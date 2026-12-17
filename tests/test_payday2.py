"""PAYDAY 2, com o catálogo de verdade: as duas versões (64-bit atual e 32-bit antiga), mods de
arquivos em assets/mod_overrides, mods Lua em mods/ e maps/, e o SuperBLT pela aba Frameworks.

O zip falso do SuperBLT copia o layout do oficial SuperBLT-4.0.6-beta.zip (dez/2026). O basemod
(mods/base) é o de verdade que vai em recursos/, conferido pela lista de SHA-256 dele.
"""

from __future__ import annotations

import dataclasses
import hashlib
from pathlib import Path

import pytest
from conftest import criar_zip

from bestafera_modmanager.aplicacao import ModManager
from bestafera_modmanager.dominio import catalogo, seguranca
from bestafera_modmanager.dominio.erros import ModManagerErro, PacoteBloqueadoErro
from bestafera_modmanager.dominio.modelos import Gravidade, JogoInstalado, Loja, Motor
from bestafera_modmanager.infra import recursos
from bestafera_modmanager.infra.armazenamento import Armazenamento
from bestafera_modmanager.nucleo import analise, detector, frameworks, leitor_pacote, reconhecer
from bestafera_modmanager.nucleo.reframework import Download
from bestafera_modmanager.ui import widgets

PD2 = catalogo.por_id("payday2")
PD2_LEGACY = catalogo.por_id("payday2_legacy")
REGRAS = seguranca.regras_do_jogo(PD2)
SBLT = frameworks.achar(PD2, "superblt")
RAIZ = Path(__file__).resolve().parents[1]

ZIP_SUPERBLT = {
    "WSOCK32.dll": b"MZ superblt",
    "WSOCK32.dll.sig": b"assinatura do atualizador",
    "README.txt": "copie a WSOCK32.dll para a pasta do jogo",
    "epic-step-1.png": b"png",
    "epic-step-2.png": b"png",
}


def _jogo(tmp_path: Path, exe: str = "PAYDAY2.exe", definicao=PD2) -> JogoInstalado:
    raiz = tmp_path / "PAYDAY 2"
    (raiz / "assets").mkdir(parents=True)
    (raiz / exe).write_bytes(b"exe")
    return JogoInstalado(definicao, raiz, Loja.STEAM)


def _importar(tmp_path: Path, arquivos: dict[str, bytes | str], nome: str = "mod.zip"):
    biblioteca = tmp_path / "biblioteca"
    biblioteca.mkdir(exist_ok=True)
    return leitor_pacote.importar(criar_zip(tmp_path / nome, arquivos), biblioteca, regras=REGRAS)


def _caminhos(pacote) -> set[str]:
    return {a for addon in pacote.addons for a in addon.arquivos}


# ---- catálogo e detecção -------------------------------------------------------------------
def test_entrada_do_catalogo():
    assert PD2.motor == Motor.DIESEL and not PD2.usa_reframework
    assert PD2.executaveis == ("payday2.exe",) and PD2.nome == "PAYDAY 2"
    assert PD2_LEGACY.executaveis == ("payday2_win32_release.exe",) and PD2_LEGACY.nome == "PAYDAY 2 (legacy)"
    assert PD2.steam_appid == PD2_LEGACY.steam_appid == 218620
    # Mesmas regras de mod nas duas; só id, nome e exe mudam.
    assert seguranca.regras_do_jogo(PD2_LEGACY) == REGRAS
    assert catalogo.serie("payday2") == catalogo.serie("payday2_legacy") == "PAYDAY"
    assert REGRAS.raiz_permitida == frozenset() and REGRAS.pastas_de_dll == ()  # nada solto na raiz, nenhuma DLL


@pytest.mark.parametrize(
    ("exes", "esperado"),
    [
        (["PAYDAY2.exe"], "payday2"),
        (["payday2_win32_release.exe"], "payday2_legacy"),
        # Sobra do branch antigo junto do exe novo: vence o 64-bit, seja qual for a ordem no disco.
        (["payday2_win32_release.exe", "PAYDAY2.exe"], "payday2"),
        (["PAYDAY2.exe", "payday2_win32_release.exe"], "payday2"),
    ],
)
def test_detecta_as_duas_versoes(tmp_path, exes, esperado):
    biblioteca = tmp_path / "Steam"
    pasta = biblioteca / "steamapps" / "common" / "PAYDAY 2"
    pasta.mkdir(parents=True)
    for exe in exes:
        (pasta / exe).write_bytes(b"exe")
    achados = detector.detectar(raizes_xbox=[], bibliotecas_steam=[biblioteca], pastas_epic=[], pastas_gog=[])
    assert [(j.definicao.id, j.pasta) for j in achados] == [(esperado, pasta)]


