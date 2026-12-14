"""Uma instância só do app, marcada por um mutex com nome do Windows.

O mesmo nome está em `AppMutex` no instalador: o Inno Setup pede para fechar o app antes
de atualizar ou desinstalar. Fora do Windows (testes) nada disso existe e tudo devolve "livre".

Quando o próprio app abre o instalador (atualizar) ou o desinstalador, ele solta o mutex antes
com `soltar()`: assim o Inno Setup não espera por uma janela que já está fechando.
"""

from __future__ import annotations

import sys

NOME_MUTEX = "BestaFeraModManager"
_ERRO_JA_EXISTE = 183  # ERROR_ALREADY_EXISTS
_SYNCHRONIZE = 0x00100000
_segurado: int | None = None  # handle do mutex desta instância, para soltar antes de sair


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
    global _segurado
    _segurado = handle or None
    return handle or object()  # sem handle (erro raro do Windows): não impede de abrir


def soltar() -> None:
    """Libera o mutex desta instância (o app vai fechar em seguida)."""
    global _segurado
    if sys.platform != "win32" or not _segurado:
        return
    import ctypes

    ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(_segurado))
    _segurado = None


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
