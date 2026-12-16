"""Cyberpunk 2077 (issue #32): só mods .archive em archive/pc/mod, com o catálogo de verdade.

O que não é .archive (CET, RED4ext, redscript, TweakXL, REDmod) é recusado com o nome certo, e
nada fica na biblioteca. Mods "só o arquivo" (roupa.archive solto no zip) vão para archive/pc/mod.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import criar_zip

from bestafera_modmanager.aplicacao import ModManager
from bestafera_modmanager.dominio import catalogo, seguranca
from bestafera_modmanager.dominio.erros import PacoteBloqueadoErro, PacoteInvalidoErro
from bestafera_modmanager.dominio.modelos import DefinicaoJogo, EstadoJogo, JogoInstalado, Loja, Motor
from bestafera_modmanager.infra.armazenamento import Armazenamento
from bestafera_modmanager.nucleo import detector, lancador, leitor_pacote, mods_de_fora

CP = catalogo.por_id("cyberpunk2077")
REGRAS = seguranca.regras_do_jogo(CP)


def _instalar_jogo(raiz: Path) -> Path:
    """Esqueleto da instalação: exe em bin/x64 e a pasta de mod vazia que o jogo já traz."""
    (raiz / "bin" / "x64").mkdir(parents=True)
    (raiz / "bin" / "x64" / "Cyberpunk2077.exe").write_bytes(b"exe")
    (raiz / "archive" / "pc" / "content").mkdir(parents=True)
    (raiz / "archive" / "pc" / "content" / "basegame_1_engine.archive").write_bytes(b"jogo")
    (raiz / "archive" / "pc" / "mod").mkdir(parents=True)
    return raiz


def _importar(tmp_path: Path, arquivos: dict[str, bytes | str], nome: str = "mod.zip"):
    biblioteca = tmp_path / "biblioteca"
    biblioteca.mkdir(exist_ok=True)
    return leitor_pacote.importar(criar_zip(tmp_path / nome, arquivos), biblioteca, regras=REGRAS)


# ---- catálogo e detecção -----------------------------------------------------------
def test_entrada_do_catalogo():
    assert CP.motor == Motor.REDENGINE and not CP.usa_reframework
    assert CP.steam_appid == 1091500
    assert REGRAS.pastas_de_mod == ("archive/pc/mod/",)
    assert not REGRAS.raiz_permitida and not REGRAS.pastas_de_dll
    assert catalogo.serie("cyberpunk2077") == ""  # sem série: vai para "Outros jogos" na lateral


def test_detecta_na_biblioteca_da_steam(tmp_path):
    raiz = _instalar_jogo(tmp_path / "Steam" / "steamapps" / "common" / "Cyberpunk 2077")
    (raiz / "bin" / "x64" / "steam_api64.dll").write_bytes(b"dll")
    (jogo,) = detector.detectar([], [tmp_path / "Steam"], [], [])
    assert (jogo.id, jogo.pasta, jogo.loja) == ("cyberpunk2077", raiz, Loja.STEAM)
    assert jogo.executavel == raiz / "bin" / "x64" / "cyberpunk2077.exe"
    assert lancador.alvo_lancamento(jogo) == "steam://rungameid/1091500"


def test_detecta_gog_pela_raiz_e_pela_pasta_do_exe(tmp_path):
    raiz = _instalar_jogo(tmp_path / "GOG Games" / "Cyberpunk 2077")
    (raiz / "goggame-1423049311.info").write_text('{"gameId": "1423049311"}')
    for pasta in (raiz, raiz / "bin" / "x64"):
        jogo = detector.identificar_pasta(pasta)
        assert (jogo.id, jogo.pasta, jogo.loja) == ("cyberpunk2077", raiz, Loja.GOG)


def test_detecta_epic_pela_raiz(tmp_path):
    raiz = _instalar_jogo(tmp_path / "Epic Games" / "Cyberpunk2077")
    (raiz / ".egstore").mkdir()
    assert detector.identificar_pasta(raiz).loja == Loja.EPIC


# ---- importação --------------------------------------------------------------------
@pytest.mark.parametrize(
    "arquivos",
    [
        {"archive/pc/mod/roupa.archive": b"a"},
        {"Roupa Nova/archive/pc/mod/roupa.archive": b"a", "Roupa Nova/LEIAME.txt": "oi"},
        {"archive/pc/mod/roupa.archive": b"a", "archive/pc/mod/roupa.xl": "x"},
    ],
)
def test_pacote_montado_do_jeito_certo(tmp_path, arquivos):
    addon = _importar(tmp_path, arquivos).addons[0]
    assert all(a.startswith("archive/pc/mod/") for a in addon.arquivos)


@pytest.mark.parametrize(
    "arquivos",
    [
        {"roupa.archive": b"a"},
        {"roupa.archive": b"a", "roupa.xl": "x", "leia-me.txt": "oi", "print.png": b"png"},
        {"Roupa Nova/roupa.archive": b"a", "Roupa Nova/readme.md": "oi"},
        {"Roupa/v2/Roupa.ARCHIVE": b"a"},
    ],
)
def test_archive_solto_vai_para_archive_pc_mod(tmp_path, arquivos):
    addon = _importar(tmp_path, arquivos).addons[0]
    esperados = sorted(
        "archive/pc/mod/" + Path(n).name for n in arquivos if Path(n).suffix.lower() in (".archive", ".xl")
    )
    assert sorted(addon.arquivos) == esperados
    for rel in addon.arquivos:  # a cópia da biblioteca já está no caminho final
        assert (addon.pasta_origem / rel).is_file()


@pytest.mark.parametrize(
    "arquivos",
    [
        {"Variante A/a.archive": b"a", "Variante B/b.archive": b"b"},  # escolher variante é com o usuário
        {"roupa.archive": b"a", "textura.dds": b"d"},  # arquivo que não é .archive nem documentação
        {"roupa.archive": b"a", "extras/b.archive": b"b"},  # subpasta ao lado do solto: não adivinha
    ],
)
def test_soltos_com_duvida_nao_sao_mexidos(tmp_path, arquivos):
    with pytest.raises((PacoteInvalidoErro, PacoteBloqueadoErro)):
        _importar(tmp_path, arquivos)
    assert not any((tmp_path / "biblioteca").iterdir())


def test_soltos_nunca_passam_por_cima_de_programa(tmp_path):
    with pytest.raises(PacoteBloqueadoErro):
        _importar(tmp_path, {"roupa.archive": b"a", "instalar.exe": b"MZ"})


@pytest.mark.parametrize(
    ("arquivos", "nome"),
    [
        ({"bin/x64/plugins/cyber_engine_tweaks/mods/x/init.lua": "x"}, "Cyber Engine Tweaks"),
        ({"version.dll": b"MZ", "bin/x64/plugins/cyber_engine_tweaks.asi": b"MZ"}, "Cyber Engine Tweaks"),
        ({"red4ext/plugins/ArchiveXL/ArchiveXL.dll": b"MZ"}, "RED4ext"),
        ({"r6/scripts/meu_mod/x.reds": "x"}, "redscript"),
        ({"r6/tweaks/x.yaml": "x"}, "TweakXL"),
        ({"mods/MeuMod/info.json": "{}", "mods/MeuMod/archives/x.archive": b"a"}, "REDmod"),
        ({"archive/pc/mod/a.archive": b"a", "r6/scripts/x.reds": "x"}, "redscript"),  # misto: recusa tudo
        ({"engine/config/platform/pc/x.ini": "x"}, "engine/config"),
    ],
)
def test_carregadores_sem_suporte_recusados_com_o_nome(tmp_path, arquivos, nome):
    with pytest.raises(PacoteBloqueadoErro, match=nome.replace("(", r"\(")):
        _importar(tmp_path, arquivos)
    assert not any((tmp_path / "biblioteca").iterdir())


def test_archive_com_modinfo_nao_e_movido(tmp_path):
    """modinfo.ini é o formato de pacote do RE Engine: aqui ele não decide nada sozinho."""
    with pytest.raises(PacoteBloqueadoErro):
        _importar(tmp_path, {"Mod/modinfo.ini": "name = x", "Mod/x.archive": b"a"})


# ---- catálogo: validação dos campos novos ------------------------------------------
@pytest.mark.parametrize(
    "campos",
    [
        {"pasta_para_soltos": "archive/pc/mod/"},  # sem extensões
        {"extensoes_soltas": (".archive",)},  # sem pasta
        {"pasta_para_soltos": "outra/", "extensoes_soltas": (".archive",)},  # não é pasta de mod
        {"pasta_para_soltos": "archive/pc/mod/", "extensoes_soltas": ("archive",)},
        {"pasta_para_soltos": "archive/pc/mod/", "extensoes_soltas": (".ARCHIVE",)},
        {"pastas_sem_suporte": (("archive/", "X"),)},  # engloba a pasta de mod
        {"pastas_sem_suporte": (("archive/pc/mod/sub/", "X"),)},  # dentro da pasta de mod
        {"pastas_sem_suporte": (("red4ext", "RED4ext"),)},
        {"pastas_sem_suporte": (("red4ext/", ""),)},
    ],
)
def test_campos_novos_validados(campos):
    with pytest.raises(ValueError):
        DefinicaoJogo("x", "X", ("x.exe",), None, Motor.REDENGINE, pastas_de_mod=("archive/pc/mod/",), **campos)


# ---- de ponta a ponta --------------------------------------------------------------
def test_instalar_e_desinstalar_archive_solto(tmp_path):
    raiz = _instalar_jogo(tmp_path / "Cyberpunk 2077")
    jogo = detector.identificar_pasta(raiz)
    arm = Armazenamento(tmp_path / "dados")
    arm.salvar_jogos([jogo])
    mm = ModManager(arm)

    (raiz / "archive/pc/mod/de_fora.archive").write_bytes(b"outro gerenciador")
    assert mods_de_fora.procurar(jogo, EstadoJogo()) == ["archive/pc/mod/de_fora.archive"]

    mm.importar(jogo, criar_zip(tmp_path / "Roupa-123-1-0-1800000000.zip", {"Roupa.archive": b"novo"}))
    (chave,) = [s.chave for s in mm.situacao(jogo)]
    plano = mm.prever(jogo, [chave], [])
    assert [a.destino for a in plano.itens[0].arquivos] == ["archive/pc/mod/Roupa.archive"]
    assert not plano.exige_confirmacao_reforcada

    assert mm.aplicar(jogo, plano).feitos
    assert (raiz / "archive/pc/mod/Roupa.archive").read_bytes() == b"novo"
    assert (raiz / "archive/pc/content/basegame_1_engine.archive").read_bytes() == b"jogo"

    mm.desinstalar(jogo, chave)
    assert not (raiz / "archive/pc/mod/Roupa.archive").exists()
    assert (raiz / "archive/pc/mod/de_fora.archive").read_bytes() == b"outro gerenciador"  # nunca mexe


def test_jogo_do_cyberpunk_nao_oferece_reframework(tmp_path):
    jogo = JogoInstalado(CP, _instalar_jogo(tmp_path / "cp"), Loja.STEAM)
    arm = Armazenamento(tmp_path / "dados")
    arm.salvar_jogos([jogo])
    titulos = [v.titulo for v in ModManager(arm).verificar(jogo)]
    assert not any("REFramework" in titulo for titulo in titulos)
