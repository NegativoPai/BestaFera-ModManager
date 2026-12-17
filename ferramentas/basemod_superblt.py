"""Gera a lista de SHA-256 do basemod do SuperBLT (PAYDAY 2) que o app confere ao instalar.

O basemod (a pasta mods/base do jogo) não tem release no GitHub, e o próprio SuperBLT o baixaria
de outro site, sem conferir assinatura. Por isso o app baixa o zip de um commit fixo do
repositório oficial (github.com/diesel-modding/PAYDAY2-SuperBLT-Lua) e confere cada arquivo com
recursos/superblt-basemod.sha256. O commit fica em nucleo/frameworks.py (extra_commit).

Para trocar de versão:

    git clone https://github.com/diesel-modding/PAYDAY2-SuperBLT-Lua basemod
    git -C basemod checkout <tag>
    python ferramentas/basemod_superblt.py basemod

e copie o commit que o script mostra para extra_commit do SuperBLT em nucleo/frameworks.py.
Só entram os arquivos que o git controla (os mesmos do zip que o GitHub monta).
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
LISTA = RAIZ / "recursos" / "superblt-basemod.sha256"
REPOSITORIO = "diesel-modding/PAYDAY2-SuperBLT-Lua"


def _git(clone: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(clone), *args], check=True, capture_output=True, text=True).stdout


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    clone = Path(argv[0])
    commit = _git(clone, "rev-parse", "HEAD").strip()
    tag = (
        _git(clone, "describe", "--tags", "--exact-match").strip() if _git(clone, "tag", "--points-at", "HEAD") else "-"
    )
    linhas = []
    for rel in sorted(_git(clone, "ls-files", "-z").split("\0")):
        if rel:
            linhas.append("%s  %s" % (hashlib.sha256((clone / rel).read_bytes()).hexdigest(), rel))
    cabecalho = [
        "# Basemod do SuperBLT (pasta mods/base do PAYDAY 2): SHA-256 de cada arquivo de github.com/%s" % REPOSITORIO,
        "# tag %s, commit %s. Gerado por ferramentas/basemod_superblt.py." % (tag, commit),
    ]
    LISTA.write_text("\n".join(cabecalho + linhas) + "\n", encoding="utf-8", newline="\n")
    print("%s atualizado (%d arquivos). extra_commit = %r" % (LISTA.relative_to(RAIZ), len(linhas), commit))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
