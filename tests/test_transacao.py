"""Revisao 2: diario com hash do original, id de transacao, jogo movido e saidas de emergencia."""

from __future__ import annotations

import shutil

import pytest
from conftest import criar_zip

from bestafera_modmanager.dominio.erros import ModManagerErro, TransacaoPendenteErro
from bestafera_modmanager.infra import arquivos


class Queda(BaseException):
    """Nao e Exception: simula o processo morrendo (o instalador nao consegue desfazer)."""


def _chave(mm, jogo, nome="p"):
    return {s.addon.nome: s.chave for s in mm.situacao(jogo)}[nome]


def _preparar(mm, jogo, pasta_jogo, tmp_path, conteudo="ORIGINAL"):
    alvo = pasta_jogo / "reframework/autorun/1.lua"
    alvo.parent.mkdir(parents=True, exist_ok=True)
    alvo.write_text(conteudo)
    mm.importar(
        jogo, criar_zip(tmp_path / "p.zip", {"reframework/autorun/1.lua": "MOD", "reframework/autorun/2.lua": "MOD"})
    )
    return alvo, _chave(mm, jogo)


def test_n1_backup_pela_metade_nunca_vai_por_cima_do_original(mm, arm, jogo, pasta_jogo, tmp_path, monkeypatch):
    alvo, chave = _preparar(mm, jogo, pasta_jogo, tmp_path)
    copiar_real = arquivos.copiar

    def backup_truncado_e_cai(origem, destino):
        if "backup" in destino.parts:  # simula disco cheio: grava metade e o processo morre
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(origem.read_bytes()[:3])
            raise Queda()
        return copiar_real(origem, destino)

    monkeypatch.setattr(arquivos, "copiar", backup_truncado_e_cai)
    with pytest.raises(Queda):
        mm.instalar(jogo, chave)
    monkeypatch.setattr(arquivos, "copiar", copiar_real)

    mm.recuperar_pendencias()
    assert alvo.read_text() == "ORIGINAL"  # o backup "ORI" nao foi restaurado por cima
    assert not (pasta_jogo / "reframework/autorun/2.lua").exists()


def test_n1_original_ja_trocado_e_backup_ruim_vira_falha_sem_sobrescrever(
    mm, arm, jogo, pasta_jogo, tmp_path, monkeypatch
):
    alvo, chave = _preparar(mm, jogo, pasta_jogo, tmp_path)
    copiar_real, n = arquivos.copiar, []

    def cai_depois_do_mod(origem, destino):
        n.append(1)
        gravado = copiar_real(origem, destino)
        if len(n) == 2:
            raise Queda()
        return gravado

    monkeypatch.setattr(arquivos, "copiar", cai_depois_do_mod)
    with pytest.raises(Queda):
        mm.instalar(jogo, chave)
    monkeypatch.setattr(arquivos, "copiar", copiar_real)
    backup = next(arm.pasta_jogo(jogo).glob("backup/*/reframework/autorun/1.lua"))
    backup.write_text("CORROMPIDO")

    with pytest.raises(TransacaoPendenteErro):
        mm.instalar(jogo, chave)
    assert alvo.read_text() == "MOD" and backup.read_text() == "CORROMPIDO"
    assert arm.arquivo_diario(jogo).exists()  # continua pendente ate o usuario decidir


def test_n2_diario_que_sobrou_de_instalacao_concluida_nao_desfaz(mm, arm, jogo, pasta_jogo, tmp_path, monkeypatch):
    alvo, chave = _preparar(mm, jogo, pasta_jogo, tmp_path)
    copia = tmp_path / "diario_salvo.json"
    gravar_real = arquivos.gravar_json_atomico

    def guardar_diario(caminho, dados):
        gravar_real(caminho, dados)
        if caminho.name == "diario.json":
            shutil.copy(caminho, copia)

    monkeypatch.setattr(arquivos, "gravar_json_atomico", guardar_diario)
    mm.instalar(jogo, chave)
    monkeypatch.setattr(arquivos, "gravar_json_atomico", gravar_real)
    shutil.copy(copia, arm.arquivo_diario(jogo))  # como se o unlink final tivesse falhado

    assert mm.recuperar_pendencias() == []
    assert alvo.read_text() == "MOD" and not arm.arquivo_diario(jogo).exists()
    assert next(s for s in mm.situacao(jogo) if s.chave == chave).instalado


