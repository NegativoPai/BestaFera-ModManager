"""Raiz de confiança do atualizador: Ed25519 (RFC 8032) e o formato SSHSIG do ssh-keygen."""

from __future__ import annotations

import base64
import os

import pytest
from dados_assinatura import (
    ASSINATURA,
    ASSINATURA_CHAVE_ESTRANHA,
    ASSINATURA_OUTRO_HASH,
    ASSINATURA_OUTRO_NAMESPACE,
    CHAVE_CONFIADA,
    CHAVE_ESTRANHA,
    SOMAS,
    SOMAS_OUTRO_HASH,
)

from bestafera_modmanager.infra import ed25519
from bestafera_modmanager.nucleo import assinatura

L = 2**252 + 27742317777372353535851937790883648493
CONFIADAS = (CHAVE_CONFIADA,)

# RFC 8032, seção 7.1, testes 1 a 3: (chave pública, mensagem, assinatura)
RFC_8032 = [
    (
        "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "",
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b",
    ),
    (
        "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
        "72",
        "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00",
    ),
    (
        "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025",
        "af82",
        "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a",
    ),
]


# ---- Ed25519 ------------------------------------------------------------------------------
@pytest.mark.parametrize(("chave", "msg", "sig"), RFC_8032)
def test_vetores_da_rfc_8032(chave, msg, sig):
    assert ed25519.verificar(bytes.fromhex(chave), bytes.fromhex(msg), bytes.fromhex(sig))


@pytest.mark.parametrize(("chave", "msg", "sig"), RFC_8032)
@pytest.mark.parametrize("onde", ["chave", "msg", "R", "S"])
def test_qualquer_bit_trocado_recusa(chave, msg, sig, onde):
    k, m, s = bytearray.fromhex(chave), bytearray.fromhex(msg), bytearray.fromhex(sig)
    if onde == "chave":
        k[5] ^= 0x01
    elif onde == "msg":
        m += b"x"
    elif onde == "R":
        s[0] ^= 0x01
    else:
        s[40] ^= 0x01
    assert not ed25519.verificar(bytes(k), bytes(m), bytes(s))


def test_assinatura_maleavel_s_mais_l_recusa():
    chave, msg, sig = (bytes.fromhex(x) for x in RFC_8032[0])
    s = int.from_bytes(sig[32:], "little") + L
    assert s < 2**256
    assert not ed25519.verificar(chave, msg, sig[:32] + s.to_bytes(32, "little"))


def test_chave_de_ordem_pequena_nao_assina_nada():
    neutro = (1).to_bytes(32, "little")  # o ponto (0, 1)
    # com a chave neutra, R neutro e S = 0 passariam em qualquer mensagem sem a checagem extra
    assert not ed25519.verificar(neutro, b"qualquer coisa", neutro + bytes(32))


@pytest.mark.parametrize(
    ("chave", "sig"),
    [
        (b"\xff" * 32, bytes.fromhex(RFC_8032[0][2])),  # y >= p: codificação não canônica
        (bytes.fromhex(RFC_8032[0][0]), b"\xff" * 32 + bytes(32)),  # R inválido
        (bytes.fromhex(RFC_8032[0][0])[:31], bytes.fromhex(RFC_8032[0][2])),  # chave curta
        (bytes.fromhex(RFC_8032[0][0]), bytes.fromhex(RFC_8032[0][2])[:63]),  # assinatura curta
        (bytes.fromhex(RFC_8032[0][0]), bytes.fromhex(RFC_8032[0][2]) + b"\x00"),  # longa
        ("texto", bytes.fromhex(RFC_8032[0][2])),  # tipo errado
    ],
)
def test_entrada_malformada_devolve_false_sem_excecao(chave, sig):
    assert ed25519.verificar(chave, b"", sig) is False


def test_confere_igual_a_biblioteca_cryptography():
    """Prova cruzada com a implementação do OpenSSL (só onde a cryptography estiver instalada)."""
    ed = pytest.importorskip("cryptography.hazmat.primitives.asymmetric.ed25519")
    serial = pytest.importorskip("cryptography.hazmat.primitives.serialization")
    for _ in range(16):
        privada = ed.Ed25519PrivateKey.generate()
        publica = privada.public_key().public_bytes(serial.Encoding.Raw, serial.PublicFormat.Raw)
        msg = os.urandom(int.from_bytes(os.urandom(1), "little"))
        sig = privada.sign(msg)
        assert ed25519.verificar(publica, msg, sig)
        assert not ed25519.verificar(publica, msg + b"\x00", sig)


# ---- SSHSIG (ssh-keygen -Y sign) ------------------------------------------------------------
def test_assinatura_do_ssh_keygen_confere():
    assert assinatura.conferir(SOMAS, ASSINATURA, CONFIADAS)
    assert assinatura.conferir(SOMAS_OUTRO_HASH, ASSINATURA_OUTRO_HASH, CONFIADAS)


def test_assinatura_com_quebra_de_linha_do_windows_confere():
    assert assinatura.conferir(SOMAS, ASSINATURA.replace(b"\n", b"\r\n"), CONFIADAS)


