"""Fachada do Mod Manager: o único ponto que a interface conhece.

A interface nunca fala com disco, rede ou serviços direto: chama métodos daqui e
recebe tipos do domínio (ou os reexportados abaixo). Isso deixa a UI trocável e o
núcleo testável sozinho. Tudo que muda o jogo passa por aqui e fica na Atividade.
"""

from __future__ import annotations

import logging
import shutil
import tempfile
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from enum import IntEnum
from pathlib import Path, PurePosixPath

from . import __version__
from .dominio import seguranca
from .dominio.erros import CanceladoErro, ModManagerErro
from .dominio.modelos import (
    Addon,
    Configuracao,
    EventoAtividade,
    JogoInstalado,
    Pacote,
    Perfil,
    RegistroAddon,
    ResultadoInstalacao,
    Verificacao,
    chave_addon,
)
from .i18n import marcar, t, tn
from .infra import arquivos as fs
from .infra import instancia, rede
from .infra.armazenamento import Armazenamento
from .nucleo import (
    analise,
    app_instalado,
    atualizacoes,
    categorias,
    conferencia,
    detector,
    frameworks,
    lancador,
    leitor_log,
    leitor_pacote,
    reframework,
)
from .nucleo.analise import AnaliseAddon
from .nucleo.andamento import NULO as andamento_nulo
from .nucleo.andamento import Andamento
from .nucleo.atualizacoes import NovaVersao
from .nucleo.biblioteca import Biblioteca, MudancaAddon, ResultadoImportacao
from .nucleo.categorias import Categoria
from .nucleo.conferencia import RelatorioConferencia
from .nucleo.frameworks import Framework
from .nucleo.instalador import Instalador
from .nucleo.leitor_log import EntradaLog
from .nucleo.perfis import GerenciadorPerfis
from .nucleo.plano import Acao, Planejador, Plano, ResultadoAplicacao, Situacao
from .nucleo.pontos import GerenciadorPontos, Volta
from .nucleo.reframework import Download
from .nucleo.verificador import Verificador

__all__ = [
    "Acao",
    "AnaliseAddon",
    "Categoria",
    "Download",
    "EntradaLog",
    "FalhaImportacao",
    "Framework",
    "InstaladoNoJogo",
    "ModManager",
    "MudancaAddon",
    "NovaVersao",
    "PacoteSemUso",
    "Plano",
    "RelatorioConferencia",
    "ResultadoAplicacao",
    "ResultadoImportacao",
    "ResultadoInstalacao",
    "ResultadoLote",
    "SaidaDesinstalacao",
    "Situacao",
    "SituacaoAddon",
    "SituacaoFramework",
    "Volta",
]

log = logging.getLogger(__name__)

# Textos de versões anteriores que ainda podem estar gravados na Atividade de quem atualizou.
# Ficam aqui (e no catálogo) só para continuarem traduzidos na tela; nada novo usa estes textos.
TEXTOS_ANTIGOS_DA_ATIVIDADE = (
    marcar("Importou o pacote {nome} ({n} addon(s)) de {origem} {sha}"),
    marcar("Conferiu {n} arquivo(s) de mod e {b} original(is) no backup: {p} problema(s)"),
    marcar("Instalou {nome} {versao} ({n} arquivo(s), {dll} DLL)"),
    marcar("Desfez a última aplicação ({n} mudança(s))"),
    # descartar_pendencia (sem uso: o Diagnóstico descarta pelo corrigir, que registra o resultado)
    marcar("Descartou uma instalação pendente (arquivos do jogo não mexidos)"),
)


@dataclass(frozen=True)
class SituacaoAddon:
    """Linha da tela de mods."""

    pacote: Pacote
    addon: Addon
    chave: str
    instalado: bool
    versao_instalada: str
    orfao: bool = False  # instalado, mas o pacote não está mais na biblioteca
    categoria: Categoria = Categoria.OUTROS
    categoria_manual: bool = False  # o usuário escolheu a categoria (não foi deduzida)

    @property
    def tem_atualizacao(self) -> bool:
        return self.instalado and not self.orfao and self.addon.versao != self.versao_instalada


@dataclass(frozen=True)
class SituacaoFramework:
    """Linha da aba Frameworks."""

    framework: Framework
    situacao: str  # frameworks.AUSENTE, CONFERIDO, SEM_CONFERENCIA ou POR_FORA
    versao_instalada: str  # tag da release instalada pelo Mod Manager ("" se não foi ele)
    faltam: tuple[str, ...]  # nomes dos frameworks de que este depende e que não estão no jogo
    # Motivo (texto-fonte) se não dá para instalar: suspenso (frameworks.SUSPENSOS) ou sem serventia
    # nesta instalação (ex.: SuperBLT 64-bit no PAYDAY 2 antigo, 32-bit).
    suspenso: str = ""
    link: str = ""  # página oficial para instalar por conta própria (frameworks.link_indisponivel)


@dataclass(frozen=True)
class InstaladoNoJogo:
    """O que o Mod Manager deixou num jogo: mostrado ao desinstalar o app."""

    jogo: JogoInstalado
    mods: int
    reframework: bool
    pasta_existe: bool


@dataclass
class ResultadoRestauracao:
    restaurados: list[str] = field(default_factory=list)  # nomes dos jogos que voltaram ao original
    falhas: list[str] = field(default_factory=list)  # "Jogo: motivo"


def _com_categoria(linha: SituacaoAddon, manual: str | None) -> SituacaoAddon:
    try:
        return replace(linha, categoria=Categoria(manual), categoria_manual=True)
    except ValueError:  # nenhuma escolha (None) ou valor que não existe mais: volta para a deduzida
        return replace(linha, categoria=categorias.deduzir(linha.addon.arquivos))


def _talvez_antivirus(erro: OSError, nome: str, download: Download) -> None:
    """O Windows Defender (ou outro antivírus) costuma bloquear frameworks como o CET, que injetam
    código no jogo. O Python só diz "[Errno 22] Invalid argument": aqui vira uma explicação, com a
    origem e o hash para o usuário decidir. O Mod Manager nunca mexe no antivírus."""
    if not fs.bloqueado_pelo_antivirus(erro):
        return
    log.warning("antivirus bloqueou %s (%s): %s", download.nome, download.repositorio, erro)
    raise ModManagerErro(
        t(
            "O antivírus do Windows bloqueou o {arquivo} logo depois do download, então nada foi instalado.\n\n"
            "Ele veio da release oficial em github.com/{repo}. SHA-256 publicado: {sha}\n\n"
            "{nome} coloca código dentro do jogo, e antivírus às vezes marcam isso como ameaça por engano. "
            "Se você confia no projeto, permita o arquivo em Segurança do Windows > Proteção contra vírus e "
            "ameaças > Histórico de proteção e tente de novo. Se não, deixe bloqueado.",
            arquivo=download.nome,
            repo=download.repositorio,
            sha=download.sha256 or "-",
            nome=nome,
        )
    ) from erro