# ---- regras de pasta -----------------------------------------------------------------------
@pytest.mark.parametrize(
    ("rel", "categoria"),
    [
        ("assets/mod_overrides/Skin/units/arma.texture", seguranca.Categoria.DADOS),
        ("mods/WolfHUD/mod.txt", seguranca.Categoria.DADOS),
        ("mods/WolfHUD/lua/hud.lua", seguranca.Categoria.SCRIPT),
        ("maps/Heist/main.xml", seguranca.Categoria.DADOS),
        ("mods/Plugin/plugin.dll", seguranca.Categoria.BLOQUEADO),  # plugin nativo do SuperBLT: recusado
        ("WSOCK32.dll", seguranca.Categoria.RAIZ_PROIBIDA),  # o carregador só entra pela aba Frameworks
        ("assets/all_1.bundle", seguranca.Categoria.FORA_DA_PASTA_DE_MOD),  # arquivo do jogo
        ("mods/x/instalar.bat", seguranca.Categoria.BLOQUEADO),
    ],
)
def test_classificacao(rel, categoria):
    assert seguranca.classificar(rel, REGRAS) == categoria


def test_pacote_montado_do_jeito_certo(tmp_path):
    pacote = _importar(
        tmp_path,
        {
            "mods/WolfHUD/mod.txt": "{}",
            "mods/WolfHUD/lua/hud.lua": "x",
            "assets/mod_overrides/Skin/units/a.texture": b"t",
        },
    )
    assert _caminhos(pacote) == {
        "mods/WolfHUD/mod.txt",
        "mods/WolfHUD/lua/hud.lua",
        "assets/mod_overrides/Skin/units/a.texture",
    }


@pytest.mark.parametrize(
    ("arquivos", "esperado"),
    [
        # mod Lua "só a pasta", com subpasta assets/ dentro (o mod.txt vence a marca de raiz)
        (
            {"WolfHUD/mod.txt": "{}", "WolfHUD/assets/guis/x.texture": b"t", "LEIA.txt": "x"},
            {"mods/WolfHUD/mod.txt", "mods/WolfHUD/assets/guis/x.texture"},
        ),
        # embrulhado numa pasta a mais
        ({"WolfHUD-master/WolfHUD/mod.txt": "{}"}, {"mods/WolfHUD/mod.txt"}),
        # skin de mod_overrides "só a pasta"
        ({"Minha Skin/units/arma.texture": b"t"}, {"assets/mod_overrides/Minha Skin/units/arma.texture"}),
        # mapa do BeardLib vai para maps/, outro mod do BeardLib para mods/
        ({"Banco/main.xml": '<table name="Banco"><level id="banco"/></table>'}, {"maps/Banco/main.xml"}),
        ({"Armas/main.xml": '<table name="Armas"><AddFiles/></table>'}, {"mods/Armas/main.xml"}),
        # vários mods num zip só
        (
            {"A/mod.txt": "{}", "B/units/x.model": b"m"},
            {"mods/A/mod.txt", "assets/mod_overrides/B/units/x.model"},
        ),
    ],
)
def test_pasta_solta_vai_para_a_pasta_de_mod_certa(tmp_path, arquivos, esperado):
    assert _caminhos(_importar(tmp_path, arquivos)) == esperado


def test_mod_txt_na_raiz_do_zip_usa_o_nome_do_zip(tmp_path):
    pacote = _importar(tmp_path, {"mod.txt": "{}", "lua/a.lua": "x"}, nome="Mod Bonito.zip")
    assert _caminhos(pacote) == {"mods/Mod Bonito/mod.txt", "mods/Mod Bonito/lua/a.lua"}


