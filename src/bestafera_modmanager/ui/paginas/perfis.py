"""Aba Perfis: salvar a combinação de addons ligada agora e trocar de uma vez (com prévia)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QStackedWidget, QVBoxLayout, QWidget

from ...aplicacao import ModManager
from ...dominio.modelos import JogoInstalado
from ...i18n import marcar, t, tn
from .. import dialogos
from ..executor import Executor
from ..widgets import EstadoVazio, botao, linha, rotulo
from .base import Pagina


class PaginaPerfis(Pagina):
    titulo = marcar("Perfis")

    def __init__(self, mm: ModManager, executor: Executor, parent: QWidget | None = None):
        super().__init__(mm, executor, parent)
        self.lista = QListWidget()
        self.lista.itemDoubleClicked.connect(lambda _: self._aplicar())
        self.lista.currentItemChanged.connect(lambda *_: self._habilitar())
        salvar = botao(t("Salvar o que está instalado agora..."), "primario")
        salvar.clicked.connect(self._salvar)
        self.aplicar = botao(t("Aplicar perfil..."))
        self.aplicar.clicked.connect(self._aplicar)
        self.remover = botao(t("Apagar perfil"), "perigo")
        self.remover.clicked.connect(self._remover)
        vazio_salvar = botao(t("Salvar o que está instalado agora..."), "primario")
        vazio_salvar.clicked.connect(self._salvar)
        vazio = self.vazio = EstadoVazio(t("Nenhum perfil salvo"), self._texto_vazio(None), [vazio_salvar])
        self.pilha = QStackedWidget()
        self.pilha.addWidget(vazio)
        self.pilha.addWidget(self.lista)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addWidget(
            rotulo(
                t("Aplicar um perfil desinstala o que sobra e instala o que falta, sempre com prévia."),
                "fraco",
                quebra=True,
            )
        )
        layout.addLayout(linha(salvar, self.aplicar, self.remover))
        layout.addWidget(self.pilha, 1)
        self._habilitar()

    @staticmethod
    def _texto_vazio(jogo: JogoInstalado | None) -> str:
        if jogo is not None and not jogo.definicao.usa_reframework:
            return t(
                'Um perfil guarda quais addons estão instalados (por exemplo "zoeira" e "jogo limpo"). '
                "Aplicar um perfil mostra a prévia e então troca tudo de uma vez. Os frameworks nunca "
                "entram em perfil."
            )
        return t(
            'Um perfil guarda quais addons estão instalados (por exemplo "zoeira" e "jogo limpo"). '
            "Aplicar um perfil mostra a prévia e então troca tudo de uma vez. O REFramework nunca "
            "entra em perfil."
        )

    def definir_jogo(self, jogo: JogoInstalado | None) -> None:
        self.vazio.texto.setText(self._texto_vazio(jogo))
        super().definir_jogo(jogo)

    def atualizar(self) -> None:
        self.lista.clear()
        perfis = self.mm.listar_perfis(self.jogo) if self.jogo else []
        for p in perfis:
            item = QListWidgetItem(
                tn("{nome}   ·   {n} addon", "{nome}   ·   {n} addons", len(p.addons), nome=p.nome, n=len(p.addons))
            )
            item.setData(Qt.ItemDataRole.UserRole, p.nome)
            self.lista.addItem(item)
        self.pilha.setCurrentIndex(1 if perfis else 0)
        self._habilitar()

    def _selecionado(self) -> str | None:
        item = self.lista.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _habilitar(self) -> None:
        tem = self._selecionado() is not None
        self.aplicar.setEnabled(tem)
        self.remover.setEnabled(tem)

    def _salvar(self) -> None:
        nome = dialogos.pedir_texto(self, t("Novo perfil"), t("Nome do perfil:"))
        jogo = self.jogo
        if nome and jogo:
            self.rodar(
                t("Salvando perfil..."),
                lambda: self.mm.salvar_perfil(jogo, nome),
                ao_concluir=lambda p: self.mensagem.emit(t("Perfil '{nome}' salvo.", nome=p.nome)),
            )

    def _aplicar(self) -> None:
        nome, jogo = self._selecionado(), self.jogo
        if nome and jogo:
            self.revisar_e_aplicar(lambda: self.mm.prever_perfil(jogo, nome))

    def _remover(self) -> None:
        nome, jogo = self._selecionado(), self.jogo
        if (
            nome
            and jogo
            and dialogos.confirmar(
                self, t("Apagar o perfil '{nome}'? Os mods instalados não mudam.", nome=nome), sim=t("Apagar")
            )
        ):
            self.mm.remover_perfil(jogo, nome)
            self.atualizar()
