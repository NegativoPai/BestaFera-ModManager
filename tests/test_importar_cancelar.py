"""Cancelar a importação, recusar cedo o que não é mod deste jogo e dizer o que o pacote tem."""

from __future__ import annotations

import os
import threading

import pytest
from conftest import criar_zip

from bestafera_modmanager.dominio import catalogo, seguranca
from bestafera_modmanager.dominio.erros import PacoteInvalidoErro
from bestafera_modmanager.nucleo import leitor_pacote, reconhecer
from bestafera_modmanager.nucleo.andamento import Andamento


def _restos(arm, jogo) -> list[str]:
    pasta = arm.pasta_biblioteca(jogo)
    return sorted(p.name for p in pasta.iterdir()) if pasta.exists() else []


def _zip_grande(caminho, n=8, tamanho=400_000):
    return criar_zip(caminho, {f"natives/STM/t{i}.tex": os.urandom(tamanho) for i in range(n)})


def _cancelar_no_meio(evento: threading.Event, nome_alvo: str):
    """Callback de progresso que liga o cancelamento quando o item alvo já andou um pouco."""

    def progresso(feito: int, _total: int, texto: str) -> None:
        if texto.startswith(nome_alvo) and feito % 1000 > 100:
            evento.set()

    return progresso


# ---- cancelar ----------------------------------------------------------------------------
def test_cancelar_no_meio_do_zip_nao_deixa_nada_dele(mm, arm, jogo, tmp_path):
    primeiro = criar_zip(tmp_path / "Primeiro.zip", {"natives/STM/a.tex": b"a"})
    grande = _zip_grande(tmp_path / "Grande.zip")
    depois = criar_zip(tmp_path / "Depois.zip", {"natives/STM/b.tex": b"b"})
    evento = threading.Event()

    lote = mm.importar_varios(jogo, [primeiro, grande, depois], _cancelar_no_meio(evento, "Grande.zip"), evento)

    assert lote.cancelado and lote.cancelado_em == "Grande.zip" and lote.nao_tentados == 1
    assert [r.pacote.nome for r in lote.importados] == ["Primeiro"]  # o que já entrou fica
    assert _restos(arm, jogo) == ["primeiro"]  # nem a pasta temporária da extração sobrou
    texto = lote.resumo()
    assert "Importação cancelada." in texto and "Grande.zip estava entrando" in texto and "1 mod nem começou." in texto


def test_cancelar_no_meio_da_pasta(mm, arm, jogo, tmp_path):
    pasta = tmp_path / "Mod Grande"
    for i in range(6):
        (pasta / "natives" / "STM").mkdir(parents=True, exist_ok=True)
        (pasta / "natives" / "STM" / f"t{i}.tex").write_bytes(os.urandom(400_000))
    evento = threading.Event()

    lote = mm.importar_varios(jogo, [pasta], _cancelar_no_meio(evento, "Mod Grande"), evento)

    assert lote.cancelado_em == "Mod Grande" and not lote.importados
    assert _restos(arm, jogo) == []


def test_cancelado_antes_de_comecar(mm, arm, jogo, tmp_path):
    evento = threading.Event()
    evento.set()
    lote = mm.importar_varios(jogo, [_zip_grande(tmp_path / "a.zip", n=1)], cancelar=evento)
    assert lote.nao_tentados == 1 and not lote.cancelado_em and _restos(arm, jogo) == []


def test_versao_antiga_fica_se_cancelar_a_nova(mm, arm, jogo, tmp_path):
    v1 = criar_zip(tmp_path / "Mod-12-1-0-1700000000.zip", {"natives/STM/a.tex": b"v1"})
    mm.importar(jogo, v1)
    v2 = criar_zip(
        tmp_path / "Mod-12-1-1-1800000000.zip", {f"natives/STM/{i}.tex": os.urandom(400_000) for i in range(6)}
    )
    evento = threading.Event()

    lote = mm.importar_varios(jogo, [v2], _cancelar_no_meio(evento, "Mod-12"), evento)

    assert lote.cancelado_em
    (pacote,) = [s.pacote for s in mm.situacao(jogo)]
    assert (mm.pasta_do_pacote(jogo, pacote.id) / "natives/STM/a.tex").read_bytes() == b"v1"


