"""Pacotes importados de um jogo (a "estante" de mods, instalados ou não)."""

from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from ..dominio import seguranca
from ..dominio.erros import ModManagerErro, PacoteBloqueadoErro, PacoteInvalidoErro
from ..dominio.modelos import Addon, JogoInstalado, Pacote
from ..i18n import t, tn
from ..infra.armazenamento import Armazenamento
from ..infra.arquivos import e_link, hash_arquivo, juntar_seguro
from . import leitor_pacote
from . import reconhecer as reconhecer_jogo
from .andamento import NULO, Andamento

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class MudancaAddon:
    """O que muda num addon entre a cópia que estava na biblioteca e a importada agora."""

    nome: str
    versao_antes: str
    versao_depois: str
    novo: bool = False  # o addon não existia na versão anterior
    arquivos_novos: tuple[str, ...] = ()
    arquivos_removidos: tuple[str, ...] = ()
    arquivos_alterados: tuple[str, ...] = ()  # mesmo caminho, SHA-256 diferente
    codigo_novo: tuple[str, ...] = ()  # DLL ou Lua novos ou alterados: merecem atenção na prévia

    @property
    def mudou(self) -> bool:
        return bool(self.novo or self.arquivos_novos or self.arquivos_removidos or self.arquivos_alterados)


@dataclass
class ResultadoImportacao:
    pacote: Pacote
    substituiu: str = ""  # nome de arquivo da versão anterior, se esta importação a trocou
    mudancas: list[MudancaAddon] = field(default_factory=list)
    addons_removidos: list[str] = field(default_factory=list)  # nomes dos addons que sumiram nesta versão

    @property
    def e_atualizacao(self) -> bool:
        return bool(self.substituiu)

    def resumo(self, limite: int = 8) -> str:
        """Texto simples (nunca HTML: nomes vêm do modinfo.ini de terceiros) do que mudou."""
        linhas = [
            t(
                "Versão nova de '{nome}' (substituiu {anterior} na biblioteca).",
                nome=self.pacote.nome,
                anterior=self.substituiu,
            )
        ]
        for m in self.mudancas:
            if m.novo:
                linhas.append(
                    tn(
                        "• {nome}: addon novo ({n} arquivo).",
                        "• {nome}: addon novo ({n} arquivos).",
                        len(m.arquivos_novos),
                        nome=m.nome,
                        n=len(m.arquivos_novos),
                    )
                )
                continue
            versao = (
                "%s → %s" % (m.versao_antes or "?", m.versao_depois or "?")
                if m.versao_antes != m.versao_depois
                else m.versao_depois
            )
            if not m.mudou:
                linhas.append(t("• {nome} {versao}: nenhum arquivo mudou.", nome=m.nome, versao=versao))
                continue
            linhas.append(
                t(
                    "• {nome} {versao}: novos: {novos}, alterados: {alterados}, removidos: {removidos}.",
                    nome=m.nome,
                    versao=versao,
                    novos=len(m.arquivos_novos),
                    alterados=len(m.arquivos_alterados),
                    removidos=len(m.arquivos_removidos),
                )
            )
        for nome in self.addons_removidos:
            linhas.append(t("• {nome}: não existe mais nesta versão.", nome=nome))
        codigo = [c for m in self.mudancas for c in m.codigo_novo]
        if codigo:
            exemplos = ", ".join(codigo[:limite]) + (" ..." if len(codigo) > limite else "")
            linhas.append("")
            linhas.append(
                t("Código novo ou alterado (DLL/Lua), confira na prévia antes de aplicar: {lista}", lista=exemplos)
            )
        linhas.append("")
        linhas.append(t("Nada mudou no jogo. Para levar a versão nova para o jogo, use Atualizar (passa pela prévia)."))
        return "\n".join(linhas)


def _hashes(addon: Addon) -> dict[str, str]:
    return {rel: hash_arquivo(addon.pasta_origem / rel) for rel in addon.arquivos}


def comparar(
    antigo: Pacote, novo: Pacote, regras: seguranca.Regras = seguranca.REGRAS_RE_ENGINE
) -> tuple[list[MudancaAddon], list[str]]:
    """Compara duas versões de um pacote arquivo por arquivo (SHA-256). Só lê, não muda nada."""
    mudancas = []
    for addon in novo.addons:
        velho = antigo.addon(addon.id)
        if velho is None:
            codigo = tuple(r for r in addon.arquivos if seguranca.classificar(r, regras) in _CODIGO)
            mudancas.append(MudancaAddon(addon.nome, "", addon.versao, True, addon.arquivos, (), (), codigo))
            continue
        antes, depois = _hashes(velho), _hashes(addon)
        novos = tuple(sorted(set(depois) - set(antes)))
        removidos = tuple(sorted(set(antes) - set(depois)))
        alterados = tuple(sorted(r for r in set(antes) & set(depois) if antes[r] != depois[r]))
        codigo = tuple(r for r in (*novos, *alterados) if seguranca.classificar(r, regras) in _CODIGO)
        mudancas.append(
            MudancaAddon(addon.nome, velho.versao, addon.versao, False, novos, removidos, alterados, codigo)
        )
    ids_novos = {a.id for a in novo.addons}
    removidos = [a.nome for a in antigo.addons if a.id not in ids_novos]
    return mudancas, removidos


