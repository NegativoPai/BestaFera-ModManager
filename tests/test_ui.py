"""Fumaça da interface (Qt sem janela): monta tudo em cada idioma e garante texto puro."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt

from bestafera_modmanager.i18n import definir_idioma


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_texto_de_mod_nunca_vira_html(app):
    from bestafera_modmanager.ui.widgets import Selo, dica_segura, rotulo

    assert rotulo("<img src=x>").textFormat() == Qt.TextFormat.PlainText
    assert Selo("<b>x</b>").textFormat() == Qt.TextFormat.PlainText
    assert "<img" not in dica_segura("<img src=x>")


@pytest.mark.parametrize("idioma", ["pt_BR", "en_US", "es_419"])
def test_janela_monta_em_cada_idioma(app, mm, jogo, idioma, zip_modinfo, monkeypatch):
    from bestafera_modmanager.ui.janela import JanelaPrincipal
    from bestafera_modmanager.ui.previa import DialogoPrevia

    monkeypatch.setattr(mm, "reframework_downloads", lambda _jogo: [])  # teste nunca usa a internet
    try:
        definir_idioma(idioma)
        mm.importar(jogo, zip_modinfo)
        janela = JanelaPrincipal(mm)
        for i in range(janela.abas.count()):
            janela.abas.setCurrentIndex(i)
            app.processEvents()
        janela.executor._pool.waitForDone(5000)
        app.processEvents()
        chaves = [s.chave for s in mm.situacao(jogo)]
        DialogoPrevia(mm.prever(jogo, chaves, []), janela)
        janela.close()
    finally:
        definir_idioma("pt_BR")


def test_links_so_para_sites_permitidos():
    from bestafera_modmanager.ui.widgets import link_permitido

    assert link_permitido("https://github.com/NegativoPai/BestaFera-ModManager")
    assert link_permitido("https://www.virustotal.com/gui/file/abc")
    assert not link_permitido("http://github.com/x")
    assert not link_permitido("https://github.com.evil.example/x")
    assert not link_permitido("file:///C:/Windows/system32/calc.exe")


@pytest.mark.parametrize("idioma", ["pt_BR", "en_US", "es_419"])
def test_traducao_do_qt_carrega(app, idioma):
    from bestafera_modmanager.ui import traducao_qt

    try:
        definir_idioma(idioma)
        traducao_qt.instalar(app)
        esperado = idioma != "en_US"  # o inglês é o texto original do Qt
        assert (traducao_qt._ativo is not None) == esperado
    finally:
        definir_idioma("pt_BR")
        traducao_qt.instalar(app)


def _dialogo_desinstalacao(mm, jogo, pasta_jogo, tmp_path):
    from conftest import criar_zip

    from bestafera_modmanager.ui.desinstalacao import DialogoDesinstalacao

    original = pasta_jogo / "reframework/autorun/a.lua"
    original.parent.mkdir(parents=True, exist_ok=True)
    original.write_text("ORIGINAL")
    mm.importar(jogo, criar_zip(tmp_path / "m.zip", {"reframework/autorun/a.lua": "MOD"}))
    mm.instalar(jogo, mm.situacao(jogo)[0].chave)
    return DialogoDesinstalacao(mm, mm.instalado_nos_jogos()), original


def test_desinstalacao_restaurar_libera_apagar(app, mm, jogo, pasta_jogo, tmp_path):
    from bestafera_modmanager.aplicacao import SaidaDesinstalacao

    dialogo, original = _dialogo_desinstalacao(mm, jogo, pasta_jogo, tmp_path)
    assert dialogo.saida == SaidaDesinstalacao.MANTER_DADOS  # fechar sem escolher não apaga nada
    dialogo._restaurar()
    assert dialogo.saida == SaidaDesinstalacao.APAGAR_DADOS
    assert original.read_text() == "ORIGINAL"


def test_desinstalacao_com_falha_oferece_tentar_de_novo(app, mm, jogo, pasta_jogo, tmp_path, monkeypatch):
    from bestafera_modmanager.aplicacao import ModManager, SaidaDesinstalacao

    dialogo, original = _dialogo_desinstalacao(mm, jogo, pasta_jogo, tmp_path)

    def jogo_aberto(*_args, **_kwargs):
        raise OSError("arquivo em uso")

    monkeypatch.setattr(ModManager, "aplicar", jogo_aberto)
    dialogo._restaurar()
    textos = [dialogo.botoes.itemAt(i).widget().text() for i in range(1, dialogo.botoes.count())]
    assert len(textos) == 3 and dialogo.saida == SaidaDesinstalacao.MANTER_DADOS
    assert original.read_text() == "MOD"


def test_diagnostico_e_de_cada_jogo(app, mm, arm, jogo, tmp_path):
    """Trocar de jogo mostra o diagnóstico do outro; voltar mostra o do primeiro; resultado atrasado
    de um jogo nunca aparece no outro."""
    from bestafera_modmanager.dominio import catalogo
    from bestafera_modmanager.dominio.modelos import Gravidade, JogoInstalado, Loja, Verificacao
    from bestafera_modmanager.ui.executor import Executor
    from bestafera_modmanager.ui.paginas.diagnostico import PaginaDiagnostico

    outro = JogoInstalado(catalogo.por_id("re3"), tmp_path / "re3", Loja.STEAM)
    pagina = PaginaDiagnostico(mm, Executor())

    def titulos() -> list[str]:
        app.processEvents()
        cartoes = (pagina.lista_cartoes.itemAt(i).widget() for i in range(pagina.lista_cartoes.count()))
        return [r.text() for w in cartoes if w is not None for r in w.findChildren(QtWidgets.QLabel)[:1]]

    def resultado(texto: str) -> tuple:
        return ([Verificacao(texto, Gravidade.OK, "")], [])

    pagina.definir_jogo(jogo)
    pagina._guardar(jogo, resultado("do RE2"))
    assert titulos() == ["do RE2"]

    pagina.definir_jogo(outro)
    assert "do RE2" not in titulos()  # nada do jogo anterior
    pagina._guardar(jogo, resultado("RE2 atrasado"))  # verificação do RE2 que terminou depois da troca
    assert "RE2 atrasado" not in titulos()
    pagina._guardar(outro, resultado("do RE3"))
    assert titulos() == ["do RE3"]

    pagina.definir_jogo(jogo)
    assert titulos() == ["RE2 atrasado"]  # volta com o último diagnóstico do RE2
    pagina.definir_jogo(outro)
    assert titulos() == ["do RE3"]


def _esperar(app, executor):
    """Deixa as tarefas em segundo plano terminarem e os sinais chegarem."""
    for _ in range(50):
        executor._pool.waitForDone(100)
        app.processEvents()
        if not executor.trabalhando:
            break
    app.processEvents()


def test_aba_mods_categorias_duplo_clique_e_desinstalar(app, mm, jogo, pasta_jogo, tmp_path, monkeypatch):
    from conftest import criar_zip

    from bestafera_modmanager.ui import dialogos
    from bestafera_modmanager.ui.executor import Executor
    from bestafera_modmanager.ui.paginas.mods import PaginaMods

    mm.importar(jogo, criar_zip(tmp_path / "script.zip", {"reframework/autorun/a.lua": "--"}))
    mm.importar(jogo, criar_zip(tmp_path / "roupa.zip", {"natives/STM/ch/a.tex.30": b"t"}))
    executor = Executor()
    pagina = PaginaMods(mm, executor)
    pagina.definir_jogo(jogo)
    pagina.atualizar()
    _esperar(app, executor)

    nomes = [pagina.categorias.item(i).text() for i in range(pagina.categorias.count())]
    assert nomes == ["Todos (2)", "Scripts (1)", "Texturas (1)"]
    pagina.categorias.setCurrentRow(1)  # só Scripts
    visiveis = [
        pagina.arvore.topLevelItem(i).text(0)
        for i in range(pagina.arvore.topLevelItemCount())
        if not pagina.arvore.topLevelItem(i).isHidden()
    ]
    assert visiveis == ["script"]

    addon = pagina.arvore.topLevelItem(0).child(0)
    pagina._duplo_clique(addon, 0)
    assert pagina._listas_pendentes()[0] == [addon.data(0, Qt.ItemDataRole.UserRole)]
    pagina._duplo_clique(addon, 0)
    assert pagina._listas_pendentes() == ([], [])

    chave = addon.data(0, Qt.ItemDataRole.UserRole)
    mm.instalar(jogo, chave)
    pagina.atualizar()
    _esperar(app, executor)
    perguntas: list[str] = []
    monkeypatch.setattr(dialogos, "confirmar", lambda _pai, pergunta, **_k: perguntas.append(pergunta) or True)
    pagina._desinstalar([chave], "script")
    _esperar(app, executor)
    assert perguntas and "script" in perguntas[0]
    assert not any(s.instalado for s in mm.situacao(jogo))


def test_configuracoes_mostram_espaco_e_salvam(app, mm, monkeypatch):
    from bestafera_modmanager.ui.executor import Executor
    from bestafera_modmanager.ui.paginas.configuracoes import PaginaConfiguracoes

    executor = Executor()
    pagina = PaginaConfiguracoes(mm, executor)
    pagina.atualizar()
    _esperar(app, executor)
    assert "MB" in pagina.uso.text() or "KB" in pagina.uso.text() or "B" in pagina.uso.text()
    pagina.combo_cor.setCurrentIndex(pagina.combo_cor.findData("rosa"))
    pagina.combo_jogar.setCurrentIndex(pagina.combo_jogar.findData("minimizar"))
    pagina.combo_escala.setCurrentIndex(pagina.combo_escala.findData(110))
    config = mm.config()
    assert (config.cor_destaque, config.ao_jogar, config.escala) == ("rosa", "minimizar", 110)


def test_atualizar_todos_aparece_so_com_atualizacao(app, mm, jogo, tmp_path, monkeypatch):
    from conftest import criar_zip

    from bestafera_modmanager.ui.janela import JanelaPrincipal

    monkeypatch.setattr(mm, "reframework_downloads", lambda _jogo: [])
    modinfo = "MeuMod/modinfo.ini"
    mm.importar(
        jogo,
        criar_zip(
            tmp_path / "Mod-5-1-0-1700000000.zip",
            {modinfo: "name=M\nversion=1", "MeuMod/reframework/autorun/a.lua": "1"},
        ),
    )
    [s] = mm.situacao(jogo)
    mm.instalar(jogo, s.chave)
    janela = JanelaPrincipal(mm)
    janela.executor._pool.waitForDone(5000)
    app.processEvents()
    assert janela.mods.atualizar_todos.isHidden()
    mm.importar(
        jogo,
        criar_zip(
            tmp_path / "Mod-5-1-1-1800000000.zip",
            {modinfo: "name=M\nversion=2", "MeuMod/reframework/autorun/a.lua": "2"},
        ),
    )
    janela.mods.atualizar()
    janela.executor._pool.waitForDone(5000)
    app.processEvents()
    assert not janela.mods.atualizar_todos.isHidden()
    assert "(1)" in janela.mods.atualizar_todos.text()
    janela.close()
