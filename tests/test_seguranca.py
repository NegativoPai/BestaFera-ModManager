"""Segurança dos pacotes: o que nunca entra no jogo e o que a prévia precisa mostrar."""

from __future__ import annotations

import os
import zipfile

import pytest
from conftest import criar_zip

from bestafera_modmanager.dominio import seguranca
from bestafera_modmanager.dominio.erros import CaminhoInseguroErro, PacoteBloqueadoErro
from bestafera_modmanager.infra.arquivos import normalizar_relativo


def _chave(mm, jogo, nome="p"):
    return {s.addon.nome: s.chave for s in mm.situacao(jogo)}[nome]


@pytest.mark.parametrize(
    "rel",
    [
        "../fora.lua",
        "reframework/../../x",
        "C:/Windows/x.dll",
        "/abs/x",
        "a/b.lua:oculto",
        "natives/CON",
        "natives/nul.txt",
        "natives/COM1.tex",
        "pasta./x",
        "pasta /x",
        "a/b<c",
        "a/\x01b",
    ],
)
def test_caminhos_perigosos_no_windows_sao_recusados(rel):
    with pytest.raises(CaminhoInseguroErro):
        normalizar_relativo(rel)


@pytest.mark.parametrize(
    "rel,esperado",
    [
        ("reframework/autorun/x.lua", "reframework/autorun/x.lua"),
        ("natives\\STM\\tex\\a.tex", "natives/STM/tex/a.tex"),
        ("./natives/consola.tex", "natives/consola.tex"),  # "con" só é reservado sozinho
    ],
)
def test_caminhos_normais_passam(rel, esperado):
    assert normalizar_relativo(rel) == esperado


@pytest.mark.parametrize(
    "arquivo",
    [
        "reframework/autorun/instalar.bat",
        "natives/STM/x.exe",
        "reframework/run.ps1",
        "atalho.lnk",
        "re2.exe",
        "re_chunk_000.pak.patch.dll",
    ],
)
def test_programa_do_windows_ou_raiz_proibida_recusa_o_pacote(mm, jogo, tmp_path, arquivo):
    z = criar_zip(tmp_path / "p.zip", {"reframework/autorun/ok.lua": "x", arquivo: b"x"})
    with pytest.raises(PacoteBloqueadoErro):
        mm.importar(jogo, z)
    assert mm.situacao(jogo) == []


def test_documentacao_solta_na_raiz_nao_vai_para_o_jogo(mm, jogo, pasta_jogo, tmp_path):
    mm.importar(
        jogo,
        criar_zip(tmp_path / "p.zip", {"reframework/autorun/ok.lua": "x", "LEIA-ME.txt": "doc", "capa.png": b"img"}),
    )
    situacao = mm.situacao(jogo)
    assert situacao[0].addon.arquivos == ("reframework/autorun/ok.lua",)
    mm.instalar(jogo, situacao[0].chave)
    assert not (pasta_jogo / "LEIA-ME.txt").exists()


def test_zip_bomba_e_recusado_antes_de_extrair(mm, jogo, tmp_path):
    z = tmp_path / "bomba.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        f.writestr("natives/STM/x.tex", b"\0" * (seguranca.TAXA_MINIMO_BYTES + 1))
    with pytest.raises(PacoteBloqueadoErro, match="zip bomba"):
        mm.importar(jogo, z)


def test_limite_de_quantidade_de_arquivos(mm, jogo, tmp_path, monkeypatch):
    monkeypatch.setattr(seguranca, "MAX_ARQUIVOS", 3)
    z = criar_zip(tmp_path / "p.zip", {"reframework/autorun/%d.lua" % i: "x" for i in range(5)})
    with pytest.raises(PacoteBloqueadoErro, match="arquivos demais"):
        mm.importar(jogo, z)


@pytest.mark.skipif(os.name == "nt", reason="criar link no Windows exige permissão especial")
def test_pasta_com_link_simbolico_e_recusada(mm, jogo, tmp_path):
    segredo = tmp_path / "segredo.txt"
    segredo.write_text("senha")
    pasta = tmp_path / "mod" / "reframework" / "autorun"
    pasta.mkdir(parents=True)
    (pasta / "ok.lua").write_text("x")
    (pasta / "vaza.lua").symlink_to(segredo)
    with pytest.raises(PacoteBloqueadoErro, match="link"):
        mm.importar(jogo, tmp_path / "mod")


def test_analise_mostra_dll_scripts_e_sinais(mm, jogo, tmp_path):
    mm.importar(
        jogo,
        criar_zip(
            tmp_path / "p.zip",
            {
                "reframework/autorun/normal.lua": "re.on_frame(function() end)",
                "reframework/autorun/suspeito.lua": "os.execute('calc')",
                "reframework/plugins/plugin.dll": b"MZ",
                "natives/STM/tex/a.tex": b"t",
            },
        ),
    )
    analise = mm.analisar(jogo, _chave(mm, jogo))
    assert [a.destino for a in analise.nativos] == ["reframework/plugins/plugin.dll"]
    assert analise.nativos[0].sha256 and len(analise.scripts) == 2
    assert [a.destino for a in analise.com_sinais] == ["reframework/autorun/suspeito.lua"]
    assert any("natives/MSG/" in a.destino for a in analise.arquivos)  # já na pasta da loja (Game Pass)


