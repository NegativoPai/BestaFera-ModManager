"""Primeira execução: escolha do idioma e o essencial em quatro cartões."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QGridLayout, QHBoxLayout, QLayout, QVBoxLayout, QWidget

from ..i18n import IDIOMAS, definir_idioma, idioma_atual, t
from .widgets import Cartao, botao, linha, rotulo

# 720 de janela, menos margens (26+26), espaço da grade (10) e margens do cartão (14+14), em 2 colunas
_LARGURA_TEXTO_CARTAO = (720 - 52 - 10) // 2 - 28 - 2 - 8  # borda do cartão e folga


class DialogoBoasVindas(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedWidth(720)  # largura fixa: a altura se ajusta ao texto quebrado dos cartões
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
        # Os quatro pontos viram cartões numa grade 2x2: dá para bater o olho no título de cada um
        # em vez de ler um bloco de texto corrido.
        grade = QGridLayout()
        grade.setSpacing(10)
        pontos = (
            (
                t("Acha seus jogos"),
                t(
                    "O Mod Manager procura seus jogos na Steam, no Game Pass, na Epic e no GOG. Se não achar, "
                    "você indica a pasta."
                ),
            ),
            (
                t("Nada muda sem prévia"),
                t(
                    "Importar um mod não mexe no jogo. Você marca os addons, revisa a prévia arquivo por arquivo "
                    "e só então aplica."
                ),
            ),
            (
                t("Backup de tudo"),
                t(
                    "Todo arquivo original substituído ganha backup. Desinstalar devolve o original, e "
                    "'Restaurar jogo original' desfaz tudo de uma vez."
                ),
            ),
            (
                t("Sem telemetria"),
                t(
                    "Ele só usa a internet quando você pede (baixar uma ferramenta de jogo, como o REFramework, "
                    "ou procurar e baixar atualizações), e só no GitHub."
                ),
            ),
        )
        for i, (titulo, texto) in enumerate(pontos):
            cartao = Cartao(margem=14)
            numero = rotulo(str(i + 1), "numeroPasso")
            numero.setFixedSize(26, 26)
            numero.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cabeca = QHBoxLayout()
            cabeca.setSpacing(10)
            cabeca.addWidget(numero)
            cabeca.addWidget(rotulo(titulo, "secao"), 1)
            cartao.corpo.addLayout(cabeca)
            corpo = rotulo(texto, "fraco", quebra=True)
            # texto quebrado dentro de grade: sem altura mínima pela largura real, o Qt corta o fim
            corpo.ensurePolished()  # aplica a fonte do tema antes de medir
            corpo.setMinimumHeight(corpo.heightForWidth(_LARGURA_TEXTO_CARTAO))
            cartao.corpo.addWidget(corpo)
            cartao.corpo.addStretch(1)
            grade.addWidget(cartao, i // 2, i % 2)
        self._layout.addLayout(grade)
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