@dataclass(frozen=True)
class PacoteSemUso:
    """Pacote da biblioteca sem nenhum addon instalado no jogo: pode ser apagado para liberar espaço."""

    jogo: JogoInstalado
    pacote_id: str
    tamanho: int


@dataclass(frozen=True)
class FalhaImportacao:
    """Um item do lote que não entrou na biblioteca, com o motivo (texto já traduzido)."""

    arquivo: str  # só o nome do arquivo ou da pasta, nunca o caminho inteiro
    motivo: str


@dataclass
class ResultadoLote:
    """Resultado de importar vários mods de uma vez: cada item entra ou é recusado sozinho."""

    importados: list[ResultadoImportacao] = field(default_factory=list)
    falhas: list[FalhaImportacao] = field(default_factory=list)
    cancelado_em: str = ""  # item que estava entrando quando o usuário cancelou (não ficou nada dele)
    nao_tentados: int = 0  # itens que nem começaram por causa do cancelamento

    @property
    def total(self) -> int:
        return len(self.importados) + len(self.falhas)

    @property
    def cancelado(self) -> bool:
        return bool(self.cancelado_em or self.nao_tentados)

    def resumo(self, limite: int = 12) -> str:
        """Texto simples (nunca HTML: nomes de arquivo e de mod vêm de terceiros)."""
        linhas = []
        if self.cancelado:
            linhas.append(t("Importação cancelada."))
            if self.cancelado_em:
                linhas.append(t("{nome} estava entrando e não ficou na biblioteca.", nome=self.cancelado_em))
            if self.nao_tentados:
                linhas.append(
                    tn(
                        "{n} mod nem começou.",
                        "{n} mods nem começaram.",
                        self.nao_tentados,
                        n=self.nao_tentados,
                    )
                )
            linhas.append("")
        linhas.append(
            tn(
                "{ok} de {total} mod importado.",
                "{ok} de {total} mods importados.",
                self.total,
                ok=len(self.importados),
                total=self.total,
            )
        )
        if self.importados:
            linhas.append(t("Marque os addons e clique em Revisar e aplicar."))
        if self.falhas:
            linhas += ["", t("Não importados (os outros não foram afetados):")]
            linhas += [t("• {arquivo}: {motivo}", arquivo=f.arquivo, motivo=f.motivo) for f in self.falhas[:limite]]
            if len(self.falhas) > limite:
                linhas.append(t("... e mais {n}.", n=len(self.falhas) - limite))
        novos = [r for r in self.importados if r.e_atualizacao]
        if novos:
            linhas += ["", t("Versões novas na biblioteca:")]
            linhas += [
                t("• {nome} (substituiu {anterior})", nome=r.pacote.nome, anterior=r.substituiu) for r in novos[:limite]
            ]
            if len(novos) > limite:
                linhas.append(t("... e mais {n}.", n=len(novos) - limite))
        return "\n".join(linhas)


class SaidaDesinstalacao(IntEnum):
    """Código de saída de `--desinstalar`, lido pelo desinstalador (instalador/*.iss)."""

    APAGAR_DADOS = 0  # nada mais depende dos dados: o desinstalador apaga a pasta toda
    MANTER_DADOS = 3  # ainda há backups necessários: a pasta fica e o usuário é avisado
    APP_ABERTO = 4  # o app está aberto: o desinstalador não apaga nada dos dados