def test_previa_diz_o_que_e_novo_e_o_que_ganha_backup(mm, jogo, pasta_jogo, tmp_path):
    original = pasta_jogo / "natives/MSG/tex/a.tex"
    original.parent.mkdir(parents=True)
    original.write_bytes(b"orig")
    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"natives/STM/tex/a.tex": b"m", "natives/STM/tex/b.tex": b"m"}))
    plano = mm.prever(jogo, [_chave(mm, jogo)], [])
    situacoes = {a.destino: a.situacao.value for a in plano.itens[0].arquivos}
    assert situacoes == {"natives/MSG/tex/a.tex": "substitui_original", "natives/MSG/tex/b.tex": "novo"}
    assert original.read_bytes() == b"orig"  # prever nunca mexe no jogo


def test_previa_pede_confirmacao_reforcada_para_dll(mm, jogo, tmp_path):
    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"reframework/plugins/x.dll": b"MZ"}))
    assert mm.prever(jogo, [_chave(mm, jogo)], []).exige_confirmacao_reforcada


def test_conflito_dentro_do_mesmo_lote_impede_so_o_segundo(mm, jogo, pasta_jogo, tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    mm.importar(jogo, criar_zip(tmp_path / "a" / "um.zip", {"reframework/autorun/x.lua": "1"}))
    mm.importar(jogo, criar_zip(tmp_path / "b" / "dois.zip", {"reframework/autorun/x.lua": "2"}))
    plano = mm.prever(jogo, [_chave(mm, jogo, "um"), _chave(mm, jogo, "dois")], [])
    assert [bool(i.impedimento) for i in plano.itens] == [False, True]
    res = mm.aplicar(jogo, plano)
    assert res.feitos == ["um"] and len(res.falhas) == 1
    assert (pasta_jogo / "reframework/autorun/x.lua").read_text() == "1"


def test_trocar_um_mod_por_outro_no_mesmo_lote_nao_e_conflito(mm, jogo, pasta_jogo, tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    mm.importar(jogo, criar_zip(tmp_path / "a" / "um.zip", {"reframework/autorun/x.lua": "1"}))
    mm.importar(jogo, criar_zip(tmp_path / "b" / "dois.zip", {"reframework/autorun/x.lua": "2"}))
    mm.instalar(jogo, _chave(mm, jogo, "um"))
    res = mm.aplicar(jogo, mm.prever(jogo, [_chave(mm, jogo, "dois")], [_chave(mm, jogo, "um")]))
    assert not res.falhas and (pasta_jogo / "reframework/autorun/x.lua").read_text() == "2"


def test_restaurar_original_remove_tudo(mm, jogo, pasta_jogo, tmp_path, zip_modinfo):
    mm.importar(jogo, zip_modinfo)
    for s in mm.situacao(jogo):
        mm.instalar(jogo, s.chave)
    res = mm.aplicar(jogo, mm.restaurar_original(jogo))
    assert not res.falhas and not any(s.instalado for s in mm.situacao(jogo))
    assert not (pasta_jogo / "reframework").exists()


def test_atividade_registra_e_traduz(mm, jogo, tmp_path):
    from bestafera_modmanager.i18n import definir_idioma, t

    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"reframework/autorun/ok.lua": "x"}))
    mm.instalar(jogo, _chave(mm, jogo))
    eventos = mm.atividade()
    assert eventos[0].texto.startswith("Instalou") and eventos[1].texto.startswith("Importou")
    try:
        definir_idioma("en_US")
        assert t(eventos[0].texto, **eventos[0].valores).startswith("Installed")
    finally:
        definir_idioma("pt_BR")


def test_jogo_com_mods_nao_sai_da_lista(mm, jogo, tmp_path):
    from bestafera_modmanager.dominio.erros import ModManagerErro

    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"reframework/autorun/ok.lua": "x"}))
    mm.instalar(jogo, _chave(mm, jogo))
    with pytest.raises(ModManagerErro, match="Restaurar"):
        mm.remover_jogo_da_lista(jogo)


def test_codigo_alterado_depois_da_previa_nao_e_instalado(mm, jogo, pasta_jogo, tmp_path):
    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"reframework/autorun/a.lua": "print('ok')"}))
    plano = mm.prever(jogo, [_chave(mm, jogo)], [])
    lua = next(mm.pasta_do_pacote(jogo, "p").rglob("a.lua"))
    lua.write_text("os.execute('calc')")  # troca depois de o usuário ver a prévia
    res = mm.aplicar(jogo, plano)
    assert res.falhas and not (pasta_jogo / "reframework/autorun/a.lua").exists()


# ---- achados da revisão independente (cada um falhava antes da correção) --------------------
def test_mod_comum_nao_se_passa_por_reframework(mm, jogo, tmp_path):
    from bestafera_modmanager.dominio.erros import ModManagerErro

    falso = criar_zip(tmp_path / "REFramework.zip", {"dinput8.dll": b"MZ falso"})
    with pytest.raises(ModManagerErro, match="aba REFramework"):
        mm.importar(jogo, falso)


