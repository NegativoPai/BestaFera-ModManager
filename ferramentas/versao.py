"""Imprime a versão do app (lida do código, sem importar o Qt). Usado pelos .bat e pelo GitHub Actions."""

import re
from pathlib import Path

TEXTO = (Path(__file__).resolve().parents[1] / "src" / "bestafera_modmanager" / "__init__.py").read_text(
    encoding="utf-8"
)
print(re.search(r'__version__\s*=\s*"([^"]+)"', TEXTO).group(1))
