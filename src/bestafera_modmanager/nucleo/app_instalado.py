"""O próprio Mod Manager como programa instalado: onde ele está e como abrir o instalador ou o desinstalador.

Só a cópia instalada pelo instalador (Inno Setup) sabe se atualizar e se desinstalar sozinha:
ela tem o desinstalador do Windows (unins000.exe e unins000.dat) ao lado do executável.
Rodando pelo código-fonte ou de uma pasta copiada à mão, os dois botões ficam desligados e o
app explica o porquê.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from ..dominio.erros import ModManagerErro
from ..i18n import t

_DESINSTALADOR = re.compile(r"^unins\d{3}\.exe$", re.IGNORECASE)


def pasta() -> Path | None:
    """Pasta do executável quando o app roda empacotado; None rodando pelo código-fonte."""
    if not getattr(sys, "frozen", False):
        return None
    return Path(sys.executable).resolve().parent


def desinstalador(base: Path | None = None) -> Path | None:
    """O desinstalador que o Inno Setup deixou ao lado do app (o .exe sempre com o seu .dat)."""
    base = base or pasta()
    if base is None or not base.is_dir():
        return None
    achados = sorted(
        p
        for p in base.iterdir()
        if _DESINSTALADOR.match(p.name) and p.is_file() and not p.is_symlink() and p.with_suffix(".dat").is_file()
    )
    return achados[0] if achados else None


def instalado(base: Path | None = None) -> bool:
    return desinstalador(base) is not None


def abrir_desinstalador(base: Path | None = None) -> None:
    exe = desinstalador(base)
    if exe is None:
        raise ModManagerErro(
            t(
                "Esta cópia não foi instalada pelo instalador (roda pelo código-fonte ou de uma pasta "
                "copiada), então não tem desinstalador. Para removê-la, apague a pasta."
            )
        )
    iniciar([str(exe)])


def iniciar(argumentos: list[str]) -> None:
    """Abre um programa separado do Mod Manager, que segue rodando depois que o app fecha."""
    if sys.platform != "win32":
        raise ModManagerErro(t("Disponível só no Windows."))
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    try:
        subprocess.Popen(argumentos, close_fds=True, creationflags=flags)
    except OSError as e:
        raise ModManagerErro(t("Não foi possível abrir {nome}: {erro}", nome=Path(argumentos[0]).name, erro=e)) from e