def test_andamento_avisa_no_maximo_mil_vezes():
    avisos: list[tuple[int, int]] = []
    a = Andamento(avisar=lambda f, t: avisos.append((f, t)))
    a.comecar(10_000_000)
    for _ in range(10_000):
        a.avancar(1000)
    assert len(avisos) <= 1001 and avisos[-1] == (10_000_000, 10_000_000)


# ---- mod de outro jogo -------------------------------------------------------------------
@pytest.mark.parametrize(
    "arquivos",
    [
        {"archive/pc/mod/carro.archive": b"a"},
        {"Carro/archive/pc/mod/carro.archive": b"a", "LEIA.txt": "oi"},
        {"bin/x64/plugins/cyber_engine_tweaks/mods/m/init.lua": "--"},
        {"r6/scripts/m/m.reds": "//"},
        {"carro.archive": b"a"},
    ],
)
def test_mod_de_cyberpunk_no_re_e_recusado_antes_de_extrair(mm, arm, jogo, tmp_path, monkeypatch, arquivos):
    def nao_pode(*_a, **_k):
        raise AssertionError("não deveria extrair nada")

    monkeypatch.setattr(leitor_pacote, "_copiar_com_teto", nao_pode)
    lote = mm.importar_varios(jogo, [criar_zip(tmp_path / "cp.zip", arquivos)])

    (falha,) = lote.falhas
    assert "parece ser de Cyberpunk 2077, não de Resident Evil 2" in falha.motivo
    assert _restos(arm, jogo) == []


def test_reconhece_unreal_e_nao_acusa_mod_do_proprio_jogo():
    re2 = catalogo.por_id("re2")
    assert reconhecer.de_outro_jogo(["Mod/Content/Paks/~mods/x_P.pak"], re2) == "um jogo da Unreal Engine"
    assert reconhecer.de_outro_jogo(["x_P.utoc", "x_P.ucas"], re2) == "um jogo da Unreal Engine"
    # mod do próprio jogo, mesmo com um arquivo com cara de outro: as regras normais decidem
    assert reconhecer.de_outro_jogo(["natives/STM/a.tex", "extra/carro.archive"], re2) is None
    assert reconhecer.de_outro_jogo(["Mod/modinfo.ini", "Mod/r6/scripts/a.reds"], re2) is None
    assert reconhecer.de_outro_jogo(["leia.txt"], re2) is None
    assert reconhecer.de_outro_jogo([], re2) is None


def test_o_que_seria_aceito_continua_aceito(mm, jogo, tmp_path):
    """O reconhecimento só troca a mensagem de uma recusa: nada que entrava deixa de entrar."""
    bons = [
        criar_zip(tmp_path / "a.zip", {"natives/STM/a.tex": b"a"}),
        criar_zip(tmp_path / "b.zip", {"Mod/modinfo.ini": "name=B\n", "Mod/natives/STM/b.tex": b"b"}),
        criar_zip(tmp_path / "c.zip", {"x/y/reframework/autorun/c.lua": "--"}),
    ]
    lote = mm.importar_varios(jogo, bons)
    assert not lote.falhas and len(lote.importados) == 3


# ---- pacote que não é mod ----------------------------------------------------------------
def test_leia_me_ao_lado_da_pasta_do_mod_nao_atrapalha(mm, jogo, tmp_path):
    z = criar_zip(
        tmp_path / "Roupa.zip",
        {"LEIA.txt": "instale", "capa.png": b"png", "Roupa/natives/STM/a.tex": b"a"},
    )
    lote = mm.importar_varios(jogo, [z])
    assert not lote.falhas
    (addon,) = lote.importados[0].pacote.addons
    assert addon.arquivos == ("natives/STM/a.tex",)


