"""Avisa quando sai uma versão nova do Mod Manager. Só consulta; nunca baixa nem instala sozinho.

Desligado por padrão: só roda se o usuário ligar nas Configurações (ou clicar em
"Verificar agora"). O aviso leva à página da release no GitHub, onde o usuário baixa.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..infra import rede

REPOSITORIO = "NegativoPai/BestaFera-ModManager"
_API = "https://api.github.com/repos/%s/releases/latest" % REPOSITORIO
PAGINA = "https://github.com/%s" % REPOSITORIO


@dataclass(frozen=True)
class NovaVersao:
    versao: str
    pagina: str


def comparavel(versao: str) -> tuple[int, ...]:
    """'v0.10.2' -> (0, 10, 2). Pedaços não numéricos (ex.: '-beta') são ignorados."""
    return tuple(int(n) for n in re.findall(r"\d+", versao.split("-")[0])[:3])


def verificar(versao_atual: str, abrir: rede.Abrir | None = None) -> NovaVersao | None:
    release = rede.baixar_json(_API, abrir)
    tag = str(release.get("tag_name") or "")
    if release.get("draft") or release.get("prerelease") or not tag:
        return None
    if comparavel(tag) > comparavel(versao_atual):
        return NovaVersao(tag, release.get("html_url") or PAGINA)
    return None
