"""O que entrou na 0.2.1: atualizar pelo próprio app, desinstalar pelas Configurações e a seta das caixas."""

from __future__ import annotations

import io
import json
import os

import pytest
from dados_assinatura import (
    ASSINATURA,
    ASSINATURA_CHAVE_ESTRANHA,
    ASSINATURA_OUTRO_HASH,
    CHAVE_CONFIADA,
    NOME,
    SETUP,
    SHA,
    SOMAS,
    SOMAS_OUTRO_HASH,
)

from bestafera_modmanager.dominio.erros import ModManagerErro, RedeErro
from bestafera_modmanager.nucleo import app_instalado, assinatura, atualizacoes

TAG = "v9.9.9"
BASE = "https://github.com/NegativoPai/BestaFera-ModManager/releases/download/v9.9.9/"


class Resposta(io.BytesIO):
    def __init__(self, dados: bytes):
        super().__init__(dados)
        self.headers = {"Content-Length": str(len(dados))}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _servidor(rotas: dict[str, bytes]):
    pedidos: list[str] = []

    def abrir(req, timeout):
        pedidos.append(req.full_url)
        for prefixo, corpo in rotas.items():
            if req.full_url.startswith(prefixo):
                return Resposta(corpo)
        raise AssertionError("url inesperada: " + req.full_url)

    abrir.pedidos = pedidos
    return abrir


def _asset(nome: str, tamanho: int, digest: str | None = None) -> dict:
    a = {"name": nome, "size": tamanho, "browser_download_url": "https://evil.example.com/" + nome}
    if digest:
        a["digest"] = "sha256:" + digest
    return a


def _release(assets: list[dict], tag: str = TAG, **extra) -> bytes:
    return json.dumps({"tag_name": tag, "body": "## Novidades\n- coisa nova", "assets": assets, **extra}).encode()


def _completa(**extra) -> bytes:
    return _release(
        [_asset(NOME, len(SETUP), SHA), _asset("SHA256SUMS.txt", 100), _asset("SHA256SUMS.txt.sig", 300)], **extra
    )


@pytest.fixture(autouse=True)
def chave_de_teste(monkeypatch):
    """O app confia só na chave do mantenedor; aqui, na chave de teste que assinou os dados."""
    monkeypatch.setattr(assinatura, "CHAVES_DE_RELEASE", (CHAVE_CONFIADA,))


def _rotas(somas: bytes = SOMAS, sig: bytes = ASSINATURA, setup: bytes = SETUP) -> dict[str, bytes]:
    # a ordem importa: o .sig começa igual ao SHA256SUMS.txt
    return {BASE + "SHA256SUMS.txt.sig": sig, BASE + "SHA256SUMS.txt": somas, BASE: setup}


API = "https://api.github.com/"


# ---- consultar ---------------------------------------------------------------------------
def test_versao_nova_traz_instalador_com_links_montados_aqui():
    nova = atualizacoes.verificar("0.2.1", _servidor({API: _completa()}))
    assert nova and nova.versao == TAG and "coisa nova" in nova.novidades
    inst = nova.instalador
    assert inst and inst.nome == NOME and inst.sha256 == SHA and inst.tamanho == len(SETUP)
    # nunca o link da resposta (evil.example.com): sempre o do repositório oficial
    assert inst.url == BASE + NOME and inst.url_somas == BASE + "SHA256SUMS.txt"
    assert inst.url_assinatura == BASE + "SHA256SUMS.txt.sig"
    assert nova.pagina == "https://github.com/NegativoPai/BestaFera-ModManager/releases/tag/v9.9.9"


@pytest.mark.parametrize(
    "corpo",
    [
        _completa(tag="v0.2.1"),  # mesma versão
        _completa(tag="v0.1.0"),  # mais antiga: nunca volta
        _completa(prerelease=True),
        _completa(draft=True),
        _completa(tag="v9.9.9-beta"),
        _completa(tag="qualquer"),
    ],
)
def test_sem_aviso_para_mesma_versao_antiga_ou_estranha(corpo):
    assert atualizacoes.verificar("0.2.1", _servidor({API: corpo})) is None


@pytest.mark.parametrize(
    "assets",
    [
        [_asset(NOME, len(SETUP), SHA)],  # sem SHA256SUMS.txt
        [_asset(NOME, len(SETUP), SHA), _asset("SHA256SUMS.txt", 100)],  # sem a assinatura
        [_asset(NOME, len(SETUP)), _asset("SHA256SUMS.txt", 100)],  # sem o hash do GitHub
        [_asset("BestaFera-ModManager-9.9.8-Setup.exe", len(SETUP), SHA), _asset("SHA256SUMS.txt", 100)],  # outra
        [_asset(NOME, 10**9, SHA), _asset("SHA256SUMS.txt", 100)],  # grande demais
        [_asset(NOME, len(SETUP), "xyz"), _asset("SHA256SUMS.txt", 100)],  # hash inválido
    ],
)
def test_release_incompleta_avisa_mas_nao_atualiza(assets):
    nova = atualizacoes.verificar("0.2.1", _servidor({API: _release(assets)}))
    assert nova and nova.instalador is None


