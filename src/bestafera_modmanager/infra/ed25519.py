"""Conferência de assinatura Ed25519 (RFC 8032), em Python puro e só para VERIFICAR.

Por que aqui e não numa biblioteca: o Mod Manager só depende do PySide6, e a única coisa que
ele precisa é conferir uma assinatura por atualização. Conferir não usa segredo nenhum, então
não há chave para vazar por tempo de execução (canal lateral); gerar assinatura fica fora do app,
com o `ssh-keygen` do próprio Windows.

O código segue a implementação de referência da seção 6 da RFC 8032, com as checagens estritas:
- a chave pública e o R da assinatura têm de ser pontos válidos e com codificação canônica
  (y < p; x = 0 com bit de sinal 1 é recusado);
- S tem de ser menor que L (recusa a assinatura "maleável" S + L);
- chave pública de ordem pequena é recusada (com ela, uma assinatura trivial passaria);
- tamanhos exatos: chave de 32 bytes, assinatura de 64.
Qualquer coisa fora disso devolve False; nunca levanta exceção com entrada ruim.
"""

from __future__ import annotations

import hashlib

_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_RAIZ_DE_MENOS_1 = pow(2, (_P - 1) // 4, _P)

Ponto = tuple[int, int, int, int]  # coordenadas estendidas (X, Y, Z, T), x = X/Z, y = Y/Z, x*y = T/Z
_NEUTRO: Ponto = (0, 1, 1, 0)


def _somar(a: Ponto, b: Ponto) -> Ponto:
    p1 = (a[1] - a[0]) * (b[1] - b[0]) % _P
    p2 = (a[1] + a[0]) * (b[1] + b[0]) % _P
    c = 2 * a[3] * b[3] * _D % _P
    d = 2 * a[2] * b[2] % _P
    e, f, g, h = p2 - p1, d - c, d + c, p2 + p1
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _multiplicar(escalar: int, ponto: Ponto) -> Ponto:
    resultado: Ponto = _NEUTRO
    while escalar > 0:
        if escalar & 1:
            resultado = _somar(resultado, ponto)
        ponto = _somar(ponto, ponto)
        escalar >>= 1
    return resultado


def _iguais(a: Ponto, b: Ponto) -> bool:
    return (a[0] * b[2] - b[0] * a[2]) % _P == 0 and (a[1] * b[2] - b[1] * a[2]) % _P == 0


def _recuperar_x(y: int, sinal: int) -> int | None:
    if y >= _P:  # codificação não canônica
        return None
    x2 = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    if x2 == 0:
        return None if sinal else 0
    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P != 0:
        x = x * _RAIZ_DE_MENOS_1 % _P
    if (x * x - x2) % _P != 0:  # não está na curva
        return None
    if (x & 1) != sinal:
        x = _P - x
    return x


def _descomprimir(dados: bytes) -> Ponto | None:
    if len(dados) != 32:
        return None
    y = int.from_bytes(dados, "little")
    sinal = y >> 255
    y &= (1 << 255) - 1
    x = _recuperar_x(y, sinal)
    if x is None:
        return None
    return (x, y, 1, x * y % _P)


_BY = 4 * pow(5, _P - 2, _P) % _P
_BX = _recuperar_x(_BY, 0)
if _BX is None:  # constante da RFC 8032: só falha com erro de digitação no código (não some com python -O)
    raise RuntimeError("ponto base do Ed25519 inválido")
_B: Ponto = (_BX, _BY, 1, _BX * _BY % _P)


def verificar(chave_publica: bytes, mensagem: bytes, assinatura: bytes) -> bool:
    """True só se `assinatura` for a assinatura Ed25519 de `mensagem` pela `chave_publica`."""
    if not isinstance(chave_publica, bytes) or not isinstance(assinatura, bytes) or not isinstance(mensagem, bytes):
        return False
    if len(chave_publica) != 32 or len(assinatura) != 64:
        return False
    a = _descomprimir(chave_publica)
    r = _descomprimir(assinatura[:32])
    if a is None or r is None:
        return False
    # chave de ordem pequena (o neutro e companhia) "assina" qualquer coisa: nunca é uma chave de verdade
    if _iguais(_multiplicar(8, a), _NEUTRO):
        return False
    s = int.from_bytes(assinatura[32:], "little")
    if s >= _L:
        return False
    h = int.from_bytes(hashlib.sha512(assinatura[:32] + chave_publica + mensagem).digest(), "little") % _L
    return _iguais(_multiplicar(s, _B), _somar(r, _multiplicar(h, a)))
