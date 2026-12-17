"""Integridade do catálogo de jogos.

Cada linha do catálogo vira nome de pasta (o id entra em JogoInstalado.chave), decide qual
arquivo da pasta do jogo é aberto (executáveis) e qual zip do REFramework serve para ele
(prefixo). Um erro de digitação numa linha nova não pode virar pasta com nome reservado do
Windows, exe ambíguo entre dois jogos ou zip de um jogo instalado em outro.
"""

import re
from pathlib import Path

import pytest

from bestafera_modmanager.dominio import catalogo
from bestafera_modmanager.dominio.modelos import JogoInstalado, Loja, Motor
from bestafera_modmanager.infra.arquivos import normalizar_relativo
from bestafera_modmanager.nucleo import detector
from bestafera_modmanager.nucleo.reframework import serve_para

JOGOS = catalogo.JOGOS
_ID = re.compile(r"^[a-z][a-z0-9_]{1,23}$")
_PREFIXO = re.compile(r"^[A-Z0-9_]{2,16}$")


def test_ids_unicos_e_seguros_como_nome_de_pasta():
    ids = [j.id for j in JOGOS]
    assert len(ids) == len(set(ids))
    for jogo_id in ids:
        assert _ID.match(jogo_id), jogo_id
        assert normalizar_relativo(jogo_id) == jogo_id  # recusa con, nul, com1...
        assert jogo_id != "reframework"


def test_executaveis_sao_nomes_simples_e_nao_se_repetem():
    vistos: dict[str, str] = {}
    for jogo in JOGOS:
        assert jogo.executaveis, jogo.id
        for exe in jogo.executaveis:
            assert exe == exe.lower(), exe  # por_executavel compara em minúsculas
            assert exe.endswith(".exe") and len(exe) <= 64, exe
            assert normalizar_relativo(exe) == exe and "/" not in exe, exe  # só o nome, nunca caminho
            assert exe not in vistos, "%s em %s e %s" % (exe, vistos.get(exe), jogo.id)
            vistos[exe] = jogo.id


def test_appids_da_steam_unicos_e_validos():
    # Versões do mesmo jogo (catalogo.VERSOES) repetem o appid do principal de propósito.
    por_id = {j.id: j for j in JOGOS}
    for versao, principal in catalogo.VERSOES.items():
        assert principal not in catalogo.VERSOES and por_id[versao].steam_appid == por_id[principal].steam_appid
    appids = [j.steam_appid for j in JOGOS if j.steam_appid is not None and j.id not in catalogo.VERSOES]
    assert len(appids) == len(set(appids))
    assert all(type(a) is int and 0 < a < 2**31 for a in appids)


def test_prefixos_do_reframework_nao_se_confundem():
    jogos = [j for j in JOGOS if j.usa_reframework]
    prefixos = [j.prefixo_reframework for j in jogos]
    assert all(_PREFIXO.match(p) for p in prefixos), prefixos
    assert len({p.lower() for p in prefixos}) == len(prefixos)
    instalados = [JogoInstalado(j, Path("C:/jogos") / j.id, Loja.STEAM) for j in jogos]
    for dono in instalados:
        for zip_antigo in (
            dono.definicao.prefixo_reframework + ".zip",
            dono.definicao.prefixo_reframework + "_TDB70.zip",
        ):
            servidos = [j.id for j in instalados if serve_para(zip_antigo, j)]
            assert servidos == [dono.id], (zip_antigo, servidos)


@pytest.mark.parametrize("jogo", [j for j in JOGOS if j.motor == Motor.RE_ENGINE], ids=lambda j: j.id)
def test_zip_universal_serve_para_todo_jogo_do_re_engine(jogo):
    assert serve_para("REFramework.zip", JogoInstalado(jogo, Path("C:/jogo"), Loja.STEAM))


@pytest.mark.parametrize(
    ("pasta", "exe", "esperado"),
    [
        ("Dragons Dogma 2", "DD2.exe", "dd2"),
        ("MonsterHunterWilds", "MonsterHunterWilds.exe", "mhwilds"),
        ("Devil May Cry 5", "DevilMayCry5.exe", "dmc5"),
        ("RESIDENT EVIL requiem BIOHAZARD requiem", "re9.exe", "re9"),
        ("Onimusha Way of the Sword", "OnimushaWOTS.exe", "onimusha_wots"),
    ],
)
def test_detecta_jogos_novos_na_biblioteca_steam(tmp_path, pasta, exe, esperado):
    steam = tmp_path / "Steam"
    alvo = steam / "steamapps" / "common" / pasta
    alvo.mkdir(parents=True)
    (alvo / exe).write_bytes(b"x")
    jogos = detector.detectar([], [steam], [], [])
    assert [(j.id, j.loja) for j in jogos] == [(esperado, Loja.STEAM)]


def test_exe_parecido_nao_vira_jogo(tmp_path):
    """A comparação é pelo nome exato: um 'dd2_launcher.exe' ou 're9demo.exe' não é o jogo."""
    pasta = tmp_path / "Outro"
    pasta.mkdir()
    (pasta / "dd2_launcher.exe").write_bytes(b"x")
    (pasta / "re9demo.exe").write_bytes(b"x")
    assert detector.detectar([tmp_path], [], [], []) == []


def test_series_so_com_ids_do_catalogo_e_sem_repetir():
    ids = [jogo_id for _, grupo in catalogo.SERIES for jogo_id in grupo]
    assert len(ids) == len(set(ids))
    assert set(ids) <= {j.id for j in JOGOS}
    assert catalogo.serie("re4") == "Resident Evil" and catalogo.serie("dmc5") == ""
    assert catalogo.ordem_da_serie("dmc5") == len(catalogo.SERIES)