def test_sem_chave_no_app_nao_atualiza(monkeypatch):
    """Sem a chave do mantenedor no código, o atualizador falha fechado: só a página da release."""
    monkeypatch.setattr(assinatura, "CHAVES_DE_RELEASE", ())
    nova = atualizacoes.verificar("0.2.1", _servidor({API: _completa()}))
    assert nova and nova.instalador is None


def test_le_somas_com_bom_crlf_e_modo_binario():
    texto = "﻿%s  %s\r\n%s *outro.exe\r\nlixo\r\n" % (SHA, NOME, "a" * 64)
    assert atualizacoes.ler_somas(texto.lstrip("﻿")) == {NOME: SHA, "outro.exe": "a" * 64}


# ---- baixar ------------------------------------------------------------------------------
def _nova():
    return atualizacoes.verificar("0.2.1", _servidor({API: _completa()}))


def test_baixa_confere_e_limpa_downloads_antigos(tmp_path):
    pasta = tmp_path / "atualizacao"
    pasta.mkdir()
    (pasta / "BestaFera-ModManager-0.2.0-Setup.exe").write_bytes(b"velho")
    progresso: list[int] = []
    caminho = atualizacoes.baixar(_nova(), pasta, lambda f, t: progresso.append(f), _servidor(_rotas()))
    assert caminho == pasta / NOME and caminho.read_bytes() == SETUP and progresso
    assert sorted(p.name for p in pasta.iterdir()) == [NOME]


@pytest.mark.parametrize(
    ("somas", "sig"),
    [
        (SOMAS_OUTRO_HASH, ASSINATURA),  # SHA256SUMS trocado, assinatura do original
        (SOMAS, ASSINATURA_CHAVE_ESTRANHA),  # assinado, mas por outra chave
        (SOMAS, b"-----BEGIN SSH SIGNATURE-----\nAAAA\n-----END SSH SIGNATURE-----\n"),
        (SOMAS, b""),
    ],
)
def test_assinatura_invalida_cancela_antes_de_baixar_o_instalador(tmp_path, somas, sig):
    """Cenário da conta tomada: quem sobe arquivos na release não tem a chave do mantenedor."""
    abrir = _servidor(_rotas(somas, sig))
    with pytest.raises(RedeErro, match="assinatura") as erro:
        atualizacoes.baixar(_nova(), tmp_path, abrir=abrir)
    assert "Não instale" in str(erro.value) and "página da release" not in str(erro.value)
    assert all(not u.endswith(".exe") for u in abrir.pedidos)
    assert not list(tmp_path.iterdir())


def test_somas_assinado_mas_diferente_do_github_cancela_antes_de_baixar(tmp_path):
    abrir = _servidor(_rotas(SOMAS_OUTRO_HASH, ASSINATURA_OUTRO_HASH))
    with pytest.raises(RedeErro, match="SHA256SUMS"):
        atualizacoes.baixar(_nova(), tmp_path, abrir=abrir)
    assert all(not u.endswith(".exe") for u in abrir.pedidos)


def test_instalador_adulterado_e_apagado(tmp_path):
    adulterado = b"instalador da versao NOVA"  # mesmo tamanho, outro conteúdo
    assert len(adulterado) == len(SETUP)
    with pytest.raises(RedeErro, match="SHA-256"):
        atualizacoes.baixar(_nova(), tmp_path, abrir=_servidor(_rotas(setup=adulterado)))
    assert not list(tmp_path.glob("*.exe*"))


def test_sem_instalador_conferivel_nao_baixa(tmp_path):
    nova = atualizacoes.NovaVersao(TAG, "https://github.com/x")
    with pytest.raises(ModManagerErro, match="consiga conferir") as erro:
        atualizacoes.baixar(nova, tmp_path, abrir=_servidor({}))
    # sem assinatura, nunca mandar baixar o instalador "à mão" da mesma release
    assert "página da release" not in str(erro.value)


def test_abrir_confere_o_hash_de_novo(tmp_path, monkeypatch):
    abertos: list[list[str]] = []
    monkeypatch.setattr(app_instalado, "iniciar", abertos.append)
    setup = tmp_path / NOME
    setup.write_bytes(SETUP)
    atualizacoes.iniciar(setup, SHA)
    assert abertos == [[str(setup), "/SILENT", "/NOCANCEL", "/NORESTART", "/CLOSEAPPLICATIONS", "/ATUALIZACAO=1"]]
    setup.write_bytes(b"trocado depois do download")
    with pytest.raises(RedeErro, match="mudou"):
        atualizacoes.iniciar(setup, SHA)
    assert len(abertos) == 1


