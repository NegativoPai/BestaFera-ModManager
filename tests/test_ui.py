"""Fumaça da interface (Qt sem janela): monta tudo em cada idioma e garante texto puro."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from PySide6 import QtGui
from PySide6.QtCore import Qt

from bestafera_modmanager.dominio import catalogo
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
        rotulos = (r for w in cartoes if w is not None for r in w.findChildren(QtWidgets.QLabel))
        return [r.text() for r in rotulos if r.property("verificacao")]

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


def test_diagnostico_junta_o_que_passou_e_destaca_problemas(app, mm, jogo):
    from bestafera_modmanager.dominio.modelos import Gravidade, Verificacao
    from bestafera_modmanager.ui.executor import Executor
    from bestafera_modmanager.ui.paginas.diagnostico import PaginaDiagnostico

    pagina = PaginaDiagnostico(mm, Executor())
    pagina.definir_jogo(jogo)
    checagens = [
        Verificacao("ok 1", Gravidade.OK, "detalhe 1"),
        Verificacao("problema", Gravidade.AVISO, ""),
        Verificacao("ok 2", Gravidade.OK, ""),
    ]
    pagina._guardar(jogo, (checagens, []))
    cartoes = [pagina.lista_cartoes.itemAt(i).widget() for i in range(pagina.lista_cartoes.count())]
    cartoes = [c for c in cartoes if c is not None]
    assert len(cartoes) == 2  # o problema sozinho em cima, os dois OK juntos num cartão só
    textos = [[r.text() for r in c.findChildren(QtWidgets.QLabel)] for c in cartoes]
    assert textos[0] == ["problema"]
    assert textos[1][1:] == ["ok 1", "ok 2"]
    assert cartoes[1].findChildren(QtWidgets.QLabel)[1].toolTip()  # o detalhe fica na dica


def test_lateral_agrupa_por_serie_quando_ha_muitos_jogos(app, mm, arm, jogo, tmp_path, monkeypatch):
    """Com 5 jogos ou mais, a lista ganha cabeçalhos de série (que não são selecionáveis) e a seleção
    continua apontando para o jogo certo, mesmo com as linhas extras."""
    from bestafera_modmanager.dominio import catalogo
    from bestafera_modmanager.dominio.modelos import JogoInstalado, Loja
    from bestafera_modmanager.ui.janela import AGRUPAR_A_PARTIR_DE, JanelaPrincipal

    monkeypatch.setattr(mm, "reframework_downloads", lambda _jogo: [])
    ids = ["dmc5", "mhwilds", "re4", "sf6", "re3"]
    assert len(ids) + 1 >= AGRUPAR_A_PARTIR_DE
    outros = [JogoInstalado(catalogo.por_id(i), tmp_path / i, Loja.STEAM) for i in ids]
    arm.salvar_jogos([jogo, *outros])
    janela = JanelaPrincipal(mm)
    lista = janela.lista_jogos
    linhas = [lista.item(i) for i in range(lista.count())]
    cabecalhos = [it.text() for it in linhas if janela._indice(it) == -1]
    assert cabecalhos == ["Resident Evil", "Monster Hunter", "Outros jogos"]
    assert all(not it.flags() & Qt.ItemFlag.ItemIsSelectable for it in linhas if janela._indice(it) == -1)
    nomes = [it.text() for it in linhas if janela._indice(it) != -1]
    assert nomes == [
        "Resident Evil 2",
        "Resident Evil 3",
        "Resident Evil 4",
        "Monster Hunter Wilds",
        "Devil May Cry 5",
        "Street Fighter 6",
    ]
    alvo = next(it for it in linhas if it.text() == "Devil May Cry 5")
    lista.setCurrentItem(alvo)
    app.processEvents()
    assert janela._jogo_atual().id == "dmc5" and janela.titulo.text() == "Devil May Cry 5"
    janela.close()


def test_lateral_sem_cabecalho_com_poucos_jogos(app, mm, jogo, monkeypatch):
    from bestafera_modmanager.ui.janela import JanelaPrincipal

    monkeypatch.setattr(mm, "reframework_downloads", lambda _jogo: [])
    janela = JanelaPrincipal(mm)
    lista = janela.lista_jogos
    assert lista.count() == 1 and janela._indice(lista.item(0)) == 0
    assert janela._jogo_atual() == jogo
    janela.close()


def test_aba_frameworks_so_no_cyberpunk_e_lista_na_ordem(app, mm, jogo, tmp_path, monkeypatch):
    from bestafera_modmanager.dominio import catalogo
    from bestafera_modmanager.dominio.modelos import JogoInstalado, Loja
    from bestafera_modmanager.ui.executor import Executor
    from bestafera_modmanager.ui.paginas.frameworks import PaginaFrameworks

    cp = JogoInstalado(catalogo.por_id("cyberpunk2077"), tmp_path / "cp", Loja.STEAM)
    (cp.pasta / "bin" / "x64").mkdir(parents=True)
    pagina = PaginaFrameworks(mm, Executor())
    assert not pagina.aplica_a(jogo) and not pagina.aplica_a(None)  # RE Engine tem a aba REFramework
    assert pagina.aplica_a(cp)

    pagina.definir_jogo(cp)
    pagina.atualizar()
    textos = [pagina.lista.item(i).text() for i in range(pagina.lista.count())]
    assert [t.split("  ·  ")[0] for t in textos] == [
        "Cyber Engine Tweaks",
        "RED4ext",
        "redscript",
        "ArchiveXL",
        "TweakXL",
        "Codeware",
    ]
    assert "Precisa também de: RED4ext, redscript" in textos[3]
    assert "Suspenso" in textos[0]  # CET suspenso (Defender): aparece, mas não instala
    assert not pagina.instalar.isEnabled() and not pagina.desinstalar.isEnabled()
    pagina.lista.setCurrentRow(1)
    assert pagina.instalar.isEnabled() and not pagina.desinstalar.isEnabled()  # nada instalado por aqui

    pedidos = []
    monkeypatch.setattr(mm, "framework_ultima_versao", lambda _j, fw_id: pedidos.append(fw_id) or 1 / 0)
    monkeypatch.setattr("bestafera_modmanager.ui.dialogos.erro", lambda *_a: pedidos.append("erro"))
    pagina.lista.setCurrentRow(1)
    pagina._consultar()
    _esperar(app, pagina.executor)
    assert pedidos == ["red4ext", "erro"]  # falha de rede vira mensagem, nunca instala


# Regra para todo jogo novo de outro motor: nada da RE Engine aparece na tela dele.
_SO_DO_RE_ENGINE = ("REFramework", "natives/", "modinfo.ini", "dinput8")


def _textos_visiveis(janela) -> list[str]:
    """Textos e dicas das abas visíveis (rótulos, botões, itens de lista e ações de menu)."""
    textos = [janela.titulo.text(), janela.subtitulo.text(), janela.selo_rf.text(), janela.selo_rf.toolTip()]
    for i, pagina in enumerate(janela.paginas):
        # Configurações fala do app (créditos, privacidade), não do jogo selecionado.
        if not janela.abas.isTabVisible(i) or pagina is janela.config:
            continue
        textos.append(janela.abas.tabText(i))
        for w in pagina.findChildren(QtWidgets.QWidget):
            if not w.isVisibleTo(pagina):
                continue
            if isinstance(w, QtWidgets.QLabel | QtWidgets.QAbstractButton):
                textos.append(w.text())
            textos.append(w.toolTip())
            if isinstance(w, QtWidgets.QListWidget):
                textos += [w.item(n).text() for n in range(w.count())]
        for a in pagina.findChildren(QtGui.QAction):
            textos += [a.text(), a.toolTip()]
    return textos


@pytest.mark.parametrize("jogo_id", [j.id for j in catalogo.JOGOS if not j.usa_reframework])
def test_jogo_de_outro_motor_nao_mostra_nada_da_re_engine(app, tmp_path, monkeypatch, jogo_id):
    from bestafera_modmanager.aplicacao import ModManager
    from bestafera_modmanager.dominio import catalogo
    from bestafera_modmanager.dominio.modelos import JogoInstalado, Loja
    from bestafera_modmanager.infra.armazenamento import Armazenamento
    from bestafera_modmanager.ui.janela import JanelaPrincipal

    definicao = catalogo.por_id(jogo_id)
    raiz = tmp_path / definicao.nome
    pasta_exe = raiz / definicao.subpasta_executavel if definicao.subpasta_executavel else raiz
    pasta_exe.mkdir(parents=True)
    (pasta_exe / definicao.executaveis[0]).write_bytes(b"exe")
    (raiz / "re2_framework_log.txt").write_text("[error] REFramework nao devia aparecer aqui")
    arm = Armazenamento(tmp_path / "dados")
    arm.salvar_jogos([JogoInstalado(definicao, raiz, Loja.STEAM)])
    mm = ModManager(arm)
    monkeypatch.setattr(mm, "framework_ultima_versao", lambda *_a: 1 / 0)  # nunca usa a internet

    janela = JanelaPrincipal(mm)
    for i in range(janela.abas.count()):
        if janela.abas.isTabVisible(i):
            janela.abas.setCurrentIndex(i)
            app.processEvents()
    _esperar(app, janela.executor)
    achados = [t for t in _textos_visiveis(janela) if any(p.lower() in t.lower() for p in _SO_DO_RE_ENGINE)]
    janela.close()
    assert not achados


def test_aba_frameworks_do_payday2_legacy_mostra_o_site_oficial(app, mm, tmp_path, monkeypatch):
    from bestafera_modmanager.dominio import catalogo
    from bestafera_modmanager.dominio.modelos import JogoInstalado, Loja
    from bestafera_modmanager.ui.executor import Executor
    from bestafera_modmanager.ui.paginas import frameworks as pagina_fw

    abertos = []
    monkeypatch.setattr(pagina_fw, "abrir_link", abertos.append)
    pagina = pagina_fw.PaginaFrameworks(mm, Executor())
    for jogo_id, exe in (("payday2_legacy", "payday2_win32_release.exe"), ("payday2", "PAYDAY2.exe")):
        jogo = JogoInstalado(catalogo.por_id(jogo_id), tmp_path / jogo_id, Loja.STEAM)
        jogo.pasta.mkdir()
        (jogo.pasta / exe).write_bytes(b"exe")
        pagina.definir_jogo(jogo)
        pagina.atualizar()
        pagina._abrir_projeto()
    legacy, atual = abertos
    assert legacy == "https://superblt.znix.xyz/#legacy-branch-32-bit-payday-2"
    assert atual == "https://github.com/diesel-modding/PAYDAY2-SuperBLT"
    assert pagina.projeto.text() == "Ver o projeto oficial no GitHub" and pagina.instalar.isEnabled()


def test_botao_baixar_mods_so_no_jogo_com_site(app, mm, jogo, tmp_path, monkeypatch):
    from bestafera_modmanager.dominio import catalogo
    from bestafera_modmanager.dominio.modelos import JogoInstalado, Loja
    from bestafera_modmanager.ui.executor import Executor
    from bestafera_modmanager.ui.paginas import mods as pagina_mods

    abertos = []
    monkeypatch.setattr(pagina_mods, "abrir_link", abertos.append)
    pagina = pagina_mods.PaginaMods(mm, Executor())
    pagina.definir_jogo(jogo)
    assert pagina.baixar_mods.isHidden()  # RE Engine: sem site fixo
    pd2 = JogoInstalado(catalogo.por_id("payday2_legacy"), tmp_path / "pd2", Loja.STEAM)
    pagina.definir_jogo(pd2)
    assert not pagina.baixar_mods.isHidden()
    pagina.baixar_mods.click()
    assert abertos == ["https://modworkshop.net/g/payday-2"]
