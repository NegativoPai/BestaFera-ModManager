"""Gera a lista de SHA-256 de um framework que o app baixa de um commit fixo no GitHub.

Alguns frameworks não têm release com zip e SHA-256 no GitHub (o basemod do SuperBLT e o BeardLib,
do PAYDAY 2). O app baixa então o zip que o GitHub monta para um commit fixo do repositório
oficial e confere cada arquivo com recursos/<lista>. O commit fica em nucleo/frameworks.py
(extra_commit). Uso:

    git clone https://github.com/<dono>/<projeto> clone
    python ferramentas/lista_sha256_commit.py clone <tag> recursos/<lista>.sha256 "<descrição>"

O script mostra o commit da tag para copiar para extra_commit. A lista sai de `git archive`, que
monta o mesmo conteúdo do zip do GitHub (respeita o export-ignore do .gitattributes do projeto).
"""

from __future__ import annotations

import hashlib
import io
import subprocess
import sys
import tarfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _git(clone: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(clone), *args], check=True, capture_output=True).stdout


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__)
        return 2
    clone, tag, lista, descricao = Path(argv[0]), argv[1], RAIZ / argv[2], argv[3]
    commit = _git(clone, "rev-parse", "%s^{commit}" % tag).decode().strip()
    origem = _git(clone, "config", "--get", "remote.origin.url").decode().strip().removesuffix(".git")
    linhas = []
    with tarfile.open(fileobj=io.BytesIO(_git(clone, "archive", "--format=tar", commit))) as tar:
        for membro in tar.getmembers():
            if membro.issym() or membro.islnk():
                raise SystemExit("o commit tem link (%s): o app recusa, não gere a lista" % membro.name)
            if membro.isfile():
                dados = tar.extractfile(membro).read()
                linhas.append("%s  %s" % (hashlib.sha256(dados).hexdigest(), membro.name))
    linhas.sort(key=lambda linha: linha[66:])
    cabecalho = [
        "# %s: SHA-256 de cada arquivo de %s" % (descricao, origem),
        "# tag %s, commit %s. Gerado por ferramentas/lista_sha256_commit.py." % (tag, commit),
    ]
    lista.write_text("\n".join(cabecalho + linhas) + "\n", encoding="utf-8", newline="\n")
    print("%s atualizado (%d arquivos). extra_commit = %r" % (lista.relative_to(RAIZ), len(linhas), commit))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
