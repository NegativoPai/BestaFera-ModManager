"""Reconhece, só pelos nomes dos arquivos, um pacote que é de OUTRO jogo.

Serve para recusar cedo (antes de extrair um zip de gigas) e com um motivo que a pessoa
entende: "isso parece mod de Cyberpunk 2077" em vez de "não achei as pastas reframework/".
Nunca aceita nada sozinho: só troca a mensagem e o momento de uma recusa que já aconteceria.
Por isso só fala quando o pacote NÃO tem cara de mod deste jogo (sem modinfo.ini e sem as
pastas de mod dele nas primeiras pastas).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import PurePosixPath

from ..dominio import catalogo, seguranca
from ..dominio.modelos import DefinicaoJogo, Motor
from ..i18n import marcar

PROFUNDIDADE = 3  # o leitor aceita até 3 pastas "embrulhando" o conteúdo


@dataclass(frozen=True)
class Assinatura:
    nome: str  # mostrado ao usuário (traduzido com t())
    pastas: tuple[str, ...] = ()  # caminhos em minúsculas, com "/" no fim
    extensoes: tuple[str, ...] = ()


# Jogos e motores conhecidos que não estão (ou não estão só) no catálogo. Caminhos tirados da
# documentação de cada carregador; o catálogo entra junto, abaixo.
_CONHECIDAS = (
    Assinatura(
        "Cyberpunk 2077",
        pastas=(
            "archive/pc/mod/",
            "r6/scripts/",
            "r6/tweaks/",
            "red4ext/",
            "bin/x64/plugins/cyber_engine_tweaks/",
        ),
        extensoes=(".archive", ".reds", ".xl"),
    ),
    Assinatura(marcar("um jogo da Unreal Engine"), pastas=("content/paks/",), extensoes=(".utoc", ".ucas")),
    Assinatura(
        marcar("um jogo da RE Engine (Resident Evil, Monster Hunter...)"),
        pastas=("reframework/", "natives/"),
    ),
)


def _assinaturas(alvo: DefinicaoJogo) -> list[Assinatura]:
    do_catalogo = [
        Assinatura(
            d.nome,
            # Só pastas com dois níveis ou mais: "mods/" ou "maps/" sozinhas (PAYDAY 2) são nomes
            # comuns demais para dizer de que jogo o pacote é.
            pastas=tuple(p.lower().rstrip("/") + "/" for p in d.pastas_de_mod if "/" in p.rstrip("/")),
            # extensões que só esse jogo usa (ex.: .archive solto, .reds), como na assinatura conhecida
            extensoes=(*d.extensoes_soltas, *d.extensoes_script),
        )
        for d in catalogo.JOGOS
        if d.id != alvo.id and d.pastas_de_mod
    ]
    conhecidas = [a for a in _CONHECIDAS if not (alvo.motor == Motor.RE_ENGINE and "reframework/" in a.pastas)]
    nomes = {a.nome for a in do_catalogo} | {alvo.nome}  # a assinatura conhecida do próprio jogo não conta
    return do_catalogo + [a for a in conhecidas if a.nome not in nomes]


def _sufixos(rel: str) -> list[str]:
    """O caminho e as versões dele sem as primeiras pastas (até PROFUNDIDADE "embrulhos")."""
    partes = PurePosixPath(rel.replace("\\", "/").lower()).parts
    return ["/".join(partes[i:]) for i in range(min(PROFUNDIDADE + 1, len(partes)))]


def de_outro_jogo(nomes: Iterable[str], alvo: DefinicaoJogo) -> str | None:
    """Nome (texto-fonte, traduzir com t()) do jogo de quem o pacote parece ser, ou None."""
    nomes = [n for n in nomes if n and not n.endswith("/")]
    if not nomes or any(PurePosixPath(n.lower()).name == "modinfo.ini" for n in nomes):
        return None
    regras = seguranca.regras_do_jogo(alvo)
    marcas = tuple(m.lower() for m in regras.marcas_raiz)
    for n in nomes:
        for s in _sufixos(n):
            if s.split("/", 1)[0] in marcas:
                return None  # tem cara de mod deste jogo: as regras normais decidem
    for assinatura in _assinaturas(alvo):
        for n in nomes:
            if assinatura.extensoes and n.lower().endswith(assinatura.extensoes):
                return assinatura.nome
            if assinatura.pastas and any(s.startswith(assinatura.pastas) for s in _sufixos(n)):
                return assinatura.nome
    return None
