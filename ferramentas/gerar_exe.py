"""Gera o executável do Windows com PyInstaller (rodar no Windows, de dentro da venv).

    pip install -e .[dev]
    python ferramentas/gerar_exe.py

Saída: dist/BestaFera Mod Manager/ (a pasta inteira é o programa; o instalador empacota ela).

Escolhas contra falso positivo de antivírus e a favor da transparência:
- pasta (--onedir), não um .exe único que se extrai num temporário a cada execução;
- sem compressão UPX (--noupx);
- informações de versão no .exe (autor, produto, versão, licença), visíveis em Propriedades.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
NOME = "BestaFera Mod Manager"

_INFO_VERSAO = """VSVersionInfo(
  ffi=FixedFileInfo(filevers={tupla}, prodvers={tupla}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'NegativoPai'),
      StringStruct('FileDescription', '{nome}'),
      StringStruct('FileVersion', '{versao}'),
      StringStruct('InternalName', '{nome}'),
      StringStruct('LegalCopyright', 'GPL-3.0-or-later, NegativoPai'),
      StringStruct('OriginalFilename', '{nome}.exe'),
      StringStruct('ProductName', '{nome}'),
      StringStruct('ProductVersion', '{versao}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def versao() -> str:
    """Lida do código sem importar o pacote (importar puxaria o Qt só para isso)."""
    texto = (RAIZ / "src" / "bestafera_modmanager" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__\s*=\s*"([^"]+)"', texto).group(1)


def main() -> int:
    v = versao()
    numeros = (*(int(n) for n in re.findall(r"\d+", v)[:3]), 0)
    trabalho = RAIZ / "build"
    trabalho.mkdir(exist_ok=True)
    info = trabalho / "versao_exe.txt"
    info.write_text(_INFO_VERSAO.format(tupla=numeros, versao=v, nome=NOME), encoding="utf-8")
    entrada = trabalho / "_entrada.py"
    entrada.write_text("from bestafera_modmanager.__main__ import main\nraise SystemExit(main())\n", encoding="utf-8")
    sep = ";" if sys.platform == "win32" else ":"
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        str(entrada),
        "--name",
        NOME,
        "--windowed",
        "--onedir",
        "--noupx",
        "--noconfirm",
        "--clean",
        "--paths",
        str(RAIZ / "src"),
        "--distpath",
        str(RAIZ / "dist"),
        "--workpath",
        str(trabalho),
        "--specpath",
        str(trabalho),
        "--version-file",
        str(info),
        "--add-data",
        "%s%srecursos" % (RAIZ / "recursos", sep),
        "--exclude-module",
        "tkinter",
    ]
    icone = RAIZ / "recursos" / "icone.ico"
    if icone.exists():
        cmd += ["--icon", str(icone)]
    print("Gerando %s %s..." % (NOME, v))
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
