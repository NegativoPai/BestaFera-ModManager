"""Perfis, detecção, diagnóstico, log, REFramework e lançador."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import criar_zip

from bestafera_modmanager.dominio.modelos import Gravidade, Loja
from bestafera_modmanager.nucleo import detector, lancador, leitor_log, reframework


def test_perfil_troca_addons(mm, jogo, zip_modinfo, pasta_jogo):
    mm.importar(jogo, zip_modinfo)
    ch = {s.addon.nome: s.chave for s in mm.situacao(jogo)}
    mm.instalar(jogo, ch["BESTA FERA SCRIPT"])
    mm.instalar(jogo, ch["Hitkill"])
    mm.salvar_perfil(jogo, "zoeira")
    mm.desinstalar(jogo, ch["Hitkill"])
    mm.salvar_perfil(jogo, "limpo")

    plano = mm.prever_perfil(jogo, "zoeira")
    assert [(i.chave, i.acao.value) for i in plano.itens] == [(ch["Hitkill"], "instalar")]
    res = mm.aplicar(jogo, plano)
    assert res.feitos == ["Hitkill"] and not res.falhas
    assert (pasta_jogo / "reframework/autorun/besta_hitkill.lua").exists()
    res = mm.aplicar(jogo, mm.prever_perfil(jogo, "limpo"))
    assert res.feitos == ["Hitkill"] and not (pasta_jogo / "reframework/autorun/besta_hitkill.lua").exists()
    assert [p.nome for p in mm.listar_perfis(jogo)] == ["limpo", "zoeira"]


def test_detecta_game_pass_e_steam(tmp_path):
    xbox = tmp_path / "XboxGames"
    (xbox / "RESIDENT EVIL 2" / "Content").mkdir(parents=True)
    (xbox / "RESIDENT EVIL 2" / "Content" / "re2.exe").write_bytes(b"x")
    (xbox / "RESIDENT EVIL 2" / "Content" / "MicrosoftGame.config").write_text("x")
    (xbox / "Outro Jogo").mkdir()
    steam = tmp_path / "Steam"
    (steam / "steamapps" / "common" / "RE3").mkdir(parents=True)
    (steam / "steamapps" / "common" / "RE3" / "re3.exe").write_bytes(b"x")
    jogos = detector.detectar([xbox], [steam], [], [])
    assert [(j.id, j.loja) for j in jogos] == [("re2", Loja.GAME_PASS), ("re3", Loja.STEAM)]
    assert jogos[0].pasta.name == "Content"


def test_adicionar_pasta_acima_da_content(mm, pasta_jogo):
    jogo = mm.adicionar_jogo(pasta_jogo.parent)
    assert jogo.pasta == pasta_jogo and jogo.loja == Loja.GAME_PASS


def test_diagnostico_loose_file_loader_e_correcao(mm, jogo, pasta_jogo, tmp_path):
    (pasta_jogo / "dinput8.dll").write_bytes(b"dll")
    cfg = pasta_jogo / "re2_fw_config.txt"
    cfg.write_text("A=1\nLooseFileLoader_Enabled=false\nB=2\n")
    mm.importar(jogo, criar_zip(tmp_path / "t.zip", {"natives/STM/a.tex": b"t"}))
    mm.instalar(jogo, mm.situacao(jogo)[0].chave)
    loose = next(v for v in mm.verificar(jogo) if v.codigo == "loose")
    assert loose.gravidade == Gravidade.ERRO and loose.corrigivel
    mm.corrigir(jogo, "loose")
    assert "LooseFileLoader_Enabled=true" in cfg.read_text()
    assert all(v.codigo != "loose" for v in mm.verificar(jogo))


def test_diagnostico_jogo_atualizado(mm, jogo, pasta_jogo):
    mm.verificar(jogo)  # registra a versao atual
    (pasta_jogo / "re2.exe").write_bytes(b"exe v2")
    aviso = next(v for v in mm.verificar(jogo) if v.codigo == "atualizacao_vista")
    assert aviso.gravidade == Gravidade.AVISO
    mm.corrigir(jogo, "atualizacao_vista")
    assert all(v.codigo != "atualizacao_vista" for v in mm.verificar(jogo))


def test_diagnostico_com_exe_protegido_do_game_pass(mm, arm, jogo, pasta_jogo, monkeypatch):
    """No Game Pass o Windows não deixa ler o re2.exe: o Diagnóstico estourava com PermissionError
    desde a 0.2.1. Agora a versão é comparada pelo tamanho e pela data, e o diagnóstico diz isso."""
    import os

    from bestafera_modmanager.infra import arquivos as fs

    original = fs.hash_arquivo

    def protegido(caminho):
        if Path(caminho).name == "re2.exe":
            raise PermissionError(13, "Permission denied", str(caminho))
        return original(caminho)

    monkeypatch.setattr(fs, "hash_arquivo", protegido)
    ok = next(v for v in mm.verificar(jogo) if v.titulo == "O jogo está na mesma versão da última checagem")
    assert "Game Pass" in ok.detalhe
    assert arm.carregar_estado(jogo).hash_executavel == "sem-leitura"
    assert mm.verificar(jogo)  # de novo, sem estourar

    exe = pasta_jogo / "re2.exe"
    exe.write_bytes(b"exe v2 maior")
    os.utime(exe, ns=(10**18, 10**18))
    aviso = next(v for v in mm.verificar(jogo) if v.codigo == "atualizacao_vista")
    assert aviso.gravidade == Gravidade.AVISO
    mm.corrigir(jogo, "atualizacao_vista")
    assert all(v.codigo != "atualizacao_vista" for v in mm.verificar(jogo))


def test_diagnostico_atualizado_fora_do_re_engine_fala_dos_frameworks(tmp_path):
    from bestafera_modmanager.aplicacao import ModManager
    from bestafera_modmanager.dominio import catalogo
    from bestafera_modmanager.dominio.modelos import JogoInstalado, Loja
    from bestafera_modmanager.infra.armazenamento import Armazenamento

    raiz = tmp_path / "cp"
    (raiz / "bin" / "x64").mkdir(parents=True)
    exe = raiz / "bin" / "x64" / "cyberpunk2077.exe"  # mesmo nome do catálogo (Linux liga para maiúsculas)
    exe.write_bytes(b"v1")
    jogo = JogoInstalado(catalogo.por_id("cyberpunk2077"), raiz, Loja.STEAM)
    arm = Armazenamento(tmp_path / "dados")
    arm.salvar_jogos([jogo])
    mm = ModManager(arm)
    mm.verificar(jogo)
    exe.write_bytes(b"v2 nova")
    aviso = next(v for v in mm.verificar(jogo) if v.codigo == "atualizacao_vista")
    assert "aba Frameworks" in aviso.detalhe and "REFramework" not in aviso.detalhe
    assert mm.erros_do_log(jogo) == []


def test_diagnostico_reframework_obrigatorio_com_script(mm, jogo, zip_modinfo):
    rf = next(v for v in mm.verificar(jogo) if "REFramework" in v.titulo)
    assert rf.gravidade == Gravidade.AVISO
    mm.importar(jogo, zip_modinfo)
    mm.instalar(jogo, mm.situacao(jogo)[0].chave)
    rf = next(v for v in mm.verificar(jogo) if "REFramework" in v.titulo)
    assert rf.gravidade == Gravidade.ERRO


def test_log_separa_erros_de_script(jogo, pasta_jogo):
    (pasta_jogo / "re2_framework_log.txt").write_text(
        "[10:00] [REFramework] [info] tudo certo\n"
        "[10:01] [REFramework] [error] [Streamline] Failed to get sl.dlss_g.dll module handle\n"
        "[10:02] [REFramework] [error] [ScriptRunner] besta_x.lua:12: attempt to call a nil value\n"
        "[10:02] [REFramework] [error] [ScriptRunner] besta_x.lua:12: attempt to call a nil value\n"
    )
    erros = leitor_log.erros(jogo)
    assert len(erros) == 1 and erros[0].e_script and "besta_x.lua" in erros[0].mensagem


def test_reframework_zip_errado_recusado_sem_apagar_o_atual(mm, jogo, pasta_jogo, tmp_path):
    from bestafera_modmanager.dominio.erros import ModManagerErro

    mm.instalar_reframework_zip(jogo, criar_zip(tmp_path / "RE2.zip", {"dinput8.dll": b"dll"}))
    with pytest.raises(ModManagerErro, match="dinput8"):
        mm.instalar_reframework_zip(jogo, criar_zip(tmp_path / "x.zip", {"reframework/a.lua": "x"}))
    assert any(s.chave == "reframework/reframework" and not s.orfao for s in mm.situacao(jogo))


def test_perfil_nunca_mexe_no_reframework(mm, jogo, zip_modinfo, pasta_jogo, tmp_path):
    mm.salvar_perfil(jogo, "vanilla")  # salvo antes do REFramework existir
    mm.instalar_reframework_zip(jogo, criar_zip(tmp_path / "RE2.zip", {"dinput8.dll": b"dll"}))
    assert mm.prever_perfil(jogo, "vanilla").itens == [] and reframework.presente(jogo)


def test_gaming_root(tmp_path):
    arq = tmp_path / ".GamingRoot"
    arq.write_bytes(b"RGBX" + (1).to_bytes(4, "little") + "Jogos Xbox".encode("utf-16-le") + b"\x00\x00")
    assert detector.pastas_gaming_root(arq) == ["Jogos Xbox"]
    assert detector.pastas_gaming_root(tmp_path / "nao_existe") == []


def test_hash_publisher_oficial():
    # valor conhecido do Windows para a Microsoft (8wekyb3d8bbwe) e o do RE na Capcom
    assert (
        lancador.hash_publisher("CN=Microsoft Corporation, O=Microsoft Corporation, L=Redmond, S=Washington, C=US")
        == "8wekyb3d8bbwe"
    )
    assert lancador.hash_publisher("CN=46AF37A2-FE67-4EE8-8DC6-2F0CD870A108") == "8fty0by30jkny"


def test_app_user_model_id(tmp_path):
    (tmp_path / "appxmanifest.xml").write_text(
        '<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10">'
        '<Identity Name="F024294D.GAMEResidentEvil2biohazard2" Publisher="CN=46AF37A2-FE67-4EE8-8DC6-2F0CD870A108"/>'
        '<Applications><Application Id="re2"/></Applications></Package>'
    )
    assert lancador.app_user_model_id(tmp_path) == "F024294D.GAMEResidentEvil2biohazard2_8fty0by30jkny!re2"


# ---- Epic e GOG ----------------------------------------------------------------------------
def test_detecta_epic_pelos_manifestos_e_abre_pelo_launcher(tmp_path):
    from bestafera_modmanager.nucleo import lancador

    jogo = tmp_path / "Epic" / "RE3"
    (jogo / ".egstore").mkdir(parents=True)
    (jogo / "re3.exe").write_bytes(b"x")
    (jogo / ".egstore" / "abc.mancpn").write_text(json.dumps({"AppName": "Ruby"}))
    manifestos = tmp_path / "Manifests"
    manifestos.mkdir()
    (manifestos / "x.item").write_text(json.dumps({"InstallLocation": str(jogo), "AppName": "Ruby"}))
    jogos = detector.detectar([], [], detector.pastas_instaladas_epic(manifestos), [])
    assert [(j.id, j.loja, j.id_loja) for j in jogos] == [("re3", Loja.EPIC, "Ruby")]
    assert lancador.alvo_lancamento(jogos[0]) == "com.epicgames.launcher://apps/Ruby?action=launch&silent=true"


def test_id_da_epic_com_formato_estranho_abre_o_exe(tmp_path):
    from bestafera_modmanager.nucleo import lancador

    jogo = tmp_path / "RE3"
    (jogo / ".egstore").mkdir(parents=True)
    (jogo / "re3.exe").write_bytes(b"x")
    (jogo / ".egstore" / "a.mancpn").write_text(json.dumps({"AppName": "x?action=evil&y=/../"}))
    achado = detector.identificar_pasta(jogo)
    assert achado.loja == Loja.EPIC and achado.id_loja == ""
    assert lancador.alvo_lancamento(achado).endswith("re3.exe")


def test_detecta_gog_pela_pasta(tmp_path):
    jogo = tmp_path / "GOG Games" / "RE2"
    jogo.mkdir(parents=True)
    (jogo / "re2.exe").write_bytes(b"x")
    (jogo / "goggame-1234567890.info").write_text("{}")
    jogos = detector.detectar([], [], [], [jogo])
    assert [(j.id, j.loja, j.id_loja) for j in jogos] == [("re2", Loja.GOG, "1234567890")]


def test_loja_e_id_sobrevivem_a_gravar_e_ler(arm, tmp_path):
    from bestafera_modmanager.dominio import catalogo
    from bestafera_modmanager.dominio.modelos import JogoInstalado

    arm.salvar_jogos([JogoInstalado(catalogo.por_id("re3"), tmp_path, Loja.EPIC, "Ruby")])
    assert arm.carregar_jogos()[0].id_loja == "Ruby"