@pytest.mark.parametrize(
    ("mensagem", "sig", "chaves"),
    [
        (SOMAS + b"\n", ASSINATURA, CONFIADAS),  # um byte a mais no SHA256SUMS
        (SOMAS.replace(b"9.9.9", b"9.9.8"), ASSINATURA, CONFIADAS),  # outro arquivo
        (SOMAS_OUTRO_HASH, ASSINATURA, CONFIADAS),  # assinatura de outro SHA256SUMS
        (SOMAS, ASSINATURA_OUTRO_NAMESPACE, CONFIADAS),  # mesma chave, feita para outra coisa (git)
        (SOMAS, ASSINATURA_CHAVE_ESTRANHA, CONFIADAS),  # chave que o app não conhece
        (SOMAS, ASSINATURA, (CHAVE_ESTRANHA,)),  # chave confiada é outra
        (SOMAS, ASSINATURA, ()),  # nenhuma chave configurada: falha fechado
        (SOMAS, b"", CONFIADAS),
        (SOMAS, b"lixo", CONFIADAS),
        (SOMAS, ASSINATURA + b"x" * assinatura.TETO_ASSINATURA, CONFIADAS),  # grande demais
        (SOMAS, ASSINATURA.replace(b"-----END SSH SIGNATURE-----", b""), CONFIADAS),
        (SOMAS, b"texto antes\n" + ASSINATURA, CONFIADAS),
    ],
)
def test_assinatura_que_nao_vale_recusa(mensagem, sig, chaves):
    assert assinatura.conferir(mensagem, sig, chaves) is False


def _blob(sig: bytes) -> bytes:
    corpo = b"".join(sig.strip().splitlines()[1:-1])
    return base64.b64decode(corpo)


def _armar(blob: bytes) -> bytes:
    texto = base64.b64encode(blob)
    linhas = [texto[i : i + 70] for i in range(0, len(texto), 70)]
    return b"-----BEGIN SSH SIGNATURE-----\n" + b"\n".join(linhas) + b"\n-----END SSH SIGNATURE-----\n"


def _s(dados: bytes) -> bytes:
    return len(dados).to_bytes(4, "big") + dados


def _campos(sig: bytes) -> dict[str, bytes]:
    blob, pos, campos = _blob(sig), 10, {}
    for nome in ("chave", "namespace", "reservado", "hash", "assinatura"):
        tamanho = int.from_bytes(blob[pos : pos + 4], "big")
        campos[nome] = blob[pos + 4 : pos + 4 + tamanho]
        pos += 4 + tamanho
    return campos


def _montar(versao: int = 1, sobra: bytes = b"", **troca: bytes) -> bytes:
    c = {**_campos(ASSINATURA), **troca}
    corpo = b"".join(_s(c[n]) for n in ("chave", "namespace", "reservado", "hash", "assinatura"))
    return _armar(b"SSHSIG" + versao.to_bytes(4, "big") + corpo + sobra)


def test_remontar_sem_mudar_nada_ainda_confere():
    """Garante que os testes abaixo mudam só o campo que dizem mudar."""
    assert assinatura.conferir(SOMAS, _montar(), CONFIADAS)


@pytest.mark.parametrize(
    "sig",
    [
        _montar(versao=2),
        _montar(sobra=b"\x00"),  # bytes sobrando depois dos campos
        _montar(reservado=b"x"),
        _montar(hash=b"sha256"),  # só sha512, o padrão do ssh-keygen
        _montar(namespace=b"bestafera-modmanager-release\x00"),
        _montar(chave=_s(b"ssh-rsa") + _s(bytes(32))),
        _montar(assinatura=_s(b"ssh-ed25519") + _s(bytes(64))),
        _montar(assinatura=_campos(ASSINATURA)["assinatura"] + b"\x00"),
        _armar(b"SSHSIG"),  # truncada
        _armar(b"XXXSIG" + _blob(ASSINATURA)[6:]),
    ],
)
def test_campo_fora_do_formato_recusa(sig):
    assert assinatura.conferir(SOMAS, sig, CONFIADAS) is False


def test_chave_dentro_da_assinatura_nao_e_confiada():
    """Trocar a chave embutida pela confiada não ajuda: a conta é feita com a chave fixa."""
    confiada = _campos(ASSINATURA)["chave"]
    estranha = _montar(chave=confiada, assinatura=_campos(ASSINATURA_CHAVE_ESTRANHA)["assinatura"])
    assert assinatura.conferir(SOMAS, estranha, CONFIADAS) is False


@pytest.mark.parametrize(
    "linha",
    [
        "",
        "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQ",
        "ssh-ed25519",
        "ssh-ed25519 não-é-base64",
        "ssh-ed25519 " + base64.b64encode(_s(b"ssh-ed25519") + _s(bytes(31))).decode(),
        "ssh-ed25519 " + base64.b64encode(_s(b"ssh-ed25519") + _s(bytes(32)) + b"x").decode(),
        "ssh-ed25519 " + base64.b64encode(_s(b"ssh-dss") + _s(bytes(32))).decode(),
    ],
)
def test_chave_publica_malformada(linha):
    with pytest.raises(ValueError):
        assinatura.chave_ed25519(linha)


def test_chave_publica_do_ssh_keygen():
    assert len(assinatura.chave_ed25519(CHAVE_CONFIADA)) == 32
    assert assinatura.chave_ed25519(CHAVE_CONFIADA + "  ") == assinatura.chave_ed25519(CHAVE_CONFIADA.rsplit(" ", 1)[0])


def test_chaves_fixas_no_app_sao_validas():
    """Uma chave digitada errado no código tem de quebrar o teste, não o atualizador do usuário."""
    for linha in assinatura.CHAVES_DE_RELEASE:
        assert len(assinatura.chave_ed25519(linha)) == 32
    assert assinatura.tem_chave() == bool(assinatura.CHAVES_DE_RELEASE)
