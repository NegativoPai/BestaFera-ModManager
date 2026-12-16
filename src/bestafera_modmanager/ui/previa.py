"""Prévia transparente: mostra arquivo por arquivo o que vai acontecer antes de aplicar.

Nada é escondido: o que é novo, o que substitui um original (e vai para o backup),
o que é código (DLL e Lua, com SHA-256 e consulta no VirusTotal) e o que não pode
ser aplicado. Código nativo exige que o usuário marque que entendeu o risco.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QBrush, QColor, QFontDatabase, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QMenu,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..aplicacao import Acao, Plano, Situacao
from ..dominio.seguranca import Categoria
from ..i18n import t, tn
from ..nucleo.analise import link_virustotal
from . import tema
from .widgets import Cartao, abrir_link, botao, dica_segura, rotulo, tamanho_legivel

_PAPEL_HASH = Qt.ItemDataRole.UserRole + 1


def _texto_acao(acao: Acao) -> str:
    return {Acao.INSTALAR: t("Instalar"), Acao.ATUALIZAR: t("Atualizar"), Acao.REMOVER: t("Remover")}[acao]


def _texto_situacao(s: Situacao) -> str:
    return {
        Situacao.NOVO: t("arquivo novo"),
        Situacao.SUBSTITUI_ORIGINAL: t("substitui o original (vai para o backup)"),
        Situacao.SUBSTITUI_DE_FORA: t("substitui um arquivo de outro mod (vai para o backup e volta ao desinstalar)"),
        Situacao.REMOVE: t("sai do jogo (o original volta, se havia)"),
    }[s]


def _texto_categoria(c: Categoria) -> str:
    return {
        Categoria.NATIVO: t("DLL (código nativo)"),
        Categoria.SCRIPT: t("script Lua"),
        Categoria.DADOS: t("dados"),
        Categoria.PAK: t(".pak de mod (entra com o próximo número de patch)"),
    }.get(c, "")


class DialogoPrevia(QDialog):
    def __init__(self, plano: Plano, parent: QWidget | None = None):
        super().__init__(parent)
        self.plano = plano
        self.setWindowTitle(t("Revisar mudanças"))
        self.resize(900, 640)
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 18, 20, 18)
        v.setSpacing(12)
        v.addWidget(rotulo(t("Revise antes de aplicar"), "titulo"))
        v.addWidget(
            rotulo(
                t(
                    "Nada foi alterado no jogo ainda. Tudo o que substitui um arquivo original ganha "
                    "backup e volta ao desinstalar."
                ),
                "fraco",
                quebra=True,
            )
        )
        v.addLayout(self._resumo())
        for aviso in self._avisos():
            v.addWidget(aviso)
        v.addWidget(self._arvore(), 1)
        v.addLayout(self._rodape())

    # ---- partes ---------------------------------------------------------------
    def _resumo(self) -> QHBoxLayout:
        p = self.plano
        instalar = sum(1 for i in p.itens if i.acao != Acao.REMOVER)
        remover = sum(1 for i in p.itens if i.acao == Acao.REMOVER)
        numeros = [
            (instalar, t("para instalar ou atualizar")),
            (remover, t("para remover")),
            (p.contar(Situacao.NOVO), t("arquivos novos")),
            (p.contar(Situacao.SUBSTITUI_ORIGINAL) + p.contar(Situacao.SUBSTITUI_DE_FORA), t("vão para o backup")),
        ]
        h = QHBoxLayout()
        h.setSpacing(10)
        for n, texto in numeros:
            c = Cartao(margem=12)
            c.corpo.setSpacing(2)
            c.corpo.addWidget(rotulo(str(n), "titulo"))
            c.corpo.addWidget(rotulo(texto, "apagado"))
            h.addWidget(c)
        return h

    def _avisos(self) -> list[Cartao]:
        p, avisos = self.plano, []
        if p.nativos:
            avisos.append(
                _aviso(
                    "erro",
                    t("Este lote tem {n} DLL (código nativo)", n=len(p.nativos)),
                    t(
                        "DLLs rodam dentro do jogo com as mesmas permissões dele: podem fazer qualquer coisa "
                        "no seu PC. "
                        "Só continue se você confia no autor. O SHA-256 de cada uma está na lista; clique com o botão "
                        "direito para consultar no VirusTotal (só o hash é consultado, o arquivo não sai do seu PC)."
                    ),
                )
            )
        if p.substitui_carregador:
            avisos.append(
                _aviso(
                    "aviso",
                    t("Substitui o dinput8.dll"),
                    t(
                        "Esse arquivo é o carregador do REFramework. Um mod que troca ele pode desligar o REFramework "
                        "oficial. Prefira instalar o REFramework pela aba REFramework."
                    ),
                )
            )
        de_fora = p.contar(Situacao.SUBSTITUI_DE_FORA)
        if de_fora:
            avisos.append(
                _aviso(
                    "aviso",
                    tn("Substitui {n} arquivo de outro mod", "Substitui {n} arquivos de outro mod", de_fora, n=de_fora),
                    t(
                        "Esses arquivos estão no jogo, mas não foram instalados pelo Mod Manager (outro gerenciador "
                        "de mods ou cópia à mão). Eles vão para o backup e voltam ao desinstalar daqui, mas "
                        "o outro gerenciador pode não saber disso. Se possível, desinstale o mod antigo por ele antes."
                    ),
                )
            )
        if p.com_sinais:
            lista = "; ".join("%s (%s)" % (a.destino.rsplit("/", 1)[-1], ", ".join(a.sinais)) for a in p.com_sinais[:4])
            avisos.append(
                _aviso(
                    "aviso",
                    t("Scripts que merecem atenção"),
                    t(
                        "{lista}. Isso é só um sinal: há usos legítimos, e um script pode esconder o que faz. "
                        "Na dúvida, pergunte ao autor.",
                        lista=lista,
                    ),
                )
            )
        if p.impedimentos:
            lista = "; ".join("%s: %s" % (i.nome, i.impedimento) for i in p.impedimentos[:4])
            avisos.append(_aviso("erro", t("{n} item(ns) não podem ser aplicados", n=len(p.impedimentos)), lista))
        return avisos

    def _arvore(self) -> QTreeWidget:
        arvore = QTreeWidget()
        arvore.setHeaderLabels([t("Arquivo"), t("O que acontece"), t("Tipo"), t("Tamanho"), "SHA-256"])
        arvore.setAlternatingRowColors(True)
        arvore.setRootIsDecorated(True)
        arvore.setUniformRowHeights(True)
        arvore.setTextElideMode(Qt.TextElideMode.ElideMiddle)  # caminho longo: mostra começo e nome do arquivo
        mono = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        for item in self.plano.itens:
            raiz = QTreeWidgetItem(["%s %s" % (item.nome, item.versao), _texto_acao(item.acao)])
            fonte = raiz.font(0)
            fonte.setBold(True)
            raiz.setFont(0, fonte)
            if item.impedimento:
                raiz.setText(1, t("não será aplicado"))
                raiz.setForeground(1, _cor(tema.ERRO))
                raiz.setToolTip(0, dica_segura(item.impedimento))
            arvore.addTopLevelItem(raiz)
            for arq in item.arquivos:
                a = arq.analisado
                filho = QTreeWidgetItem(
                    [
                        arq.destino,
                        _texto_situacao(arq.situacao),
                        _texto_categoria(a.categoria) if a else "",
                        tamanho_legivel(a.tamanho) if a else "",
                        a.sha256[:16] + "…" if a and a.sha256 else "",
                    ]
                )
                filho.setToolTip(0, dica_segura(arq.destino))
                filho.setTextAlignment(
                    3, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )  # tamanhos alinham
                filho.setFont(4, mono)  # hash em fonte de largura fixa: comparar com outro lugar fica mais fácil
                if arq.situacao == Situacao.SUBSTITUI_DE_FORA:
                    filho.setForeground(1, QBrush(QColor(tema.AVISO)))
                filho.setToolTip(1, dica_segura(filho.text(1)))
                if a and a.sha256:
                    filho.setData(4, _PAPEL_HASH, a.sha256)
                    filho.setToolTip(4, dica_segura(a.sha256))
                if a and a.categoria == Categoria.NATIVO:
                    filho.setForeground(2, _cor(tema.ERRO))
                elif a and a.sinais:
                    filho.setForeground(2, _cor(tema.AVISO))
                    filho.setToolTip(2, dica_segura(", ".join(a.sinais)))
                raiz.addChild(filho)
        total = sum(len(i.arquivos) for i in self.plano.itens)
        for n in range(arvore.topLevelItemCount()):  # transparência: aberto por padrão, salvo lotes enormes
            item = self.plano.itens[n]
            arvore.topLevelItem(n).setExpanded(
                total <= 60 or bool(item.analise and (item.analise.nativos or item.analise.com_sinais))
            )
        cab = arvore.header()
        cab.setStretchLastSection(False)
        cab.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        cab.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        cab.resizeSection(1, 250)
        cab.setMinimumSectionSize(64)  # "Tipo" e "Tamanho" não ficam espremidos contra a borda
        for col in (2, 3, 4):
            cab.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        cab.model().setHeaderData(
            3, Qt.Orientation.Horizontal, Qt.AlignmentFlag.AlignRight, Qt.ItemDataRole.TextAlignmentRole
        )
        arvore.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        arvore.customContextMenuRequested.connect(lambda pos: self._menu(arvore, pos))
        return arvore

    def _rodape(self) -> QHBoxLayout:
        self.entendi = QCheckBox(t("Entendo que DLLs rodam dentro do jogo e confio na origem deste mod"))
        self.entendi.setVisible(self.plano.exige_confirmacao_reforcada)
        cancelar = botao(t("Cancelar"))
        cancelar.clicked.connect(self.reject)
        self.aplicar = botao(t("Aplicar"), "primario")
        self.aplicar.clicked.connect(self.accept)
        self.entendi.toggled.connect(self._atualizar_botao)
        self._atualizar_botao()
        h = QHBoxLayout()
        h.addWidget(self.entendi)
        h.addStretch(1)
        h.addWidget(cancelar)
        h.addWidget(self.aplicar)
        return h

    def _atualizar_botao(self) -> None:
        aplicaveis = [i for i in self.plano.itens if not i.impedimento]
        ok = bool(aplicaveis) and (self.entendi.isChecked() or not self.plano.exige_confirmacao_reforcada)
        self.aplicar.setEnabled(ok)
        self.aplicar.setText(tn("Aplicar {n} mudança", "Aplicar {n} mudanças", len(aplicaveis), n=len(aplicaveis)))

    def _menu(self, arvore: QTreeWidget, pos: QPoint) -> None:
        item = arvore.itemAt(pos)
        sha = item.data(4, _PAPEL_HASH) if item else None
        if not sha:
            return
        menu = QMenu(self)
        menu.addAction(t("Consultar no VirusTotal"), lambda: abrir_link(link_virustotal(sha)))
        menu.addAction(t("Copiar SHA-256"), lambda: QGuiApplication.clipboard().setText(sha))
        menu.exec(arvore.viewport().mapToGlobal(pos))


def _aviso(tom: str, titulo: str, texto: str) -> Cartao:
    c = Cartao(margem=12)
    c.setStyleSheet(
        "QFrame#cartao { background: %s; border: 1px solid %s; border-radius: 6px; }"
        % (tema.FUNDO_GRAVIDADE[tom], tema.COR_GRAVIDADE[tom])
    )
    titulo_w = rotulo(titulo, "secao")
    titulo_w.setStyleSheet("color: %s;" % tema.COR_GRAVIDADE[tom])
    c.corpo.addWidget(titulo_w)
    c.corpo.addWidget(rotulo(texto, quebra=True))
    return c


def _cor(hexa: str) -> QBrush:
    return QBrush(QColor(hexa))