class ModManager:
    def __init__(self, armazenamento: Armazenamento | None = None):
        self._arm = armazenamento or Armazenamento()
        self._biblioteca = Biblioteca(self._arm)
        self._instalador = Instalador(self._arm)
        self._perfis = GerenciadorPerfis(self._arm)
        self._pontos = GerenciadorPontos(self._arm)
        self._verificador = Verificador(self._arm)
        self._planejador = Planejador(self._arm, self._instalador, self._achar_addon)
        self._zips_oficiais: dict[Path, str] = {}  # cópia privada do zip escolhido -> SHA-256 conferido

    @property
    def pasta_dados(self) -> Path:
        return self._arm.raiz

    @property
    def pasta_logs(self) -> Path:
        return self._arm.pasta_logs()

    # ---- configuração e atividade ---------------------------------------------
    def config(self) -> Configuracao:
        return self._arm.carregar_config()

    def salvar_config(self, config: Configuracao) -> None:
        self._arm.salvar_config(config)

    def atividade(self, limite: int = 500) -> list[EventoAtividade]:
        return self._arm.carregar_atividade(limite)

    def _registrar(self, jogo: JogoInstalado | None, texto: str, **valores: object) -> None:
        self._arm.registrar_atividade(
            EventoAtividade(
                time.time(), jogo.definicao.nome if jogo else "", texto, {k: str(v) for k, v in valores.items()}
            )
        )

    @staticmethod
    def conexoes() -> list[rede.Conexao]:
        """Todas as conexões que o Mod Manager abriu nesta sessão (tela Sobre)."""
        return rede.historico()

    # ---- jogos ----------------------------------------------------------------
    def jogos(self) -> list[JogoInstalado]:
        return self._arm.carregar_jogos()

    def detectar_jogos(self) -> list[JogoInstalado]:
        """Junta os jogos achados agora com os já conhecidos (os manuais não somem)."""
        conhecidos = {_chave_pasta(j.pasta): j for j in self.jogos()}
        for j in detector.detectar():
            if _chave_pasta(j.pasta) not in conhecidos:
                conhecidos = self._registrar_novo(conhecidos, j)
        return self._salvar_lista(conhecidos)

    def adicionar_jogo(self, pasta: Path) -> JogoInstalado:
        jogo = detector.identificar_pasta(pasta)
        conhecidos = {_chave_pasta(j.pasta): j for j in self.jogos()}
        if _chave_pasta(jogo.pasta) not in conhecidos:
            self._salvar_lista(self._registrar_novo(conhecidos, jogo))
        return jogo

    def remover_jogo_da_lista(self, jogo: JogoInstalado) -> None:
        """Só tira da lista. Com mods instalados, recusa: sem o registro não daria para restaurar."""
        if self._arm.carregar_estado(jogo).registros:
            raise ModManagerErro(
                t(
                    "Este jogo ainda tem mods instalados pelo Mod Manager. Use 'Restaurar jogo original' "
                    "antes de tirá-lo da lista."
                )
            )
        self._salvar_lista({_chave_pasta(j.pasta): j for j in self.jogos() if j.chave != jogo.chave})

    def _registrar_novo(self, conhecidos: dict[str, JogoInstalado], novo: JogoInstalado) -> dict[str, JogoInstalado]:
        """Jogo movido de pasta (app Xbox, letra de unidade nova): se existe um registro do
        mesmo jogo e loja numa pasta que sumiu, os dados (estado e backups) vêm junto.
        Sem isso, o mod reinstalado faria backup de si mesmo como se fosse o original."""
        for chave, antigo in list(conhecidos.items()):
            if (
                antigo.id == novo.id
                and antigo.loja == novo.loja
                and not antigo.pasta.exists()
                and self._arm.carregar_estado(antigo).registros
                and not self._arm.arquivo_diario(antigo).exists()  # diário aponta para a pasta antiga
                and self._arm.mover_dados(antigo, novo)
            ):
                log.info("dados de %s migrados de %s para %s", novo.id, antigo.pasta, novo.pasta)
                del conhecidos[chave]
                break
        conhecidos[_chave_pasta(novo.pasta)] = novo
        return conhecidos

    def _salvar_lista(self, conhecidos: dict[str, JogoInstalado]) -> list[JogoInstalado]:
        jogos = sorted(conhecidos.values(), key=lambda j: (j.definicao.nome, j.loja.value, str(j.pasta)))
        self._arm.salvar_jogos(jogos)
        return jogos

    def lancar(self, jogo: JogoInstalado) -> None:
        lancador.lancar(jogo)

    def recuperar_pendencias(self) -> list[str]:
        """Roda ao abrir o programa: desfaz instalações interrompidas. Devolve o que fez."""
        feitos = []
        for jogo in self.jogos():
            try:
                if self._instalador.recuperar_pendente(jogo):
                    feitos.append(t("Instalação interrompida desfeita em {jogo}.", jogo=jogo.definicao.nome))
                    self._registrar(jogo, marcar("Desfez uma instalação que tinha sido interrompida"))
            except ModManagerErro as e:
                feitos.append("%s: %s" % (jogo.definicao.nome, e))
        return feitos

    # ---- desinstalação do app ---------------------------------------------------
    def instalado_nos_jogos(self) -> list[InstaladoNoJogo]:
        """Jogos onde ainda há mod ou REFramework instalado pelo Mod Manager."""
        achados = []
        for jogo in self.jogos():
            registros = self._arm.carregar_estado(jogo).registros
            if not registros:
                continue
            rf = any(c.startswith(reframework.PACOTE_ID + "/") for c in registros)
            achados.append(InstaladoNoJogo(jogo, len(registros) - int(rf), rf, jogo.pasta.is_dir()))
        return achados

    def restaurar_todos(self) -> ResultadoRestauracao:
        """Devolve todos os jogos ao original (usado ao desinstalar o app).

        Jogo cuja pasta não existe mais (desinstalado da loja) não tem o que restaurar e conta
        como restaurado. Se a unidade inteira sumiu (HD externo desconectado), é falha: o jogo
        ainda existe e precisa dos backups. Qualquer falha fica registrada e os backups ficam.
        """
        resultado = ResultadoRestauracao()
        for item in self.instalado_nos_jogos():
            nome = item.jogo.definicao.nome
            if not item.pasta_existe:
                unidade = item.jogo.pasta.anchor
                if unidade and not Path(unidade).exists():
                    resultado.falhas.append(
                        "%s: %s" % (nome, t("a unidade {unidade} não está conectada", unidade=unidade))
                    )
                else:
                    resultado.restaurados.append(nome)
                continue
            try:
                self._instalador.recuperar_pendente(item.jogo)
                plano = self.restaurar_original(item.jogo)
                if plano.impedimentos:
                    resultado.falhas.extend("%s: %s" % (nome, i.impedimento) for i in plano.impedimentos)
                    continue
                aplicado = self.aplicar(item.jogo, plano)
            except (ModManagerErro, OSError) as e:
                resultado.falhas.append("%s: %s" % (nome, e))
                continue
            if aplicado.falhas or self._arm.carregar_estado(item.jogo).registros:
                motivos = aplicado.falhas or [t("ainda há arquivos instalados")]
                resultado.falhas.extend("%s: %s" % (nome, m) for m in motivos)
            else:
                resultado.restaurados.append(nome)
        return resultado

    # ---- espaço e limpeza --------------------------------------------------------
    def espaco_ocupado(self) -> dict[str, int]:
        """Bytes usados na pasta de dados: biblioteca (pacotes importados), backups e o total."""
        uso = {"biblioteca": 0, "backups": 0, "total": fs.tamanho_pasta(self._arm.raiz)}
        for jogo in self.jogos():
            uso["biblioteca"] += fs.tamanho_pasta(self._arm.pasta_biblioteca(jogo))
            uso["backups"] += fs.tamanho_pasta(self._arm.pasta_jogo(jogo) / "backup")
        return uso

    def pacotes_sem_uso(self) -> list[PacoteSemUso]:
        """Pacotes de cada jogo que não têm nenhum addon instalado nele."""
        achados = []
        for jogo in self.jogos():
            em_uso = {c.partition("/")[0] for c in self._arm.carregar_estado(jogo).registros}
            for pacote in self._biblioteca.listar(jogo):
                if pacote.id not in em_uso:
                    pasta = fs.juntar_seguro(self._arm.pasta_biblioteca(jogo), pacote.id)
                    achados.append(PacoteSemUso(jogo, pacote.id, fs.tamanho_pasta(pasta)))
        return achados

    def apagar_pacotes_sem_uso(self) -> tuple[int, int]:
        """Tira da biblioteca os pacotes sem uso. Não mexe em nenhum jogo. Devolve (quantos, bytes)."""
        quantos, liberado = 0, 0
        for item in self.pacotes_sem_uso():
            self.remover_pacote(item.jogo, item.pacote_id)  # confere de novo que nada dele está instalado
            quantos += 1
            liberado += item.tamanho
        return quantos, liberado

    # ---- mods -----------------------------------------------------------------
    def importar(self, jogo: JogoInstalado, origem: Path) -> Pacote:
        return self.importar_com_novidades(jogo, origem).pacote

    def importar_com_novidades(
        self, jogo: JogoInstalado, origem: Path, andamento: Andamento = andamento_nulo, nome: str | None = None
    ) -> ResultadoImportacao:
        """Importa para a biblioteca. Se for versão nova de um pacote que já estava lá, diz o que muda.
        `andamento` recebe o progresso da extração e pode cancelar antes de a biblioteca mudar.
        `nome` troca o nome do arquivo como nome e id do pacote (zips repetidos de um pacote de pacotes)."""
        resultado = self._biblioteca.importar_com_novidades(jogo, origem, nome=nome, andamento=andamento)
        pacote = resultado.pacote
        sha = fs.hash_arquivo(origem) if origem.is_file() else ""
        self._registrar(
            jogo,
            marcar("Importou o pacote {nome} de {origem} (addons: {n}) {sha}"),
            nome=pacote.nome,
            n=len(pacote.addons),
            origem=origem.name,
            sha=("SHA-256 " + sha) if sha else "",
        )
        if resultado.e_atualizacao and resultado.substituiu != origem.name:
            self._registrar(
                jogo,
                marcar("{origem} substituiu {anterior} na biblioteca (versão nova do mesmo mod)"),
                origem=origem.name,
                anterior=resultado.substituiu,
            )
        return resultado

    def importar_varios(
        self,
        jogo: JogoInstalado,
        origens: Sequence[Path],
        progresso: Callable[[int, int, str], None] | None = None,
        cancelar: threading.Event | None = None,
    ) -> ResultadoLote:
        """Importa um de cada vez, na ordem recebida. Um pacote recusado (script do Windows, zip
        quebrado, mod de outro jogo...) entra em `falhas` com o motivo e o lote continua: cada
        importação já é tudo-ou-nada sozinha, então um item recusado não deixa resto na
        biblioteca nem mexe nos outros.

        Pasta ou zip que só tem .zip dentro (a pasta de downloads, um zip com vários mods
        zipados) vira mais itens do lote, um nível só: os .zip de dentro são importados como
        qualquer outro, com todas as conferências. Os de um zip são tirados para uma pasta
        temporária da biblioteca, apagada no fim.

        `progresso(feito, total, texto)`: `feito`/`total` medem o lote inteiro (em milésimos de
        item, contando os bytes extraídos do item atual) e `texto` é o que a tela mostra
        ("nome.zip (3 de 10)"). `cancelar` ligado para o item atual sem deixar nada dele e não
        começa os seguintes; os que já entraram ficam."""
        # (origem, pode abrir?, nome no lugar do nome do arquivo)
        fila: list[tuple[Path, bool, str | None]] = [(o, True, None) for o in dict.fromkeys(origens)]
        # id que cada item do lote vai ganhar -> origem: dois "mod.zip" de pastas diferentes virariam
        # o mesmo pacote, e o segundo substituiria o primeiro em silêncio (aparecendo como "atualização").
        ids_do_lote: dict[str, Path] = {}
        lote = ResultadoLote()
        biblioteca = self._arm.pasta_biblioteca(jogo)
        for padrao in (".lote_*", ".importando_*"):
            # sobra de um lote ou de uma importação interrompida (queda de energia, app fechado à força):
            # pasta oculta que ninguém lista e que pode ter gigas
            for velha in biblioteca.glob(padrao) if biblioteca.is_dir() else []:
                shutil.rmtree(velha, ignore_errors=True)
        temporarias: list[Path] = []
        i = 0
        try:
            while i < len(fila):
                origem, pode_abrir, nome_item = fila[i]
                n = len(fila)
                texto = (
                    origem.name if n == 1 else t("{nome} ({atual} de {total})", nome=origem.name, atual=i + 1, total=n)
                )

                def avisar(feito: int, total: int, i: int = i, n: int = n, texto: str = texto) -> None:
                    if progresso:
                        progresso(i * 1000 + (feito * 1000 // total if total else 0), n * 1000, texto)

                if cancelar is not None and cancelar.is_set():
                    lote.nao_tentados = n - i
                    break
                avisar(0, 0)
                i += 1
                if origem.is_file() and origem.suffix.lower() != ".zip":
                    # Só .zip ou pasta: um .exe autoextraível também "é zip" para o Python e não deve entrar.
                    lote.falhas.append(
                        FalhaImportacao(
                            origem.name, t("Formato não suportado: use .zip ou uma pasta ({nome}).", nome=origem.name)
                        )
                    )
                    continue
                try:
                    de_dentro = leitor_pacote.zips_de_dentro(origem) if pode_abrir else []
                    if de_dentro:
                        if origem.is_dir():
                            filhos = {rel: origem / rel for rel in de_dentro}
                        else:
                            biblioteca.mkdir(parents=True, exist_ok=True)
                            pasta = Path(tempfile.mkdtemp(prefix=".lote_", dir=biblioteca))
                            temporarias.append(pasta)
                            extraidos = leitor_pacote.extrair_zips(origem, pasta, Andamento(cancelar, avisar))
                            filhos = {f.relative_to(pasta.resolve()).as_posix(): f for f in extraidos}
                        log.info("%s tem %d .zip dentro: viraram itens do lote", origem.name, len(filhos))
                        nomes = _nomes_dos_de_dentro(list(filhos))
                        fila[i:i] = [(f, False, nomes.get(rel)) for rel, f in filhos.items()]
                        continue
                    id_item = leitor_pacote.slug(nome_item or origem.stem)
                    if ids_do_lote.setdefault(id_item, origem) != origem:
                        lote.falhas.append(
                            FalhaImportacao(
                                origem.name,
                                t(
                                    "Outro arquivo com o mesmo nome ({nome}) já entrou neste lote. "
                                    "Renomeie um deles e importe de novo.",
                                    nome=origem.name,
                                ),
                            )
                        )
                        continue
                    lote.importados.append(
                        self.importar_com_novidades(jogo, origem, Andamento(cancelar, avisar), nome=nome_item)
                    )
                except CanceladoErro:
                    lote.cancelado_em = origem.name
                    lote.nao_tentados = len(fila) - i
                    break
                except ModManagerErro as e:
                    lote.falhas.append(FalhaImportacao(origem.name, str(e)))
                except Exception as e:  # zip corrompido, disco, permissão: registra e segue com os outros
                    log.exception("falha ao importar %s", origem.name)
                    lote.falhas.append(
                        FalhaImportacao(
                            origem.name,
                            t(
                                "Erro inesperado: {erro}. Os detalhes estão no log (Configurações > Abrir logs).",
                                erro=e,
                            ),
                        )
                    )
        finally:
            for pasta in temporarias:
                shutil.rmtree(pasta, ignore_errors=True)
        if lote.cancelado:
            log.info("importacao cancelada em %s; %d nao tentados", lote.cancelado_em or "-", lote.nao_tentados)
        elif progresso:
            n = len(fila)
            progresso(n * 1000, n * 1000, "")
        return lote

    def conferir_arquivos(
        self, jogo: JogoInstalado, progresso: Callable[[int, int], None] | None = None
    ) -> RelatorioConferencia:
        """Confere pelo SHA-256 os arquivos dos mods no jogo e os originais no backup. Só lê."""
        rel = conferencia.conferir(self._arm, jogo, progresso)
        self._registrar(
            jogo,
            marcar("Conferiu os arquivos pelo SHA-256. Arquivos de mod: {n}; originais no backup: {b}; problemas: {p}"),
            n=rel.arquivos,
            b=rel.backups,
            p=len(rel.achados),
        )
        return rel

    def prever_reinstalacao(self, jogo: JogoInstalado, chaves: list[str]) -> Plano:
        """Prévia para reinstalar addons afetados (arquivo sumido ou trocado no jogo)."""
        instalados = self._arm.carregar_estado(jogo).registros
        return self.prever(jogo, [c for c in chaves if c in instalados], [])

    def chaves_com_atualizacao(self, jogo: JogoInstalado) -> list[str]:
        """Addons instalados cuja versão na biblioteca é outra (o REFramework tem aba própria)."""
        return [s.chave for s in self.situacao(jogo) if s.tem_atualizacao and not seguranca.id_reservado(s.pacote.id)]

    def prever_atualizacoes(self, jogo: JogoInstalado) -> Plano:
        """Uma prévia só para atualizar todos os mods que têm versão nova na biblioteca."""
        return self.prever(jogo, self.chaves_com_atualizacao(jogo), [])

    def situacao(self, jogo: JogoInstalado) -> list[SituacaoAddon]:
        """Addons da biblioteca + instalados cujo pacote saiu dela (para poder desinstalar)."""
        estado = self._arm.carregar_estado(jogo)
        manuais = self._arm.carregar_categorias(jogo)
        linhas, vistas = [], set()
        for pacote in self._biblioteca.listar(jogo):
            for addon in pacote.addons:
                chave = chave_addon(pacote.id, addon.id)
                reg = estado.registros.get(chave)
                vistas.add(chave)
                linhas.append(SituacaoAddon(pacote, addon, chave, reg is not None, reg.versao if reg else ""))
        for chave, reg in estado.registros.items():
            # Frameworks (fw-...) ficam na aba Frameworks: a cópia deles não está na lista da biblioteca.
            if chave not in vistas and not reg.pacote_id.startswith(seguranca.PREFIXO_FRAMEWORK):
                linhas.append(_linha_orfa(chave, reg))
        return [_com_categoria(linha, manuais.get(linha.chave)) for linha in linhas]

    def definir_categoria(self, jogo: JogoInstalado, chave: str, categoria: Categoria | None) -> None:
        """Troca a categoria de um addon à mão; None volta para a categoria deduzida dos arquivos."""
        manuais = self._arm.carregar_categorias(jogo)
        if categoria is None:
            manuais.pop(chave, None)
        else:
            manuais[chave] = categoria.value
        self._arm.salvar_categorias(jogo, manuais)

    def prever_desinstalacao(self, jogo: JogoInstalado, chaves: list[str]) -> Plano:
        """Plano para tirar estes addons do jogo, para o botão Desinstalar (sem a tela de prévia:
        tirar um mod só remove o que o Mod Manager pôs e devolve os originais do backup)."""
        instalados = self._arm.carregar_estado(jogo).registros
        return self.prever(jogo, [], [c for c in chaves if c in instalados])

    def mods_instalados(self, jogo: JogoInstalado) -> list[str]:
        """Chaves dos mods instalados, sem o REFramework e os frameworks (que têm aba e botão próprios)."""
        return [c for c in self._arm.carregar_estado(jogo).registros if not seguranca.id_reservado(c.partition("/")[0])]

    def analisar(self, jogo: JogoInstalado, chave: str) -> AnaliseAddon:
        _, addon = self._achar_addon(jogo, chave)
        return analise.analisar(addon, jogo.loja, seguranca.regras_do_jogo(jogo.definicao))

    def pasta_do_pacote(self, jogo: JogoInstalado, pacote_id: str) -> Path:
        return fs.juntar_seguro(self._arm.pasta_biblioteca(jogo), pacote_id)

    def prever(self, jogo: JogoInstalado, instalar: list[str], remover: list[str]) -> Plano:
        return self._planejador.prever(jogo, instalar, remover)

    def aplicar(self, jogo: JogoInstalado, plano: Plano, guardar_ponto: bool = True) -> ResultadoAplicacao:
        """Aplica um plano já revisado. Antes, guarda um ponto de restauração (para "Desfazer")."""
        if guardar_ponto and any(not i.impedimento for i in plano.itens):
            try:
                self._pontos.guardar(jogo)
            except OSError:
                log.exception("nao deu para guardar o ponto de restauracao")  # não impede a aplicação
        res = self._planejador.aplicar(jogo, plano)
        feitos = set(res.feitos)
        for item in plano.itens:
            if item.nome not in feitos:
                continue
            if item.acao == Acao.REMOVER:
                self._registrar(jogo, marcar("Desinstalou {nome} {versao}"), nome=item.nome, versao=item.versao)
            else:
                nativos = len(item.analise.nativos) if item.analise else 0
                self._registrar(
                    jogo,
                    marcar("Instalou {nome} {versao} (arquivos: {n}, DLL: {dll})"),
                    nome=item.nome,
                    versao=item.versao,
                    n=len(item.arquivos),
                    dll=nativos,
                )
        for falha in res.falhas:
            self._registrar(jogo, marcar("Falhou: {detalhe}"), detalhe=falha)
        return res

    # ---- desfazer a última aplicação ----------------------------------------------------
    def descrever_desfazer(self, jogo: JogoInstalado) -> Volta | None:
        """O que "Desfazer a última aplicação" faria agora (None: não há ponto guardado)."""
        na_biblioteca = {s.chave: s.addon.versao for s in self.situacao(jogo) if not s.orfao}
        return self._pontos.volta(jogo, na_biblioteca)

    def prever_desfazer(self, jogo: JogoInstalado, volta: Volta) -> Plano:
        return self.prever(jogo, volta.instalar, volta.remover)

    def aplicar_desfazer(self, jogo: JogoInstalado, plano: Plano, volta: Volta) -> ResultadoAplicacao:
        """Volta ao ponto. Se tudo deu certo, o ponto sai da lista (o próximo Desfazer vai mais para trás)."""
        res = self.aplicar(jogo, plano, guardar_ponto=False)
        if not res.falhas:
            self._pontos.descartar_ultimo(jogo, volta.ponto)
        self._registrar(jogo, marcar("Desfez a última aplicação (mudanças: {n})"), n=len(res.feitos))
        return res

    def restaurar_original(self, jogo: JogoInstalado) -> Plano:
        """Plano para remover TUDO que o Mod Manager instalou (inclusive o REFramework)."""
        return self.prever(jogo, [], list(self._arm.carregar_estado(jogo).registros))

    # usados pelos testes e por operações de um addon só
    def instalar(self, jogo: JogoInstalado, chave: str) -> ResultadoInstalacao:
        pacote_id, addon = self._achar_addon(jogo, chave)
        resultado = self._instalador.instalar(jogo, pacote_id, addon)
        self._registrar(jogo, marcar("Instalou {nome} {versao}"), nome=addon.nome, versao=addon.versao)
        return resultado

    def desinstalar(self, jogo: JogoInstalado, chave: str) -> list[str]:
        avisos = self._instalador.desinstalar(jogo, chave)
        self._registrar(jogo, marcar("Desinstalou {nome} {versao}"), nome=chave, versao="")
        return avisos

    def esquecer_registro(self, jogo: JogoInstalado, chave: str) -> str:
        """Saída de emergência para um registro preso: NÃO mexe nos arquivos do jogo.
        Os backups desse addon vão para a pasta 'alterados', nunca são apagados."""
        msg = self._instalador.esquecer(jogo, chave)
        self._registrar(jogo, marcar("Esqueceu o registro de {chave} (arquivos do jogo não mexidos)"), chave=chave)
        return msg

    def remover_pacote(self, jogo: JogoInstalado, pacote_id: str) -> None:
        instalados = [c for c in self._arm.carregar_estado(jogo).registros if c.partition("/")[0] == pacote_id]
        if instalados:
            raise ModManagerErro(t("Desinstale antes os addons deste pacote: {lista}", lista=", ".join(instalados)))
        self._biblioteca.remover(jogo, pacote_id)
        self._registrar(jogo, marcar("Removeu o pacote {pacote} da biblioteca"), pacote=pacote_id)

    def _achar_addon(self, jogo: JogoInstalado, chave: str) -> tuple[str, Addon]:
        pacote_id, _, addon_id = chave.partition("/")
        pacote = self._biblioteca.pacote(jogo, pacote_id)
        addon = pacote.addon(addon_id) if pacote else None
        if addon is None:
            raise ModManagerErro(
                t("Addon não encontrado na biblioteca: {chave}. Importe o pacote de novo.", chave=chave)
            )
        return pacote_id, addon

    # ---- perfis -----------------------------------------------------------------
    def listar_perfis(self, jogo: JogoInstalado) -> list[Perfil]:
        return self._perfis.listar(jogo)

    def salvar_perfil(self, jogo: JogoInstalado, nome: str) -> Perfil:
        perfil = self._perfis.salvar_atual(jogo, nome)
        self._registrar(jogo, marcar("Salvou o perfil {nome}"), nome=perfil.nome)
        return perfil

    def prever_perfil(self, jogo: JogoInstalado, nome: str) -> Plano:
        instalar, remover = self._perfis.diferenca(jogo, nome)
        return self.prever(jogo, instalar, remover)

    def remover_perfil(self, jogo: JogoInstalado, nome: str) -> None:
        self._perfis.remover(jogo, nome)

    # ---- REFramework -------------------------------------------------------------
    def reframework_chave_instalada(self, jogo: JogoInstalado) -> str | None:
        """Chave do REFramework se foi o Mod Manager que instalou (aí dá para desinstalar)."""
        registros = self._arm.carregar_estado(jogo).registros
        return next((c for c in registros if c.startswith(reframework.PACOTE_ID + "/")), None)

    def reframework_situacao(self, jogo: JogoInstalado) -> str:
        """reframework.AUSENTE, CONFERIDO, SEM_CONFERENCIA ou POR_FORA."""
        return reframework.situacao(jogo, self._arm.carregar_estado(jogo))

    def reframework_revisao(self, jogo: JogoInstalado) -> str:
        return reframework.revisao_instalada(jogo)

    def reframework_hash(self, jogo: JogoInstalado) -> str:
        return reframework.hash_carregador(jogo)

    def reframework_downloads(self, jogo: JogoInstalado) -> list[Download]:
        return reframework.listar_downloads(jogo)

    def preparar_zip_reframework(self, jogo: JogoInstalado, zip_path: Path) -> tuple[Path, Download | None, str]:
        """Copia o zip escolhido para a pasta do Mod Manager e compara ESSA cópia com as releases
        oficiais. Só a cópia é instalada depois: trocar o arquivo original no meio não adianta.
        Devolve (cópia, release oficial igual ou None, motivo de não ter conferido)."""
        sha = fs.hash_arquivo(zip_path)
        downloads = self._arm.pasta_jogo(jogo) / "downloads"
        copia = downloads / ("escolhido-%s.zip" % sha[:16])
        for velha in downloads.glob("escolhido-*.zip") if downloads.is_dir() else []:
            if velha != copia:  # cópia de uma escolha que não foi instalada (o usuário desistiu)
                _apagar_download(velha)
                self._zips_oficiais.pop(velha, None)
        copia.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(zip_path, copia)
        try:
            oficial = reframework.conferir_zip_oficial(copia)
        except ModManagerErro as e:
            return copia, None, str(e)
        if oficial:
            self._zips_oficiais[copia] = oficial.sha256 or ""
        return copia, oficial, ""

    def instalar_reframework_zip(self, jogo: JogoInstalado, zip_path: Path) -> ResultadoInstalacao:
        """Zip escolhido pelo usuário. Só conta como conferido se for a cópia preparada e ainda
        tiver o mesmo SHA-256 que bateu com uma release oficial."""
        sha = fs.hash_arquivo(zip_path)
        verificacao = reframework.ZIP_OFICIAL if self._zips_oficiais.get(zip_path) == sha else reframework.NAO_CONFERIDO
        try:
            resultado = self._instalar_reframework(jogo, zip_path, verificacao)
        finally:
            # Só a cópia feita por preparar_zip_reframework, nunca o arquivo original do usuário.
            if zip_path.parent == self._arm.pasta_jogo(jogo) / "downloads" and zip_path.name.startswith("escolhido-"):
                _apagar_download(zip_path)
                self._zips_oficiais.pop(zip_path, None)
        self._registrar(
            jogo,
            marcar("Instalou o REFramework de um zip escolhido: {arquivo} (SHA-256 {sha})"),
            arquivo=zip_path.name,
            sha=sha,
        )
        return resultado

    def _instalar_reframework(self, jogo: JogoInstalado, zip_path: Path, verificacao: str) -> ResultadoInstalacao:
        esperado = reframework.hash_dll_no_zip(zip_path)  # o dll do zip que foi conferido
        resultado = reframework.instalar_zip(jogo, zip_path, self._biblioteca, self._instalador)
        instalado = reframework.hash_carregador(jogo)
        estado = self._arm.carregar_estado(jogo)
        registro = estado.registros[resultado.registro.chave]
        registro.verificacao = verificacao if instalado == esperado else reframework.NAO_CONFERIDO
        registro.sha_verificado = instalado
        self._arm.salvar_estado(jogo, estado)
        return resultado

    def baixar_e_instalar_reframework(
        self, jogo: JogoInstalado, download: Download, progresso: Callable[[int, int], None] | None = None
    ) -> ResultadoInstalacao:
        reframework.validar_download(jogo, download)  # nunca instala de outro repositório ou de outro jogo
        destino = self._arm.pasta_jogo(jogo) / "downloads" / download.nome
        verificacao = reframework.OFICIAL if download.sha256 else reframework.NAO_CONFERIDO
        try:
            sha = reframework.baixar(download, destino, progresso)
            resultado = self._instalar_reframework(jogo, destino, verificacao)
        except OSError as e:
            _talvez_antivirus(e, "REFramework", download)
            raise
        finally:
            _apagar_download(destino)  # a cópia conferida fica na biblioteca; o zip não serve mais
        self._registrar(
            jogo,
            marcar("Baixou e instalou o REFramework {versao} de github.com/{repo} (SHA-256 {sha}, {conferido})"),
            versao=download.versao,
            repo=download.repositorio,
            sha=sha,
            conferido=t("conferido com o publicado") if download.sha256 else t("sem hash publicado"),
        )
        return resultado

    # ---- frameworks (Cyberpunk: CET, RED4ext, redscript...; PAYDAY 2: SuperBLT) -----------------
    def frameworks(self, jogo: JogoInstalado) -> list[SituacaoFramework]:
        """Frameworks do jogo, na ordem de instalação recomendada (vazio para os jogos do RE Engine)."""
        estado = self._arm.carregar_estado(jogo)
        lista = frameworks.frameworks_do_jogo(jogo.definicao)
        nomes = {f.id: f.nome for f in lista}
        presentes = {f.id for f in lista if frameworks.presente(jogo, f)}
        linhas = []
        for fw in lista:
            reg = frameworks.registro(estado, fw)
            linhas.append(
                SituacaoFramework(
                    fw,
                    frameworks.situacao(jogo, fw, estado),
                    reg.versao if reg else "",
                    tuple(nomes[d] for d in fw.depende if d not in presentes),
                    frameworks.suspenso(fw) or frameworks.indisponivel(jogo, fw),
                    frameworks.link_indisponivel(jogo, fw),
                )
            )
        return linhas

    def framework_ultima_versao(self, jogo: JogoInstalado, framework_id: str) -> Download:
        fw = frameworks.achar(jogo.definicao, framework_id)
        frameworks.conferir_serve(jogo, fw)
        return frameworks.ultima_versao(fw)

    def baixar_e_instalar_framework(
        self,
        jogo: JogoInstalado,
        framework_id: str,
        download: Download,
        progresso: Callable[[int, int], None] | None = None,
    ) -> ResultadoInstalacao:
        """Só da release oficial, com SHA-256 publicado e conferido, e conteúdo na lista do framework."""
        fw = frameworks.achar(jogo.definicao, framework_id)
        frameworks.conferir_serve(jogo, fw)
        frameworks.validar_download(fw, download)
        # Modo só commit (BeardLib): não há zip de release, só a parte extra.
        destino = None if fw.so_commit else self._arm.pasta_jogo(jogo) / "downloads" / download.nome
        # Parte sem release (basemod do SuperBLT, BeardLib): zip de um commit fixo, conferido arquivo por arquivo.
        extra = self._arm.pasta_jogo(jogo) / "downloads" / ("%s-extra.zip" % fw.id) if fw.extra_commit else None
        try:
            sha = frameworks.baixar(download, destino, progresso) if destino is not None else ""
            if extra is not None:
                frameworks.baixar_extra(fw, extra, progresso)
            addon = frameworks.preparar(fw, jogo, destino, self._arm.pasta_biblioteca(jogo), download.versao, extra)
        except OSError as e:
            _talvez_antivirus(e, fw.nome, download)
            raise
        finally:
            if destino is not None:
                _apagar_download(destino)  # extraído e conferido na biblioteca (ou recusado): o zip não serve mais
            if extra is not None:
                _apagar_download(extra)
        esperado = frameworks.assinatura_nativos(addon.pasta_origem, fw)  # o código que foi conferido
        resultado = self._instalador.instalar(jogo, fw.pacote_id, addon)
        estado = self._arm.carregar_estado(jogo)
        registro = estado.registros[fw.chave]
        instalado = frameworks.assinatura_nativos(jogo.pasta, fw)
        registro.verificacao = frameworks.OFICIAL if instalado == esperado else frameworks.NAO_CONFERIDO
        registro.sha_verificado = instalado
        self._arm.salvar_estado(jogo, estado)
        if fw.so_commit:
            self._registrar(
                jogo,
                marcar(
                    "Baixou e instalou {nome} {versao} de github.com/{repo} (commit {commit}, cada arquivo "
                    "conferido pelo SHA-256)"
                ),
                nome=fw.nome,
                versao=download.versao,
                repo=download.repositorio,
                commit=fw.extra_commit,
            )
            return resultado
        self._registrar(
            jogo,
            marcar("Baixou e instalou {nome} {versao} de github.com/{repo} (SHA-256 {sha}, conferido com o publicado)"),
            nome=fw.nome,
            versao=download.versao,
            repo=download.repositorio,
            sha=sha,
        )
        return resultado

    def desinstalar_framework(self, jogo: JogoInstalado, framework_id: str) -> list[str]:
        fw = frameworks.achar(jogo.definicao, framework_id)
        if fw.chave not in self._arm.carregar_estado(jogo).registros:
            raise ModManagerErro(t("{nome} não foi instalado pelo Mod Manager.", nome=fw.nome))
        return self.desinstalar(jogo, fw.chave)

    # ---- diagnóstico ----------------------------------------------------------------
    def verificar(self, jogo: JogoInstalado) -> list[Verificacao]:
        return self._verificador.verificar(jogo)

    def corrigir(self, jogo: JogoInstalado, codigo: str) -> str:
        msg = self._verificador.corrigir(jogo, codigo)
        self._registrar(jogo, marcar("Correção do diagnóstico: {resultado}"), resultado=msg)
        return msg

    def erros_do_log(self, jogo: JogoInstalado) -> list[EntradaLog]:
        """Erros do log do REFramework; os outros motores ainda não têm leitor de log."""
        return leitor_log.erros(jogo) if jogo.definicao.usa_reframework else []

    # ---- o próprio Mod Manager: atualizar e desinstalar --------------------------------------
    @staticmethod
    def verificar_atualizacao() -> NovaVersao | None:
        return atualizacoes.verificar(__version__)

    @staticmethod
    def instalado_pelo_instalador() -> bool:
        """Só a cópia instalada pelo instalador se atualiza e se desinstala por dentro do app."""
        return app_instalado.instalado()

    def baixar_atualizacao(self, nova: NovaVersao, progresso: Callable[[int, int], None] | None = None) -> Path:
        if not app_instalado.instalado():
            raise ModManagerErro(
                t(
                    "Esta cópia não foi instalada pelo instalador, então não se atualiza sozinha. "
                    "Baixe a versão nova pela página do GitHub."
                )
            )
        caminho = atualizacoes.baixar(nova, self._arm.pasta_atualizacao, progresso)
        log.info("atualizacao %s baixada e conferida: %s", nova.versao, caminho.name)
        return caminho

    def abrir_instalador(self, nova: NovaVersao, caminho: Path) -> None:
        """Abre o instalador conferido. Quem chama fecha o app logo em seguida."""
        if nova.instalador is None:
            raise ModManagerErro(
                t(
                    "Esta versão não traz um instalador assinado que o Mod Manager consiga conferir, então não dá para "
                    "atualizar por aqui. Não instale um arquivo baixado por fora sem conferir a assinatura "
                    "(docs/ASSINATURA.md no GitHub)."
                )
            )
        self._abrir_fora(lambda: atualizacoes.iniciar(caminho, nova.instalador.sha256))
        log.info("instalador da versao %s aberto; o app vai fechar", nova.versao)

    def abrir_desinstalador(self) -> None:
        """Abre o desinstalador do Windows. Quem chama fecha o app logo em seguida."""
        self._abrir_fora(app_instalado.abrir_desinstalador)
        log.info("desinstalador aberto; o app vai fechar")

    @staticmethod
    def _abrir_fora(abrir: Callable[[], None]) -> None:
        # solta a marca de "app aberto" antes: o instalador e o desinstalador esperam por ela
        instancia.soltar()
        try:
            abrir()
        except BaseException:
            instancia.segurar()  # não abriu: o app continua aberto e volta a se marcar
            raise

    def limpar_atualizacao_baixada(self) -> None:
        atualizacoes.limpar(self._arm.pasta_atualizacao)


def _chave_pasta(pasta: Path) -> str:
    return str(pasta).lower()


def _linha_orfa(chave: str, reg: RegistroAddon) -> SituacaoAddon:
    pacote = Pacote(id=reg.pacote_id, nome=t("{pacote} (fora da biblioteca)", pacote=reg.pacote_id), addons=())
    addon = Addon(
        id=reg.addon_id,
        nome=reg.nome,
        pasta_origem=Path(),
        arquivos=tuple(a.caminho for a in reg.arquivos),
        versao=reg.versao,
        descricao=t("Instalado, mas o pacote não está mais na biblioteca. Pode desinstalar normalmente."),
    )
    return SituacaoAddon(pacote, addon, chave, True, reg.versao, orfao=True)


def _apagar_download(caminho: Path) -> None:
    """Zip baixado ou copiado para downloads/ que já não serve: o conteúdo conferido fica na
    biblioteca. Antes ficavam todos lá, um por versão. Falha ao apagar (antivírus segurando o
    arquivo) não derruba a operação."""
    try:
        caminho.unlink(missing_ok=True)
    except OSError:
        log.warning("nao deu para apagar o download %s", caminho.name)


def _nomes_dos_de_dentro(relativos: Sequence[str]) -> dict[str, str]:
    """Nome de pacote para os .zip de dentro que têm o mesmo nome de outro ("Opção A/mod.zip" e
    "Opção B/mod.zip", comum em mods com variantes): o caminho entra no nome ("Opção A - mod").
    Os de nome único ficam sem nome próprio (o nome do arquivo, como sempre)."""
    por_id: dict[str, list[str]] = {}
    for rel in relativos:
        por_id.setdefault(leitor_pacote.slug(PurePosixPath(rel.replace("\\", "/")).stem), []).append(rel)
    return {
        rel: " - ".join(PurePosixPath(rel.replace("\\", "/")).with_suffix("").parts)
        for repetidos in por_id.values()
        if len(repetidos) > 1
        for rel in repetidos
    }
