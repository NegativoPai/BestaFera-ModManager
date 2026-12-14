"""Traduções do próprio Qt (menu de clique direito das caixas de texto, botões OK/Cancelar...).

Sem isso esses textos aparecem sempre em inglês. O Qt já traz os arquivos .qm; o inglês não precisa.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QTranslator
from PySide6.QtWidgets import QApplication

from ..i18n import idioma_atual

log = logging.getLogger(__name__)

ARQUIVOS_QT = {"pt_BR": "qtbase_pt_BR", "es_419": "qtbase_es"}
_ativo: QTranslator | None = None


def instalar(app: QApplication) -> None:
    """Troca a tradução do Qt pela do idioma ativo do app."""
    global _ativo
    if _ativo is not None:
        app.removeTranslator(_ativo)
        _ativo = None
    arquivo = ARQUIVOS_QT.get(idioma_atual())
    if not arquivo:
        return
    tradutor = QTranslator(app)
    for pasta in _pastas_de_traducao():
        if tradutor.load(arquivo, pasta):
            app.installTranslator(tradutor)
            _ativo = tradutor
            return
    log.warning("traducao do Qt nao encontrada: %s", arquivo)


def _pastas_de_traducao() -> list[str]:
    """Onde o Qt diz que estão as traduções e, no .exe do PyInstaller, a pasta junto do PySide6."""
    import PySide6

    base = Path(PySide6.__file__).resolve().parent
    return [
        QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath),
        str(base / "Qt" / "translations"),
        str(base / "translations"),
    ]