@pytest.mark.parametrize(
    "arquivos",
    [
        {"A/mod.txt": "{}", "B/coisa.bin": b"?"},  # uma pasta sem cara de mod: nada muda, recusa
        {"Pasta/arquivo.bin": b"?"},
        {"Mod/mod.txt": "{}", "x/Mod/mod.txt": "{}"},  # dois mods iguais em níveis diferentes: dúvida
    ],
)
def test_duvida_nao_e_mexida_e_recusa(tmp_path, arquivos):
    with pytest.raises(ModManagerErro):
        _importar(tmp_path, arquivos)
    assert not [p for p in (tmp_path / "biblioteca").iterdir() if not p.name.startswith(".")]


def test_basemod_e_carregador_nao_entram_como_mod(tmp_path):
    with pytest.raises(PacoteBloqueadoErro, match="SuperBLT"):
        _importar(tmp_path, {"base/mod.txt": "{}", "base/base.lua": "x"})  # vira mods/base/
    with pytest.raises(PacoteBloqueadoErro):
        _importar(tmp_path, {"WSOCK32.dll": b"MZ", "mods/x/mod.txt": "{}"})


@pytest.mark.parametrize(
    ("nome", "esperado"),
    [
        ("Mod Bonito", "Mod Bonito"),
        ("Mod: ruim", "meu-mod"),
        ("CON", "meu-mod"),
        ("nome.", "meu-mod"),
        ("..", "meu-mod"),
    ],
)
def test_nome_de_pasta_seguro_no_windows(nome, esperado):
    assert leitor_pacote._nome_de_pasta(nome, "Meu Mod") == esperado


def test_mods_e_maps_sozinhas_nao_acusam_payday_em_outro_jogo():
    re4 = catalogo.por_id("re4")
    assert reconhecer.de_outro_jogo(["Pacote/mods/coisa.txt", "Pacote/maps/x.bin"], re4) is None
    assert reconhecer.de_outro_jogo(["Skin/assets/mod_overrides/Skin/a.texture"], re4) == "PAYDAY 2"


def test_previa_avisa_lua_que_acessa_internet(tmp_path):
    lua = tmp_path / "a.lua"
    lua.write_bytes(b'dohttpreq("https://exemplo", function() end)\nblt.load_native("x.dll")')
    assert set(analise._sinais_lua(lua)) == {"pode acessar a internet", "pode carregar DLL"}


# ---- SuperBLT --------------------------------------------------------------------------------
# Basemod falso, com a mesma forma do zip que o GitHub monta para um commit ("<projeto>-<commit>/...").
BASEMOD = {"mod.txt": "{}", "base.lua": "-- base", "wren/base.wren": "// wren", "LICENSE.md": "MIT"}


def test_lista_do_basemod_e_do_commit_fixado():
    """A lista em recursos/ é do commit que o framework baixa (veja ferramentas/basemod_superblt.py)."""
    lista = frameworks.lista_extra(SBLT)
    assert {"mod.txt", "base.lua", "LICENSE.md", "wren/base.wren"} <= set(lista) and len(lista) == 87
    assert not any(Path(r).suffix.lower() in (".dll", ".exe", ".asi") for r in lista)
    cabecalho = (RAIZ / "recursos" / "superblt-basemod.sha256").read_text(encoding="utf-8")
    assert "commit %s" % SBLT.extra_commit in cabecalho
    assert SBLT.url_extra == (
        "https://github.com/diesel-modding/PAYDAY2-SuperBLT-Lua/archive/21d14bc42a5792f71275a8501e317378e71ed81f.zip"
    )
    assert not (RAIZ / "recursos" / "superblt-basemod").exists()  # nenhum arquivo de terceiros no repositório


@pytest.fixture
def lista_falsa(tmp_path, monkeypatch):
    """Lista de SHA-256 do basemod falso, no lugar da de verdade."""
    pasta = tmp_path / "recursos"
    pasta.mkdir()
    linhas = ["# teste"] + [
        "%s  %s" % (hashlib.sha256(c.encode()).hexdigest(), rel) for rel, c in sorted(BASEMOD.items())
    ]
    (pasta / SBLT.extra_lista).write_text("\n".join(linhas) + "\n", encoding="utf-8")
    monkeypatch.setattr(recursos, "pasta", lambda: pasta)
    return pasta / SBLT.extra_lista


