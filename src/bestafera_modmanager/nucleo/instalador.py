"""Instala e desinstala addons com backup, diário de transação e recuperação.

Regras de segurança (cada uma tem teste em tests/test_instalacao.py e test_transacao.py):
  1. Antes de tocar no disco, o plano inteiro vai para o DIÁRIO (diario.json), com o
     hash de cada original. Se o programa cair no meio (queda de energia, Gerenciador
     de Tarefas), a próxima operação lê o diário e desfaz o que ficou pela metade.
  2. Todo arquivo que já existia no jogo vai para o backup antes de ser substituído.
     Um backup existente NUNCA é sobrescrito, e só volta para o jogo se o hash conferir.
  3. Arquivo de outro addon instalado = conflito: nada é instalado.
  4. Dois arquivos do mesmo addon no mesmo destino (ex.: natives/STM e natives/MSG
     num pacote para as duas lojas): fica a versão da loja do jogo; sem critério, recusa.
  5. Desinstalar só mexe no que está registrado. Arquivo mudado por fora (edição do
     usuário ou atualização do jogo) é preservado, nunca perdido.
  6. Sem o backup de um original, o arquivo do jogo NÃO é apagado: o registro fica
     pendente com aviso.
  7. Mod em .pak (RE Engine) vai para a raiz como o próximo patch numerado, sempre um nome
     novo; ao sair, os .pak do Mod Manager acima dele descem um número (veja nucleo/paks.py).
     Nos jogos com pak_mods no catálogo, vai para pak_mods/<addon>/ com o nome dele.
"""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from ..dominio.erros import (
    AddonNaoInstaladoErro,
    ConflitoErro,
    ModManagerErro,
    PacoteInvalidoErro,
    TransacaoPendenteErro,
)
from ..dominio.modelos import (
    Addon,
    ArquivoInstalado,
    EstadoJogo,
    JogoInstalado,
    Loja,
    RegistroAddon,
    ResultadoInstalacao,
    chave_addon,
)
from ..i18n import t
from ..infra import arquivos as fs
from ..infra.armazenamento import Armazenamento
from . import paks

log = logging.getLogger(__name__)

_NATIVES = {Loja.GAME_PASS: "natives/MSG/", Loja.STEAM: "natives/STM/"}


def destino_no_jogo(rel: str, loja: Loja) -> str:
    """Mods do Nexus vem para Steam (natives/STM). No Game Pass a pasta e natives/MSG."""
    alvo = _NATIVES.get(loja)
    if not alvo:
        return rel
    for origem in _NATIVES.values():
        if rel.lower().startswith(origem.lower()):
            return alvo + rel[len(origem) :]
    return rel


@dataclass(frozen=True)
class Passo:
    origem_rel: str  # caminho dentro do addon
    destino_rel: str  # caminho dentro do jogo


def planejar(
    addon: Addon,
    loja: Loja,
    numerador: paks.Numerador | paks.PastaPakMods | None = None,
    pacote_id: str = "",
) -> list[Passo]:
    """Um passo por destino. Resolve duplicatas (regra 4) antes de qualquer escrita.
    Os .pak de mod recebem o nome do `numerador` (paks.destinador): o próximo número de patch, na
    ordem do nome no pacote (mod com patch_004 e patch_005 continua com o 004 antes do 005), ou
    pak_mods/<addon>/ nos jogos em que o REFramework carrega de lá."""
    grupos: dict[str, list[Passo]] = {}
    pak = sorted((rel for rel in addon.arquivos if paks.e_pak_de_mod(rel)), key=str.casefold)
    if pak and numerador is None:
        raise PacoteInvalidoErro(t("Mod em .pak precisa da pasta do jogo para ser planejado."))
    chave = chave_addon(pacote_id, addon.id)
    destinos_pak = {rel: numerador.destino(chave, rel) for rel in pak} if numerador else {}
    for rel in addon.arquivos:
        passo = Passo(rel, destinos_pak.get(rel) or destino_no_jogo(rel, loja))
        grupos.setdefault(passo.destino_rel.lower(), []).append(passo)
    plano = []
    for passos in grupos.values():
        if len(passos) == 1:
            plano.append(passos[0])
            continue
        nativos = [p for p in passos if p.origem_rel.lower() == p.destino_rel.lower()]
        if len(nativos) != 1:
            raise PacoteInvalidoErro(
                t(
                    "O addon '{nome}' tem arquivos repetidos para o mesmo destino: {lista}",
                    nome=addon.nome,
                    lista=", ".join(p.origem_rel for p in passos),
                )
            )
        plano.append(nativos[0])
    return plano


