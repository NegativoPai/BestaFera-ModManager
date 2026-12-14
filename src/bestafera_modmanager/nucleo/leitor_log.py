"""Lê o log do REFramework e separa só os erros, principalmente os de script Lua."""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from ..dominio.modelos import JogoInstalado

_LINHA = re.compile(r"^\[(?P<quando>[^\]]+)\]\s*\[(?P<fonte>[^\]]+)\]\s*\[(?P<nivel>[^\]]+)\]\s*(?P<msg>.*)$")
_RUIDO = ("Streamline", "sl.dlss")  # erros conhecidos e inofensivos


@dataclass(frozen=True)
class EntradaLog:
    quando: str
    nivel: str
    mensagem: str
    e_script: bool


def arquivo_log(jogo: JogoInstalado) -> Path | None:
    logs = sorted(jogo.pasta.glob("*_framework_log.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
    return logs[0] if logs else None


def erros(jogo: JogoInstalado, limite: int = 60, ultimas_linhas: int = 20000) -> list[EntradaLog]:
    caminho = arquivo_log(jogo)
    if not caminho:
        return []
    with open(caminho, encoding="utf-8", errors="replace") as f:
        cauda = deque(f, maxlen=ultimas_linhas)
    achados: list[EntradaLog] = []
    for linha in cauda:
        entrada = _interpretar(linha.rstrip())
        if entrada and (not achados or achados[-1].mensagem != entrada.mensagem):
            achados.append(entrada)
    return achados[-limite:]


def _interpretar(linha: str) -> EntradaLog | None:
    m = _LINHA.match(linha)
    if not m:
        return None
    nivel, msg = m["nivel"].lower(), m["msg"]
    e_script = ".lua" in msg or "ScriptRunner" in msg
    if nivel not in ("error", "critical") and not (e_script and "error" in msg.lower()):
        return None
    if any(r in msg for r in _RUIDO):
        return None
    return EntradaLog(m["quando"], nivel, msg, e_script)