def _zip_basemod(tmp_path: Path, arquivos: dict[str, str] | None = None, topo: str | None = None) -> bytes:
    topo = topo or "PAYDAY2-SuperBLT-Lua-%s" % SBLT.extra_commit
    conteudo = {"%s/%s" % (topo, rel): c for rel, c in (arquivos or BASEMOD).items()}
    return criar_zip(tmp_path / "basemod.zip", conteudo).read_bytes()


@pytest.mark.parametrize("estrago", ["lista", "nao_utf8", "vazia"])
def test_lista_estragada_nao_instala(lista_falsa, estrago):
    if estrago == "lista":
        lista_falsa.write_text("isso não é uma lista\n", encoding="utf-8")
    elif estrago == "nao_utf8":  # bytes que não são UTF-8 (ex.: lista salva em cp1252 no Windows)
        lista_falsa.write_bytes("não".encode("cp1252"))
    else:
        lista_falsa.write_text("# só comentário\n", encoding="utf-8")
    with pytest.raises(PacoteBloqueadoErro, match="estragada"):
        frameworks.lista_extra(SBLT)


@pytest.mark.parametrize("nome", ["SuperBLT-4.0.6-beta.zip", "SuperBLT-4.1.zip"])
def test_nomes_de_zip(nome):
    assert frameworks.re.fullmatch(SBLT.asset, nome)


@pytest.mark.parametrize("nome", ["SuperBLT-4.0.6-beta.zip\n", "WSOCK32.pdb", "SuperBLT-nightly.zip"])
def test_nomes_de_zip_recusados(nome):
    assert not frameworks.re.fullmatch(SBLT.asset, nome)


def _download(dados: bytes, nome: str = "SuperBLT-4.0.6-beta.zip") -> Download:
    return Download(
        nome=nome,
        url="https://github.com/%s/releases/download/4.0.6-beta/%s" % (SBLT.repositorio, nome),
        tamanho=len(dados),
        repositorio=SBLT.repositorio,
        versao="4.0.6-beta",
        sha256=hashlib.sha256(dados).hexdigest(),
    )


@pytest.fixture
def mm_pd2(tmp_path, monkeypatch, lista_falsa):
    jogo = _jogo(tmp_path)
    arm = Armazenamento(tmp_path / "dados")
    arm.salvar_jogos([jogo])
    servidos: dict[str, bytes] = {SBLT.url_extra: _zip_basemod(tmp_path)}
    pedidos: list[str] = []

    def baixar_arquivo(url, destino, teto, progresso=None, abrir=None):
        pedidos.append(url)
        assert len(servidos[url]) <= teto
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(servidos[url])
        return destino

    monkeypatch.setattr(frameworks.rede, "baixar_arquivo", baixar_arquivo)

    def oficial(arquivos: dict | None = None, basemod: bytes | None = None) -> Download:
        dados = criar_zip(tmp_path / "sblt.zip", arquivos or ZIP_SUPERBLT).read_bytes()
        d = _download(dados)
        servidos[d.url] = dados
        if basemod is not None:
            servidos[SBLT.url_extra] = basemod
        return d

    mm = ModManager(arm)
    mm.pedidos = pedidos  # para os testes conferirem de onde baixou
    return mm, jogo, oficial


def test_instala_dll_e_basemod_confere_e_desinstala(mm_pd2):
    mm, jogo, oficial = mm_pd2
    mm.baixar_e_instalar_framework(jogo, "superblt", oficial())
    assert (jogo.pasta / "WSOCK32.dll").read_bytes() == b"MZ superblt"
    assert (jogo.pasta / "WSOCK32.dll.sig").is_file()
    assert not (jogo.pasta / "README.txt").exists() and not (jogo.pasta / "epic-step-1.png").exists()
    base = jogo.pasta / "mods" / "base"
    assert {p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()} == set(BASEMOD)
    assert (base / "base.lua").read_text() == "-- base"
    assert mm.pedidos[-1] == SBLT.url_extra  # só do GitHub, do commit fixado
    assert not list((jogo.pasta.parent / "dados").rglob("downloads/*.zip"))  # os dois zips foram apagados
    linha = mm.frameworks(jogo)[0]
    assert (linha.situacao, linha.versao_instalada, linha.suspenso) == (frameworks.CONFERIDO, "4.0.6-beta", "")
    assert mm.situacao(jogo) == [] and mm.mods_instalados(jogo) == []  # não aparece como mod

    mm.desinstalar_framework(jogo, "superblt")
    assert not (jogo.pasta / "WSOCK32.dll").exists() and not base.exists()
    assert mm.frameworks(jogo)[0].situacao == frameworks.AUSENTE


