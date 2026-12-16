"""Instalar, desinstalar, backup, conflito e desfazer em caso de erro."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import criar_zip

from bestafera_modmanager.dominio.erros import ConflitoErro, PermissaoErro
from bestafera_modmanager.dominio.modelos import Loja
from bestafera_modmanager.nucleo.instalador import destino_no_jogo


def _chaves(mm, jogo):
    return {s.addon.nome: s.chave for s in mm.situacao(jogo)}


def test_importa_pacote_com_modinfo(mm, jogo, zip_modinfo):
    pacote = mm.importar(jogo, zip_modinfo)
    assert pacote.nome == "BESTA FERA SCRIPT v9"
    nomes = {a.nome: a for a in pacote.addons}
    assert set(nomes) == {"BESTA FERA SCRIPT", "Hitkill", "Textura"}
    assert nomes["Hitkill"].addon_de == "BESTA FERA SCRIPT"
    assert nomes["BESTA FERA SCRIPT"].arquivos == ("reframework/autorun/besta_0_base.lua",)  # sem modinfo/capa


def test_instala_e_desinstala_limpo(mm, jogo, zip_modinfo, pasta_jogo):
    mm.importar(jogo, zip_modinfo)
    chave = _chaves(mm, jogo)["Hitkill"]
    mm.instalar(jogo, chave)
    lua = pasta_jogo / "reframework/autorun/besta_hitkill.lua"
    assert lua.read_text() == "-- hitkill"
    assert mm.desinstalar(jogo, chave) == []
    assert not lua.exists()
    assert not (pasta_jogo / "reframework").exists()  # pastas criadas pelo mod somem


def test_backup_restaura_original(mm, jogo, pasta_jogo, tmp_path):
    original = pasta_jogo / "natives/MSG/tex/x.tex"
    original.parent.mkdir(parents=True)
    original.write_bytes(b"original")
    mm.importar(jogo, criar_zip(tmp_path / "tex.zip", {"natives/STM/tex/x.tex": b"mod"}))
    chave = next(iter(_chaves(mm, jogo).values()))
    mm.instalar(jogo, chave)
    assert original.read_bytes() == b"mod"  # STM virou MSG no Game Pass
    mm.desinstalar(jogo, chave)
    assert original.read_bytes() == b"original"
    assert original.parent.exists()  # pasta que ja existia nao e apagada


def test_conflito_bloqueia_sem_mexer_em_nada(mm, jogo, pasta_jogo, tmp_path):
    mm.importar(jogo, criar_zip(tmp_path / "a.zip", {"reframework/autorun/x.lua": "A"}))
    mm.importar(
        jogo, criar_zip(tmp_path / "b.zip", {"reframework/autorun/x.lua": "B", "reframework/autorun/y.lua": "B"})
    )
    ch = _chaves(mm, jogo)
    mm.instalar(jogo, ch["a"])
    with pytest.raises(ConflitoErro) as erro:
        mm.instalar(jogo, ch["b"])
    assert "a/a" in str(erro.value)
    assert (pasta_jogo / "reframework/autorun/x.lua").read_text() == "A"
    assert not (pasta_jogo / "reframework/autorun/y.lua").exists()


def test_reinstalar_atualiza_sem_conflito_consigo(mm, jogo, pasta_jogo, tmp_path):
    mm.importar(jogo, criar_zip(tmp_path / "a.zip", {"reframework/autorun/x.lua": "v1"}))
    ch = _chaves(mm, jogo)["a"]
    mm.instalar(jogo, ch)
    mm.importar(jogo, criar_zip(tmp_path / "a.zip", {"reframework/autorun/x.lua": "v2"}))
    mm.instalar(jogo, ch)
    assert (pasta_jogo / "reframework/autorun/x.lua").read_text() == "v2"
    mm.desinstalar(jogo, ch)
    assert not (pasta_jogo / "reframework/autorun/x.lua").exists()


def test_erro_no_meio_desfaz_tudo(mm, arm, jogo, pasta_jogo, tmp_path, monkeypatch):
    existente = pasta_jogo / "reframework/autorun/1.lua"
    existente.parent.mkdir(parents=True)
    existente.write_text("original")
    mm.importar(
        jogo, criar_zip(tmp_path / "p.zip", {"reframework/autorun/1.lua": "mod1", "reframework/autorun/2.lua": "mod2"})
    )
    chave = _chaves(mm, jogo)["p"]

    from bestafera_modmanager.infra import arquivos

    copiar_real = arquivos.copiar

    def copiar_que_falha(origem: Path, destino: Path):
        if destino.name == "2.lua":
            raise PermissaoErro("bloqueado")
        return copiar_real(origem, destino)

    monkeypatch.setattr(arquivos, "copiar", copiar_que_falha)
    with pytest.raises(PermissaoErro):
        mm.instalar(jogo, chave)
    monkeypatch.setattr(arquivos, "copiar", copiar_real)
    assert existente.read_text() == "original"
    assert not (pasta_jogo / "reframework/autorun/2.lua").exists()
    assert arm.carregar_estado(jogo).registros == {}


def test_arquivo_alterado_por_fora_e_preservado(mm, arm, jogo, pasta_jogo, tmp_path):
    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"reframework/autorun/x.lua": "mod"}))
    chave = _chaves(mm, jogo)["p"]
    mm.instalar(jogo, chave)
    (pasta_jogo / "reframework/autorun/x.lua").write_text("editado pelo usuario")
    avisos = mm.desinstalar(jogo, chave)
    assert len(avisos) == 1 and "alterado" in avisos[0]
    copia = next(arm.pasta_alterados(jogo).rglob("x.lua"))
    assert copia.read_text() == "editado pelo usuario"


def test_zip_slip_rejeitado(mm, jogo, tmp_path):
    from bestafera_modmanager.dominio.erros import CaminhoInseguroErro

    with pytest.raises(CaminhoInseguroErro):
        mm.importar(jogo, criar_zip(tmp_path / "mal.zip", {"../../fora.txt": "x"}))
    assert not (tmp_path / "fora.txt").exists()


def test_pak_recusado(mm, jogo, tmp_path):
    from bestafera_modmanager.dominio.erros import PacoteInvalidoErro

    with pytest.raises(PacoteInvalidoErro, match="pak"):
        mm.importar(
            jogo, criar_zip(tmp_path / "pak.zip", {"modinfo.ini": "name=x", "re_chunk_000.pak.patch_004.pak": "x"})
        )


@pytest.mark.parametrize(
    "rel,loja,esperado",
    [
        ("natives/STM/a.tex", Loja.GAME_PASS, "natives/MSG/a.tex"),
        ("natives/MSG/a.tex", Loja.STEAM, "natives/STM/a.tex"),
        ("reframework/autorun/a.lua", Loja.GAME_PASS, "reframework/autorun/a.lua"),
        ("natives/STM/a.tex", Loja.MANUAL, "natives/STM/a.tex"),
    ],
)
def test_destino_natives_por_loja(rel, loja, esperado):
    assert destino_no_jogo(rel, loja) == esperado


# ---- regressoes da revisao independente -------------------------------------
def test_c1_stm_e_msg_no_mesmo_pacote_preserva_original(mm, arm, jogo, pasta_jogo, tmp_path):
    """Pacote para as duas lojas: no Game Pass fica o MSG; o original volta intacto."""
    original = pasta_jogo / "natives/MSG/x.tex"
    original.parent.mkdir(parents=True)
    original.write_bytes(b"ORIGINAL")
    mm.importar(
        jogo, criar_zip(tmp_path / "duas.zip", {"natives/STM/x.tex": b"MOD_STM", "natives/MSG/x.tex": b"MOD_MSG"})
    )
    chave = mm.situacao(jogo)[0].chave
    reg = mm.instalar(jogo, chave).registro
    assert original.read_bytes() == b"MOD_MSG" and len(reg.arquivos) == 1
    mm.desinstalar(jogo, chave)
    assert original.read_bytes() == b"ORIGINAL"
    assert arm.carregar_estado(jogo).registros == {}


def test_c1_duplicata_sem_criterio_recusada(mm, jogo, pasta_jogo, tmp_path):
    from bestafera_modmanager.dominio.erros import PacoteInvalidoErro

    # no Windows os dois nomes são o mesmo arquivo: o zip é recusado já na importação
    with pytest.raises(PacoteInvalidoErro, match="repetidos"):
        mm.importar(jogo, criar_zip(tmp_path / "dup.zip", {"natives/STM/a.tex": b"1", "natives/stm/A.tex": b"2"}))
    assert not (pasta_jogo / "natives").exists()


def test_c2_queda_no_meio_e_desfeita_na_proxima_operacao(mm, arm, jogo, pasta_jogo, tmp_path, monkeypatch):
    """Simula o programa morrendo no meio: o diario fica e a proxima operacao desfaz."""
    um = pasta_jogo / "reframework/autorun/1.lua"
    um.parent.mkdir(parents=True)
    um.write_text("ORIGINAL")
    mm.importar(
        jogo, criar_zip(tmp_path / "p.zip", {"reframework/autorun/1.lua": "MOD", "reframework/autorun/2.lua": "MOD"})
    )
    chave = _chaves(mm, jogo)["p"]

    from bestafera_modmanager.infra import arquivos

    copiar_real, chamadas = arquivos.copiar, []

    class Queda(BaseException):
        """Nao e Exception: o instalador NAO consegue desfazer (igual a um processo morto)."""

    def copiar_e_cair(origem, destino):
        chamadas.append(destino)
        gravado = copiar_real(origem, destino)
        if len(chamadas) == 2:  # backup do 1.lua + mod no 1.lua, e cai
            raise Queda()
        return gravado

    monkeypatch.setattr(arquivos, "copiar", copiar_e_cair)
    with pytest.raises(Queda):
        mm.instalar(jogo, chave)
    monkeypatch.setattr(arquivos, "copiar", copiar_real)
    assert um.read_text() == "MOD" and arm.arquivo_diario(jogo).exists()

    mm.instalar(jogo, chave)  # a proxima operacao recupera antes
    mm.desinstalar(jogo, chave)
    assert um.read_text() == "ORIGINAL"
    assert not arm.arquivo_diario(jogo).exists()


def test_c2_backup_existente_nunca_e_sobrescrito(mm, arm, jogo, pasta_jogo, tmp_path):
    from bestafera_modmanager.dominio.erros import TransacaoPendenteErro

    alvo = pasta_jogo / "reframework/autorun/x.lua"
    alvo.parent.mkdir(parents=True)
    alvo.write_text("ORIGINAL")
    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"reframework/autorun/x.lua": "MOD"}))
    chave = _chaves(mm, jogo)["p"]
    velho = arm.pasta_backup(jogo, chave) / "reframework/autorun/x.lua"
    velho.parent.mkdir(parents=True)
    velho.write_text("BACKUP ANTIGO")
    with pytest.raises(TransacaoPendenteErro, match="não será sobrescrito"):
        mm.instalar(jogo, chave)
    assert velho.read_text() == "BACKUP ANTIGO" and alvo.read_text() == "ORIGINAL"


def test_c3_duas_copias_do_jogo_tem_estados_separados(tmp_path, arm):
    from bestafera_modmanager.dominio import catalogo
    from bestafera_modmanager.dominio.modelos import JogoInstalado

    a = JogoInstalado(catalogo.por_id("re2"), tmp_path / "A", Loja.STEAM)
    b = JogoInstalado(catalogo.por_id("re2"), tmp_path / "B", Loja.STEAM)
    assert a.chave != b.chave
    assert arm.pasta_jogo(a) != arm.pasta_jogo(b)


def test_a1_orfao_aparece_e_desinstala(mm, arm, jogo, pasta_jogo, tmp_path):
    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"reframework/autorun/x.lua": "MOD"}))
    chave = _chaves(mm, jogo)["p"]
    mm.instalar(jogo, chave)
    import shutil

    shutil.rmtree(arm.pasta_biblioteca(jogo) / "p")  # pacote sumiu por fora
    orfa = next(s for s in mm.situacao(jogo) if s.chave == chave)
    assert orfa.orfao and orfa.instalado
    mm.desinstalar(jogo, chave)
    assert not (pasta_jogo / "reframework/autorun/x.lua").exists()


def test_a1_reimportar_sem_addon_instalado_e_recusado(mm, jogo, tmp_path):
    from bestafera_modmanager.dominio.erros import ModManagerErro

    mm.importar(
        jogo,
        criar_zip(
            tmp_path / "Pack.zip",
            {
                "Pack/modinfo.ini": "name=Pack",
                "Pack/reframework/autorun/a.lua": "a",
                "Opcao A/modinfo.ini": "name=Opcao A\nAddonFor=Pack",
                "Opcao A/reframework/autorun/b.lua": "b",
            },
        ),
    )
    chave = next(s.chave for s in mm.situacao(jogo) if s.addon.nome == "Opcao A")
    mm.instalar(jogo, chave)
    with pytest.raises(ModManagerErro, match="Desinstale"):
        mm.importar(
            jogo,
            criar_zip(
                tmp_path / "Pack v2.zip",
                {
                    "Pack/modinfo.ini": "name=Pack",
                    "Pack/reframework/autorun/a.lua": "a",
                    "Opcao A v2/modinfo.ini": "name=Opcao A v2\nAddonFor=Pack",
                    "Opcao A v2/reframework/autorun/b.lua": "b",
                },
            ),
        )
    assert any(s.chave == chave and not s.orfao for s in mm.situacao(jogo))


def test_a1_nova_versao_substitui_a_antiga(mm, jogo, tmp_path):
    """O id do pacote vem do mod base: v9.7 substitui v9.6 em vez de virar outro pacote."""

    def pacote(v):
        return criar_zip(
            tmp_path / ("BF %s.zip" % v),
            {
                "BF/modinfo.ini": "name=BF\nversion=%s" % v,
                "BF/reframework/autorun/a.lua": v,
                "X/modinfo.ini": "name=X\nAddonFor=BF",
                "X/reframework/autorun/x.lua": v,
            },
        )

    mm.importar(jogo, pacote("v1"))
    mm.instalar(jogo, next(s.chave for s in mm.situacao(jogo) if s.addon.nome == "BF"))
    mm.importar(jogo, pacote("v2"))
    linhas = mm.situacao(jogo)
    assert len(linhas) == 2
    base = next(s for s in linhas if s.addon.nome == "BF")
    assert base.tem_atualizacao and base.versao_instalada == "v1"


def test_a1_slug_nao_colide():
    from bestafera_modmanager.nucleo.leitor_pacote import slug

    assert slug("日本語") != slug("Русский")
    assert slug("BESTA FERA SCRIPT") == "besta-fera-script"


def test_a2_sem_backup_nao_apaga_arquivo_do_jogo(mm, arm, jogo, pasta_jogo, tmp_path):
    dll = pasta_jogo / "dinput8.dll"
    dll.write_bytes(b"ORIGINAL")
    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"dinput8.dll": b"MOD"}))
    chave = _chaves(mm, jogo)["p"]
    mm.instalar(jogo, chave)
    import shutil

    shutil.rmtree(arm.pasta_jogo(jogo) / "backup")  # antivirus/limpeza levou o backup
    avisos = mm.desinstalar(jogo, chave)
    assert dll.exists() and "não foi encontrado" in avisos[0]
    assert chave in arm.carregar_estado(jogo).registros  # pendente, nao some


def test_m1_atualizacao_do_jogo_e_mantida(mm, arm, jogo, pasta_jogo, tmp_path):
    dll = pasta_jogo / "dinput8.dll"
    dll.write_bytes(b"ORIGINAL v1")
    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"dinput8.dll": b"MOD"}))
    chave = _chaves(mm, jogo)["p"]
    mm.instalar(jogo, chave)
    dll.write_bytes(b"OFICIAL v2")  # atualizacao do jogo
    avisos = mm.desinstalar(jogo, chave)
    assert dll.read_bytes() == b"OFICIAL v2" and "mantido" in avisos[0]
    assert next(arm.pasta_alterados(jogo).rglob("dinput8.dll")).read_bytes() == b"ORIGINAL v1"


def test_m2_repetir_desinstalacao_nao_perde_copia(mm, arm, jogo, pasta_jogo, tmp_path, monkeypatch):
    mm.importar(
        jogo, criar_zip(tmp_path / "p.zip", {"reframework/autorun/a.lua": "MOD", "reframework/autorun/b.lua": "MOD"})
    )
    chave = _chaves(mm, jogo)["p"]
    mm.instalar(jogo, chave)
    (pasta_jogo / "reframework/autorun/a.lua").write_text("EDICAO DO USUARIO")
    from bestafera_modmanager.dominio.erros import PermissaoErro
    from bestafera_modmanager.infra import arquivos

    remover_real = arquivos.remover_arquivo

    def falha_no_b(caminho):
        if caminho.name == "b.lua":
            raise PermissaoErro("jogo aberto")
        remover_real(caminho)

    monkeypatch.setattr(arquivos, "remover_arquivo", falha_no_b)
    with pytest.raises(PermissaoErro):
        mm.desinstalar(jogo, chave)
    monkeypatch.setattr(arquivos, "remover_arquivo", remover_real)
    mm.desinstalar(jogo, chave)
    copias = [p.read_text() for p in arm.pasta_alterados(jogo).rglob("a.lua")]
    assert "EDICAO DO USUARIO" in copias
