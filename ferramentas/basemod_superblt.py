"""Gera a lista de SHA-256 do basemod do SuperBLT que vai dentro do app (PAYDAY 2).

O basemod (a pasta mods/base do jogo) não tem release no GitHub, e o próprio SuperBLT o baixaria
de outro site, sem conferir assinatura. Por isso o app leva uma cópia exata de uma tag oficial de
github.com/diesel-modding/PAYDAY2-SuperBLT-Lua em recursos/superblt-basemod/ e confere cada
arquivo com recursos/superblt-basemod.sha256 antes de instalar.

Para trocar de versão (sem rede aqui; a cópia é feita à mão e revisada no PR):

    git clone --depth 1 --branch <tag> https://github.com/diesel-modding/PAYDAY2-SuperBLT-Lua basemod
    (apague recursos/superblt-basemod/ e copie para lá os arquivos de `git -C basemod ls-files`)
    python ferramentas/basemod_superblt.py <tag> <commit>

Uso só para conferir a lista atual (o CI faz o mesmo no teste):

    python ferramentas/basemod_superblt.py --conferir
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PASTA = RAIZ / "recursos" / "superblt-basemod"
LISTA = RAIZ / "recursos" / "superblt-basemod.sha256"
REPOSITORIO = "diesel-modding/PAYDAY2-SuperBLT-Lua"


def calcular() -> list[str]:
    linhas = []
    for arquivo in sorted(p for p in PASTA.rglob("*") if p.is_file()):
        rel = arquivo.relative_to(PASTA).as_posix()
        linhas.append("%s  %s" % (hashlib.sha256(arquivo.read_bytes()).hexdigest(), rel))
    return linhas


def main(argv: list[str]) -> int:
    if argv == ["--conferir"]:
        atual = [linha for linha in LISTA.read_text(encoding="utf-8").splitlines() if not linha.startswith("#")]
        if atual != calcular():
            print("recursos/superblt-basemod.sha256 não bate com a pasta. Rode de novo com a tag e o commit.")
            return 1
        print("ok: %d arquivos conferidos" % len(atual))
        return 0
    if len(argv) != 2:
        print(__doc__)
        return 2
    tag, commit = argv
    cabecalho = [
        "# Basemod do SuperBLT (pasta mods/base do PAYDAY 2), copiado de github.com/%s" % REPOSITORIO,
        "# tag %s, commit %s. Licença MIT (LICENSE.md). Gerado por ferramentas/basemod_superblt.py." % (tag, commit),
    ]
    LISTA.write_text("\n".join(cabecalho + calcular()) + "\n", encoding="utf-8", newline="\n")
    print("%s atualizado" % LISTA.relative_to(RAIZ))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
