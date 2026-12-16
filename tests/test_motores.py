"""Base para jogos de outros motores (issue #31): raiz e pastas de mod por jogo, regras por motor.

Os jogos daqui são de mentira (o catálogo de verdade ainda só tem RE Engine): um com o executável
em subpasta e pasta de mod fixa, no estilo do Cyberpunk, e um Unreal com a pasta ~mods. O que
importa é a regra: fora do RE Engine, nada é gravado fora das pastas de mod do catálogo.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import criar_zip

from bestafera_modmanager.aplicacao import ModManager
from bestafera_modmanager.dominio import catalogo, seguranca
from bestafera_modmanager.dominio.erros import JogoInvalidoErro, PacoteBloqueadoErro, PacoteInvalidoErro
from bestafera_modmanager.dominio.modelos import DefinicaoJogo, EstadoJogo, JogoInstalado, Loja, Motor
from bestafera_modmanager.infra.armazenamento import Armazenamento
from bestafera_modmanager.nucleo import detector, lancador, leitor_pacote, mods_de_fora

RED = DefinicaoJogo(
    "teste_red",
    "Jogo de Teste RED",
    ("testered.exe",),
    None,
    Motor.REDENGINE,
    subpasta_executavel="bin/x64",
    pastas_de_mod=("archive/pc/mod/",),
)
UNREAL = DefinicaoJogo(
    "teste_ue",
    "Jogo de Teste Unreal",
    ("testeue-win64-shipping.exe",),
    None,
    Motor.UNREAL,
    subpasta_executavel="TesteUE/Binaries/Win64",
    pastas_de_mod=("testeue/content/paks/~mods/",),
)
REGRAS_RED = seguranca.regras_do_jogo(RED)
REGRAS_UE = seguranca.regras_do_jogo(UNREAL)


@pytest.fixture
def catalogo_de_teste(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(catalogo, "JOGOS", (*catalogo.JOGOS, RED, UNREAL))


def _instalar_red(raiz: Path, exe: bytes = b"exe") -> Path:
    pasta_exe = raiz / "bin" / "x64"
    pasta_exe.mkdir(parents=True)
    (pasta_exe / "TesteRED.exe").write_bytes(exe)  # caixa diferente do catálogo, como no Windows
    (raiz / "archive" / "pc" / "mod").mkdir(parents=True)
    return raiz


# ---- catálogo ----------------------------------------------------------------------
@pytest.mark.parametrize(
    "campos",
    [
        {"motor": Motor.UNREAL},  # fora do RE Engine sem pastas de mod: tudo ficaria liberado
        {"motor": Motor.OUTRO},
        {"motor": Motor.UNREAL, "pastas_de_mod": ("Mods/",)},  # maiúscula: a comparação é em minúsculas
        {"motor": Motor.UNREAL, "pastas_de_mod": ("mods",)},  # sem "/" no fim, "modsx/" passaria
        {"motor": Motor.UNREAL, "pastas_de_mod": ("../mods/",)},
        {"motor": Motor.UNREAL, "pastas_de_mod": ("/mods/",)},
        {"motor": Motor.UNREAL, "pastas_de_mod": ("c:/mods/",)},
        {"motor": Motor.UNREAL, "pastas_de_mod": ("a\\mods/",)},
        {"motor": Motor.UNREAL, "pastas_de_mod": ("a//mods/",)},
        {"motor": Motor.UNREAL, "pastas_de_mod": ("/",)},
        {"motor": Motor.UNREAL, "pastas_de_mod": ("mods/",), "subpasta_executavel": "../bin"},
        {"motor": Motor.UNREAL, "pastas_de_mod": ("mods/",), "subpasta_executavel": "bin/"},
        {"motor": Motor.RE_ENGINE, "pastas_de_mod": ("natives/",)},  # RE Engine tem regra própria
        {"motor": Motor.RE_ENGINE, "subpasta_executavel": "bin"},
    ],
)
def test_definicao_invalida_nem_importa(campos):
    with pytest.raises(ValueError):
        DefinicaoJogo("x", "X", ("x.exe",), None, **campos)


def test_catalogo_de_verdade_continua_valido():
    for jogo in catalogo.JOGOS:
        regras = seguranca.regras_do_jogo(jogo)
        if jogo.motor == Motor.RE_ENGINE:
            assert regras is seguranca.REGRAS_RE_ENGINE
        else:
            assert regras.pastas_de_mod and not regras.raiz_permitida
            # DLL de mod só dentro de uma pasta de mod (no Cyberpunk, red4ext/plugins/)
            assert all(any(d.startswith(m) for m in regras.pastas_de_mod) for d in regras.pastas_de_dll)


def test_regras_de_outro_motor_sao_fechadas():
    assert REGRAS_RED.pastas_de_mod == ("archive/pc/mod/",)
    assert REGRAS_RED.marcas_raiz == ("archive",)
    assert REGRAS_UE.marcas_raiz == ("testeue",)
    for regras in (REGRAS_RED, REGRAS_UE):
        assert not regras.raiz_permitida and not regras.pastas_de_dll and not regras.aceita_pak


# ---- classificação -----------------------------------------------------------------
@pytest.mark.parametrize(
    ("rel", "esperado"),
    [
        ("archive/pc/mod/roupa.archive", seguranca.Categoria.DADOS),
        ("Archive/PC/Mod/Roupa.archive", seguranca.Categoria.DADOS),
        ("archive/pc/mod/sub/x.xl", seguranca.Categoria.DADOS),
        ("archive/pc/content/basegame.archive", seguranca.Categoria.FORA_DA_PASTA_DE_MOD),  # arquivo do jogo
        ("archive/pc/modx/a.archive", seguranca.Categoria.FORA_DA_PASTA_DE_MOD),  # prefixo parecido
        ("r6/scripts/x.reds", seguranca.Categoria.FORA_DA_PASTA_DE_MOD),
        ("engine/config/platform/pc/x.ini", seguranca.Categoria.FORA_DA_PASTA_DE_MOD),  # .ini fora: recusa
        ("bin/x64/plugins/cet.dll", seguranca.Categoria.FORA_DA_PASTA_DE_MOD),
        ("archive/pc/mod/x.dll", seguranca.Categoria.BLOQUEADO),  # DLL nunca, nem dentro da pasta de mod
        ("archive/pc/mod/x.asi", seguranca.Categoria.BLOQUEADO),
        ("archive/pc/mod/x.exe", seguranca.Categoria.BLOQUEADO),
        ("dinput8.dll", seguranca.Categoria.RAIZ_PROIBIDA),  # raiz permitida é só do RE Engine
        ("version.dll", seguranca.Categoria.RAIZ_PROIBIDA),
        ("x.archive", seguranca.Categoria.RAIZ_PROIBIDA),
        ("leia-me.txt", seguranca.Categoria.DOC),
    ],
)
def test_classificar_em_outro_motor(rel, esperado):
    assert seguranca.classificar(rel, REGRAS_RED) == esperado


def test_classificar_sem_regras_continua_re_engine():
    assert seguranca.classificar("dinput8.dll") == seguranca.Categoria.NATIVO
    assert seguranca.classificar("reframework/plugins/x.dll") == seguranca.Categoria.NATIVO
    assert seguranca.classificar("archive/pc/mod/x.archive") == seguranca.Categoria.DADOS


# ---- leitura de pacote -------------------------------------------------------------
def _importar(tmp_path: Path, arquivos: dict[str, bytes | str], regras: seguranca.Regras):
    biblioteca = tmp_path / "biblioteca"
    biblioteca.mkdir(exist_ok=True)
    return leitor_pacote.importar(criar_zip(tmp_path / "mod.zip", arquivos), biblioteca, regras=regras)


def test_pacote_com_pasta_de_mod_e_embrulho(tmp_path):
    pacote = _importar(
        tmp_path, {"Meu Mod v2/archive/pc/mod/roupa.archive": b"a", "Meu Mod v2/LEIAME.txt": "oi"}, REGRAS_RED
    )
    assert pacote.addons[0].arquivos == ("archive/pc/mod/roupa.archive",)


def test_pacote_unreal_na_pasta_mods(tmp_path):
    arquivos = {"TesteUE/Content/Paks/~mods/Mod_P.%s" % ext: b"x" for ext in ("pak", "utoc", "ucas")}
    pacote = _importar(tmp_path, arquivos, REGRAS_UE)
    assert sorted(pacote.addons[0].arquivos) == sorted(a for a in arquivos)


@pytest.mark.parametrize(
    "arquivos",
    [
        {"archive/pc/mod/a.archive": b"a", "r6/scripts/x.reds": "x"},
        {"archive/pc/mod/a.archive": b"a", "engine/config/x.ini": "x"},
        {"archive/pc/mod/a.archive": b"a", "bin/x64/plugins/cyber_engine_tweaks/mods/x/init.lua": "x"},
    ],
)
def test_arquivo_fora_da_pasta_de_mod_recusa_o_pacote_inteiro(tmp_path, arquivos):
    with pytest.raises(PacoteBloqueadoErro, match="archive/pc/mod/"):
        _importar(tmp_path, arquivos, REGRAS_RED)
    assert not any((tmp_path / "biblioteca").iterdir())  # nada fica na biblioteca


@pytest.mark.parametrize(
    "arquivos",
    [
        {"archive/pc/mod/a.archive": b"a", "archive/pc/mod/x.dll": b"MZ"},
        {"archive/pc/mod/a.archive": b"a", "dinput8.dll": b"MZ"},
        {"archive/pc/mod/a.archive": b"a", "solto.archive": b"a"},
    ],
)
def test_dll_e_arquivo_na_raiz_recusam_em_outro_motor(tmp_path, arquivos):
    with pytest.raises(PacoteBloqueadoErro):
        _importar(tmp_path, arquivos, REGRAS_RED)


def test_pak_na_raiz_so_entra_no_re_engine(tmp_path):
    pacote = _importar(tmp_path, {"natives/STM/a.tex": b"a", "mod.pak": b"p"}, seguranca.REGRAS_RE_ENGINE)
    assert set(pacote.addons[0].arquivos) == {"natives/STM/a.tex", "mod.pak"}
    (tmp_path / "mod.zip").unlink()
    with pytest.raises(PacoteBloqueadoErro):  # no Unreal, .pak na raiz é só arquivo fora do lugar (#33)
        _importar(tmp_path, {"TesteUE/Content/Paks/~mods/a.pak": b"a", "b.pak": b"p"}, REGRAS_UE)


def test_pacote_sem_pasta_de_mod_explica_quais_pastas_procurou(tmp_path):
    with pytest.raises(PacoteInvalidoErro, match="archive/pc/mod/"):
        _importar(tmp_path, {"Mod/qualquer/coisa.archive": b"a"}, REGRAS_RED)


def test_pacote_do_re_engine_nao_serve_para_outro_motor(tmp_path):
    with pytest.raises(PacoteInvalidoErro):
        _importar(tmp_path, {"natives/STM/a.tex": b"a"}, REGRAS_RED)


# ---- detecção e executável ---------------------------------------------------------
def test_detecta_pela_raiz(catalogo_de_teste, tmp_path):
    raiz = _instalar_red(tmp_path / "Jogo RED")
    jogo = detector.identificar_pasta(raiz)
    assert jogo.definicao is RED and jogo.pasta == raiz
    assert jogo.pasta_executavel == raiz / "bin" / "x64"
    assert jogo.executavel == raiz / "bin" / "x64" / "testered.exe"


def test_detecta_pela_pasta_do_exe_e_devolve_a_raiz(catalogo_de_teste, tmp_path):
    raiz = _instalar_red(tmp_path / "Jogo RED")
    assert detector.identificar_pasta(raiz / "bin" / "x64").pasta == raiz


def test_exe_fora_do_caminho_do_catalogo_nao_e_o_jogo(catalogo_de_teste, tmp_path):
    """Exe com o nome certo no lugar errado: a raiz calculada seria outra pasta, então recusa."""
    pasta = tmp_path / "copia solta"
    pasta.mkdir()
    (pasta / "testered.exe").write_bytes(b"exe")
    with pytest.raises(JogoInvalidoErro):
        detector.identificar_pasta(pasta)


def test_detecta_unreal_com_subpasta_em_caixa_mista(catalogo_de_teste, tmp_path):
    raiz = tmp_path / "Teste UE"
    exe = raiz / "TesteUE" / "Binaries" / "Win64" / "TesteUE-Win64-Shipping.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"exe")
    assert detector.identificar_pasta(raiz).pasta == raiz
    assert detector.identificar_pasta(exe.parent).pasta == raiz


def test_loja_steam_pela_dll_ao_lado_do_exe(catalogo_de_teste, tmp_path):
    raiz = _instalar_red(tmp_path / "Jogo RED")
    (raiz / "bin" / "x64" / "steam_api64.dll").write_bytes(b"dll")
    assert detector.identificar_pasta(raiz).loja == Loja.STEAM


def test_varredura_da_steam_acha_jogo_com_exe_em_subpasta(catalogo_de_teste, tmp_path):
    raiz = _instalar_red(tmp_path / "Steam" / "steamapps" / "common" / "Jogo RED")
    achados = detector.detectar([], [tmp_path / "Steam"], [], [])
    assert [(j.id, j.pasta, j.loja) for j in achados] == [("teste_red", raiz, Loja.STEAM)]


def test_jogo_do_re_engine_continua_com_exe_na_raiz(pasta_jogo, jogo):
    assert jogo.pasta_executavel == pasta_jogo
    assert jogo.executavel == pasta_jogo / "re2.exe"


def test_abrir_jogo_manual_usa_o_exe_da_subpasta(tmp_path):
    jogo = JogoInstalado(RED, tmp_path, Loja.MANUAL)
    assert lancador.alvo_lancamento(jogo) == str(tmp_path / "bin" / "x64" / "testered.exe")


def test_mods_de_fora_olha_so_as_pastas_de_mod(tmp_path):
    raiz = _instalar_red(tmp_path / "Jogo RED")
    (raiz / "archive" / "pc" / "mod" / "de_outro.archive").write_bytes(b"a")
    (raiz / "archive" / "pc" / "content").mkdir(parents=True)
    (raiz / "archive" / "pc" / "content" / "basegame.archive").write_bytes(b"jogo")
    jogo = JogoInstalado(RED, raiz, Loja.STEAM)
    assert mods_de_fora.areas(jogo) == ("archive/pc/mod/",)

    assert mods_de_fora.procurar(jogo, EstadoJogo()) == ["archive/pc/mod/de_outro.archive"]


# ---- de ponta a ponta --------------------------------------------------------------
def test_importar_prever_aplicar_e_desinstalar_em_outro_motor(catalogo_de_teste, tmp_path):
    raiz = _instalar_red(tmp_path / "Jogo RED")
    jogo = detector.identificar_pasta(raiz)
    arm = Armazenamento(tmp_path / "dados")
    arm.salvar_jogos([jogo])
    mm = ModManager(arm)

    with pytest.raises(PacoteBloqueadoErro):  # pacote com DLL nem entra na biblioteca deste jogo
        mm.importar(
            jogo, criar_zip(tmp_path / "cet.zip", {"archive/pc/mod/a.archive": b"a", "bin/x64/plugins/cet.dll": b"MZ"})
        )
    mm.importar(jogo, criar_zip(tmp_path / "roupa.zip", {"archive/pc/mod/roupa.archive": b"novo"}))
    (chave,) = [s.chave for s in mm.situacao(jogo)]

    plano = mm.prever(jogo, [chave], [])
    assert [a.destino for a in plano.itens[0].arquivos] == ["archive/pc/mod/roupa.archive"]
    assert not plano.exige_confirmacao_reforcada
    assert not (raiz / "archive/pc/mod/roupa.archive").exists()  # prever não mexe no jogo

    assert mm.aplicar(jogo, plano).feitos
    assert (raiz / "archive/pc/mod/roupa.archive").read_bytes() == b"novo"
    assert not (raiz / "bin/x64/archive").exists()  # foi para a raiz, não para a pasta do exe

    mm.desinstalar(jogo, chave)
    assert not (raiz / "archive/pc/mod/roupa.archive").exists()
    assert (raiz / "archive/pc/mod").is_dir()  # a pasta do jogo continua lá
