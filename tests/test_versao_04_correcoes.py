"""Correções e otimizações da 0.4.0 (varredura de 17/12/2026)."""

from __future__ import annotations

from conftest import criar_zip

from bestafera_modmanager.nucleo import leitor_pacote


def test_metadados_corrompidos_nao_derrubam_a_biblioteca(mm, arm, jogo, tmp_path):
    """Um .bf_pacote.json estragado (disco cheio, edição à mão) levantava ValueError e a aba
    Mods inteira parava de listar. Agora vale como metadados ausentes."""
    mm.importar(jogo, criar_zip(tmp_path / "a.zip", {"reframework/autorun/a.lua": "a"}))
    mm.importar(jogo, criar_zip(tmp_path / "b.zip", {"reframework/autorun/b.lua": "b"}))
    (arm.pasta_biblioteca(jogo) / "a" / leitor_pacote.METADADOS).write_text("{quebrado", encoding="utf-8")
    (arm.pasta_biblioteca(jogo) / "b" / leitor_pacote.METADADOS).write_text("[1, 2]", encoding="utf-8")
    assert sorted(s.pacote.id for s in mm.situacao(jogo)) == ["a", "b"]
    mm.importar(jogo, criar_zip(tmp_path / "c.zip", {"reframework/autorun/c.lua": "c"}))
    assert sorted(s.pacote.id for s in mm.situacao(jogo)) == ["a", "b", "c"]


def test_procurar_versao_anterior_nao_rele_a_biblioteca_inteira(mm, arm, jogo, tmp_path, monkeypatch):
    """No lote, cada zip relia todos os pacotes da biblioteca para achar a versão anterior
    (200 pacotes, 20 zips: 18,6 s). Com a identidade gravada, só o pacote que bate é lido."""
    for i in range(5):
        mm.importar(jogo, criar_zip(tmp_path / ("m%d.zip" % i), {"reframework/autorun/m%d.lua" % i: "x"}))
    lidos: list[str] = []
    ler = leitor_pacote.ler
    monkeypatch.setattr(leitor_pacote, "ler", lambda pasta, pid, *a, **k: lidos.append(pid) or ler(pasta, pid, *a, **k))
    modinfo = "name = Novo\nauthor = Fulano\n"
    mm.importar(jogo, criar_zip(tmp_path / "Novo.zip", {"modinfo.ini": modinfo, "reframework/autorun/n.lua": "1"}))
    assert not {"m%d" % i for i in range(5)} & set(lidos)
    # e a versão nova ainda é reconhecida pela identidade, mesmo com outro nome de arquivo
    r = mm.importar_com_novidades(
        jogo, criar_zip(tmp_path / "Novo v2.zip", {"modinfo.ini": modinfo, "reframework/autorun/n.lua": "2"})
    )
    assert r.e_atualizacao and len(mm.situacao(jogo)) == 6