def test_n4_jogo_movido_leva_estado_e_backups(mm, arm, jogo, pasta_jogo, tmp_path):
    _, chave = _preparar(mm, jogo, pasta_jogo, tmp_path)
    mm.instalar(jogo, chave)
    nova = tmp_path / "D" / "XboxGames" / "RESIDENT EVIL 2" / "Content"
    nova.parent.mkdir(parents=True)
    shutil.move(str(pasta_jogo), str(nova))

    movido = mm.adicionar_jogo(nova)
    assert [j.pasta for j in mm.jogos()] == [movido.pasta]
    assert next(s for s in mm.situacao(movido) if s.chave == chave).instalado
    mm.desinstalar(movido, chave)
    assert (nova / "reframework/autorun/1.lua").read_text() == "ORIGINAL"
    assert not (nova / "reframework/autorun/2.lua").exists()


def test_n4_copia_nova_com_original_ainda_existente_nao_rouba_dados(mm, arm, jogo, pasta_jogo, tmp_path):
    _, chave = _preparar(mm, jogo, pasta_jogo, tmp_path)
    mm.instalar(jogo, chave)
    outra = tmp_path / "E" / "Content"
    shutil.copytree(pasta_jogo, outra)
    copia = mm.adicionar_jogo(outra)
    assert len(mm.jogos()) == 2
    assert not any(s.instalado for s in mm.situacao(copia))


def test_n5_esquecer_registro_nao_mexe_no_jogo_e_guarda_backup(mm, arm, jogo, pasta_jogo, tmp_path):
    alvo, chave = _preparar(mm, jogo, pasta_jogo, tmp_path)
    mm.instalar(jogo, chave)
    msg = mm.esquecer_registro(jogo, chave)
    assert alvo.read_text() == "MOD"
    assert not any(s.instalado for s in mm.situacao(jogo))
    guardado = list(arm.pasta_alterados(jogo).glob("*/backup/reframework/autorun/1.lua"))
    assert guardado and guardado[0].read_text() == "ORIGINAL" and "alterados" in msg


def test_n5_descartar_pendencia_pelo_diagnostico(mm, arm, jogo, pasta_jogo, tmp_path, monkeypatch):
    alvo, chave = _preparar(mm, jogo, pasta_jogo, tmp_path)
    copiar_real, n = arquivos.copiar, []

    def cai(origem, destino):
        n.append(1)
        gravado = copiar_real(origem, destino)
        if len(n) == 2:
            raise Queda()
        return gravado

    monkeypatch.setattr(arquivos, "copiar", cai)
    with pytest.raises(Queda):
        mm.instalar(jogo, chave)
    monkeypatch.setattr(arquivos, "copiar", copiar_real)

    pendente = [v for v in mm.verificar(jogo) if v.codigo == "descartar_diario"]
    assert pendente and pendente[0].corrigivel
    mm.corrigir(jogo, "descartar_diario")
    assert not arm.arquivo_diario(jogo).exists()
    assert list(arm.pasta_alterados(jogo).glob("*/diario.json"))
    assert alvo.read_text() == "MOD"  # descartar nunca mexe no jogo


def test_n6_jogo_desinstalado_nao_e_recriado_na_recuperacao(mm, arm, jogo, pasta_jogo, tmp_path, monkeypatch):
    _, chave = _preparar(mm, jogo, pasta_jogo, tmp_path)
    copiar_real, n = arquivos.copiar, []

    def cai(origem, destino):
        n.append(1)
        gravado = copiar_real(origem, destino)
        if len(n) == 2:
            raise Queda()
        return gravado

    monkeypatch.setattr(arquivos, "copiar", cai)
    with pytest.raises(Queda):
        mm.instalar(jogo, chave)
    monkeypatch.setattr(arquivos, "copiar", copiar_real)
    shutil.rmtree(pasta_jogo)

    avisos = mm.recuperar_pendencias()
    assert avisos and "não existe mais" in avisos[0]
    assert not pasta_jogo.exists()


def test_n7_pacote_diferente_com_mesmo_id_e_recusado(mm, jogo, tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    mm.importar(jogo, criar_zip(tmp_path / "a" / "Meu Mod!.zip", {"reframework/autorun/a.lua": "A"}))
    chave = next(s.chave for s in mm.situacao(jogo))
    mm.instalar(jogo, chave)
    with pytest.raises(ModManagerErro, match="mesmo id"):
        mm.importar(jogo, criar_zip(tmp_path / "b" / "Meu Mod#.zip", {"reframework/autorun/b.lua": "B"}))
    assert next(s for s in mm.situacao(jogo) if s.chave == chave).instalado


def test_n9_exe_com_data_nova_e_mesmo_conteudo_atualiza_assinatura(mm, arm, jogo, pasta_jogo):
    import os

    mm.verificar(jogo)
    antes = arm.carregar_estado(jogo).assinatura_executavel
    exe = pasta_jogo / "re2.exe"
    os.utime(exe, (exe.stat().st_atime, exe.stat().st_mtime + 100))
    mm.verificar(jogo)
    depois = arm.carregar_estado(jogo)
    assert depois.assinatura_executavel != antes and depois.hash_executavel
