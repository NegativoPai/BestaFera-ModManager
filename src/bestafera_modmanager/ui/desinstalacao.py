"""Tela mostrada pelo desinstalador do Windows (`--desinstalar`) quando ainda há algo nos jogos.

O usuário escolhe entre devolver os jogos ao original ou manter os mods. Fechar a janela
sem escolher não apaga nada: os jogos ficam como estão e os backups continuam guardados.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QVBoxLayout, QWidget

from ..aplicacao import InstaladoNoJogo, ModManager, SaidaDesinstalacao
from ..i18n import t, tn
from .widgets import Cartao, botao, nome_loja, rotulo


def descrever(item: InstaladoNoJogo) -> str:
    if item.mods and item.reframework:
        conteudo = tn("{n} mod e o REFramework", "{n} mods e o REFramework", item.mods, n=item.mods)
    elif item.mods:
        conteudo = tn("{n} mod", "{n} mods", item.mods, n=item.mods)
    else:
        conteudo = "REFramework"
    texto = "%s (%s): %s" % (item.jogo.definicao.nome, nome_loja(item.jogo.loja), conteudo)
    if not item.pasta_existe:
        texto += t(" (pasta do jogo não existe mais)")
    return texto


_LARGURA = 640
_MARGEM = 26


class DialogoDesinstalacao(QDialog):
    def __init__(self, mm: ModManager, instalado: list[InstaladoNoJogo], parent: QWidget | None = None):
        super().__init__(parent)
        self.mm = mm
        self.saida = SaidaDesinstalacao.MANTER_DADOS  # fechar sem escolher: nada é apagado
        self.setWindowTitle(t("Desinstalar o BestaFera Mod Manager"))
        # aberto pelo desinstalador do Windows: sem isso pode ficar escondido atrás da janela dele
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.setFixedWidth(_LARGURA)  # largura fixa: a altura acompanha o texto (_ajustar_altura)
        v = QVBoxLayout(self)
        v.setContentsMargins(_MARGEM, 24, _MARGEM, 22)
        v.setSpacing(12)
        v.addWidget(rotulo(t("Seus jogos ainda têm coisas instaladas pelo Mod Manager"), "titulo", quebra=True))
        lista = Cartao()
        for item in instalado:
            lista.corpo.addWidget(rotulo(descrever(item), quebra=True))
        v.addWidget(lista)
        self.explicacao = rotulo("", quebra=True)
        v.addWidget(self.explicacao)
        self.botoes = QHBoxLayout()
        self.botoes.addStretch(1)
        v.addLayout(self.botoes)
        self._escolha_inicial()

    def _explicar(self, texto: str) -> None:
        self.explicacao.setText(texto)
        if self.isVisible():
            self._ajustar_altura()

    def showEvent(self, evento: QShowEvent) -> None:
        super().showEvent(evento)
        self._ajustar_altura()

    def _ajustar_altura(self) -> None:
        """Texto com quebra de linha não faz o QDialog crescer sozinho: a altura vem do layout,
        calculada depois que o tema (fontes) já foi aplicado."""
        layout = self.layout()
        layout.activate()
        self.setFixedHeight(layout.totalHeightForWidth(_LARGURA))

    def _limpar_botoes(self) -> None:
        while self.botoes.count() > 1:
            item = self.botoes.takeAt(1)
            if item.widget():
                item.widget().deleteLater()

    def _adicionar(self, texto: str, nome: str, acao: Callable[[], None]) -> None:
        b = botao(texto, nome)
        b.clicked.connect(acao)
        self.botoes.addWidget(b)

    def _escolha_inicial(self) -> None:
        self._explicar(
            t(
                "Restaurar devolve os arquivos originais de cada jogo e tira tudo o que o Mod Manager instalou "
                "(mods e ferramentas como o REFramework). Depois disso, nada do Mod Manager fica no seu PC.\n\n"
                "Se mantiver os mods, eles continuam funcionando, mas os backups dos arquivos originais são apagados "
                "junto com o app. Para voltar um jogo ao original depois, só verificando os arquivos dele na loja "
                "(Steam, app Xbox, Epic ou GOG)."
            )
        )
        self._limpar_botoes()
        self._adicionar(t("Manter os mods e desinstalar"), "", lambda: self._sair(SaidaDesinstalacao.APAGAR_DADOS))
        self._adicionar(t("Restaurar os jogos e desinstalar"), "primario", self._restaurar)

    def _restaurar(self) -> None:
        self._limpar_botoes()
        self._explicar(t("Restaurando os jogos. Não feche esta janela..."))
        QApplication.processEvents()
        resultado = self.mm.restaurar_todos()
        if not resultado.falhas:
            self._sair(SaidaDesinstalacao.APAGAR_DADOS)
            return
        self._explicar(
            t(
                "Não deu para restaurar tudo:\n{falhas}\n\n"
                "Se o jogo estiver aberto, feche e tente de novo. Se mantiver os backups, a pasta de dados do "
                "Mod Manager fica no PC: instale o app de novo quando quiser e use 'Restaurar jogo original'.",
                falhas="\n".join(resultado.falhas),
            )
        )
        self._adicionar(t("Apagar tudo mesmo assim"), "", lambda: self._sair(SaidaDesinstalacao.APAGAR_DADOS))
        self._adicionar(t("Manter os backups"), "", lambda: self._sair(SaidaDesinstalacao.MANTER_DADOS))
        self._adicionar(t("Tentar de novo"), "primario", self._restaurar)

    def _sair(self, saida: SaidaDesinstalacao) -> None:
        self.saida = saida
        self.accept()