def test_zip_escolhido_que_nao_bate_nao_fica_conferido(mm, jogo, tmp_path):
    from bestafera_modmanager.nucleo import reframework

    mm.instalar_reframework_zip(jogo, criar_zip(tmp_path / "REFramework.zip", {"dinput8.dll": b"MZ"}))
    assert mm.reframework_situacao(jogo) == reframework.SEM_CONFERENCIA


def test_conferido_so_enquanto_o_dll_for_o_mesmo(mm, arm, jogo, pasta_jogo, tmp_path):
    from bestafera_modmanager.nucleo import reframework

    mm.instalar_reframework_zip(jogo, criar_zip(tmp_path / "REFramework.zip", {"dinput8.dll": b"MZ"}))
    estado = arm.carregar_estado(jogo)
    estado.registros["reframework/reframework"].verificacao = reframework.OFICIAL
    arm.salvar_estado(jogo, estado)
    assert mm.reframework_situacao(jogo) == reframework.CONFERIDO
    (pasta_jogo / "dinput8.dll").write_bytes(b"trocado por outro programa")
    assert mm.reframework_situacao(jogo) == reframework.SEM_CONFERENCIA


@pytest.mark.parametrize(
    "arquivo",
    [
        "reframework/a.url",
        "natives/STM/x.scf",
        "reframework/b.library-ms",
        "natives/STM/c.dll",
        "re2.exe.local/comctl32.dll",
        "reframework/x.py",
    ],
)
def test_arquivos_que_o_explorer_ou_o_windows_executam_sao_recusados(arquivo):
    assert seguranca.classificar(arquivo) == seguranca.Categoria.BLOQUEADO


def test_programa_fora_dos_addons_tambem_recusa_o_pacote(mm, jogo, tmp_path):
    z = criar_zip(
        tmp_path / "p.zip",
        {"Mod/modinfo.ini": "name = Mod\n", "Mod/reframework/autorun/a.lua": "x", "INSTALAR.exe": b"MZ"},
    )
    with pytest.raises(PacoteBloqueadoErro):
        mm.importar(jogo, z)


@pytest.mark.parametrize("rel", ["reframework/con .txt", "natives/nul .tex", "natives/LONGFI~1.TEX"])
def test_nomes_que_o_ntfs_trata_diferente_sao_recusados(rel):
    with pytest.raises(CaminhoInseguroErro):
        normalizar_relativo(rel)


def test_conflito_compara_como_o_ntfs():
    from bestafera_modmanager.dominio.modelos import ArquivoInstalado, EstadoJogo, RegistroAddon

    estado = EstadoJogo({"a/a": RegistroAddon("a", "a", "A", "", [ArquivoInstalado("reframework/STRASSE.lua", "h")])})
    assert estado.dono_de("REFRAMEWORK/strasse.LUA") == "a/a"


def test_backup_corrompido_nunca_vai_por_cima_do_jogo(mm, arm, jogo, pasta_jogo, tmp_path):
    original = pasta_jogo / "natives/MSG/tex/a.tex"
    original.parent.mkdir(parents=True)
    original.write_bytes(b"original")
    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"natives/STM/tex/a.tex": b"mod"}))
    chave = _chave(mm, jogo)
    mm.instalar(jogo, chave)
    next(arm.pasta_jogo(jogo).glob("backup/*/natives/MSG/tex/a.tex")).write_bytes(b"lixo")
    avisos = mm.desinstalar(jogo, chave)
    assert original.read_bytes() == b"mod" and "corrompido" in avisos[0]
    assert chave in arm.carregar_estado(jogo).registros  # fica pendente


def test_atualizacao_do_jogo_que_cria_o_mesmo_arquivo_fica_no_jogo(mm, jogo, pasta_jogo, tmp_path):
    mm.importar(jogo, criar_zip(tmp_path / "p.zip", {"natives/STM/tex/novo.tex": b"mod"}))
    chave = _chave(mm, jogo)
    mm.instalar(jogo, chave)
    (pasta_jogo / "natives/MSG/tex/novo.tex").write_bytes(b"oficial da atualizacao")
    mm.desinstalar(jogo, chave)
    assert (pasta_jogo / "natives/MSG/tex/novo.tex").read_bytes() == b"oficial da atualizacao"


def test_download_com_nome_ou_url_estranhos_e_recusado(mm, jogo):
    from bestafera_modmanager.dominio.erros import ModManagerErro
    from bestafera_modmanager.nucleo import reframework

    base = "https://github.com/praydog/REFramework-nightly/releases/download/n/"
    for nome, url in [
        ("RE2_/../../x.zip", base + "x.zip"),
        ("REFramework.zip", "https://github.com/alguem/REFramework-nightly/releases/download/n/x.zip"),
    ]:
        with pytest.raises(ModManagerErro):
            reframework.validar_download(
                jogo, reframework.Download(nome, url, 1, "praydog/REFramework-nightly", "n", None)
            )
