"""Jogos suportados. Para suportar um jogo novo, basta acrescentar uma linha aqui.

O Mod Manager não é só para Resident Evil: o motor (Motor) diz quais recursos o jogo tem.
Qualquer jogo do RE Engine ganha REFramework e pacotes com modinfo.ini; jogos de outros motores
entram como Motor.OUTRO e usam só a instalação de arquivos com backup.
"""

from __future__ import annotations

from .modelos import DefinicaoJogo, Motor

JOGOS: tuple[DefinicaoJogo, ...] = (
    DefinicaoJogo("re2", "Resident Evil 2", ("re2.exe",), 883710, Motor.RE_ENGINE, "RE2"),
    DefinicaoJogo("re3", "Resident Evil 3", ("re3.exe",), 952060, Motor.RE_ENGINE, "RE3"),
    DefinicaoJogo("re4", "Resident Evil 4", ("re4.exe",), 2050650, Motor.RE_ENGINE, "RE4"),
    DefinicaoJogo("re7", "Resident Evil 7", ("re7.exe",), 418370, Motor.RE_ENGINE, "RE7"),
    DefinicaoJogo("re8", "Resident Evil Village", ("re8.exe",), 1196590, Motor.RE_ENGINE, "RE8"),
)


def por_id(jogo_id: str) -> DefinicaoJogo | None:
    return next((j for j in JOGOS if j.id == jogo_id), None)


def por_executavel(nome_arquivo: str) -> DefinicaoJogo | None:
    nome = nome_arquivo.lower()
    return next((j for j in JOGOS if nome in j.executaveis), None)