# ---- o próprio app instalado ---------------------------------------------------------------
def test_desinstalador_so_com_exe_e_dat(tmp_path):
    assert app_instalado.desinstalador(tmp_path) is None
    (tmp_path / "unins000.exe").write_bytes(b"x")
    assert app_instalado.desinstalador(tmp_path) is None  # sem o .dat não é o do Inno Setup
    (tmp_path / "unins000.dat").write_bytes(b"x")
    (tmp_path / "unins000.exe.bak").write_bytes(b"x")
    assert app_instalado.desinstalador(tmp_path) == tmp_path / "unins000.exe"
    assert app_instalado.instalado(tmp_path)


def test_rodando_pelo_codigo_nao_se_atualiza_nem_desinstala(mm):
    assert not mm.instalado_pelo_instalador()
    with pytest.raises(ModManagerErro, match="não foi instalada"):
        mm.baixar_atualizacao(_nova())
    with pytest.raises(ModManagerErro, match="não foi instalada"):
        mm.abrir_desinstalador()


def test_se_nao_abrir_o_app_volta_a_se_marcar_como_aberto(mm, monkeypatch):
    from bestafera_modmanager.infra import instancia

    passos: list[str] = []
    monkeypatch.setattr(instancia, "soltar", lambda: passos.append("soltou"))
    monkeypatch.setattr(instancia, "segurar", lambda: passos.append("segurou"))
    with pytest.raises(ModManagerErro):
        mm.abrir_desinstalador()
    assert passos == ["soltou", "segurou"]


def test_limpa_instalador_baixado_ao_abrir(mm, arm):
    arm.pasta_atualizacao.mkdir(parents=True)
    (arm.pasta_atualizacao / NOME).write_bytes(SETUP)
    mm.limpar_atualizacao_baixada()
    assert not list(arm.pasta_atualizacao.iterdir())


# ---- interface ------------------------------------------------------------------------------
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def app():
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_dialogo_mostra_novidades_e_so_atualiza_copia_instalada(app, mm, monkeypatch):
    from PySide6.QtCore import QUrl
    from PySide6.QtWidgets import QTextBrowser

    from bestafera_modmanager.ui.atualizacao import DialogoAtualizacao
    from bestafera_modmanager.ui.executor import Executor

    nova = _nova()
    dialogo = DialogoAtualizacao(mm, Executor(), nova)
    assert not dialogo.atualizar.isEnabled()  # rodando pelo código-fonte
    monkeypatch.setattr(app_instalado, "instalado", lambda base=None: True)
    dialogo = DialogoAtualizacao(mm, Executor(), nova)
    assert dialogo.atualizar.isEnabled()
    assert "coisa nova" in dialogo.findChild(QTextBrowser).toPlainText()
    # notas sem HTML e sem carregar arquivo do PC
    perigosa = atualizacoes.NovaVersao(TAG, nova.pagina, "<b>negrito</b> ![x](file:///C:/Windows/win.ini)", None)
    dialogo = DialogoAtualizacao(mm, Executor(), perigosa)
    texto = dialogo.findChild(QTextBrowser)
    assert "<b>" in texto.toPlainText() and texto.loadResource(2, QUrl("x")) is None
    sem_setup = atualizacoes.NovaVersao(TAG, nova.pagina, "x", None)
    assert not DialogoAtualizacao(mm, Executor(), sem_setup).atualizar.isEnabled()


def test_botao_de_desinstalar_so_na_copia_instalada(app, mm, monkeypatch):
    from bestafera_modmanager.ui.executor import Executor
    from bestafera_modmanager.ui.paginas.configuracoes import PaginaConfiguracoes

    assert not PaginaConfiguracoes(mm, Executor()).desinstalar.isEnabled()
    monkeypatch.setattr(app_instalado, "instalado", lambda base=None: True)
    pagina = PaginaConfiguracoes(mm, Executor())
    pedidos: list[bool] = []
    pagina.desinstalar_app.connect(lambda: pedidos.append(True))
    pagina.desinstalar.click()
    assert pedidos == [True]


def test_caixas_de_escolha_tem_seta(app):
    from bestafera_modmanager.ui import tema
    from bestafera_modmanager.ui.recursos import caminho

    qss = tema.qss()
    for nome in ("seta_baixo.svg", "seta_cima.svg"):
        assert caminho(nome).is_file() and caminho(nome).as_posix() in qss
