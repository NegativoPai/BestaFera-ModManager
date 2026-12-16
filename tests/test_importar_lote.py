"""Importar vários mods de uma vez: um recusado não derruba os outros, e o rodapé mostra o progresso."""

from __future__ import annotations

import os
import zipfile

import pytest
from conftest import criar_zip

from bestafera_modmanager.aplicacao import ResultadoLote


def _lote(tmp_path):
    """Três mods bons com um recusado por segurança (script do Windows) no meio."""
    pasta = tmp_path / "baixados"
    pasta.mkdir()
    return [
        criar_zip(pasta / "Roupa Leon.zip", {"natives/STM/ch/leon.tex.30": b"tex"}),
        criar_zip(pasta / "Script Malandro.zip", {"reframework/autorun/a.lua": "--", "instalar.bat": "@echo off"}),
        criar_zip(pasta / "HUD Limpo.zip", {"reframework/autorun/hud.lua": "-- hud"}),
        criar_zip(pasta / "Arma Nova.zip", {"natives/STM/wp/arma.mesh": b"mesh"}),
    ]


def test_recusado_no_meio_nao_descarta_os_outros(mm, arm, jogo, tmp_path):
    lote = mm.importar_varios(jogo, _lote(tmp_path))

    assert [r.pacote.nome for r in lote.importados] == ["Roupa Leon", "HUD Limpo", "Arma Nova"]
    assert [f.arquivo for f in lote.falhas] == ["Script Malandro.zip"]
    assert "instalar.bat" in lote.falhas[0].motivo
    assert {s.pacote.nome for s in mm.situacao(jogo)} == {"Roupa Leon", "HUD Limpo", "Arma Nova"}
    # nada do recusado ficou para trás na biblioteca (nem a pasta temporária da extração)
    restos = [p.name for p in arm.pasta_biblioteca(jogo).iterdir() if p.name.startswith(".")]
    assert restos == []


def test_progresso_avisa_cada_item_e_o_fim(mm, jogo, tmp_path):
    chamadas: list[tuple[int, int, str]] = []
    origens = _lote(tmp_path)
    mm.importar_varios(jogo, origens, lambda feito, total, texto: chamadas.append((feito, total, texto)))

    inicios: dict[str, int] = {}
    for feito, total, texto in chamadas:
        assert total == 4000
        if texto:
            inicios.setdefault(texto, feito)
    assert inicios == {
        "Roupa Leon.zip (1 de 4)": 0,
        "Script Malandro.zip (2 de 4)": 1000,
        "HUD Limpo.zip (3 de 4)": 2000,
        "Arma Nova.zip (4 de 4)": 3000,
    }
    assert chamadas[-1] == (4000, 4000, "")
    feitos = [c[0] for c in chamadas]
    assert feitos == sorted(feitos)  # nunca volta para trás


def test_progresso_dentro_de_um_zip_so(mm, jogo, tmp_path):
    grande = criar_zip(tmp_path / "Grande.zip", {f"natives/STM/t{i}.tex": b"x" * 300_000 for i in range(10)})
    chamadas: list[tuple[int, int, str]] = []
    mm.importar_varios(jogo, [grande], lambda feito, total, texto: chamadas.append((feito, total, texto)))
    assert chamadas[0] == (0, 1000, "Grande.zip")  # um só: sem "(1 de 1)"
    assert len({c[0] for c in chamadas}) > 5 and chamadas[-1] == (1000, 1000, "")


def test_formato_errado_e_repetido(mm, jogo, tmp_path):
    bom = criar_zip(tmp_path / "bom.zip", {"natives/STM/a.tex": b"t"})
    solto = tmp_path / "script.lua"
    solto.write_text("-- lua solto")
    # .exe autoextraível também passa no zipfile.is_zipfile: tem de ser recusado pelo nome, sem abrir
    falso_exe = criar_zip(tmp_path / "instalador.exe", {"natives/STM/b.tex": b"t"})

    lote = mm.importar_varios(jogo, [bom, solto, bom, falso_exe])

    assert [r.pacote.nome for r in lote.importados] == ["bom"]  # o repetido conta uma vez só
    assert [f.arquivo for f in lote.falhas] == ["script.lua", "instalador.exe"]
    assert all("Formato não suportado" in f.motivo for f in lote.falhas)
    assert lote.total == 3


