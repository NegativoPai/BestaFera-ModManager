"""Aba REFramework: estado, versões oficiais com origem e SHA-256 conferidos, zip próprio com aviso."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from ...aplicacao import Download, ModManager, ResultadoInstalacao
from ...dominio.modelos import JogoInstalado
from ...i18n import marcar, t
from ...nucleo import reframework
from ...nucleo.analise import link_virustotal
from .. import dialogos
from ..executor import Executor
from ..widgets import Cartao, Selo, abrir_link, botao, dica_segura, linha, rotulo, tamanho_legivel
from .base import Pagina

_REPO_OFICIAL = "https://github.com/praydog/REFramework"


class PaginaREFramework(Pagina):
    titulo = marcar("REFramework")

    def __init__(self, mm: ModManager, executor: Executor, parent: QWidget | None = None):
        super().__init__(mm, executor, parent)
        self._downloads: list[Download] = []
        self._buscou_para: JogoInstalado | None = None

        estado = Cartao()
        self.selo = Selo()
        self.estado = rotulo("", "secao")
        self.revisao = rotulo("", "fraco", quebra=True)
        self.hash_atual = rotulo("", "apagado", quebra=True)
        self.hash_atual.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.consultar = botao(t("Consultar o dinput8.dll no VirusTotal"), "link")
        self.consultar.clicked.connect(self._consultar_atual)
        self.desinstalar = botao(t("Desinstalar"), "perigo")
        self.desinstalar.clicked.connect(self._desinstalar)
        estado.corpo.addLayout(linha(self.estado, self.selo))
        estado.corpo.addWidget(self.revisao)
        estado.corpo.addWidget(self.hash_atual)
        estado.corpo.addLayout(linha(self.consultar, self.desinstalar))

        confianca = Cartao()
        confianca.corpo.addWidget(rotulo(t("Como o Mod Manager confere o download"), "secao"))
        confianca.corpo.addWidget(
            rotulo(
                t(
                    "1. Só baixa dos repositórios oficiais do praydog no GitHub, por HTTPS.\n"
                    "2. Confere o SHA-256 do arquivo com o que o GitHub publicou para aquela release.\n"
                    "3. Confere que o zip só tem arquivos do REFramework.\n"
                    "4. Instala com backup: desinstalar devolve o que havia antes."
                ),
                "fraco",
                quebra=True,
            )
        )
        repo = botao(t("Ver o projeto oficial no GitHub"), "link")
        repo.clicked.connect(lambda: abrir_link(_REPO_OFICIAL))
        confianca.corpo.addWidget(repo)

        self.lista = QListWidget()
        self.lista.setWordWrap(True)
        self.lista.currentRowChanged.connect(lambda _: self._habilitar())
        self.lista.itemDoubleClicked.connect(lambda _: self._baixar())
        buscar = botao(t("Buscar de novo"))
        buscar.clicked.connect(self._buscar)
        self.baixar = botao(t("Instalar a versão selecionada"), "primario")
        self.baixar.clicked.connect(self._baixar)
        do_zip = botao(
            t("Instalar de um zip..."),
            dica=t("Para quem já baixou. O Mod Manager compara o hash com as releases oficiais antes de instalar."),
        )
        do_zip.clicked.connect(self._de_zip)
        self.barra = QProgressBar()
        self.barra.setTextVisible(False)
        self.barra.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addLayout(linha(estado, confianca, esticar=False))
        layout.addWidget(rotulo(t("Versões oficiais disponíveis"), "secao"))
        layout.addLayout(linha(self.baixar, do_zip, buscar))
        layout.addWidget(self.barra)
        layout.addWidget(self.lista, 1)

    def aplica_a(self, jogo: JogoInstalado | None) -> bool:
        return bool(jogo and jogo.definicao.usa_reframework)

    def definir_jogo(self, jogo: JogoInstalado | None) -> None:
        if jogo != self.jogo:  # a lista de downloads era do jogo anterior
            self._downloads = []
            self.lista.clear()
        super().definir_jogo(jogo)

    # ---- estado --------------------------------------------------------------------
    def atualizar(self) -> None:
        jogo = self.jogo
        if not jogo:
            return
        situacao = self.mm.reframework_situacao(jogo)
        presente = situacao != reframework.AUSENTE
        chave = self.mm.reframework_chave_instalada(jogo)
        if situacao == reframework.CONFERIDO:
            self.estado.setText(t("Instalado pelo Mod Manager"))
            self.selo.definir(t("conferido"), "ok")
        elif situacao == reframework.SEM_CONFERENCIA:
            self.estado.setText(t("Instalado pelo Mod Manager"))
            self.selo.definir(t("origem não conferida"), "aviso")
        elif situacao == reframework.POR_FORA:
            self.estado.setText(t("Instalado por fora do Mod Manager"))
            self.selo.definir(t("origem não conferida"), "aviso")
        else:
            self.estado.setText(t("Não instalado"))
            self.selo.definir(t("necessário para mods de script"), "neutro")
        revisao = self.mm.reframework_revisao(jogo) if presente else ""
        self.revisao.setText(t("Revisão: {r}", r=revisao) if revisao else "")
        self._hash = self.mm.reframework_hash(jogo) if presente else ""
        self.hash_atual.setText("SHA-256 dinput8.dll: %s" % self._hash if self._hash else "")
        self.consultar.setVisible(bool(self._hash))
        self.desinstalar.setVisible(chave is not None)
        if self._buscou_para != jogo:  # busca sozinha ao abrir a aba, uma vez por jogo
            self._buscou_para = jogo
            self._buscar()
        self._habilitar()

    def _habilitar(self) -> None:
        self.baixar.setEnabled(0 <= self.lista.currentRow() < len(self._downloads))

    def _consultar_atual(self) -> None:
        if self._hash:
            abrir_link(link_virustotal(self._hash))

    # ---- versões ---------------------------------------------------------------------
    def _buscar(self) -> None:
        jogo = self.jogo
        if jogo:
            # versões antigas são específicas de cada jogo: a lista só vale para o jogo que pediu
            self.executor.rodar(
                t("Consultando o GitHub..."),
                lambda: self.mm.reframework_downloads(jogo),
                self.se_ainda_for(jogo, self._mostrar_downloads),
                self.se_ainda_for(jogo, self._falha_busca),
            )

    def _falha_busca(self, msg: str) -> None:
        self.lista.clear()
        self.lista.addItem(t("Não deu para consultar o GitHub agora: {erro}", erro=msg))
        self._downloads = []
        self._habilitar()

    def _mostrar_downloads(self, downloads: list[Download]) -> None:
        self._downloads = downloads
        self.lista.clear()
        for i, d in enumerate(downloads):
            tipo = t("universal, para todos os jogos") if d.universal else t("específico deste jogo (release antiga)")
            canal = "nightly" if d.nightly else t("estável")
            hash_txt = (
                t("SHA-256 publicado: {h}", h=d.sha256[:16] + "…")
                if d.sha256
                else t("sem SHA-256 publicado nesta release")
            )
            data = d.publicado[:10]
            texto = "%s   %s\n%s · %s · %s · github.com/%s\n%s" % (
                d.nome,
                t("(recomendado)") if i == 0 else "",
                tipo,
                canal,
                tamanho_legivel(d.tamanho) + (" · " + data if data else ""),
                d.repositorio,
                hash_txt,
            )
            item = QListWidgetItem(texto)
            item.setToolTip(dica_segura(d.sha256 or ""))
            self.lista.addItem(item)
        if downloads:
            self.lista.setCurrentRow(0)
        self._habilitar()

    def _baixar(self) -> None:
        linha_n, jogo = self.lista.currentRow(), self.jogo
        if not jogo or not 0 <= linha_n < len(self._downloads):
            return
        download = self._downloads[linha_n]
        if not download.sha256 and not dialogos.confirmar(
            self,
            t(
                "Esta release não publicou o SHA-256, então o Mod Manager não consegue conferir o arquivo além "
                "da origem (github.com/{repo}). Instalar mesmo assim?",
                repo=download.repositorio,
            ),
        ):
            return
        self.barra.setValue(0)
        self.barra.show()

        def progresso(feito: int, total: int) -> None:
            self.barra.setMaximum(max(total, 1))
            self.barra.setValue(feito)

        def fim(resultado: ResultadoInstalacao) -> None:
            self.barra.hide()
            self.atualizar()
            self.jogo_alterado.emit()
            extra = ("\n\n" + "\n".join(resultado.avisos)) if resultado.avisos else ""
            dialogos.info(
                self, t("REFramework instalado e conferido. Abra o jogo e aperte Insert para ver o menu dele.") + extra
            )

        def falha(msg: str) -> None:
            self.barra.hide()
            dialogos.erro(self, msg)

        self.executor.rodar(
            t("Baixando {nome}...", nome=download.nome),
            lambda p: self.mm.baixar_e_instalar_reframework(jogo, download, p),
            fim,
            falha,
            progresso,
        )

    def _de_zip(self) -> None:
        caminho, _ = QFileDialog.getOpenFileName(self, t("Zip do REFramework"), "", "Zip (*.zip)")
        jogo = self.jogo
        if caminho and jogo:
            self.executor.rodar(
                t("Comparando com as releases oficiais..."),
                lambda: self.mm.preparar_zip_reframework(jogo, Path(caminho)),
                self.se_ainda_for(jogo, lambda r: self._confirmar_zip(*r)),  # conferido para este jogo
                lambda msg: dialogos.erro(self, msg),
            )

    def _confirmar_zip(self, zip_path: Path, oficial: Download | None, sem_rede: str = "") -> None:
        """`zip_path` é a cópia privada que foi conferida: é ela que será instalada."""
        jogo = self.jogo
        if not jogo:
            return
        if oficial:
            pergunta = t(
                "Este zip é idêntico ao {nome} da release {versao} (github.com/{repo}). Instalar?",
                nome=oficial.nome,
                versao=oficial.versao,
                repo=oficial.repositorio,
            )
        else:
            motivo = sem_rede or t("O SHA-256 deste zip não bate com nenhuma release oficial recente.")
            pergunta = t(
                "ATENÇÃO: {motivo}\n\nO dinput8.dll roda dentro do jogo com as mesmas permissões dele. "
                "Só instale se você sabe de onde veio este arquivo.",
                motivo=motivo,
            )
        if dialogos.confirmar(self, pergunta, sim=t("Instalar")):
            self.rodar(
                t("Instalando REFramework..."),
                lambda: self.mm.instalar_reframework_zip(jogo, zip_path),
                ao_concluir=lambda _r: self.jogo_alterado.emit(),
            )

    def _desinstalar(self) -> None:
        chave, jogo = self.mm.reframework_chave_instalada(self.jogo) if self.jogo else None, self.jogo
        if (
            chave
            and jogo
            and dialogos.confirmar(
                self,
                t("Desinstalar o REFramework? Mods de script param de funcionar até instalar de novo."),
                sim=t("Desinstalar"),
            )
        ):
            self.rodar(
                t("Desinstalando REFramework..."),
                lambda: self.mm.desinstalar(jogo, chave),
                ao_concluir=lambda _r: self.jogo_alterado.emit(),
            )
