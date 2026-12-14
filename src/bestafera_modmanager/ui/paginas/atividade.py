"""Aba Atividade: tudo o que o Mod Manager fez, em ordem, no idioma escolhido. Transparência."""

from __future__ import annotations

from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from ...aplicacao import ModManager
from ...dominio.modelos import JogoInstalado
from ...i18n import marcar, t
from ..executor import Executor
from ..widgets import abrir_pasta, botao, dica_segura, linha, quando_legivel, rotulo
from .base import Pagina


class PaginaAtividade(Pagina):
    titulo = marcar("Atividade")

    def __init__(self, mm: ModManager, executor: Executor, parent: QWidget | None = None):
        super().__init__(mm, executor, parent)
        self.tabela = QTableWidget(0, 3)
        self.tabela.setHorizontalHeaderLabels([t("Quando"), t("Jogo"), t("O que o Mod Manager fez")])
        self.tabela.verticalHeader().hide()
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setWordWrap(True)
        cab = self.tabela.horizontalHeader()
        cab.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        cab.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        cab.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        pasta = botao(t("Abrir pasta de dados"))
        pasta.clicked.connect(lambda: abrir_pasta(self.mm.pasta_dados))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addWidget(
            rotulo(
                t(
                    "Registro local de tudo que o Mod Manager fez nos seus jogos, com hash dos arquivos de "
                    "origem. Fica só no seu PC."
                ),
                "fraco",
                quebra=True,
            )
        )
        layout.addLayout(linha(pasta))
        layout.addWidget(self.tabela, 1)

    def definir_jogo(self, jogo: JogoInstalado | None) -> None:
        self.jogo = jogo  # o histórico é do app inteiro: a aba vale mesmo sem jogo

    def atualizar(self) -> None:
        eventos = self.mm.atividade()
        self.tabela.setRowCount(len(eventos))
        for linha_n, e in enumerate(eventos):
            texto = t(e.texto, **e.valores) if e.valores else t(e.texto)
            for col, valor in enumerate((quando_legivel(e.quando), e.jogo, texto)):
                celula = QTableWidgetItem(valor)
                celula.setToolTip(dica_segura(valor))
                self.tabela.setItem(linha_n, col, celula)
        self.tabela.resizeRowsToContents()