def test_zip_corrompido_vira_falha_e_o_lote_segue(mm, jogo, tmp_path):
    quebrado = criar_zip(tmp_path / "quebrado.zip", {"natives/STM/a.tex": b"x" * 4096})
    dados = bytearray(quebrado.read_bytes())
    inicio = dados.index(b"x" * 64)  # estraga o conteúdo comprimido: o CRC não confere na extração
    dados[inicio : inicio + 64] = b"y" * 64
    quebrado.write_bytes(bytes(dados))
    assert zipfile.is_zipfile(quebrado)
    bom = criar_zip(tmp_path / "bom.zip", {"natives/STM/b.tex": b"t"})

    lote = mm.importar_varios(jogo, [quebrado, bom])

    assert [r.pacote.nome for r in lote.importados] == ["bom"]
    assert [f.arquivo for f in lote.falhas] == ["quebrado.zip"]


def test_resumo_lista_recusados_e_versoes_novas(mm, jogo, tmp_path):
    v1 = criar_zip(tmp_path / "Mod-12-1-0-1700000000.zip", {"natives/STM/a.tex": b"1"})
    mm.importar(jogo, v1)
    v2 = criar_zip(tmp_path / "Mod-12-1-1-1800000000.zip", {"natives/STM/a.tex": b"2"})
    ruim = criar_zip(tmp_path / "ruim.zip", {"natives/STM/a.tex": b"1", "x.ps1": "rm"})

    texto = mm.importar_varios(jogo, [v2, ruim]).resumo()

    assert "1 de 2 mods importados." in texto
    assert "• ruim.zip:" in texto
    assert "Mod-12-1-0-1700000000.zip" in texto  # quem foi substituído


def test_resumo_corta_listas_grandes():
    from bestafera_modmanager.aplicacao import FalhaImportacao

    lote = ResultadoLote(falhas=[FalhaImportacao(f"m{i}.zip", "motivo") for i in range(20)])
    texto = lote.resumo(limite=5)
    assert "m4.zip" in texto and "m5.zip" not in texto
    assert "... e mais 15." in texto


# ---- interface ----------------------------------------------------------------------------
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


def test_soltar_varios_importa_todos_e_avisa_o_recusado(app, mm, jogo, tmp_path, monkeypatch):
    from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
    from PySide6.QtGui import QDropEvent

    from bestafera_modmanager.ui import dialogos
    from bestafera_modmanager.ui.executor import Executor
    from bestafera_modmanager.ui.paginas.mods import PaginaMods

    avisos: list[str] = []
    monkeypatch.setattr(dialogos, "aviso", lambda _pai, msg, _titulo="": avisos.append(msg))
    monkeypatch.setattr(dialogos, "erro", lambda _pai, msg: pytest.fail("não deveria abrir erro: " + msg))
    executor = Executor()
    progresso: list[tuple[int, int, str]] = []
    executor.progresso.connect(lambda f, t, n: progresso.append((f, t, n)))
    pagina = PaginaMods(mm, executor)
    pagina.definir_jogo(jogo)

    dados = QMimeData()
    dados.setUrls([QUrl.fromLocalFile(str(p)) for p in _lote(tmp_path)])
    evento = QDropEvent(
        QPointF(5, 5), Qt.DropAction.CopyAction, dados, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier
    )
    pagina.dropEvent(evento)
    _esperar(app, executor)

    assert len(mm.situacao(jogo)) == 3
    assert len(avisos) == 1 and "Script Malandro.zip" in avisos[0]
    assert progresso[0] == (0, 4000, "Roupa Leon.zip (1 de 4)") and progresso[-1] == (4000, 4000, "")


def test_rodape_mostra_barra_com_nome_e_some_no_fim(app, mm, monkeypatch):
    from PySide6.QtCore import Qt

    from bestafera_modmanager.ui.janela import JanelaPrincipal

    monkeypatch.setattr(mm, "reframework_downloads", lambda _jogo: [])
    janela = JanelaPrincipal(mm)
    _esperar(app, janela.executor)
    janela.show()

    janela._ocupado(True, "Importando 3 mods...")
    janela._progredir(1, 3, "<b>Mod</b> com nome.zip (2 de 3)")
    assert janela._progresso.isVisible()
    assert janela.progresso_barra.value() == 333
    assert janela.progresso_texto.text().endswith("(2 de 3)")
    assert janela.progresso_texto.textFormat() == Qt.TextFormat.PlainText
    assert "<b>" not in janela.progresso_texto.toolTip()  # nome de terceiros nunca vira HTML

    janela._progredir(10_000_000_000, 20_000_000_000, "")  # bytes de download: não estoura o int do Qt
    assert janela.progresso_barra.value() == 500
    assert janela.progresso_texto.text() == "Importando 3 mods..."

    janela._ocupado(False, "")
    assert not janela._progresso.isVisible()
    janela.close()
