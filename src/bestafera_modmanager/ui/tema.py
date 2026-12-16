"""Sistema visual: cores, tamanhos e o QSS. Nada de cor solta em outro arquivo.

Direção: ferramenta séria, não "app gerado". Uma cor de destaque só (azul-gelo por padrão,
que o usuário pode trocar em Configurações), fundo grafite em três níveis, sem gradiente,
sem emoji, cantos de 6px, espaçamento em múltiplos de 4.
Verde, amarelo e vermelho são reservados para estado (ok, atenção, erro), por isso nenhuma
cor de destaque é verde, amarela, laranja ou vermelha.
"""

from __future__ import annotations

from ..i18n import marcar
from .recursos import caminho

_CHECK = caminho("check.svg").as_posix()
# seta das caixas de escolha: sem ela, um QComboBox estilizado parece um botão comum
_SETA_BAIXO = caminho("seta_baixo.svg").as_posix()
_SETA_CIMA = caminho("seta_cima.svg").as_posix()

FONTE = '"Segoe UI", "Inter", "Noto Sans", sans-serif'

# superfícies (do fundo para a frente)
FUNDO = "#121418"
PAINEL = "#1a1d23"
ELEVADO = "#23272f"
BORDA = "#2f343e"
BORDA_FORTE = "#3d4350"
# texto
TEXTO = "#e8eaed"
TEXTO_FRACO = "#9ba3af"
TEXTO_APAGADO = "#868e9b"  # 5,6:1 no fundo e 4,5:1 no elevado (WCAG AA)
# destaque (definir_destaque troca os quatro de uma vez, antes de montar a interface)
DESTAQUE = "#4ea8de"
DESTAQUE_HOVER = "#6bb9e6"
DESTAQUE_FUNDO = "#16303f"  # seleção e realce discreto
SOBRE_DESTAQUE = "#0b1a24"  # texto em cima de um botão com a cor de destaque

# cor -> (destaque, hover, fundo, texto em cima), todas conferidas sobre o grafite
DESTAQUES: dict[str, tuple[str, str, str, str]] = {
    "azul": ("#4ea8de", "#6bb9e6", "#16303f", "#0b1a24"),
    "roxo": ("#a78bfa", "#bba5fc", "#2a2347", "#160f2e"),
    "rosa": ("#f472b6", "#f78fc6", "#40192f", "#2a0a1c"),
    "turquesa": ("#2dd4bf", "#5eead4", "#123a36", "#04211e"),
    "cinza": ("#c3c9d3", "#d7dce3", "#2b3039", "#15181d"),
}
NOMES_DESTAQUE = {
    "azul": marcar("Azul-gelo"),
    "roxo": marcar("Roxo"),
    "rosa": marcar("Rosa"),
    "turquesa": marcar("Turquesa"),
    "cinza": marcar("Cinza"),
}
DESTAQUE_PADRAO = "azul"
# estado
OK = "#3ecf8e"
AVISO = "#f2c94c"
ERRO = "#f2545b"
OK_FUNDO = "#123326"
AVISO_FUNDO = "#3a3115"
ERRO_FUNDO = "#3d1a1d"

COR_GRAVIDADE = {"ok": OK, "aviso": AVISO, "erro": ERRO}
FUNDO_GRAVIDADE = {"ok": OK_FUNDO, "aviso": AVISO_FUNDO, "erro": ERRO_FUNDO}


def definir_destaque(nome: str) -> None:
    """Troca a cor de destaque. Vale para o que for montado depois (o app aplica ao abrir)."""
    global DESTAQUE, DESTAQUE_HOVER, DESTAQUE_FUNDO, SOBRE_DESTAQUE
    DESTAQUE, DESTAQUE_HOVER, DESTAQUE_FUNDO, SOBRE_DESTAQUE = DESTAQUES.get(nome, DESTAQUES[DESTAQUE_PADRAO])


