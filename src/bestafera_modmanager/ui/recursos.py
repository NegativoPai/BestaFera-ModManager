"""Acha arquivos de recursos (ícone) tanto rodando do código quanto do .exe do PyInstaller."""

from __future__ import annotations

import sys
from pathlib import Path


def caminho(nome: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[3]))
    return base / "recursos" / nome
