"""Acha a pasta recursos/ tanto rodando do código quanto do .exe do PyInstaller."""

from __future__ import annotations

import sys
from pathlib import Path


def pasta() -> Path:
    """recursos/ na raiz do repositório, ou dentro do .exe (o PyInstaller põe em sys._MEIPASS)."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[3])) / "recursos"


def caminho(nome: str) -> Path:
    return pasta() / nome