class Instalador:
    def __init__(self, armazenamento: Armazenamento):
        self._arm = armazenamento

    # ---- consulta -------------------------------------------------------
    def conflitos(self, jogo: JogoInstalado, pacote_id: str, addon: Addon) -> dict[str, str]:
        estado = self._arm.carregar_estado(jogo)
        propria = chave_addon(pacote_id, addon.id)
        achados = {}
        donos = estado.indice_donos()
        for passo in planejar(addon, jogo.loja, paks.destinador(jogo), pacote_id):
            dono = donos.get(passo.destino_rel.casefold())
            if dono and dono != propria:
                achados[passo.destino_rel] = dono
        return achados

    # ---- recuperação ----------------------------------------------------
    def recuperar_pendente(self, jogo: JogoInstalado) -> bool:
        """Desfaz uma instalação interrompida, se houver. True se havia algo para desfazer."""
        diario_path = self._arm.arquivo_diario(jogo)
        estado_pak = self._arm.carregar_estado(jogo)
        if paks.recuperar(jogo, estado_pak, diario_path):
            self._arm.salvar_estado(jogo, estado_pak)
        diario = fs.ler_json(diario_path, None)
        if not diario:
            return False
        registro = self._arm.carregar_estado(jogo).registros.get(diario.get("chave", ""))
        if registro and registro.transacao == diario.get("id"):
            # a instalação terminou (estado gravado); só o diário não chegou a ser apagado
            _apagar_diario(diario_path)
            return False
        if not jogo.pasta.exists():
            raise TransacaoPendenteErro(
                t(
                    "Há uma instalação interrompida em {pasta}, mas a pasta do jogo não existe mais. Nada foi "
                    "mexido; reinstale o jogo na mesma pasta ou descarte a pendência no Diagnóstico.",
                    pasta=jogo.pasta,
                )
            )
        log.warning("instalacao interrompida de %s encontrada; desfazendo", diario.get("chave"))
        falhas = self._desfazer(jogo, diario)
        if falhas:
            raise TransacaoPendenteErro(
                t(
                    "Uma instalação anterior ficou pela metade e não deu para desfazer tudo ({detalhes}). "
                    "Feche o jogo e tente de novo.",
                    detalhes="; ".join(falhas[:3]),
                )
            )
        diario_path.unlink(missing_ok=True)
        return True

    def _desfazer(self, jogo: JogoInstalado, diario: dict) -> list[str]:
        """Melhor esforco: tenta cada item e devolve o que falhou.

        Um backup só é restaurado se o hash dele bate com o do original anotado no diário
        ANTES da cópia. Assim um backup incompleto nunca vai por cima do original."""
        backup_base = Path(diario["pasta_backup"])
        falhas, restaurados = [], []
        for e in reversed(diario["entradas"]):
            try:
                destino = fs.juntar_seguro(jogo.pasta, e["caminho"])
                if not e["existia"]:
                    # só apaga o que é o arquivo do mod: algo diferente ali não foi o Mod Manager que pôs
                    if destino.exists() and fs.hash_arquivo(destino) == e.get("hash_novo"):
                        fs.remover_arquivo(destino)
                    elif destino.exists():
                        log.warning("recuperacao: %s nao e o arquivo do mod; mantido", e["caminho"])
                    continue
                backup = fs.juntar_seguro(backup_base, e["caminho"])
                original = e["hash_original"]
                if destino.exists() and fs.hash_arquivo(destino) == original:
                    restaurados.append(backup)  # original ainda intacto no jogo
                elif backup.exists() and fs.hash_arquivo(backup) == original:
                    fs.copiar(backup, destino)
                    restaurados.append(backup)
                else:
                    falhas.append(
                        t("{arquivo}: o original não confere com o backup; nada foi sobrescrito", arquivo=e["caminho"])
                    )
            except Exception as erro:  # um item que falha não impede os outros
                falhas.append("%s: %s" % (e["caminho"], erro))
        if not falhas:
            for b in restaurados:
                b.unlink(missing_ok=True)
            fs.remover_pastas_vazias(jogo.pasta, diario.get("pastas", []))
        return falhas

    # ---- instalar -------------------------------------------------------
    def instalar(self, jogo: JogoInstalado, pacote_id: str, addon: Addon) -> ResultadoInstalacao:
        self.recuperar_pendente(jogo)
        chave = chave_addon(pacote_id, addon.id)
        plano = planejar(addon, jogo.loja, paks.destinador(jogo), pacote_id)  # valida duplicatas antes de tudo
        for passo in plano:
            if not (addon.pasta_origem / passo.origem_rel).is_file():
                raise PacoteInvalidoErro(
                    t(
                        "Um arquivo do pacote sumiu da biblioteca: {arquivo}. Importe o pacote de novo.",
                        arquivo=passo.origem_rel,
                    )
                )
        conflitos = self.conflitos(jogo, pacote_id, addon)
        if conflitos:
            raise ConflitoErro(conflitos)

        avisos: list[str] = []
        estado = self._arm.carregar_estado(jogo)
        if chave in estado.registros:  # reinstalar = atualizar
            avisos += self._desinstalar_registro(jogo, estado, chave)
            if chave in estado.registros:
                raise TransacaoPendenteErro(
                    t("A versão antiga não saiu por completo; nada foi instalado. {avisos}", avisos=" ".join(avisos))
                )

        # Números dos .pak só agora: desinstalar a versão antiga (acima) pode ter liberado números.
        plano = planejar(addon, jogo.loja, paks.destinador(jogo), pacote_id)
        for passo in plano:
            numerado = paks.e_pak_de_mod(passo.origem_rel) and paks.e_pak_de_mod(passo.destino_rel)
            if numerado and (jogo.pasta / passo.destino_rel).exists():
                # o numerador só dá nomes livres; se apareceu um arquivo ali no meio tempo, não mexe nele
                raise ModManagerErro(
                    t("{arquivo} apareceu no jogo agora há pouco. Nada foi instalado.", arquivo=passo.destino_rel)
                )
        pasta_backup = self._arm.pasta_backup(jogo, chave)
        diario = self._montar_diario(jogo, chave, plano, pasta_backup, addon.pasta_origem)
        fs.gravar_json_atomico(self._arm.arquivo_diario(jogo), diario)
        registro = RegistroAddon(
            addon.id, pacote_id, addon.nome, addon.versao, pastas_criadas=diario["pastas"], transacao=diario["id"]
        )
        try:
            for passo, entrada in zip(plano, diario["entradas"], strict=True):
                destino = fs.juntar_seguro(jogo.pasta, passo.destino_rel)
                if entrada["existia"]:
                    backup = fs.juntar_seguro(pasta_backup, passo.destino_rel)
                    fs.copiar(destino, backup)
                    if fs.hash_arquivo(backup) != entrada["hash_original"]:  # cópia ruim: aborta e desfaz
                        raise ModManagerErro(
                            t("O backup de {arquivo} não conferiu. Nada foi instalado.", arquivo=passo.destino_rel)
                        )
                gravado = fs.copiar(addon.pasta_origem / passo.origem_rel, destino)
                if gravado != entrada["hash_novo"]:
                    # O arquivo da biblioteca mudou no meio. O que foi gravado é nosso (o hash veio da
                    # própria cópia), então o desfazer pode tirá-lo: anota o hash real antes de abortar.
                    entrada["hash_novo"] = gravado
                    raise ModManagerErro(
                        t(
                            "O pacote mudou durante a instalação ({arquivo}). Nada foi instalado.",
                            arquivo=passo.destino_rel,
                        )
                    )
                registro.arquivos.append(
                    ArquivoInstalado(
                        passo.destino_rel,
                        gravado,  # hash calculado na cópia: não precisa reler o arquivo do jogo
                        passo.destino_rel if entrada["existia"] else None,
                        entrada["hash_original"],
                    )
                )
            estado.registros[chave] = registro
            self._arm.salvar_estado(jogo, estado)
        except Exception as erro:
            log.exception("instalacao de %s falhou; desfazendo", chave)
            falhas = self._desfazer(jogo, diario)
            if falhas:
                raise TransacaoPendenteErro(
                    t(
                        "{erro}. Não deu para desfazer tudo agora ({detalhes}); o Mod Manager tenta de novo na "
                        "próxima operação.",
                        erro=erro,
                        detalhes="; ".join(falhas[:3]),
                    )
                ) from erro
            _apagar_diario(self._arm.arquivo_diario(jogo))
            raise
        _apagar_diario(self._arm.arquivo_diario(jogo))  # se falhar, a recuperação reconhece pelo id
        log.info("instalado %s (%d arquivos)", chave, len(registro.arquivos))
        return ResultadoInstalacao(registro, avisos)

    def _montar_diario(
        self, jogo: JogoInstalado, chave: str, plano: list[Passo], pasta_backup: Path, addon_pasta: Path
    ) -> dict:
        entradas: list[dict] = []
        pastas: list[str] = []
        raiz = jogo.pasta.resolve()
        for passo in plano:
            destino = fs.juntar_seguro(jogo.pasta, passo.destino_rel)
            existia = destino.exists()
            if existia and fs.juntar_seguro(pasta_backup, passo.destino_rel).exists():
                raise TransacaoPendenteErro(
                    t(
                        "Já existe um backup antigo de {arquivo} em {pasta}. Ele não será sobrescrito; "
                        "confira essa pasta antes de instalar.",
                        arquivo=passo.destino_rel,
                        pasta=pasta_backup,
                    )
                )
            entradas.append(
                {
                    "caminho": passo.destino_rel,
                    "existia": existia,
                    "hash_original": fs.hash_arquivo(destino) if existia else None,
                    "hash_novo": fs.hash_arquivo(addon_pasta / passo.origem_rel),
                }
            )
            for pasta in _pastas_novas(raiz, destino):
                if pasta not in pastas:
                    pastas.append(pasta)
        return {
            "id": uuid.uuid4().hex,
            "chave": chave,
            "pasta_backup": str(pasta_backup),
            "entradas": entradas,
            "pastas": pastas,
        }

    # ---- saídas de emergência (sempre confirmadas pelo usuário) ------------
    def esquecer(self, jogo: JogoInstalado, chave: str) -> str:
        estado = self._arm.carregar_estado(jogo)
        if chave not in estado.registros:
            raise AddonNaoInstaladoErro(t("O addon não está instalado: {chave}", chave=chave))
        guarda = _pasta_unica(self._arm.pasta_alterados(jogo))
        backup = self._arm.pasta_backup(jogo, chave)
        if backup.exists():
            guarda.mkdir(parents=True, exist_ok=True)
            backup.rename(guarda / "backup")
        del estado.registros[chave]
        self._arm.salvar_estado(jogo, estado)
        if (guarda / "backup").exists():
            return t(
                "Registro esquecido. Os arquivos do jogo não foram mexidos; os originais guardados estão em {pasta}",
                pasta=guarda / "backup",
            )
        return t("Registro esquecido. Os arquivos do jogo não foram mexidos.")

    def descartar_diario(self, jogo: JogoInstalado) -> str:
        diario = self._arm.arquivo_diario(jogo)
        dados = fs.ler_json(diario, None)
        if not dados:
            return t("Não há instalação pendente.")
        guarda = _pasta_unica(self._arm.pasta_alterados(jogo))
        guarda.mkdir(parents=True, exist_ok=True)
        backup = Path(dados.get("pasta_backup", ""))
        if backup.is_dir():
            backup.rename(guarda / "backup")
        diario.rename(guarda / "diario.json")
        return t("Pendência descartada sem mexer no jogo. Diário e backups guardados em {pasta}", pasta=guarda)

    # ---- desinstalar ----------------------------------------------------
    def desinstalar(self, jogo: JogoInstalado, chave: str) -> list[str]:
        """Remove o addon. Devolve avisos para mostrar ao usuário."""
        self.recuperar_pendente(jogo)
        estado = self._arm.carregar_estado(jogo)
        if chave not in estado.registros:
            raise AddonNaoInstaladoErro(t("O addon não está instalado: {chave}", chave=chave))
        return self._desinstalar_registro(jogo, estado, chave)

    def _desinstalar_registro(self, jogo: JogoInstalado, estado: EstadoJogo, chave: str) -> list[str]:
        registro = estado.registros[chave]
        pasta_backup = self._arm.pasta_backup(jogo, chave)
        guarda = _pasta_unica(self._arm.pasta_alterados(jogo))
        avisos: list[str] = []
        pendentes: list[ArquivoInstalado] = []
        backups_usados: list[Path] = []
        for arq in registro.arquivos:
            destino = fs.juntar_seguro(jogo.pasta, arq.caminho)
            atual = fs.hash_arquivo(destino) if destino.exists() else None
            if arq.backup:
                backup = fs.juntar_seguro(pasta_backup, arq.backup)
                if not backup.exists():
                    pendentes.append(arq)
                    avisos.append(
                        t(
                            "{arquivo}: o backup do original não foi encontrado; o arquivo foi mantido no jogo.",
                            arquivo=arq.caminho,
                        )
                    )
                    continue
                original = fs.hash_arquivo(backup)
                if arq.hash_original and original != arq.hash_original:
                    # backup estragado (disco, antivírus): nunca vai por cima do que está no jogo
                    pendentes.append(arq)
                    avisos.append(
                        t(
                            "{arquivo}: o backup do original está corrompido; o arquivo foi mantido no "
                            "jogo. Use 'Verificar arquivos' da loja do jogo para recuperar o original.",
                            arquivo=arq.caminho,
                        )
                    )
                    continue
                if atual is None:
                    # o jogo (ou o usuário) tirou o arquivo: não ressuscita a versão antiga
                    fs.copiar(backup, fs.juntar_seguro(guarda / "original_antigo", arq.caminho))
                    avisos.append(
                        t(
                            "{arquivo} não estava mais no jogo e o original antigo não foi devolvido. Ele "
                            "está em {pasta}",
                            arquivo=arq.caminho,
                            pasta=guarda,
                        )
                    )
                elif atual not in (arq.hash, original):
                    # mudou depois da instalação: fica o atual; o original antigo vai para a guarda
                    fs.copiar(backup, fs.juntar_seguro(guarda / "original_antigo", arq.caminho))
                    avisos.append(
                        t(
                            "{arquivo} foi alterado depois da instalação (edição ou atualização do jogo) "
                            "e foi mantido. O original antigo está em {pasta}",
                            arquivo=arq.caminho,
                            pasta=guarda,
                        )
                    )
                elif atual != original:
                    fs.copiar(backup, destino)
                backups_usados.append(backup)
            elif atual is not None:
                if atual != arq.hash and not arq.caminho.lower().startswith("reframework/"):
                    # fora da pasta de scripts, um arquivo diferente provavelmente é do jogo (atualização)
                    avisos.append(
                        t(
                            "{arquivo} foi alterado por fora (talvez por uma atualização do jogo) e foi "
                            "mantido no jogo.",
                            arquivo=arq.caminho,
                        )
                    )
                    continue
                if atual != arq.hash:
                    fs.copiar(destino, fs.juntar_seguro(guarda, arq.caminho))
                    avisos.append(
                        t(
                            "{arquivo} tinha sido alterado por fora; cópia guardada em {pasta}",
                            arquivo=arq.caminho,
                            pasta=guarda,
                        )
                    )
                fs.remover_arquivo(destino)
        if pendentes:
            registro.arquivos = pendentes
        else:
            del estado.registros[chave]
        self._arm.salvar_estado(jogo, estado)
        # backups só saem depois do estado gravado: repetir a operação continua seguro
        for b in backups_usados:
            b.unlink(missing_ok=True)
        if not pendentes:
            self._limpar_pastas(jogo, estado, registro.pastas_criadas)
        if any(paks.e_pak_de_mod(a.caminho) for a in registro.arquivos):
            avisos += paks.compactar(
                jogo, estado, self._arm.arquivo_diario(jogo), lambda e: self._arm.salvar_estado(jogo, e)
            )
        log.info("desinstalado %s (%d pendente[s])", chave, len(pendentes))
        return avisos

    def _limpar_pastas(self, jogo: JogoInstalado, estado: EstadoJogo, pastas: list[str]) -> None:
        """Apaga as pastas vazias criadas pelo Mod Manager, inclusive as que outro addon segurava."""
        candidatas = set(pastas) | set(estado.pastas_pendentes)
        fs.remover_pastas_vazias(jogo.pasta, list(candidatas))
        restantes = sorted(p for p in candidatas if fs.juntar_seguro(jogo.pasta, p).exists())
        if restantes != estado.pastas_pendentes:
            estado.pastas_pendentes = restantes
            self._arm.salvar_estado(jogo, estado)


def _pastas_novas(raiz: Path, destino: Path) -> list[str]:
    """Pastas que não existem ainda entre a raiz do jogo e o arquivo (para apagar depois)."""
    novas = []
    pasta = destino.parent
    while pasta != raiz and not pasta.exists():
        novas.append(pasta.relative_to(raiz).as_posix())
        pasta = pasta.parent
    return novas


def _apagar_diario(caminho: Path) -> None:
    try:
        caminho.unlink(missing_ok=True)
    except OSError:
        log.warning("nao deu para apagar %s agora; a recuperacao reconhece a transacao concluida", caminho)


def _pasta_unica(base: Path) -> Path:
    """Pasta nova a cada desinstalação: cópias guardadas nunca se sobrescrevem."""
    nome = time.strftime("%Y%m%d-%H%M%S")
    pasta, n = base / nome, 2
    while pasta.exists():
        pasta, n = base / ("%s_%d" % (nome, n)), n + 1
    return pasta