def qss() -> str:
    """A folha de estilo com a cor de destaque atual."""
    return f"""
* {{ font-family: {FONTE}; }}
QWidget {{ background: {FUNDO}; color: {TEXTO}; font-size: 10pt; }}
QToolTip {{ background: {ELEVADO}; color: {TEXTO}; border: 1px solid {BORDA_FORTE}; padding: 6px; }}

QFrame#barraLateral {{ background: {PAINEL}; border-right: 1px solid {BORDA}; }}
QFrame#cabecalho {{ background: {FUNDO}; border-bottom: 1px solid {BORDA}; }}
QFrame#cartao {{ background: {PAINEL}; border: 1px solid {BORDA}; border-radius: 6px; }}
QFrame#barraPendente {{ background: {DESTAQUE_FUNDO}; border: 1px solid {DESTAQUE}; border-radius: 6px; }}
QFrame#barraLateral QLabel, QFrame#cabecalho QLabel, QFrame#cartao QLabel, QFrame#barraPendente QLabel {{
    background: transparent; }}

QLabel#marca {{ font-size: 12pt; font-weight: 700; letter-spacing: 1px; }}
QLabel#marcaSub {{ color: {TEXTO_APAGADO}; font-size: 8.5pt; letter-spacing: 2px; }}
QLabel#titulo {{ font-size: 17pt; font-weight: 600; }}
QLabel#secao {{ font-size: 11pt; font-weight: 600; }}
QLabel#fraco {{ color: {TEXTO_FRACO}; }}
QLabel#apagado {{ color: {TEXTO_APAGADO}; font-size: 9pt; }}
QFrame#cartao QLabel#numeroPasso {{ background: {DESTAQUE_FUNDO}; color: {DESTAQUE}; border-radius: 13px;
    font-weight: 700; }}
QLabel#rotuloLateral {{ color: {TEXTO_APAGADO}; font-size: 8.5pt; font-weight: 600; letter-spacing: 1px; }}

QPushButton {{ background: {ELEVADO}; border: 1px solid {BORDA}; border-radius: 6px; padding: 7px 14px; }}
QPushButton:hover {{ border-color: {BORDA_FORTE}; background: #2a2f38; }}
QPushButton:pressed {{ background: {BORDA}; }}
QPushButton:disabled {{ color: {TEXTO_APAGADO}; background: {PAINEL}; border-color: {PAINEL}; }}
QPushButton#primario {{ background: {DESTAQUE}; color: {SOBRE_DESTAQUE}; font-weight: 600;
    border: 1px solid {DESTAQUE}; }}
QPushButton#primario:hover {{ background: {DESTAQUE_HOVER}; }}
QPushButton#primario:disabled {{ background: {ELEVADO}; color: {TEXTO_APAGADO}; border-color: {BORDA}; }}
QPushButton#perigo {{ color: {ERRO}; }}
QPushButton#perigo:hover {{ border-color: {ERRO}; }}
QPushButton#link {{ background: transparent; border: none; color: {DESTAQUE}; padding: 2px 0; text-align: left; }}
QPushButton#link:hover {{ color: {DESTAQUE_HOVER}; text-decoration: underline; }}
QPushButton::menu-indicator {{ subcontrol-position: right center; right: 8px; }}

QLineEdit, QComboBox {{ background: {PAINEL}; border: 1px solid {BORDA}; border-radius: 6px; padding: 6px 10px; }}
QComboBox:hover {{ border-color: {BORDA_FORTE}; }}
QLineEdit:focus, QComboBox:focus {{ border-color: {DESTAQUE}; }}
QComboBox {{ padding-right: 30px; }}
QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right; width: 26px;
    border: none; border-left: 1px solid {BORDA}; }}
QComboBox::down-arrow {{ image: url("{_SETA_BAIXO}"); width: 12px; height: 12px; }}
QComboBox::down-arrow:on {{ image: url("{_SETA_CIMA}"); }}
QTextBrowser#notas {{ background: {PAINEL}; border: 1px solid {BORDA}; border-radius: 6px; padding: 10px; }}
QComboBox QAbstractItemView {{ background: {ELEVADO}; border: 1px solid {BORDA_FORTE};
    selection-background-color: {DESTAQUE_FUNDO}; }}
QCheckBox {{ background: transparent; spacing: 8px; }}
QCheckBox::indicator, QTreeWidget::indicator {{ width: 15px; height: 15px; border: 1px solid {BORDA_FORTE};
    border-radius: 4px; background: {FUNDO}; }}
QCheckBox::indicator:hover, QTreeWidget::indicator:hover {{ border-color: {DESTAQUE}; }}
QCheckBox::indicator:checked, QTreeWidget::indicator:checked {{ background: {DESTAQUE}; border-color: {DESTAQUE};
    image: url("{_CHECK}"); }}
QTreeWidget::indicator:indeterminate {{ background: {DESTAQUE_FUNDO}; border-color: {DESTAQUE}; }}

QListWidget, QTreeWidget, QTableWidget {{ background: {PAINEL}; border: 1px solid {BORDA}; border-radius: 6px;
    outline: none; alternate-background-color: #1d2027; }}
QListWidget::item {{ padding: 8px 10px; border-radius: 4px; }}
QListWidget#listaJogos::item {{ padding: 10px; margin: 1px 0; }}
QListWidget#categorias::item {{ padding: 7px 10px; margin: 1px 0; }}
QListWidget#categorias::item:selected {{ color: {TEXTO}; font-weight: 600; }}
QListWidget::item:selected, QTreeWidget::item:selected, QTableWidget::item:selected {{
    background: {DESTAQUE_FUNDO}; color: {TEXTO}; }}
QListWidget::item:hover:!selected, QTreeWidget::item:hover:!selected {{ background: {ELEVADO}; }}
QTreeWidget::item {{ padding: 5px 2px; }}
QHeaderView::section {{ background: {PAINEL}; color: {TEXTO_APAGADO}; border: none; border-bottom: 1px solid {BORDA};
    padding: 7px 6px; font-size: 9pt; font-weight: 600; }}

QTabWidget::pane {{ border: none; border-top: 1px solid {BORDA}; top: -1px; }}
QTabBar::tab {{ background: transparent; color: {TEXTO_FRACO}; padding: 10px 16px; margin-right: 4px;
    border-bottom: 2px solid transparent; }}
QTabBar::tab:hover {{ color: {TEXTO}; }}
QTabBar::tab:selected {{ color: {TEXTO}; border-bottom: 2px solid {DESTAQUE}; }}

QTextBrowser, QPlainTextEdit {{ background: {PAINEL}; border: 1px solid {BORDA}; border-radius: 6px; padding: 6px; }}
QProgressBar {{ background: {PAINEL}; border: 1px solid {BORDA}; border-radius: 4px; text-align: center;
    max-height: 10px; }}
QProgressBar::chunk {{ background: {DESTAQUE}; border-radius: 4px; }}
QStatusBar {{ background: {PAINEL}; color: {TEXTO_FRACO}; border-top: 1px solid {BORDA}; }}
QStatusBar QLabel {{ background: transparent; }}
QStatusBar::item {{ border: none; }}
QSplitter::handle {{ background: {FUNDO}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {BORDA_FORTE}; border-radius: 4px; min-height: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {BORDA_FORTE}; border-radius: 4px; min-width: 24px; }}
QMenu {{ background: {ELEVADO}; border: 1px solid {BORDA_FORTE}; padding: 4px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 4px; }}
QMenu::item:selected {{ background: {DESTAQUE_FUNDO}; }}
QMenu::separator {{ height: 1px; background: {BORDA}; margin: 4px 6px; }}
QDialog {{ background: {FUNDO}; }}
"""
