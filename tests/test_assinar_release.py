"""ferramentas/assinar_release.py: só assina o que confere e só envia o que o app aceitaria."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from dados_assinatura import (
    ASSINATURA,
    ASSINATURA_CHAVE_ESTRANHA,
    CHAVE_CONFIADA,
    CHAVE_ESTRANHA,
    NOME,
    SETUP,
    SOMAS,
)

from bestafera_modmanager.nucleo import assinatura

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("assinar_release", RAIZ / "ferramentas" / "assinar_release.py")
ferramenta = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ferramenta)

TAG = "v9.9.9"


@pytest.fixture(autouse=True)
def chave_de_teste(monkeypatch):
    monkeypatch.setattr(assinatura, "CHAVES_DE_RELEASE", (CHAVE_CONFIADA,))


def _chave(tmp_path: Path, publica: str = CHAVE_CONFIADA) -> Path:
    privada = tmp_path / "chave" / "release_ed25519"
    privada.parent.mkdir()
    privada.write_text("nunca lida pelo script")  # conteúdo falso: o script só copia
    privada.with_name("release_ed25519.pub").write_text(publica + "\n")
    return privada


def _falso(pasta: Path, somas: bytes = SOMAS, sig: bytes = ASSINATURA, setup: bytes = SETUP, extra=None):
    comandos: list[list[str]] = []

    def rodar(argumentos):
        comandos.append(list(argumentos))
        if argumentos[:3] == ["gh", "release", "download"]:
            (pasta / NOME).write_bytes(setup)
            (pasta / "SHA256SUMS.txt").write_bytes(somas)
            for nome, dados in (extra or {}).items():
                (pasta / nome).write_bytes(dados)
        elif argumentos[0] == "ssh-keygen":
            chave = Path(argumentos[argumentos.index("-f") + 1])
            # assina com uma cópia dentro da pasta temporária, nunca direto do pendrive
            assert chave.parent == pasta / "chave" and chave.read_text() == "nunca lida pelo script"
            assert chave.with_name(chave.name + ".pub").is_file()
            (pasta / "SHA256SUMS.txt.sig").write_bytes(sig)

    rodar.comandos = comandos
    return rodar


def _enviou(rodar) -> bool:
    return any(c[:3] == ["gh", "release", "upload"] for c in rodar.comandos)


def test_caminho_feliz_confere_atestado_assina_confere_e_envia(tmp_path):
    pasta = tmp_path / "rel"
    pasta.mkdir()
    rodar = _falso(pasta)
    sig = ferramenta.assinar(TAG, _chave(tmp_path), pasta, rodar)
    assert sig == pasta / "SHA256SUMS.txt.sig"
    etapas = [" ".join(c[:3]) for c in rodar.comandos]
    assert etapas == ["gh release download", "gh attestation verify", "ssh-keygen -Y sign", "gh release upload"]
    atestado = rodar.comandos[1]
    assert "NegativoPai/BestaFera-ModManager/.github/workflows/release.yml" in atestado
    assert "refs/tags/v9.9.9" in atestado and "--deny-self-hosted-runners" in atestado
    assert "bestafera-modmanager-release" in rodar.comandos[2]
    assert not (pasta / "chave").exists()  # a cópia da chave some logo depois de assinar


def test_copia_da_chave_some_mesmo_se_o_ssh_keygen_falhar(tmp_path):
    pasta = tmp_path / "rel"
    pasta.mkdir()
    rodar_ok = _falso(pasta)

    def rodar(argumentos):
        rodar_ok(argumentos)
        if argumentos[0] == "ssh-keygen":
            raise OSError("senha errada")

    with pytest.raises(OSError):
        ferramenta.assinar(TAG, _chave(tmp_path), pasta, rodar)
    assert not (pasta / "chave").exists()


def test_chave_que_o_app_nao_conhece_para_antes_de_tudo(tmp_path):
    rodar = _falso(tmp_path)
    with pytest.raises(ferramenta.Recusado, match="CHAVES_DE_RELEASE"):
        ferramenta.assinar(TAG, _chave(tmp_path, CHAVE_ESTRANHA), tmp_path, rodar)
    assert rodar.comandos == []


@pytest.mark.parametrize("tag", ["9.9.9", "v9.9", "v9.9.9; rm -rf /", "--repo=x"])
def test_tag_estranha_recusa(tmp_path, tag):
    rodar = _falso(tmp_path)
    with pytest.raises(ferramenta.Recusado, match="Tag"):
        ferramenta.assinar(tag, _chave(tmp_path), tmp_path, rodar)
    assert rodar.comandos == []


@pytest.mark.parametrize(
    ("kw", "erro"),
    [
        ({"setup": b"instalador trocado na release"}, "SHA-256"),
        ({"somas": SOMAS.replace(b"9.9.9", b"9.9.8")}, "não lista"),
        ({"somas": SOMAS + b"%s  ../fora.exe\n" % (b"a" * 64)}, "não veio"),
        ({"somas": SOMAS + b"%s  outro.exe\n" % (b"a" * 64)}, "não veio"),
    ],
)
def test_arquivo_que_nao_confere_nao_e_assinado(tmp_path, kw, erro):
    pasta = tmp_path / "rel"
    pasta.mkdir()
    rodar = _falso(pasta, **kw)
    with pytest.raises(ferramenta.Recusado, match=erro):
        ferramenta.assinar(TAG, _chave(tmp_path), pasta, rodar)
    assert not any(c[0] == "ssh-keygen" for c in rodar.comandos) and not _enviou(rodar)


def test_assinatura_que_o_app_recusaria_nao_e_enviada(tmp_path):
    pasta = tmp_path / "rel"
    pasta.mkdir()
    rodar = _falso(pasta, sig=ASSINATURA_CHAVE_ESTRANHA)
    with pytest.raises(ferramenta.Recusado, match="não confere"):
        ferramenta.assinar(TAG, _chave(tmp_path), pasta, rodar)
    assert not _enviou(rodar)
