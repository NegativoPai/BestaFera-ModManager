"""Peças pequenas reutilizadas pelas telas: selo, cartão, estado vazio, links seguros.

Texto de terceiros (nome e descrição de mod, nome de arquivo, release do GitHub) nunca
vira HTML: o Qt interpreta HTML sozinho em QLabel, QMessageBox e dica (tooltip) quando o
texto "parece" HTML. Por isso `rotulo` e `Selo` são sempre texto puro e as dicas com
conteúdo externo passam por `dica_segura`.
"""

from __future__ import annotations

import html
import time
import urllib.parse
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..dominio.modelos import Loja
from ..i18n import t
from . import tema

# Links que a interface pode abrir no navegador. Qualquer outro é ignorado (um texto de
# mod ou de release não consegue mandar o usuário para um site qualquer).
# superblt.znix.xyz: site oficial do SuperBLT (linkado no README dele no GitHub), único lugar da
# versão 32-bit do PAYDAY 2; só abre no navegador, o app não baixa nada de lá.
# modworkshop.net: onde ficam os mods do PAYDAY 2 (DefinicaoJogo.site_de_mods); também só navegador.
_SITES_PERMITIDOS = frozenset({"github.com", "www.virustotal.com", "superblt.znix.xyz", "modworkshop.net"})

_TONS = {
    "ok": (tema.OK, tema.OK_FUNDO),
    "aviso": (tema.AVISO, tema.AVISO_FUNDO),
    "erro": (tema.ERRO, tema.ERRO_FUNDO),
    "destaque": (tema.DESTAQUE, tema.DESTAQUE_FUNDO),
    "neutro": (tema.TEXTO_FRACO, tema.ELEVADO),
}


class Selo(QLabel):
    """Etiqueta curta de estado ("instalado", "DLL", "recomendado")."""

    def __init__(self, texto: str = "", tom: str = "neutro", parent: QWidget | None = None):
        super().__init__(texto, parent)
        self.definir(texto, tom)

    def definir(self, texto: str, tom: str = "neutro") -> None:
        cor, fundo = _TONS[tom]
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setText(texto)
        self.setStyleSheet(
            "QLabel { color: %s; background: %s; border-radius: 4px; padding: 2px 8px; "
            "font-size: 8.5pt; font-weight: 600; }" % (cor, fundo)
        )
        self.setVisible(bool(texto))


class Cartao(QFrame):
    def __init__(self, parent: QWidget | None = None, margem: int = 14):
        super().__init__(parent)
        self.setObjectName("cartao")
        self.corpo = QVBoxLayout(self)
        self.corpo.setContentsMargins(margem, margem, margem, margem)
        self.corpo.setSpacing(8)


class EstadoVazio(QWidget):
    """O que aparece no lugar de uma lista vazia: diz o que fazer, não só que está vazio."""

    def __init__(self, titulo: str, texto: str, botoes: list[QPushButton] | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        v.addStretch(1)
        self.titulo = rotulo(titulo, "secao")
        self.texto = rotulo(texto, "fraco")
        for w in (self.titulo, self.texto):
            w.setAlignment(Qt.AlignmentFlag.AlignCenter)
            w.setWordWrap(True)
            v.addWidget(w)
        if botoes:
            h = QHBoxLayout()
            h.addStretch(1)
            for b in botoes:
                h.addWidget(b)
            h.addStretch(1)
            v.addSpacing(8)
            v.addLayout(h)
        v.addStretch(2)


def rotulo(texto: str, nome: str = "", quebra: bool = False) -> QLabel:
    r = QLabel()
    r.setTextFormat(Qt.TextFormat.PlainText)
    r.setText(texto)
    if nome:
        r.setObjectName(nome)
    r.setWordWrap(quebra)
    return r


def botao(texto: str, nome: str = "", dica: str = "") -> QPushButton:
    b = QPushButton(texto)
    if nome:
        b.setObjectName(nome)
    if dica:
        b.setToolTip(dica_segura(dica))
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def dica_segura(texto: str) -> str:
    """Dica (tooltip) com texto externo: escapado e embrulhado, mostra o texto literal."""
    return "<qt>%s</qt>" % html.escape(texto).replace("\n", "<br>") if texto else ""


def abrir_pasta(caminho: Path) -> None:
    if caminho.is_dir():
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(caminho)))


def link_permitido(url: str) -> bool:
    partes = urllib.parse.urlsplit(url)
    return partes.scheme == "https" and (partes.hostname or "").lower() in _SITES_PERMITIDOS


def abrir_link(url: str) -> bool:
    if not link_permitido(url):
        return False
    return QDesktopServices.openUrl(QUrl(url))


def tamanho_legivel(n: int) -> str:
    for unidade in ("B", "KB", "MB", "GB"):
        if n < 1024 or unidade == "GB":
            return ("%d %s" % (n, unidade)) if unidade == "B" else ("%.1f %s" % (n, unidade))
        n /= 1024
    return ""


def quando_legivel(instante: float) -> str:
    return time.strftime(t("%d/%m/%Y %H:%M"), time.localtime(instante))


def linha(*widgets: QWidget, espaco: int = 8, esticar: bool = True) -> QHBoxLayout:
    h = QHBoxLayout()
    h.setSpacing(espaco)
    for w in widgets:
        h.addWidget(w)
    if esticar:
        h.addStretch(1)
    return h


def nome_loja(loja: Loja) -> str:
    return {
        Loja.GAME_PASS: "Game Pass",
        Loja.STEAM: "Steam",
        Loja.EPIC: "Epic Games",
        Loja.GOG: "GOG",
        Loja.MANUAL: t("Pasta manual"),
    }[loja]
