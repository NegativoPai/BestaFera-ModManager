"""Monta as notas da release a partir do modelo, do CHANGELOG e do instalador gerado.

    python ferramentas/notas_release.py 0.2.0 dist/BestaFera-ModManager-0.2.0-Setup.exe dist/NOTAS_RELEASE.md

Usado pelo workflow de release: assim a versão, o SHA-256 e as novidades saem certos sem
ninguém editar a release à mão. As novidades são a seção "## <versão>" do CHANGELOG.md.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def novidades(changelog: str, versao: str) -> str:
    """Texto da seção "## <versão>" (até a próxima seção de mesmo nível)."""
    linhas = changelog.splitlines()
    titulo = "## " + versao
    try:
        inicio = next(i for i, linha in enumerate(linhas) if linha.strip() == titulo or linha.startswith(titulo + " "))
    except StopIteration:
        raise SystemExit("A versão %s não tem seção no CHANGELOG.md." % versao) from None
    corpo = []
    for linha in linhas[inicio + 1 :]:
        if linha.startswith("## "):
            break
        corpo.append(linha)
    return "\n".join(corpo).strip()


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def montar(versao: str, instalador: Path) -> str:
    modelo = (RAIZ / "instalador" / "NOTAS_RELEASE.md").read_text(encoding="utf-8")
    changelog = (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")
    return (
        modelo.replace("{novidades}", novidades(changelog, versao))
        .replace("{versao}", versao)
        .replace("{sha256}", sha256(instalador))
    )


def main() -> None:
    versao, instalador, saida = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    saida.write_text(montar(versao, instalador), encoding="utf-8")
    print("notas da release em", saida)


if __name__ == "__main__":
    main()