_CODIGO = (seguranca.Categoria.NATIVO, seguranca.Categoria.SCRIPT)


class Biblioteca:
    def __init__(self, armazenamento: Armazenamento):
        self._arm = armazenamento

    def importar(
        self,
        jogo: JogoInstalado,
        origem: Path,
        pacote_id: str | None = None,
        nome: str | None = None,
        validar: leitor_pacote.Validador | None = None,
    ) -> Pacote:
        return self.importar_com_novidades(jogo, origem, pacote_id, nome, validar).pacote

    def _id_da_versao_anterior(self, jogo: JogoInstalado, provisorio: Pacote, nome_arquivo: str) -> str | None:
        """Id do pacote da biblioteca que é uma versão anterior deste (mesma `identidade`).

        Só para identidades fortes (modinfo.ini ou padrão do Nexus); com o mesmo nome de
        arquivo o id já sai igual. Prefere o pacote que tem addon instalado."""
        alvo = leitor_pacote.identidade(provisorio, nome_arquivo)
        if alvo.startswith("arquivo:"):
            return None
        pasta = self._arm.pasta_biblioteca(jogo)
        if not pasta.is_dir():
            return None
        self._recuperar_trocas(pasta)
        instalados = {c.partition("/")[0] for c in self._arm.carregar_estado(jogo).registros}
        # Mesmos pacotes que listar(), mas sem reler a biblioteca inteira a cada zip do lote: a
        # identidade salva nos metadados basta. Só lê o pacote quando ela falta (importação antiga)
        # ou quando bate (pacote ilegível não conta, como em listar()).
        iguais = []
        for sub in sorted(p for p in pasta.iterdir() if p.is_dir() and not p.name.startswith(".") and not e_link(p)):
            if seguranca.id_reservado(sub.name):
                continue
            salva = leitor_pacote.identidade_gravada(sub)
            if salva is not None and salva != alvo:
                continue
            pacote = self.pacote(jogo, sub.name)
            if pacote is not None and (salva or leitor_pacote.identidade_salva(sub, pacote)) == alvo:
                iguais.append(sub.name)
        iguais.sort(key=lambda i: i not in instalados)  # instalado primeiro; sort é estável
        return iguais[0] if iguais else None

    def importar_com_novidades(
        self,
        jogo: JogoInstalado,
        origem: Path,
        pacote_id: str | None = None,
        nome: str | None = None,
        validar: leitor_pacote.Validador | None = None,
        andamento: Andamento = NULO,
    ) -> ResultadoImportacao:
        """Importa sem nunca deixar um addon instalado sem a sua origem na biblioteca.

        Se o pacote é uma versão nova de um que já está na biblioteca (mesmo modinfo.ini ou
        mesmo mod do Nexus, mesmo com outro nome de arquivo), ele substitui o antigo em vez
        de virar outro mod, e o resultado diz o que mudou. O jogo não é tocado: instalar a
        versão nova passa pela prévia, como sempre."""
        instalados = set(self._arm.carregar_estado(jogo).registros)
        pasta = self._arm.pasta_biblioteca(jogo)
        regras = seguranca.regras_do_jogo(jogo.definicao)
        comparacao: list[tuple[str, list[MudancaAddon], list[str]]] = []  # (origem anterior, mudanças, removidos)
        pela_identidade: set[str] = set()

        def id_existente(provisorio: Pacote, nome_arquivo: str) -> str | None:
            achado = self._id_da_versao_anterior(jogo, provisorio, nome_arquivo)
            if achado:
                pela_identidade.add(achado)
            return achado

        def checar(pacote: Pacote) -> None:
            from . import frameworks  # aqui: frameworks -> reframework -> biblioteca seria import circular

            suspenso = frameworks.suspenso_para(jogo.definicao, [a for ad in pacote.addons for a in ad.arquivos])
            if suspenso is not None:
                raise PacoteBloqueadoErro(
                    t(
                        "Este mod precisa do {nome}, que está suspenso no Mod Manager. {motivo} Nada foi importado.",
                        nome=suspenso.nome,
                        motivo=t(frameworks.suspenso(suspenso)),
                    )
                )
            if pacote_id is None and pacote.id.startswith(seguranca.PREFIXO_FRAMEWORK):
                raise ModManagerErro(
                    t(
                        "O nome deste arquivo ('{id}') é reservado para os frameworks. Renomeie antes de importar.",
                        id=pacote.id,
                    )
                )
            if pacote_id is None and pacote.id in seguranca.IDS_RESERVADOS:
                raise ModManagerErro(
                    t(
                        "Este pacote parece ser o REFramework. Instale-o pela aba REFramework, que "
                        "confere a origem e o SHA-256."
                    )
                )
            instalados_dele = [c for c in instalados if c.partition("/")[0] == pacote.id]
            anterior = leitor_pacote.metadados(self._arm.pasta_biblioteca(jogo) / pacote.id)
            if (
                instalados_dele
                and pacote_id is None
                and pacote.id not in pela_identidade
                and not leitor_pacote.id_vem_do_mod_base(pacote)
                and anterior.get("origem") not in (None, origem.name)
            ):
                raise ModManagerErro(
                    t(
                        "Já existe um pacote diferente com o mesmo id ('{id}', vindo de {origem}) e com "
                        "addons instalados. Renomeie o arquivo antes de importar.",
                        id=pacote.id,
                        origem=anterior.get("origem"),
                    )
                )
            ids_novos = {a.id for a in pacote.addons}
            perdidos = [
                c for c in instalados if c.partition("/")[0] == pacote.id and c.partition("/")[2] not in ids_novos
            ]
            if perdidos:
                raise ModManagerErro(
                    t(
                        "Esta versão do pacote não tem addons que estão instalados ({lista}). "
                        "Desinstale-os antes de importar.",
                        lista=", ".join(sorted(perdidos)),
                    )
                )
            if validar:
                validar(pacote)
            antigo = self.pacote(jogo, pacote.id)  # a cópia antiga ainda está lá: compara antes de trocar
            if antigo is not None:
                comparacao.append((str(anterior.get("origem") or antigo.nome), *comparar(antigo, pacote, regras)))

        pasta.mkdir(parents=True, exist_ok=True)
        achar = id_existente if pacote_id is None else None

        def reconhecer(nomes: list[str]) -> None:
            outro = reconhecer_jogo.de_outro_jogo(nomes, jogo.definicao)
            if outro:
                raise PacoteInvalidoErro(
                    t(
                        "Este mod parece ser de {outro}, não de {jogo}. Nada foi importado.",
                        outro=t(outro),
                        jogo=jogo.definicao.nome,
                    )
                )

        pacote = leitor_pacote.importar(
            origem, pasta, pacote_id, nome, checar, achar, regras, andamento=andamento, reconhecer=reconhecer
        )
        log.info("importado %s com %d addon(s)", pacote.id, len(pacote.addons))
        if not comparacao:
            return ResultadoImportacao(pacote)
        substituiu, mudancas, removidos = comparacao[-1]
        return ResultadoImportacao(pacote, substituiu, mudancas, removidos)

    def listar(self, jogo: JogoInstalado) -> list[Pacote]:
        pasta = self._arm.pasta_biblioteca(jogo)
        if not pasta.exists():
            return []
        self._recuperar_trocas(pasta)
        regras = seguranca.regras_do_jogo(jogo.definicao)
        pacotes = []
        for sub in sorted(p for p in pasta.iterdir() if p.is_dir() and not p.name.startswith(".") and not e_link(p)):
            try:
                pacotes.append(leitor_pacote.ler(sub, sub.name, regras=regras))
            except ModManagerErro as e:
                log.warning("pacote ignorado %s: %s", sub.name, e)
        return pacotes

    @staticmethod
    def _recuperar_trocas(pasta: Path) -> None:
        """Se o programa caiu no meio de uma troca de versão, devolve a cópia antiga."""
        for antigo in pasta.glob(".antigo_*"):
            destino = pasta / antigo.name.removeprefix(".antigo_")
            if destino.exists():
                shutil.rmtree(antigo, ignore_errors=True)
            else:
                antigo.rename(destino)

    def pacote(self, jogo: JogoInstalado, pacote_id: str) -> Pacote | None:
        """Lê só a pasta deste pacote. Antes relia a biblioteca inteira a cada addon da prévia
        e do Aplicar (com 40 pacotes, 20 mods levavam 7,8 s só na prévia).

        Mesmo resultado de procurar em `listar`: id que não é um nome de pasta seguro, pasta
        oculta (começa com "."), link ou pacote ilegível devolvem None."""
        pasta = self._arm.pasta_biblioteca(jogo)
        if not pasta.is_dir() or not pacote_id or pacote_id.startswith("."):
            return None
        self._recuperar_trocas(pasta)
        try:
            sub = juntar_seguro(pasta, pacote_id)
        except ModManagerErro:
            return None
        if sub.parent != pasta.resolve() or sub.name != pacote_id or not sub.is_dir() or e_link(pasta / pacote_id):
            return None  # "a/b", outra caixa de letras ou link: listar() também não devolveria
        try:
            return leitor_pacote.ler(sub, sub.name, regras=seguranca.regras_do_jogo(jogo.definicao))
        except ModManagerErro as e:
            log.warning("pacote ignorado %s: %s", pacote_id, e)
            return None

    def remover(self, jogo: JogoInstalado, pacote_id: str) -> None:
        """Tira o pacote da estante. Quem chama garante que nenhum addon dele está instalado."""
        pasta = self._arm.pasta_biblioteca(jogo) / pacote_id
        if pasta.exists():
            shutil.rmtree(pasta)
