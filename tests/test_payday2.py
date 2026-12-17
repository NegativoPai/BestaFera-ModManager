"""PAYDAY 2, com o catálogo de verdade: as duas versões (64-bit atual e 32-bit antiga), mods de
arquivos em assets/mod_overrides, mods Lua em mods/ e maps/, e o SuperBLT pela aba Frameworks.

O zip falso do SuperBLT copia o layout do oficial SuperBLT-4.0.6-beta.zip (dez/2026). O basemod
(mods/base) é o de verdade que vai em recursos/, conferido pela lista de SHA-256 dele.
"""

from __future__ import annotations

import hashlib
import shutil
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

PD2 = catalogo.por_id("payday2")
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


def _jogo(tmp_path: Path, exe: str = "PAYDAY2.exe") -> JogoInstalado:
    raiz = tmp_path / "PAYDAY 2"
    (raiz / "assets").mkdir(parents=True)
    (raiz / exe).write_bytes(b"exe")
    return JogoInstalado(PD2, raiz, Loja.STEAM)


def _importar(tmp_path: Path, arquivos: dict[str, bytes | str], nome: str = "mod.zip"):
    biblioteca = tmp_path / "biblioteca"
    biblioteca.mkdir(exist_ok=True)
    return leitor_pacote.importar(criar_zip(tmp_path / nome, arquivos), biblioteca, regras=REGRAS)


def _caminhos(pacote) -> set[str]:
    return {a for addon in pacote.addons for a in addon.arquivos}


# ---- catálogo e detecção -------------------------------------------------------------------
def test_entrada_do_catalogo():
    assert PD2.motor == Motor.DIESEL and not PD2.usa_reframework
    assert PD2.executaveis == ("payday2.exe", "payday2_win32_release.exe")
    assert PD2.steam_appid == 218620
    assert REGRAS.raiz_permitida == frozenset() and REGRAS.pastas_de_dll == ()  # nada solto na raiz, nenhuma DLL


@pytest.mark.parametrize("exe", ["PAYDAY2.exe", "payday2_win32_release.exe"])
def test_detecta_as_duas_versoes(tmp_path, exe):
    biblioteca = tmp_path / "Steam"
    pasta = biblioteca / "steamapps" / "common" / "PAYDAY 2"
    pasta.mkdir(parents=True)
    (pasta / exe).write_bytes(b"exe")
    achados = detector.detectar(raizes_xbox=[], bibliotecas_steam=[biblioteca], pastas_epic=[], pastas_gog=[])
    assert [(j.definicao.id, j.pasta) for j in achados] == [("payday2", pasta)]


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
def test_lista_do_basemod_confere():
    """A cópia em recursos/ é byte a byte a da tag oficial (veja ferramentas/basemod_superblt.py)."""
    arquivos = dict(frameworks.conferir_embutido(SBLT))
    assert {"mod.txt", "base.lua", "LICENSE.md"} <= set(arquivos) and "wren/base.wren" in arquivos
    assert not any(Path(r).suffix.lower() in (".dll", ".exe", ".asi") for r in arquivos)
    linhas = (RAIZ / "recursos" / "superblt-basemod.sha256").read_text(encoding="utf-8")
    assert "commit 21d14bc42a5792f71275a8501e317378e71ed81f" in linhas


@pytest.fixture
def recursos_copia(tmp_path, monkeypatch):
    """Cópia de recursos/ para os testes que estragam o basemod sem tocar no repositório."""
    copia = tmp_path / "recursos"
    shutil.copytree(recursos.pasta() / "superblt-basemod", copia / "superblt-basemod")
    shutil.copy2(recursos.pasta() / "superblt-basemod.sha256", copia)
    monkeypatch.setattr(recursos, "pasta", lambda: copia)
    return copia


@pytest.mark.parametrize("estrago", ["alterado", "a_mais", "a_menos", "lista", "nao_utf8"])
def test_basemod_estragado_nao_instala(recursos_copia, estrago):
    pasta = recursos_copia / "superblt-basemod"
    if estrago == "alterado":
        (pasta / "base.lua").write_text("os.execute('calc')")
    elif estrago == "a_mais":
        (pasta / "extra.lua").write_text("x")
    elif estrago == "a_menos":
        (pasta / "mod.txt").unlink()
    elif estrago == "lista":
        (recursos_copia / "superblt-basemod.sha256").write_text("isso não é uma lista\n", encoding="utf-8")
    else:  # bytes que não são UTF-8 (ex.: lista salva em cp1252 no Windows)
        (recursos_copia / "superblt-basemod.sha256").write_bytes("não".encode("cp1252"))
    with pytest.raises(PacoteBloqueadoErro, match="não confere"):
        frameworks.conferir_embutido(SBLT)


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
def mm_pd2(tmp_path, monkeypatch):
    jogo = _jogo(tmp_path)
    arm = Armazenamento(tmp_path / "dados")
    arm.salvar_jogos([jogo])
    servidos: dict[str, bytes] = {}

    def baixar_arquivo(url, destino, teto, progresso=None, abrir=None):
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(servidos[url])
        return destino

    monkeypatch.setattr(frameworks.rede, "baixar_arquivo", baixar_arquivo)

    def oficial(arquivos: dict | None = None) -> Download:
        dados = criar_zip(tmp_path / "sblt.zip", arquivos or ZIP_SUPERBLT).read_bytes()
        d = _download(dados)
        servidos[d.url] = dados
        return d

    return ModManager(arm), jogo, oficial


def test_instala_dll_e_basemod_confere_e_desinstala(mm_pd2):
    mm, jogo, oficial = mm_pd2
    mm.baixar_e_instalar_framework(jogo, "superblt", oficial())
    assert (jogo.pasta / "WSOCK32.dll").read_bytes() == b"MZ superblt"
    assert (jogo.pasta / "WSOCK32.dll.sig").is_file()
    assert not (jogo.pasta / "README.txt").exists() and not (jogo.pasta / "epic-step-1.png").exists()
    base = jogo.pasta / "mods" / "base"
    original = recursos.pasta() / "superblt-basemod"
    assert (base / "mod.txt").read_bytes() == (original / "mod.txt").read_bytes()
    assert (base / "wren" / "base.wren").is_file()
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


def test_versao_antiga_32_bit_nao_instala_o_superblt_64(tmp_path):
    jogo = _jogo(tmp_path, exe="payday2_win32_release.exe")
    arm = Armazenamento(tmp_path / "dados")
    arm.salvar_jogos([jogo])
    mm = ModManager(arm)
    linha = mm.frameworks(jogo)[0]
    assert "32-bit" in linha.suspenso
    with pytest.raises(ModManagerErro, match="32-bit"):
        mm.framework_ultima_versao(jogo, "superblt")
    with pytest.raises(ModManagerErro, match="32-bit"):
        mm.baixar_e_instalar_framework(jogo, "superblt", _download(b"zip"))


def test_mod_lua_sem_superblt_aparece_no_diagnostico(mm_pd2, tmp_path):
    mm, jogo, _ = mm_pd2
    mm.importar(jogo, criar_zip(tmp_path / "wolf.zip", {"WolfHUD/mod.txt": "{}", "WolfHUD/a.lua": "x"}))
    (chave,) = [s.chave for s in mm.situacao(jogo)]
    assert mm.aplicar(jogo, mm.prever(jogo, [chave], [])).feitos
    assert (jogo.pasta / "mods" / "WolfHUD" / "mod.txt").is_file()
    erro = next(v for v in mm.verificar(jogo) if v.gravidade == Gravidade.ERRO)
    assert "SuperBLT" in erro.detalhe and "wolf" in erro.detalhe.lower()
