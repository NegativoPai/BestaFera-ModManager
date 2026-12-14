"""Primeira execução: escolha do idioma e o essencial em quatro frases."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QDialog, QLayout, QVBoxLayout, QWidget

from ..i18n import IDIOMAS, definir_idioma, idioma_atual, t
from .widgets import Cartao, botao, linha, rotulo


class DialogoBoasVindas(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setMinimumWidth(560)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(26, 24, 26, 22)
        self._montar()

    def _montar(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                _limpar(item.layout())
        self.setWindowTitle(t("Bem-vindo"))
        self.idioma = QComboBox()
        for codigo, nome in IDIOMAS.items():
            self.idioma.addItem(nome, codigo)
        self.idioma.setCurrentIndex(list(IDIOMAS).index(idioma_atual()))
        self.idioma.currentIndexChanged.connect(self._trocar_idioma)
        self._layout.addWidget(rotulo(t("Bem-vindo ao BestaFera Mod Manager"), "titulo"))
        self._layout.addLayout(linha(rotulo(t("Idioma"), "fraco"), self.idioma))
        cartao = Cartao()
        for texto in (
            t(
                "1. O Mod Manager procura seus jogos na Steam, no Game Pass, na Epic e no GOG. Se não achar, você "
                "indica a pasta."
            ),
            t(
                "2. Importar um mod não mexe no jogo. Você marca os addons, revisa a prévia arquivo por arquivo e "
                "só então aplica."
            ),
            t(
                "3. Todo arquivo original substituído ganha backup. Desinstalar devolve o original, e 'Restaurar "
                "jogo original' desfaz tudo de uma vez."
            ),
            t(
                "4. Sem telemetria. Ele só usa a internet quando você pede (baixar uma ferramenta de jogo, como "
                "o REFramework, ou procurar e baixar atualizações), e só no GitHub."
            ),
        ):
            cartao.corpo.addWidget(rotulo(texto, quebra=True))
        self._layout.addWidget(cartao)
        comecar = botao(t("Começar"), "primario")
        comecar.clicked.connect(self.accept)
        rodape = linha(esticar=False)
        rodape.addStretch(1)
        rodape.addWidget(comecar)
        self._layout.addLayout(rodape)

    def _trocar_idioma(self) -> None:
        definir_idioma(self.idioma.currentData())
        self._montar()


def _limpar(layout: QLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            _limpar(item.layout())
