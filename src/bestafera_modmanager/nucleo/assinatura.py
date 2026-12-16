"""Assinatura da release: a raiz de confiança do atualizador que NÃO depende do GitHub.

O SHA-256 que o GitHub mostra e o SHA256SUMS.txt saem do mesmo lugar: quem conseguir subir
arquivos na release (conta ou token do mantenedor vazado) troca os dois juntos. Por isso o
SHA256SUMS.txt de cada release é assinado pelo mantenedor, no PC dele, com uma chave Ed25519
que nunca vai para o GitHub (`ssh-keygen -Y sign`, que já vem no Windows). O app traz a chave
pública fixa no código (CHAVES_DE_RELEASE) e só abre um instalador listado num SHA256SUMS.txt
com assinatura válida dessa chave.

Formato: SSHSIG do OpenSSH (PROTOCOL.sshsig), só com o que o mantenedor usa e nada além:
- versão 1, chave ssh-ed25519 igual a uma de CHAVES_DE_RELEASE (a chave dentro da assinatura
  não é confiada: é comparada byte a byte com a fixa);
- namespace exatamente NAMESPACE (uma assinatura feita para outra coisa, como um commit do git,
  não vale aqui);
- hash sha512, campo reservado vazio, nada sobrando depois dos campos.
Qualquer desvio é recusado (False), nunca "aceito com aviso".

Trocar de chave: publique uma versão assinada com a chave antiga que já traga as duas em
CHAVES_DE_RELEASE; na versão seguinte, tire a antiga. Docs em docs/ASSINATURA.md.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import re

from ..infra import ed25519

NAMESPACE = "bestafera-modmanager-release"

# Chave pública do mantenedor, linha do .pub gerado pelo ssh-keygen (o comentário no fim é ignorado).
# Vazia, o atualizador fica desligado (falha fechado) e manda o usuário para a página da release.
CHAVES_DE_RELEASE: tuple[str, ...] = (
    "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIA3jX8Dkyv+rnqyEgiJT5NxP8tx1Ez8Bz0+7MVXIFjo7 BestaFera-ModManager release",
)

TETO_ASSINATURA = 4 * 1024
_MAGICA = b"SSHSIG"
_TIPO = b"ssh-ed25519"
_HASH = b"sha512"
_ARMADURA = re.compile(
    rb"\A\s*-----BEGIN SSH SIGNATURE-----\r?\n([A-Za-z0-9+/=\r\n]+?)-----END SSH SIGNATURE-----\s*\Z"
)


class _Leitor:
    """Lê os campos do formato do SSH (uint32 big-endian + bytes) sem passar do fim."""

    def __init__(self, dados: bytes):
        self.dados = dados
        self.pos = 0

    def bytes_fixos(self, n: int) -> bytes:
        if n < 0 or self.pos + n > len(self.dados):
            raise ValueError("curto")
        pedaco = self.dados[self.pos : self.pos + n]
        self.pos += n
        return pedaco

    def uint32(self) -> int:
        return int.from_bytes(self.bytes_fixos(4), "big")

    def string(self) -> bytes:
        return self.bytes_fixos(self.uint32())

    def acabou(self) -> bool:
        return self.pos == len(self.dados)


def _string(dados: bytes) -> bytes:
    return len(dados).to_bytes(4, "big") + dados


def chave_ed25519(linha: str) -> bytes:
    """'ssh-ed25519 AAAA... comentário' -> os 32 bytes da chave. ValueError se não for isso."""
    partes = linha.strip().split()
    if len(partes) < 2 or partes[0] != _TIPO.decode():
        raise ValueError("não é uma chave ssh-ed25519")
    try:
        blob = base64.b64decode(partes[1], validate=True)
    except binascii.Error as e:
        raise ValueError("base64 inválido") from e
    leitor = _Leitor(blob)
    try:
        tipo, chave = leitor.string(), leitor.string()
    except ValueError as e:
        raise ValueError("chave truncada") from e
    if tipo != _TIPO or len(chave) != 32 or not leitor.acabou():
        raise ValueError("chave ssh-ed25519 malformada")
    return chave


def _chaves_confiadas(chaves: tuple[str, ...] | None) -> list[bytes]:
    return [chave_ed25519(linha) for linha in (CHAVES_DE_RELEASE if chaves is None else chaves)]


def tem_chave() -> bool:
    return bool(CHAVES_DE_RELEASE)


def conferir(mensagem: bytes, assinatura_armada: bytes, chaves: tuple[str, ...] | None = None) -> bool:
    """True só se `assinatura_armada` (o .sig do ssh-keygen) assinar `mensagem` com uma chave confiada."""
    confiadas = _chaves_confiadas(chaves)
    if not confiadas or len(assinatura_armada) > TETO_ASSINATURA:
        return False
    armadura = _ARMADURA.match(assinatura_armada)
    if not armadura:
        return False
    try:
        blob = base64.b64decode(re.sub(rb"[\r\n]", b"", armadura.group(1)), validate=True)
        leitor = _Leitor(blob)
        if leitor.bytes_fixos(6) != _MAGICA or leitor.uint32() != 1:
            return False
        chave_blob = leitor.string()
        namespace, reservado, algoritmo = leitor.string(), leitor.string(), leitor.string()
        assinatura_blob = leitor.string()
        if not leitor.acabou():
            return False
        chave_l = _Leitor(chave_blob)
        tipo_chave, chave = chave_l.string(), chave_l.string()
        assinatura_l = _Leitor(assinatura_blob)
        tipo_assinatura, assinatura = assinatura_l.string(), assinatura_l.string()
        if not (chave_l.acabou() and assinatura_l.acabou()):
            return False
    except (ValueError, binascii.Error):
        return False
    if (
        tipo_chave != _TIPO
        or tipo_assinatura != _TIPO
        or namespace != NAMESPACE.encode()
        or reservado != b""
        or algoritmo != _HASH
        or chave not in confiadas
    ):
        return False
    resumo = hashlib.sha512(mensagem).digest()
    assinado = _MAGICA + _string(namespace) + _string(reservado) + _string(algoritmo) + _string(resumo)
    return ed25519.verificar(chave, assinado, assinatura)
