"""REFramework: só repositório oficial, só endereços permitidos, hash publicado conferido."""

from __future__ import annotations

import hashlib
import io
import json

import pytest
from conftest import criar_zip

from bestafera_modmanager.dominio.erros import ModManagerErro, RedeErro
from bestafera_modmanager.infra import rede
from bestafera_modmanager.nucleo import reframework


class Resposta(io.BytesIO):
    def __init__(self, dados: bytes, tamanho: int | None = None):
        super().__init__(dados)
        self.headers = {"Content-Length": str(len(dados) if tamanho is None else tamanho)}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _servidor(rotas: dict[str, bytes]):
    pedidos = []

    def abrir(req, timeout):
        pedidos.append(req.full_url)
        for prefixo, corpo in rotas.items():
            if req.full_url.startswith(prefixo):
                return Resposta(corpo)
        raise AssertionError("url inesperada: " + req.full_url)

    abrir.pedidos = pedidos
    return abrir


ZIP_OK = b"conteudo do zip"


def _release(assets, tag="nightly-01433"):
    return json.dumps(
        {"tag_name": tag, "html_url": "https://github.com/praydog/x", "published_at": "2026-10-21", "assets": assets}
    ).encode()


def _asset(nome, dados=ZIP_OK, digest=True):
    a = {
        "name": nome,
        "size": len(dados),
        "browser_download_url": "https://github.com/praydog/REFramework-nightly/releases/download/n/" + nome,
    }
    if digest:
        a["digest"] = "sha256:" + hashlib.sha256(dados).hexdigest()
    return a


def test_aceita_zip_universal_e_do_jogo_com_universal_primeiro(jogo):
    abrir = _servidor(
        {
            "https://api.github.com/repos/praydog/REFramework-nightly/": _release(
                [_asset("csharp-api.zip"), _asset("VR.zip"), _asset("REFramework.zip")]
            ),
            "https://api.github.com/repos/praydog/REFramework/": _release(
                [_asset("RE2.zip"), _asset("RE2_TDB66.zip"), _asset("RE3.zip")], tag="v1.5"
            ),
        }
    )
    downloads = reframework.listar_downloads(jogo, abrir)
    assert [d.nome for d in downloads] == ["REFramework.zip", "RE2.zip", "RE2_TDB66.zip"]
    assert downloads[0].universal and downloads[0].nightly and downloads[0].sha256


def test_download_confere_hash_publicado(jogo, tmp_path):
    d = reframework.Download(
        "REFramework.zip",
        _asset("REFramework.zip")["browser_download_url"],
        len(ZIP_OK),
        "praydog/REFramework-nightly",
        "n",
        hashlib.sha256(ZIP_OK).hexdigest(),
    )
    abrir = _servidor({"https://github.com/": ZIP_OK})
    assert reframework.baixar(d, tmp_path / "rf.zip", abrir=abrir) == d.sha256

    adulterado = _servidor({"https://github.com/": b"conteudo do zap"})  # mesmo tamanho, outro conteudo
    with pytest.raises(RedeErro, match="SHA-256"):
        reframework.baixar(d, tmp_path / "rf2.zip", abrir=adulterado)
    assert not (tmp_path / "rf2.zip").exists() and not (tmp_path / "rf2.zip.parcial").exists()


def test_download_maior_que_o_publicado_e_cortado(jogo, tmp_path):
    d = reframework.Download(
        "REFramework.zip",
        _asset("REFramework.zip")["browser_download_url"],
        5,
        "praydog/REFramework-nightly",
        "n",
        None,
    )
    with pytest.raises(RedeErro):
        reframework.baixar(d, tmp_path / "rf.zip", abrir=_servidor({"https://github.com/": b"x" * 50}))
    assert not list(tmp_path.glob("rf.zip*"))


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/praydog/a.zip",  # sem HTTPS
        "https://evil.example.com/REFramework.zip",  # fora da lista
        "https://github.com.evil.example/a.zip",
        "file:///C:/Windows/system32/x.dll",
    ],
)
def test_endereco_fora_da_lista_e_bloqueado(url):
    with pytest.raises(RedeErro, match="bloqueado"):
        rede.conferir_url(url)


def test_redirecionamento_para_fora_da_lista_e_bloqueado():
    handler = rede._RedirecionamentoSeguro()
    with pytest.raises(RedeErro):
        handler.redirect_request(None, None, 302, "", {}, "https://evil.example.com/x.zip")


def test_download_de_outro_jogo_ou_repo_recusado(mm, jogo):
    url = "https://github.com/praydog/REFramework/releases/download/v1/RE3.zip"
    with pytest.raises(ModManagerErro, match="não é um REFramework oficial"):
        mm.baixar_e_instalar_reframework(
            jogo, reframework.Download("RE3.zip", url, 1, "praydog/REFramework", "v1", None)
        )
    with pytest.raises(ModManagerErro, match="não é um REFramework oficial"):
        mm.baixar_e_instalar_reframework(
            jogo, reframework.Download("REFramework.zip", url, 1, "alguem/REFramework", "v1", None)
        )


def test_zip_oficial_reconhecido_pelo_hash(tmp_path):
    zip_rf = criar_zip(tmp_path / "REFramework.zip", {"dinput8.dll": b"dll"})
    dados = zip_rf.read_bytes()
    lista = json.dumps([json.loads(_release([_asset("REFramework.zip", dados)]))]).encode()
    abrir = _servidor(
        {
            "https://api.github.com/repos/praydog/REFramework-nightly/": lista,
            "https://api.github.com/repos/praydog/REFramework/": b"[]",
        }
    )
    assert reframework.conferir_zip_oficial(zip_rf, abrir).nome == "REFramework.zip"
    outro = criar_zip(tmp_path / "falso.zip", {"dinput8.dll": b"malicioso"})
    assert reframework.conferir_zip_oficial(outro, abrir) is None


def test_instala_universal_troca_de_versao_e_desinstala(mm, jogo, pasta_jogo, tmp_path):
    zip_rf = criar_zip(tmp_path / "REFramework.zip", {"dinput8.dll": b"dll", "reframework_revision.txt": "r1"})
    registro = mm.instalar_reframework_zip(jogo, zip_rf).registro
    assert registro.chave == "reframework/reframework"
    assert mm.reframework_revisao(jogo) == "r1"
    (tmp_path / "v2").mkdir()
    mm.instalar_reframework_zip(jogo, criar_zip(tmp_path / "v2" / "REFramework.zip", {"dinput8.dll": b"dll2"}))
    assert (pasta_jogo / "dinput8.dll").read_bytes() == b"dll2"
    mm.desinstalar(jogo, registro.chave)
    assert not mm.reframework_presente(jogo)


def test_zip_com_arquivos_estranhos_recusado(mm, jogo, tmp_path):
    with pytest.raises(ModManagerErro, match="não são do REFramework"):
        mm.instalar_reframework_zip(
            jogo, criar_zip(tmp_path / "REFramework.zip", {"dinput8.dll": b"dll", "natives/STM/x.tex": b"t"})
        )
