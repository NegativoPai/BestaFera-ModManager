"""Uma instância só do app, marcada por um mutex com nome do Windows.

O mesmo nome está em `AppMutex` no instalador: o Inno Setup pede para fechar o app antes
de atualizar ou desinstalar. Fora do Windows (testes) nada disso existe e tudo devolve "livre".
"""

from __future__ import annotations

import sys

NOME_MUTEX = "BestaFeraModManager"
_ERRO_JA_EXISTE = 183  # ERROR_ALREADY_EXISTS
_SYNCHRONIZE = 0x00100000


def segurar() -> object | None:
    """Cria o mutex e devolve o handle (guarde enquanto o app estiver aberto).

    Devolve None se outra instância já está aberta.
    """
    if sys.platform != "win32":
        return object()
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel32.CreateMutexW(None, False, NOME_MUTEX)
    if handle and ctypes.get_last_error() == _ERRO_JA_EXISTE:
        kernel32.CloseHandle(ctypes.c_void_p(handle))
        return None
    return handle or object()  # sem handle (erro raro do Windows): não impede de abrir


def aberta() -> bool:
    """True se o app está aberto agora (sem criar o mutex)."""
    if sys.platform != "win32":
        return False
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenMutexW.restype = ctypes.c_void_p
    handle = kernel32.OpenMutexW(_SYNCHRONIZE, False, NOME_MUTEX)
    if not handle:
        return False
    kernel32.CloseHandle(ctypes.c_void_p(handle))
    return True
