"""Desinstalar o app: devolve os jogos ao original e só libera apagar os dados quando nada mais depende deles."""

from __future__ import annotations

import shutil
from pathlib import Path

from conftest import criar_zip

from bestafera_modmanager.__main__ import _desinstalar
from bestafera_modmanager.aplicacao import ModManager, SaidaDesinstalacao
from bestafera_modmanager.infra import instancia


def _instalar_mod(mm, jogo, pasta_jogo, tmp_path):
    original = pasta_jogo / "reframework/autorun/a.lua"
    original.parent.mkdir(parents=True, exist_ok=True)
    original.write_text("ORIGINAL")
    mm.importar(jogo, criar_zip(tmp_path / "m.zip", {"reframework/autorun/a.lua": "MOD", "natives/x.pak": "MOD"}))
    chave = mm.situacao(jogo)[0].chave
    mm.instalar(jogo, chave)
    return original


def test_sem_nada_instalado_libera_apagar_sem_perguntar(arm, mm):
    assert mm.instalado_nos_jogos() == []
    assert _desinstalar(arm, silencioso=True) == SaidaDesinstalacao.APAGAR_DADOS


def test_lista_o_que_ficou_em_cada_jogo(mm, jogo, pasta_jogo, tmp_path):
    _instalar_mod(mm, jogo, pasta_jogo, tmp_path)
    [item] = mm.instalado_nos_jogos()
    assert (item.jogo.chave, item.mods, item.reframework, item.pasta_existe) == (jogo.chave, 1, False, True)


def test_restaurar_todos_devolve_o_original_e_tira_o_mod(arm, mm, jogo, pasta_jogo, tmp_path):
    original = _instalar_mod(mm, jogo, pasta_jogo, tmp_path)
    assert original.read_text() == "MOD"
    assert _desinstalar(arm, silencioso=True) == SaidaDesinstalacao.APAGAR_DADOS
    assert original.read_text() == "ORIGINAL"
    assert not (pasta_jogo / "natives/x.pak").exists()
    assert mm.instalado_nos_jogos() == []


def test_jogo_que_sumiu_nao_segura_os_dados(arm, mm, jogo, pasta_jogo, tmp_path):
    _instalar_mod(mm, jogo, pasta_jogo, tmp_path)
    shutil.rmtree(pasta_jogo)  # o jogo foi desinstalado da loja: não há o que restaurar
    [item] = mm.instalado_nos_jogos()
    assert not item.pasta_existe
    resultado = mm.restaurar_todos()
    assert resultado.falhas == [] and resultado.restaurados == [jogo.definicao.nome]
    assert _desinstalar(arm, silencioso=True) == SaidaDesinstalacao.APAGAR_DADOS


def test_falha_ao_restaurar_mantem_os_dados(arm, mm, jogo, pasta_jogo, tmp_path, monkeypatch):
    original = _instalar_mod(mm, jogo, pasta_jogo, tmp_path)

    def jogo_aberto(*_args, **_kwargs):
        raise OSError("arquivo em uso")

    monkeypatch.setattr(ModManager, "aplicar", jogo_aberto)  # vale também para o ModManager de _desinstalar
    resultado = mm.restaurar_todos()
    assert resultado.restaurados == [] and "arquivo em uso" in resultado.falhas[0]
    assert _desinstalar(arm, silencioso=True) == SaidaDesinstalacao.MANTER_DADOS
    assert original.read_text() == "MOD"  # nada foi mexido: o backup continua valendo
    assert arm.carregar_estado(jogo).registros


def test_app_aberto_nao_libera_apagar(arm, mm, jogo, pasta_jogo, tmp_path, monkeypatch):
    _instalar_mod(mm, jogo, pasta_jogo, tmp_path)
    monkeypatch.setattr(instancia, "aberta", lambda: True)
    assert _desinstalar(arm, silencioso=True) == SaidaDesinstalacao.APP_ABERTO
    assert mm.instalado_nos_jogos()  # nada foi restaurado nem apagado


def test_idioma_escolhido_no_instalador(tmp_path):
    from bestafera_modmanager.__main__ import idioma_do_instalador

    assert idioma_do_instalador(tmp_path) is None  # sem instalador.ini (rodando do código)
    (tmp_path / "instalador.ini").write_bytes("[instalador]\r\nidioma=es_419\r\n".encode("utf-16"))
    assert idioma_do_instalador(tmp_path) == "es_419"
    (tmp_path / "instalador.ini").write_text("[instalador]\nidioma=klingon\n")
    assert idioma_do_instalador(tmp_path) is None
    (tmp_path / "instalador.ini").write_text("lixo sem seção")
    assert idioma_do_instalador(tmp_path) is None


def test_hd_desconectado_nao_conta_como_jogo_desinstalado(arm, mm, jogo, pasta_jogo, tmp_path, monkeypatch):
    _instalar_mod(mm, jogo, pasta_jogo, tmp_path)
    shutil.rmtree(pasta_jogo)
    existe_real = Path.exists
    monkeypatch.setattr(Path, "exists", lambda p: False if str(p) == pasta_jogo.anchor else existe_real(p))
    resultado = mm.restaurar_todos()
    assert resultado.restaurados == [] and pasta_jogo.anchor in resultado.falhas[0]
    assert _desinstalar(arm, silencioso=True) == SaidaDesinstalacao.MANTER_DADOS
