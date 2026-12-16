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
    monkeypatch.setattr(
        leitor_pacote, "ler", lambda pasta, pid, nome=None: (lidos.append(pid), ler_real(pasta, pid, nome))[1]
    )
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