@pytest.mark.parametrize(
    "extra",
    [
        {"IPHLPAPI.dll": b"MZ"},  # DLL fora da lista exata
        {"mods/base/base.lua": "outro basemod"},  # não mistura com a cópia conferida
        {"mods/Outro/mod.txt": "{}"},  # mod escondido no zip do framework
        {"instalar.bat": "x"},
    ],
)
def test_zip_com_algo_a_mais_e_recusado(mm_pd2, extra):
    mm, jogo, oficial = mm_pd2
    with pytest.raises(PacoteBloqueadoErro):
        mm.baixar_e_instalar_framework(jogo, "superblt", oficial({**ZIP_SUPERBLT, **extra}))
    assert not (jogo.pasta / "WSOCK32.dll").exists() and not (jogo.pasta / "mods").exists()


@pytest.mark.parametrize(
    "basemod",
    [
        {**BASEMOD, "base.lua": "os.execute('calc')"},  # arquivo alterado
        {**BASEMOD, "extra.lua": "x"},  # arquivo a mais
        {k: v for k, v in BASEMOD.items() if k != "mod.txt"},  # arquivo a menos
    ],
)
def test_basemod_diferente_do_commit_nao_instala(mm_pd2, tmp_path, basemod):
    mm, jogo, oficial = mm_pd2
    with pytest.raises(PacoteBloqueadoErro, match="não conferem"):
        mm.baixar_e_instalar_framework(jogo, "superblt", oficial(basemod=_zip_basemod(tmp_path, basemod)))
    assert not (jogo.pasta / "WSOCK32.dll").exists() and not (jogo.pasta / "mods").exists()


def test_basemod_de_outro_commit_nao_instala(mm_pd2, tmp_path):
    mm, jogo, oficial = mm_pd2
    with pytest.raises(PacoteBloqueadoErro, match="não conferem"):
        mm.baixar_e_instalar_framework(jogo, "superblt", oficial(basemod=_zip_basemod(tmp_path, topo="x-" + "0" * 40)))


@pytest.mark.parametrize("definicao", [PD2_LEGACY, PD2], ids=["legacy", "trocou-de-branch"])
def test_versao_antiga_32_bit_nao_instala_o_superblt_64(tmp_path, definicao):
    # "trocou-de-branch": salvo como PAYDAY 2 e a pasta virou 32-bit; vale o exe no disco, não o id.
    jogo = _jogo(tmp_path, exe="payday2_win32_release.exe", definicao=definicao)
    arm = Armazenamento(tmp_path / "dados")
    arm.salvar_jogos([jogo])
    mm = ModManager(arm)
    linha = mm.frameworks(jogo)[0]
    assert "32-bit" in linha.suspenso
    assert linha.link == "https://superblt.znix.xyz/#legacy-branch-32-bit-payday-2"
    assert widgets.link_permitido(linha.link)
    with pytest.raises(ModManagerErro, match="32-bit"):
        mm.framework_ultima_versao(jogo, "superblt")
    with pytest.raises(ModManagerErro, match="32-bit"):
        mm.baixar_e_instalar_framework(jogo, "superblt", _download(b"zip"))


def test_superblt_64_mostra_o_github_e_nao_o_site_do_32(mm_pd2):
    mm, jogo, _ = mm_pd2
    linha = mm.frameworks(jogo)[0]
    assert not linha.suspenso and not linha.link


def test_link_do_framework_so_https():
    fw = frameworks.FRAMEWORKS["payday2"][0]
    for ruim in ("http://superblt.znix.xyz/", "https://", "javascript:alert(1)"):
        with pytest.raises(ValueError, match="link"):
            dataclasses.replace(fw, link_sem_executavel=ruim)
    with pytest.raises(ValueError, match="link"):  # link sem exe para conferir não faz sentido
        dataclasses.replace(fw, executavel="", motivo_sem_executavel="", link_sem_executavel=fw.link_sem_executavel)
    assert frameworks.FRAMEWORKS["payday2_legacy"] == frameworks.FRAMEWORKS["payday2"]


