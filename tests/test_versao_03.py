"""O que entrou na 0.3.0: desempenho da biblioteca e da prévia, atualizar mods de verdade,
conferir os arquivos dos mods por SHA-256 e desfazer a última aplicação."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from conftest import criar_zip

from bestafera_modmanager.dominio.erros import ModManagerErro
from bestafera_modmanager.dominio.modelos import ArquivoInstalado, EstadoJogo, RegistroAddon
from bestafera_modmanager.infra import arquivos
from bestafera_modmanager.nucleo import leitor_pacote


def _chave(mm, jogo, pacote: str) -> str:
    return next(s.chave for s in mm.situacao(jogo) if s.pacote.id == pacote)


def _importar_varios(mm, jogo, tmp_path: Path, n: int) -> list[str]:
    for i in range(n):
        pasta = tmp_path / ("p%d" % i)
        pasta.mkdir()
        criar_zip(pasta / ("mod%d.zip" % i), {"reframework/autorun/m%d.lua" % i: "-- %d" % i})
        mm.importar(jogo, pasta / ("mod%d.zip" % i))
    return [_chave(mm, jogo, "mod%d" % i) for i in range(n)]


# ---- desempenho (#16) --------------------------------------------------------------------------
def test_previa_le_so_os_pacotes_que_usa(mm, jogo, tmp_path, monkeypatch):
    """Antes, cada addon da prévia relia a biblioteca inteira: 3 addons x 8 pacotes = 24 leituras."""
    chaves = _importar_varios(mm, jogo, tmp_path, 8)
    lidos: list[str] = []
    ler_real = leitor_pacote.ler

    def ler_contando(pasta, pid, nome=None, **kw):
        lidos.append(pid)
        return ler_real(pasta, pid, nome, **kw)

    monkeypatch.setattr(leitor_pacote, "ler", ler_contando)
    plano = mm.prever(jogo, chaves[:3], [])
    assert not plano.impedimentos
    assert sorted(lidos) == ["mod0", "mod1", "mod2"]
    lidos.clear()
    res = mm.aplicar(jogo, plano)
    assert not res.falhas and sorted(lidos) == ["mod0", "mod1", "mod2"]


def test_pacote_recusa_o_que_listar_nao_mostraria(mm, jogo, tmp_path):
    _importar_varios(mm, jogo, tmp_path, 1)
    bib = mm._biblioteca  # teste da camada de baixo
    assert bib.pacote(jogo, "mod0").id == "mod0"
    for ruim in ("", "..", "../mod0", "mod0/..", ".importando_x", "MOD0", "mod0/reframework", "nao_existe"):
        assert bib.pacote(jogo, ruim) is None, ruim


def test_indice_donos_igual_a_dono_de():
    estado = EstadoJogo(
        registros={
            "a/a": RegistroAddon("a", "a", "A", "1", [ArquivoInstalado("reframework/autorun/X.lua", "h")]),
            "b/b": RegistroAddon("b", "b", "B", "1", [ArquivoInstalado("natives/STM/y.tex", "h")]),
        }
    )
    indice = estado.indice_donos()
    for caminho in ("REFRAMEWORK/autorun/x.LUA", "natives/stm/Y.tex", "natives/stm/z.tex"):
        assert indice.get(caminho.casefold()) == estado.dono_de(caminho)


def test_addon_aninhado_continua_separado(mm, jogo, zip_modinfo):
    """A troca da busca de modinfo.ini aninhado não pode misturar arquivos entre addons."""
    pacote = mm.importar(jogo, zip_modinfo)
    por_nome = {a.nome: set(a.arquivos) for a in pacote.addons}
    assert por_nome["BESTA FERA SCRIPT"] == {"reframework/autorun/besta_0_base.lua"}
    assert por_nome["Hitkill"] == {"reframework/autorun/besta_hitkill.lua"}
    assert por_nome["Textura"] == {"natives/STM/tex/x.tex"}


def test_copiar_devolve_o_sha256_do_que_gravou(tmp_path):
    origem = tmp_path / "a.bin"
    origem.write_bytes(b"x" * (3 * 1024 * 1024 + 7))  # mais de um bloco
    assert arquivos.copiar(origem, tmp_path / "b.bin") == hashlib.sha256(origem.read_bytes()).hexdigest()
    assert (tmp_path / "b.bin").read_bytes() == origem.read_bytes()


def test_instalar_nao_rele_o_arquivo_do_jogo_para_o_hash(mm, jogo, pasta_jogo, tmp_path, monkeypatch):
    chave = _importar_varios(mm, jogo, tmp_path, 1)[0]
    hasheados: list[Path] = []
    hash_real = arquivos.hash_arquivo
    monkeypatch.setattr(arquivos, "hash_arquivo", lambda p: (hasheados.append(Path(p)), hash_real(p))[1])
    mm.instalar(jogo, chave)
    assert not [p for p in hasheados if pasta_jogo in p.parents]  # arquivo novo: nada do jogo foi relido


def test_pacote_mudado_no_meio_da_instalacao_desfaz_tudo(mm, arm, jogo, pasta_jogo, tmp_path, monkeypatch):
    criar_zip(tmp_path / "p.zip", {"reframework/autorun/1.lua": "um", "reframework/autorun/2.lua": "dois"})
    mm.importar(jogo, tmp_path / "p.zip")
    chave = _chave(mm, jogo, "p")
    original = pasta_jogo / "reframework/autorun/2.lua"  # um original que vai para o backup e tem de voltar
    original.parent.mkdir(parents=True)
    original.write_text("original")
    copiar_real = arquivos.copiar

    def troca_a_origem_e_copia(origem: Path, destino: Path) -> str:
        if destino.name == "2.lua" and "biblioteca" in origem.parts:  # só a cópia do mod, não o desfazer
            origem.write_text("trocado por outro programa")
        return copiar_real(origem, destino)

    monkeypatch.setattr(arquivos, "copiar", troca_a_origem_e_copia)
    with pytest.raises(ModManagerErro):
        mm.instalar(jogo, chave)
    assert not (pasta_jogo / "reframework/autorun/1.lua").exists()
    assert original.read_text() == "original"
    assert not arm.arquivo_diario(jogo).exists()
    assert chave not in arm.carregar_estado(jogo).registros


# ---- atualizar mod (#17) -------------------------------------------------------------------------
def _zip_mod(destino: Path, versao: str, arquivos: dict[str, str], nome="Meu Mod", autor="Fulano") -> Path:
    conteudo = {"MeuMod/modinfo.ini": "name = %s\nauthor = %s\nversion = %s\n" % (nome, autor, versao)}
    conteudo.update({"MeuMod/" + k: v for k, v in arquivos.items()})
    return criar_zip(destino, conteudo)


@pytest.mark.parametrize(
    ("primeiro", "segundo"),
    [
        ("Meu Mod-123-1-0-1700000000.zip", "Meu Mod-123-1-1-1800000000.zip"),  # padrão do Nexus
        ("meu mod v1.zip", "MEU MOD versao nova.zip"),  # nomes livres: vale o modinfo.ini
    ],
)
def test_versao_nova_com_outro_nome_de_arquivo_e_atualizacao(mm, jogo, pasta_jogo, tmp_path, primeiro, segundo):
    mm.importar(jogo, _zip_mod(tmp_path / primeiro, "1.0", {"reframework/autorun/m.lua": "-- v1"}))
    [linha] = mm.situacao(jogo)
    mm.instalar(jogo, linha.chave)
    r = mm.importar_com_novidades(
        jogo, _zip_mod(tmp_path / segundo, "1.1", {"reframework/autorun/m.lua": "-- v2", "natives/STM/x.tex": "t"})
    )
    assert r.e_atualizacao and r.substituiu == primeiro
    [m] = r.mudancas
    assert (m.versao_antes, m.versao_depois) == ("1.0", "1.1")
    assert m.arquivos_alterados == ("reframework/autorun/m.lua",) and m.arquivos_novos == ("natives/STM/x.tex",)
    assert m.codigo_novo == ("reframework/autorun/m.lua",)
    assert "1.0 → 1.1" in r.resumo()
    [linha] = mm.situacao(jogo)  # continua UM mod, agora com atualização
    assert linha.tem_atualizacao and mm.chaves_com_atualizacao(jogo) == [linha.chave]
    plano = mm.prever_atualizacoes(jogo)
    assert not plano.impedimentos  # antes: "Conflito com outro addon" com a própria versão antiga
    assert not mm.aplicar(jogo, plano).falhas
    assert (pasta_jogo / "reframework/autorun/m.lua").read_text() == "-- v2"
    assert mm.chaves_com_atualizacao(jogo) == []


def test_mesmo_nome_de_mod_com_outro_autor_nao_mistura(mm, jogo, tmp_path):
    mm.importar(jogo, _zip_mod(tmp_path / "a.zip", "1", {"reframework/autorun/a.lua": "a"}, autor="Fulano"))
    r = mm.importar_com_novidades(
        jogo, _zip_mod(tmp_path / "b.zip", "1", {"reframework/autorun/b.lua": "b"}, autor="Ciclano")
    )
    assert not r.e_atualizacao and len({s.pacote.id for s in mm.situacao(jogo)}) == 2


def test_numero_no_fim_do_nome_nao_vira_atualizacao(mm, jogo, tmp_path):
    """Sem modinfo.ini e fora do padrão do Nexus, "Pack 2" e "Pack 3" podem ser mods diferentes."""
    mm.importar(jogo, criar_zip(tmp_path / "Pack 2.zip", {"reframework/autorun/a.lua": "a"}))
    r = mm.importar_com_novidades(jogo, criar_zip(tmp_path / "Pack 3.zip", {"reframework/autorun/b.lua": "b"}))
    assert not r.e_atualizacao and len(mm.situacao(jogo)) == 2


def test_biblioteca_antiga_sem_identidade_gravada_tambem_reconhece(mm, arm, jogo, tmp_path):
    import json

    mm.importar(jogo, _zip_mod(tmp_path / "Meu Mod-9-1-0-1700000000.zip", "1.0", {"reframework/autorun/m.lua": "1"}))
    [linha] = mm.situacao(jogo)
    meta = arm.pasta_biblioteca(jogo) / linha.pacote.id / leitor_pacote.METADADOS
    dados = json.loads(meta.read_text(encoding="utf-8"))
    del dados["identidade"]  # como gravavam as versões até a 0.2.1
    meta.write_text(json.dumps(dados), encoding="utf-8")
    r = mm.importar_com_novidades(
        jogo, _zip_mod(tmp_path / "Meu Mod-9-1-1-1800000000.zip", "1.1", {"reframework/autorun/m.lua": "2"})
    )
    assert r.e_atualizacao and len(mm.situacao(jogo)) == 1


def test_resumo_nao_vira_html_e_avisa_addon_removido(mm, jogo, tmp_path, zip_modinfo):
    mm.importar(jogo, zip_modinfo)
    sem_textura = criar_zip(
        tmp_path / "BESTA FERA SCRIPT v10.zip",
        {
            "BESTA FERA SCRIPT/modinfo.ini": "name = BESTA FERA SCRIPT\nauthor = NegativoPai\nversion = v10\n",
            "BESTA FERA SCRIPT/reframework/autorun/besta_0_base.lua": "-- base",
            "BF - Hitkill/modinfo.ini": "name = <b>Hitkill</b>\nAddonFor = BESTA FERA SCRIPT\n",
            "BF - Hitkill/reframework/autorun/besta_hitkill.lua": "-- hitkill",
        },
    )
    r = mm.importar_com_novidades(jogo, sem_textura)
    assert r.addons_removidos == ["Textura"]
    assert "<b>Hitkill</b>" in r.resumo()  # texto puro: a interface mostra como PlainText


# ---- conferir arquivos (#18) ---------------------------------------------------------------------
def _instalar_com_original(mm, jogo, pasta_jogo, tmp_path):
    original = pasta_jogo / "reframework/autorun/b.lua"
    original.parent.mkdir(parents=True)
    original.write_text("original")
    criar_zip(tmp_path / "m.zip", {"reframework/autorun/a.lua": "a", "reframework/autorun/b.lua": "mod b"})
    mm.importar(jogo, tmp_path / "m.zip")
    chave = _chave(mm, jogo, "m")
    mm.instalar(jogo, chave)
    return chave, original


def test_conferir_tudo_certo(mm, jogo, pasta_jogo, tmp_path):
    _instalar_com_original(mm, jogo, pasta_jogo, tmp_path)
    rel = mm.conferir_arquivos(jogo)
    assert rel.tudo_certo and (rel.arquivos, rel.backups) == (2, 1)
    assert "SHA-256" in rel.resumo()


def test_conferir_acha_sumido_e_alterado_e_reinstalar_conserta(mm, jogo, pasta_jogo, tmp_path):
    from bestafera_modmanager.nucleo.conferencia import Problema

    chave, original = _instalar_com_original(mm, jogo, pasta_jogo, tmp_path)
    (pasta_jogo / "reframework/autorun/a.lua").unlink()
    original.write_text("trocado por uma atualização")
    progresso: list[tuple[int, int]] = []
    rel = mm.conferir_arquivos(jogo, lambda f, t: progresso.append((f, t)))
    assert {(a.caminho, a.problema) for a in rel.achados} == {
        ("reframework/autorun/a.lua", Problema.SUMIU),
        ("reframework/autorun/b.lua", Problema.ALTERADO),
    }
    assert progresso[-1] == (2, 2) and rel.para_reinstalar == [chave]
    assert original.read_text() == "trocado por uma atualização"  # conferir não mexe em nada
    res = mm.aplicar(jogo, mm.prever_reinstalacao(jogo, rel.para_reinstalar))
    assert not res.falhas
    assert mm.conferir_arquivos(jogo).tudo_certo


def test_conferir_acha_backup_danificado_e_nao_manda_reinstalar(mm, arm, jogo, pasta_jogo, tmp_path):
    from bestafera_modmanager.nucleo.conferencia import Problema

    chave, _ = _instalar_com_original(mm, jogo, pasta_jogo, tmp_path)
    [backup] = [p for p in arm.pasta_backup(jogo, chave).rglob("*") if p.is_file()]
    backup.write_text("bit podre")
    rel = mm.conferir_arquivos(jogo)
    assert [a.problema for a in rel.achados] == [Problema.BACKUP_DANIFICADO]
    assert rel.para_reinstalar == [] and "Verificar arquivos" in rel.resumo()
    backup.unlink()
    assert [a.problema for a in mm.conferir_arquivos(jogo).achados] == [Problema.BACKUP_SUMIU]


def test_conferir_nao_le_fora_do_jogo_com_estado_adulterado(mm, arm, jogo, pasta_jogo, tmp_path, monkeypatch):
    chave, _ = _instalar_com_original(mm, jogo, pasta_jogo, tmp_path)
    estado = arm.carregar_estado(jogo)
    estado.registros[chave].arquivos[0].caminho = "../../fora.txt"
    arm.salvar_estado(jogo, estado)
    lidos: list[Path] = []
    hash_real = arquivos.hash_arquivo
    monkeypatch.setattr(arquivos, "hash_arquivo", lambda p: (lidos.append(Path(p)), hash_real(p))[1])
    mm.conferir_arquivos(jogo)
    assert lidos and all(pasta_jogo in p.parents or arm.raiz in p.parents for p in lidos)


# ---- desfazer a última aplicação (#19) ---------------------------------------------------------
def _desfazer(mm, jogo):
    volta = mm.descrever_desfazer(jogo)
    return volta, mm.aplicar_desfazer(jogo, mm.prever_desfazer(jogo, volta), volta)


def test_desfazer_volta_uma_aplicacao_por_vez(mm, jogo, pasta_jogo, tmp_path):
    a, b = _importar_varios(mm, jogo, tmp_path, 2)
    assert mm.descrever_desfazer(jogo) is None
    mm.aplicar(jogo, mm.prever(jogo, [a], []))
    mm.aplicar(jogo, mm.prever(jogo, [b], [a]))
    assert mm.mods_instalados(jogo) == [b]

    volta, res = _desfazer(mm, jogo)
    assert (volta.instalar, volta.remover) == ([a], [b]) and not res.falhas
    assert mm.mods_instalados(jogo) == [a]

    volta, res = _desfazer(mm, jogo)  # mais um: volta para antes do primeiro Aplicar
    assert (volta.instalar, volta.remover) == ([], [a]) and not res.falhas
    assert mm.mods_instalados(jogo) == [] and mm.descrever_desfazer(jogo) is None
    assert not (pasta_jogo / "reframework/autorun/m0.lua").exists()


def test_desfazer_avisa_versao_que_nao_existe_mais(mm, jogo, tmp_path):
    mm.importar(jogo, _zip_mod(tmp_path / "Meu Mod-1-1-0-1700000000.zip", "1.0", {"reframework/autorun/m.lua": "1"}))
    [s] = mm.situacao(jogo)
    mm.aplicar(jogo, mm.prever(jogo, [s.chave], []))
    mm.importar(jogo, _zip_mod(tmp_path / "Meu Mod-1-2-0-1800000000.zip", "2.0", {"reframework/autorun/m.lua": "2"}))
    mm.aplicar(jogo, mm.prever_atualizacoes(jogo))
    volta = mm.descrever_desfazer(jogo)
    assert volta.vazia and volta.versoes_perdidas == [(s.chave, "1.0", "2.0")]


def test_pontos_guardam_so_dados_sem_repetir_e_no_maximo_10(mm, arm, jogo, tmp_path):
    from bestafera_modmanager.nucleo import pontos

    chaves = _importar_varios(mm, jogo, tmp_path, 12)
    for c in chaves:
        mm.aplicar(jogo, mm.prever(jogo, [c], []))
    salvos = arm.carregar_pontos(jogo)
    assert len(salvos) == pontos.MAXIMO
    assert len(salvos[-1].addons) == 11  # antes do 12º Aplicar
    mm.aplicar(jogo, mm.prever(jogo, [], []))  # plano vazio: não guarda ponto
    pontos.GerenciadorPontos(arm).guardar(jogo)
    pontos.GerenciadorPontos(arm).guardar(jogo)  # igual ao último: não repete
    assert len(arm.carregar_pontos(jogo)) == pontos.MAXIMO
    assert not any(c.startswith("reframework/") for p in arm.carregar_pontos(jogo) for c in p.addons)


def test_pontos_corrompidos_nao_quebram(mm, arm, jogo):
    (arm.pasta_jogo(jogo)).mkdir(parents=True, exist_ok=True)
    (arm.pasta_jogo(jogo) / "pontos.json").write_text("{nao e json", encoding="utf-8")
    assert mm.descrever_desfazer(jogo) is None
    (arm.pasta_jogo(jogo) / "pontos.json").write_text('[{"quando": "x"}, 5, {"quando": 1, "addons": {"a/a": "1"}}]')
    assert [p.addons for p in arm.carregar_pontos(jogo)] == [{"a/a": "1"}]


def test_desfazer_com_falha_mantem_o_ponto(mm, arm, jogo, tmp_path, monkeypatch):
    [a] = _importar_varios(mm, jogo, tmp_path, 1)
    mm.aplicar(jogo, mm.prever(jogo, [a], []))
    volta = mm.descrever_desfazer(jogo)
    plano = mm.prever_desfazer(jogo, volta)
    monkeypatch.setattr(mm._instalador, "desinstalar", lambda *_: (_ for _ in ()).throw(ModManagerErro("travado")))
    res = mm.aplicar_desfazer(jogo, plano, volta)
    assert res.falhas and arm.carregar_pontos(jogo) == [volta.ponto]


def test_nome_do_nexus_vira_nome_legivel_sem_mudar_o_id(mm, jogo, tmp_path):
    assert leitor_pacote.nome_legivel("Lanterna-10-1-1-1800000000") == "Lanterna"
    assert leitor_pacote.nome_legivel("Pack 2") == "Pack 2"
    p1 = mm.importar(jogo, criar_zip(tmp_path / "Lanterna-10-1-0-1700000000.zip", {"reframework/autorun/a.lua": "a"}))
    p2 = mm.importar(jogo, criar_zip(tmp_path / "Lanterna-99-1-0-1700000000.zip", {"reframework/autorun/b.lua": "b"}))
    assert p1.nome == p2.nome == "Lanterna"
    assert p1.id != p2.id  # outro mod do Nexus com o mesmo nome continua separado