def test_erro_de_nao_reconhecido_mostra_o_que_tem(mm, jogo, tmp_path):
    z = criar_zip(tmp_path / "estranho.zip", {"Opcao A/x.tex": b"a", "Opcao B/y.tex": b"b"})
    (falha,) = mm.importar_varios(jogo, [z]).falhas
    assert "O que tem nele: Opcao A/, Opcao B/" in falha.motivo


def _zips_de_mods(pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    criar_zip(pasta / "Roupa.zip", {"natives/STM/roupa.tex": b"r"})
    criar_zip(pasta / "Script.zip", {"reframework/autorun/s.lua": "--"})
    criar_zip(pasta / "Ruim.zip", {"natives/STM/x.tex": b"x", "instalar.bat": "@echo off"})


def test_pasta_de_zips_vira_lote(mm, arm, jogo, tmp_path):
    pasta = tmp_path / "Downloads"
    _zips_de_mods(pasta)
    (pasta / "desktop.ini").write_text("[x]")
    (pasta / "LEIA.txt").write_text("mods do RE9")

    lote = mm.importar_varios(jogo, [pasta])

    assert sorted(r.pacote.nome for r in lote.importados) == ["Roupa", "Script"]
    assert [f.arquivo for f in lote.falhas] == ["Ruim.zip"]  # o recusado não derruba os outros
    assert _restos(arm, jogo) == ["roupa", "script"]


def test_zip_de_zips_vira_lote_e_a_pasta_temporaria_some(mm, arm, jogo, tmp_path):
    _zips_de_mods(tmp_path / "dentro")
    externo = criar_zip(
        tmp_path / "Mods RE9.zip",
        {f"Mods/{p.name}": p.read_bytes() for p in (tmp_path / "dentro").iterdir()} | {"Mods/LEIA.txt": "oi"},
    )
    chamadas: list[str] = []

    lote = mm.importar_varios(jogo, [externo], lambda _f, _t, texto: chamadas.append(texto))

    assert sorted(r.pacote.nome for r in lote.importados) == ["Roupa", "Script"]
    assert [f.arquivo for f in lote.falhas] == ["Ruim.zip"]
    assert _restos(arm, jogo) == ["roupa", "script"]  # sem .lote_ sobrando
    assert "Mods RE9.zip" in chamadas[0] and any(c.startswith("Roupa.zip (") for c in chamadas)


def test_um_nivel_so(mm, arm, jogo, tmp_path):
    _zips_de_mods(tmp_path / "a")
    meio = criar_zip(tmp_path / "meio.zip", {p.name: p.read_bytes() for p in (tmp_path / "a").iterdir()})
    externo = criar_zip(tmp_path / "externo.zip", {"meio.zip": meio.read_bytes()})

    lote = mm.importar_varios(jogo, [externo])

    assert not lote.importados and [f.arquivo for f in lote.falhas] == ["meio.zip"]
    assert _restos(arm, jogo) == []


def test_cancelar_enquanto_abre_o_zip_de_zips(mm, arm, jogo, tmp_path):
    dentro = tmp_path / "dentro"
    dentro.mkdir()
    for i in range(6):
        criar_zip(dentro / f"m{i}.zip", {f"natives/STM/{i}.tex": os.urandom(400_000)})
    externo = criar_zip(tmp_path / "Pacotao.zip", {p.name: p.read_bytes() for p in dentro.iterdir()})
    evento = threading.Event()

    lote = mm.importar_varios(jogo, [externo], _cancelar_no_meio(evento, "Pacotao.zip"), evento)

    assert lote.cancelado_em == "Pacotao.zip" and not lote.importados
    assert _restos(arm, jogo) == []


def test_zip_de_zips_respeita_limites(mm, arm, jogo, tmp_path, monkeypatch):
    _zips_de_mods(tmp_path / "a")
    externo = criar_zip(tmp_path / "externo.zip", {p.name: p.read_bytes() for p in (tmp_path / "a").iterdir()})
    monkeypatch.setattr(seguranca, "MAX_ARQUIVOS", 2)
    (falha,) = mm.importar_varios(jogo, [externo]).falhas
    assert "arquivos demais" in falha.motivo and _restos(arm, jogo) == []


def test_pasta_de_zips_direto_no_leitor_continua_recusada(tmp_path):
    pasta = tmp_path / "Downloads"
    _zips_de_mods(pasta)
    with pytest.raises(PacoteInvalidoErro, match=r"3 arquivos \.zip dentro"):
        leitor_pacote.importar(pasta, tmp_path / "bib")


def test_pasta_grande_demais_e_recusada_antes_de_copiar(mm, arm, jogo, tmp_path, monkeypatch):
    pasta = tmp_path / "Enorme"
    (pasta / "natives").mkdir(parents=True)
    (pasta / "natives" / "a.tex").write_bytes(b"x" * 2048)
    monkeypatch.setattr(seguranca, "MAX_TOTAL_BYTES", 1024)
    (falha,) = mm.importar_varios(jogo, [pasta]).falhas
    assert "passa de" in falha.motivo and _restos(arm, jogo) == []


def test_programa_do_windows_recusado_antes_de_extrair(mm, jogo, tmp_path, monkeypatch):
    monkeypatch.setattr(leitor_pacote, "_copiar_com_teto", lambda *_a, **_k: pytest.fail("extraiu"))
    z = criar_zip(tmp_path / "m.zip", {"natives/STM/a.tex": b"a", "Instalar.BAT": "@echo off"})
    (falha,) = mm.importar_varios(jogo, [z]).falhas
    assert "Instalar.BAT" in falha.motivo


# ---- interface ---------------------------------------------------------------------------
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def app():
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _esperar(app, executor):
    for _ in range(100):
        executor._pool.waitForDone(100)
        app.processEvents()
        if not executor.trabalhando:
            break
    app.processEvents()


def test_botao_cancelar_do_rodape_para_a_importacao(app, mm, jogo, tmp_path, monkeypatch):
    from bestafera_modmanager.ui import dialogos
    from bestafera_modmanager.ui.janela import JanelaPrincipal

    monkeypatch.setattr(mm, "reframework_downloads", lambda _jogo: [])
    monkeypatch.setattr(dialogos, "erro", lambda _p, m: pytest.fail("erro inesperado: " + m))
    monkeypatch.setattr(dialogos, "aviso", lambda _p, m, _t="": pytest.fail("aviso inesperado: " + m))
    comecou = threading.Event()
    original = mm.importar_com_novidades

    def lento(j, origem, andamento):
        comecou.set()
        for _ in range(500):  # espera o clique em Cancelar, conferindo como a extração confere
            andamento.conferir()
            threading.Event().wait(0.01)
        return original(j, origem, andamento)

    monkeypatch.setattr(mm, "importar_com_novidades", lento)
    janela = JanelaPrincipal(mm)
    _esperar(app, janela.executor)
    janela.show()
    janela.mods.definir_jogo(jogo)
    mensagens: list[str] = []
    janela.mods.mensagem.connect(mensagens.append)

    janela.mods.importar_varios([criar_zip(tmp_path / "a.zip", {"natives/STM/a.tex": b"a"})])
    assert comecou.wait(5)
    app.processEvents()
    assert janela.cancelar.isVisible() and janela.cancelar.isEnabled()

    janela.cancelar.click()
    assert not janela.cancelar.isEnabled()  # "Cancelando..." até o pacote ser limpo
    _esperar(app, janela.executor)

    assert not janela._progresso.isVisible() and not janela.cancelar.isVisible()
    assert mensagens == ["Importação cancelada. Nada mudou na biblioteca."]
    assert mm.situacao(jogo) == []
    janela.close()


@pytest.mark.parametrize("nome", ["re_chunk_000.pak.patch_004.pak", "Roupa Grace/re_chunk_000.pak.patch_004.pak"])
def test_pak_solto_ou_dentro_de_pasta_explica_o_motivo(mm, arm, jogo, tmp_path, nome):
    z = criar_zip(tmp_path / "pak.zip", {nome: b"KPKA", "LEIA.txt": "renomeie"})
    (falha,) = mm.importar_varios(jogo, [z]).falhas
    assert "Mod em .pak" in falha.motivo and "natives/" in falha.motivo
    assert _restos(arm, jogo) == []