def test_mod_lua_sem_superblt_aparece_no_diagnostico(mm_pd2, tmp_path):
    mm, jogo, _ = mm_pd2
    mm.importar(jogo, criar_zip(tmp_path / "wolf.zip", {"WolfHUD/mod.txt": "{}", "WolfHUD/a.lua": "x"}))
    (chave,) = [s.chave for s in mm.situacao(jogo)]
    assert mm.aplicar(jogo, mm.prever(jogo, [chave], [])).feitos
    assert (jogo.pasta / "mods" / "WolfHUD" / "mod.txt").is_file()
    erro = next(v for v in mm.verificar(jogo) if v.gravidade == Gravidade.ERRO)
    assert "SuperBLT" in erro.detalhe and "wolf" in erro.detalhe.lower()


def test_zip_do_commit_so_de_hosts_do_github():
    rede = frameworks.rede
    rede.conferir_url(SBLT.url_extra)
    rede.conferir_url("https://codeload.github.com/diesel-modding/PAYDAY2-SuperBLT-Lua/zip/" + SBLT.extra_commit)
    with pytest.raises(ModManagerErro):
        rede.conferir_url("https://api.modworkshop.net/mods/58345/download")  # de onde o SuperBLT baixaria


# ---- nome, autor e capa do mod.txt; categoria -------------------------------------------------
_PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 16


def test_mod_txt_da_autor_versao_descricao_e_capa(tmp_path):
    mod_txt = (
        '{"name": "WolfHUD", "author": "Kamikaze94", "version": "3.4", "description": "HUD", "image": "img/w.png"}'
    )
    pacote = _importar(tmp_path, {"WolfHUD/mod.txt": mod_txt, "WolfHUD/img/w.png": _PNG, "WolfHUD/a.lua": "x"})
    (addon,) = pacote.addons
    assert (addon.autor, addon.versao, addon.descricao) == ("Kamikaze94", "3.4", "HUD")
    assert addon.capa == addon.pasta_origem / "mods/WolfHUD/img/w.png" and addon.capa.is_file()
    assert "mods/WolfHUD/img/w.png" in addon.arquivos  # a imagem é do mod: continua sendo instalada


@pytest.mark.parametrize(
    "mod_txt",
    ['{"image": "../../fora.png"}', '{"image": "C:/x.png"}', "não é json", '["lista"]', '{"image": 5}'],
)
def test_mod_txt_ruim_nao_quebra_e_capa_cai_no_nome_padrao(tmp_path, mod_txt):
    pacote = _importar(tmp_path, {"M/mod.txt": mod_txt, "M/preview.jpg": b"jpg", "M/a.lua": "x"})
    (addon,) = pacote.addons
    assert addon.capa == addon.pasta_origem / "mods/M/preview.jpg"
    assert addon.autor == ""


def test_mod_de_arquivos_sem_imagem_fica_sem_capa(tmp_path):
    (addon,) = _importar(tmp_path, {"Skin/units/arma.texture": b"t"}).addons
    assert addon.capa is None


@pytest.mark.parametrize(
    ("arquivos", "categoria"),
    [
        (["mods/WolfHUD/mod.txt", "mods/WolfHUD/a.lua"], "scripts"),
        (["assets/mod_overrides/Skin/units/arma.texture"], "texturas"),
        (["assets/mod_overrides/Skin/units/arma.model", "assets/mod_overrides/Skin/units/arma.texture"], "modelos"),
        (["assets/mod_overrides/Voz/soundbanks/x.stream"], "sons"),
        (["assets/mod_overrides/Tr/strings/pt.strings"], "textos"),
        (["r6/scripts/mod/a.reds"], "scripts"),  # Cyberpunk
        (["red4ext/plugins/x/x.dll"], "scripts"),
        (["archive/pc/mod/roupa.archive"], "outros"),
        (["bin/x64/version.dll"], "outros"),  # DLL fora de pasta de plugin não vira "script"
    ],
)
def test_categoria_vale_para_outros_motores(arquivos, categoria):
    from bestafera_modmanager.nucleo import categorias

    assert categorias.deduzir(arquivos).value == categoria
