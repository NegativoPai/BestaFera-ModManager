"""O que entrou na 0.2.0: categorias, desinstalar na hora, limpeza da biblioteca, mods de outros
gerenciadores e as configurações novas."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import criar_zip

from bestafera_modmanager.aplicacao import Categoria, ModManager
from bestafera_modmanager.dominio import catalogo
from bestafera_modmanager.dominio.modelos import Configuracao, JogoInstalado, Loja
from bestafera_modmanager.infra.armazenamento import Armazenamento
from bestafera_modmanager.nucleo import categorias, mods_de_fora
from bestafera_modmanager.nucleo.plano import Situacao


# ---- categorias ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("arquivos", "esperada"),
    [
        (["reframework/autorun/a.lua"], Categoria.SCRIPTS),
        (["reframework/plugins/p.dll", "natives/x/a.tex.30"], Categoria.SCRIPTS),  # script vence
        (["natives/STM/ch/pl0000.mesh.2109108288", "natives/STM/ch/pl0000.tex.30"], Categoria.MODELOS),
        (["natives/STM/ch/pl0000_ALBM.tex.30"], Categoria.TEXTURAS),
        (["natives/STM/sound/som.bnk.2.x64"], Categoria.SONS),
        (["natives/STM/message/m.msg.539100710"], Categoria.TEXTOS),
        (["natives/STM/ui/algo.user.2"], Categoria.OUTROS),
        ([], Categoria.OUTROS),
    ],
)
def test_categoria_deduzida_pelos_arquivos(arquivos, esperada):
    assert categorias.deduzir(arquivos) == esperada


def test_categoria_manual_fica_guardada_e_pode_voltar_a_automatica(mm, jogo, tmp_path):
    mm.importar(jogo, criar_zip(tmp_path / "t.zip", {"natives/STM/ch/a.tex.30": b"t"}))
    [linha] = mm.situacao(jogo)
    assert (linha.categoria, linha.categoria_manual) == (Categoria.TEXTURAS, False)

    mm.definir_categoria(jogo, linha.chave, Categoria.MODELOS)
    [linha] = mm.situacao(jogo)
    assert (linha.categoria, linha.categoria_manual) == (Categoria.MODELOS, True)

    mm.definir_categoria(jogo, linha.chave, None)
    assert mm.situacao(jogo)[0].categoria == Categoria.TEXTURAS


def test_categoria_manual_invalida_volta_para_a_deduzida(mm, arm, jogo, tmp_path):
    mm.importar(jogo, criar_zip(tmp_path / "t.zip", {"reframework/autorun/a.lua": "--"}))
    chave = mm.situacao(jogo)[0].chave
    arm.salvar_categorias(jogo, {chave: "nao-existe"})
    assert mm.situacao(jogo)[0].categoria == Categoria.SCRIPTS


# ---- desinstalar na hora ----------------------------------------------------------------------
def _instalado(mm, jogo, pasta_jogo, tmp_path, nome="m.zip"):
    original = pasta_jogo / "reframework/autorun/a.lua"
    original.parent.mkdir(parents=True, exist_ok=True)
    original.write_text("ORIGINAL")
    mm.importar(jogo, criar_zip(tmp_path / nome, {"reframework/autorun/a.lua": "MOD", "natives/STM/x.tex.30": b"x"}))
    chave = mm.situacao(jogo)[0].chave
    mm.instalar(jogo, chave)
    return chave, original


def test_desinstalar_na_hora_devolve_o_original(mm, jogo, pasta_jogo, tmp_path):
    chave, original = _instalado(mm, jogo, pasta_jogo, tmp_path)
    plano = mm.prever_desinstalacao(jogo, [chave])
    assert [i.chave for i in plano.itens] == [chave]
    resultado = mm.aplicar(jogo, plano)
    assert not resultado.falhas
    assert original.read_text() == "ORIGINAL"
    assert not (pasta_jogo / "natives/MSG/x.tex.30").exists()


def test_desinstalar_ignora_o_que_nao_esta_instalado(mm, jogo, tmp_path):
    mm.importar(jogo, criar_zip(tmp_path / "m.zip", {"reframework/autorun/a.lua": "--"}))
    assert mm.prever_desinstalacao(jogo, [mm.situacao(jogo)[0].chave, "inventado/x"]).itens == []


def test_desinstalar_todos_deixa_o_reframework(mm, arm, jogo, pasta_jogo, tmp_path):
    chave, _ = _instalado(mm, jogo, pasta_jogo, tmp_path)
    estado = arm.carregar_estado(jogo)
    registro_rf = type(estado.registros[chave])("reframework", "reframework", "REFramework", "1")
    estado.registros[registro_rf.chave] = registro_rf
    arm.salvar_estado(jogo, estado)
    assert mm.mods_instalados(jogo) == [chave]


# ---- limpeza ------------------------------------------------------------------------------------
def test_limpeza_apaga_so_pacotes_sem_nada_instalado(mm, jogo, pasta_jogo, tmp_path):
    chave, _ = _instalado(mm, jogo, pasta_jogo, tmp_path, "usado.zip")
    mm.importar(jogo, criar_zip(tmp_path / "parado.zip", {"natives/STM/y.tex.30": b"y" * 2000}))
    sem_uso = mm.pacotes_sem_uso()
    assert [p.pacote_id for p in sem_uso] == ["parado"] and sem_uso[0].tamanho >= 2000
    uso = mm.espaco_ocupado()
    assert uso["biblioteca"] > 0 and uso["backups"] > 0 and uso["total"] >= uso["biblioteca"] + uso["backups"]

    quantos, liberado = mm.apagar_pacotes_sem_uso()
    assert quantos == 1 and liberado >= 2000
    assert [s.chave for s in mm.situacao(jogo)] == [chave]  # o pacote instalado continua
    assert mm.pacotes_sem_uso() == []


# ---- mods de outros gerenciadores ----------------------------------------------------------------
@pytest.fixture
def jogo_steam(tmp_path: Path) -> JogoInstalado:
    pasta = tmp_path / "steamapps" / "common" / "RE3"
    pasta.mkdir(parents=True)
    (pasta / "re3.exe").write_bytes(b"exe")
    return JogoInstalado(catalogo.por_id("re3"), pasta, Loja.STEAM)


def test_acha_mods_de_fora_e_ignora_os_nossos(tmp_path, jogo_steam):
    arm = Armazenamento(tmp_path / "dados2")
    arm.salvar_jogos([jogo_steam])
    mm = ModManager(arm)
    (jogo_steam.pasta / "natives/STM/outro").mkdir(parents=True)
    (jogo_steam.pasta / "natives/STM/outro/roupa.tex.30").write_bytes(b"f")
    (jogo_steam.pasta / "reframework/autorun").mkdir(parents=True)
    (jogo_steam.pasta / "reframework/autorun/de_fora.lua").write_text("--")
    (jogo_steam.pasta / "reframework/data").mkdir(parents=True)
    (jogo_steam.pasta / "reframework/data/config.json").write_text("{}")  # do próprio REFramework: não conta
    mm.importar(jogo_steam, criar_zip(tmp_path / "nosso.zip", {"reframework/autorun/nosso.lua": "--"}))
    mm.instalar(jogo_steam, mm.situacao(jogo_steam)[0].chave)

    achados = mods_de_fora.procurar(jogo_steam, arm.carregar_estado(jogo_steam))
    assert sorted(achados) == ["natives/STM/outro/roupa.tex.30", "reframework/autorun/de_fora.lua"]
    titulos = [v.titulo for v in mm.verificar(jogo_steam)]
    assert any("2" in t and "fora" in t for t in titulos)


def test_game_pass_nao_conta_natives(jogo, pasta_jogo, arm):
    (pasta_jogo / "natives/MSG").mkdir(parents=True)
    (pasta_jogo / "natives/MSG/do_jogo.tex.30").write_bytes(b"j")
    assert mods_de_fora.procurar(jogo, arm.carregar_estado(jogo)) == []


def test_previa_avisa_quando_substitui_arquivo_de_outro_mod(tmp_path, jogo_steam):
    arm = Armazenamento(tmp_path / "dados3")
    arm.salvar_jogos([jogo_steam])
    mm = ModManager(arm)
    alvo = jogo_steam.pasta / "natives/STM/a.tex.30"
    alvo.parent.mkdir(parents=True)
    alvo.write_bytes(b"de outro gerenciador")
    mm.importar(jogo_steam, criar_zip(tmp_path / "m.zip", {"natives/STM/a.tex.30": b"meu"}))
    plano = mm.prever(jogo_steam, [mm.situacao(jogo_steam)[0].chave], [])
    assert plano.itens[0].arquivos[0].situacao == Situacao.SUBSTITUI_DE_FORA
    assert mm.aplicar(jogo_steam, plano).feitos
    mm.aplicar(jogo_steam, mm.prever_desinstalacao(jogo_steam, mm.mods_instalados(jogo_steam)))
    assert alvo.read_bytes() == b"de outro gerenciador"  # o arquivo do outro gerenciador voltou


# ---- configurações -----------------------------------------------------------------------------
def test_configuracoes_novas_tem_padrao_e_sao_salvas(arm):
    config = arm.carregar_config()
    assert (config.cor_destaque, config.ao_jogar, config.escala) == ("azul", "nada", 100)
    config.cor_destaque, config.ao_jogar, config.escala = "roxo", "minimizar", 125
    arm.salvar_config(config)
    assert arm.carregar_config() == Configuracao(**{**config.__dict__})


def test_cor_de_destaque_muda_o_estilo():
    from bestafera_modmanager.ui import tema

    try:
        tema.definir_destaque("roxo")
        assert "#a78bfa" in tema.qss()
        tema.definir_destaque("nao-existe")  # valor estranho no config.json: volta ao padrão
        assert tema.DESTAQUES[tema.DESTAQUE_PADRAO][0] == tema.DESTAQUE
    finally:
        tema.definir_destaque(tema.DESTAQUE_PADRAO)


# ---- sinais novos nos scripts Lua -------------------------------------------------------------
@pytest.mark.parametrize(
    ("codigo", "sinal"),
    [
        (b'os.execute("powershell -enc SQBFAFgA")', "PowerShell"),
        (b"local x = [[cmd.exe /c del]]", "PowerShell"),
        (b"loadstring(dados)()", "ofuscado"),
        (b"load(string.char(104,105))()", "ofuscado"),
        (b"local t = {" + b", ".join(b"%d" % (i % 250) for i in range(120)) + b"}", "ofuscado"),
        (b'local b = "' + b"QUJD" * 120 + b'"', "ofuscado"),
    ],
)
def test_sinais_de_mod_com_virus(tmp_path, codigo, sinal):
    from bestafera_modmanager.nucleo.analise import _sinais_lua

    script = tmp_path / "s.lua"
    script.write_bytes(codigo)
    assert any(sinal in s for s in _sinais_lua(script))


def test_script_comum_nao_ganha_sinal_novo(tmp_path):
    from bestafera_modmanager.nucleo.analise import _sinais_lua

    script = tmp_path / "ok.lua"
    script.write_bytes(b're.on_frame(function() imgui.text("Contador: " .. tostring(10)) end)\n-- local cmd = 1')
    assert _sinais_lua(script) == ()


# ---- notas da release -------------------------------------------------------------------------
def test_notas_da_release_saem_com_versao_hash_e_novidades(tmp_path):
    import importlib.util

    raiz = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("notas_release", raiz / "ferramentas" / "notas_release.py")
    notas = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(notas)

    from bestafera_modmanager import __version__

    setup = tmp_path / "setup.exe"
    setup.write_bytes(b"instalador")
    texto = notas.montar(__version__, setup)
    assert "{" not in texto.replace("{B}", "")  # nenhum campo do modelo ficou sem preencher
    assert __version__ in texto and notas.sha256(setup) in texto
    secao = notas.novidades((raiz / "CHANGELOG.md").read_text(encoding="utf-8"), __version__)
    assert secao.strip() and secao.strip() in texto  # a seção da versão veio do CHANGELOG
    with pytest.raises(SystemExit):
        notas.novidades("# Changelog\n## 0.1.0\n- x", "9.9.9")
