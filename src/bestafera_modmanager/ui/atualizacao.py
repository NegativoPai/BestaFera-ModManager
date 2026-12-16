"""Aviso de versão nova: mostra as novidades e, se o usuário pedir, baixa e confere o instalador.

O diálogo só baixa e confere. Quem abre o instalador e fecha o app é a janela principal,
depois que este diálogo termina com "aceito" (`self.instalador` aponta para o arquivo conferido).
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import QDialog, QHBoxLayout, QProgressBar, QTextBrowser, QVBoxLayout, QWidget

from .. import __version__
from ..aplicacao import ModManager, NovaVersao
from ..i18n import t
from . import dialogos
from .executor import Executor
from .widgets import abrir_link, botao, link_permitido, rotulo


class _Notas(QTextBrowser):
    """Notas da release como texto e links: sem HTML e sem carregar imagem ou arquivo nenhum."""

    def loadResource(self, tipo: int, nome: QUrl) -> object:
        return None

    def mostrar(self, markdown: str) -> None:
        recursos = QTextDocument.MarkdownFeature
        self.document().setMarkdown(markdown, recursos.MarkdownDialectGitHub | recursos.MarkdownNoHTML)


class DialogoAtualizacao(QDialog):
    def __init__(self, mm: ModManager, executor: Executor, nova: NovaVersao, parent: QWidget | None = None):
        super().__init__(parent)
        self.mm = mm
        self.executor = executor
        self.nova = nova
        self.instalador: Path | None = None
        self._baixando = False
        self.setWindowTitle(t("Atualização do Mod Manager"))
        self.setMinimumSize(620, 520)

        v = QVBoxLayout(self)
        v.setContentsMargins(24, 22, 24, 20)
        v.setSpacing(12)
        v.addWidget(rotulo(t("Versão nova: {nova}", nova=nova.versao), "titulo"))
        v.addWidget(rotulo(t("Você está na v{atual}. Novidades desta versão:", atual=__version__), "fraco"))

        notas = _Notas()
        notas.setObjectName("notas")
        notas.setOpenLinks(False)  # links abrem no navegador, e só os permitidos
        notas.anchorClicked.connect(self._abrir_link)
        notas.mostrar(nova.novidades or t("Esta versão não trouxe notas."))
        v.addWidget(notas, 1)

        pode, explicacao = self._pode_atualizar()
        v.addWidget(rotulo(explicacao, "apagado", quebra=True))
        self.barra = QProgressBar()
        self.barra.hide()
        v.addWidget(self.barra)

        botoes = QHBoxLayout()
        self.pagina = botao(t("Ver no GitHub"), "link")
        self.pagina.clicked.connect(lambda: abrir_link(nova.pagina))
        self.depois = botao(t("Agora não"))
        self.depois.clicked.connect(self.reject)
        self.atualizar = botao(t("Atualizar agora"), "primario")
        self.atualizar.setEnabled(pode)
        self.atualizar.clicked.connect(self._baixar)
        botoes.addWidget(self.pagina)
        botoes.addStretch(1)
        botoes.addWidget(self.depois)
        botoes.addWidget(self.atualizar)
        v.addLayout(botoes)

    def _pode_atualizar(self) -> tuple[bool, str]:
        if not self.mm.instalado_pelo_instalador():
            return False, t(
                "Esta cópia não foi instalada pelo instalador, então não se atualiza sozinha. "
                "Baixe a versão nova pela página do GitHub."
            )
        if self.nova.instalador is None:
            return False, t(
                "Esta versão não traz um instalador assinado que o Mod Manager consiga conferir, então não dá para "
                "atualizar por aqui. Não instale um arquivo baixado por fora sem conferir a assinatura "
                "(docs/ASSINATURA.md no GitHub)."
            )
        return True, t(
            "O instalador ({mb} MB) é baixado do GitHub e só abre se a assinatura do mantenedor e o SHA-256 "
            "conferirem. O Mod Manager fecha, atualiza e abre de novo sozinho. Mods, backups e configurações "
            "continuam como estão.",
            mb=max(1, round(self.nova.instalador.tamanho / 10**6)),
        )

    @staticmethod
    def _abrir_link(url: QUrl) -> None:
        texto = url.toString()
        if link_permitido(texto):
            abrir_link(texto)

    def _baixar(self) -> None:
        if self.executor.trabalhando:
            dialogos.info(self, t("Espere a operação em andamento terminar para atualizar."))
            return
        self._baixando = True
        for b in (self.atualizar, self.depois):
            b.setEnabled(False)
        self.barra.setValue(0)
        self.barra.show()

        def progresso(feito: int, total: int) -> None:
            self.barra.setMaximum(max(total, 1))
            self.barra.setValue(feito)

        def fim(caminho: Path) -> None:
            self._baixando = False
            self.instalador = caminho
            self.accept()

        def falha(msg: str) -> None:
            self._baixando = False
            self.barra.hide()
            self.atualizar.setEnabled(True)
            self.depois.setEnabled(True)
            dialogos.erro(self, msg)

        self.executor.rodar(
            t("Baixando a versão {v}...", v=self.nova.versao),
            lambda p: self.mm.baixar_atualizacao(self.nova, p),
            fim,
            falha,
            progresso,
        )

    def reject(self) -> None:
        if not self._baixando:  # durante o download, o diálogo fica até terminar ou falhar
            super().reject()
