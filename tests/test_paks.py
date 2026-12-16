"""Mods em .pak no RE Engine: próximo número livre, nunca mexer em .pak de outro dono, sem buracos."""

from __future__ import annotations

import pytest
from conftest import criar_zip

from bestafera_modmanager.dominio.erros import PacoteInvalidoErro
from bestafera_modmanager.dominio.modelos import Gravidade
from bestafera_modmanager.infra import arquivos as fs
from bestafera_modmanager.nucleo import paks

SUB = "re_chunk_000.pak.sub_000.pak"


@pytest.fixture
def jogo_com_paks(pasta_jogo):
    """Como o RE9/MH Wilds: base sub_000 e dois patches oficiais."""
    (pasta_jogo / "re_chunk_000.pak").write_bytes(b"base")
    (pasta_jogo / SUB).write_bytes(b"sub")
    (pasta_jogo / f"{SUB}.patch_001.pak").write_bytes(b"oficial 1")
    (pasta_jogo / f"{SUB}.patch_002.pak").write_bytes(b"oficial 2")
    return pasta_jogo


def _mod_pak(mm, jogo, tmp_path, nome, conteudo=None, arquivo="re_chunk_000.pak.patch_004.pak"):
    z = criar_zip(tmp_path / f"{nome}.zip", {arquivo: conteudo or nome.encode()})
    pacote = mm.importar(jogo, z)
    return "%s/%s" % (pacote.id, pacote.addons[0].id)


def _patches(pasta):
    return {n: (pasta / nome).read_bytes() for n, nome in paks.patches(pasta, SUB).items()}


def test_instala_com_o_proximo_numero_e_nunca_com_o_nome_do_pacote(mm, jogo, jogo_com_paks, tmp_path):
    chave = _mod_pak(mm, jogo, tmp_path, "Roupa", arquivo="re_chunk_000.pak.sub_000.pak.patch_001.pak")
    mm.instalar(jogo, chave)
    assert _patches(jogo_com_paks) == {1: b"oficial 1", 2: b"oficial 2", 3: b"Roupa"}  # o oficial 001 intacto


def test_jogo_antigo_sem_sub_000(mm, jogo, pasta_jogo, tmp_path):
    (pasta_jogo / "re_chunk_000.pak").write_bytes(b"base")
    (pasta_jogo / "re_chunk_000.pak.patch_001.pak").write_bytes(b"oficial")
    mm.instalar(jogo, _mod_pak(mm, jogo, tmp_path, "Mod"))
    assert (pasta_jogo / "re_chunk_000.pak.patch_002.pak").read_bytes() == b"Mod"


def test_sem_pak_base_recusa_sem_mexer(mm, jogo, pasta_jogo, tmp_path):
    chave = _mod_pak(mm, jogo, tmp_path, "Mod")
    with pytest.raises(PacoteInvalidoErro, match=r"re_chunk_000\.pak"):
        mm.instalar(jogo, chave)
    assert not any(p.suffix == ".pak" for p in pasta_jogo.iterdir())


def test_previa_mostra_numeros_seguidos_para_dois_mods(mm, jogo, jogo_com_paks, tmp_path):
    a = _mod_pak(mm, jogo, tmp_path, "A")
    b = _mod_pak(mm, jogo, tmp_path, "B")
    plano = mm.prever(jogo, [a, b], [])
    destinos = [arq.destino for item in plano.itens for arq in item.arquivos]
    assert destinos == [f"{SUB}.patch_003.pak", f"{SUB}.patch_004.pak"]
    assert not any(item.impedimento for item in plano.itens)


def test_mod_com_varios_paks_mantem_a_ordem(mm, jogo, jogo_com_paks, tmp_path):
    z = criar_zip(
        tmp_path / "multi.zip",
        {"Mod/re_chunk_000.pak.patch_005.pak": b"segundo", "Mod/re_chunk_000.pak.patch_004.pak": b"primeiro"},
    )
    pacote = mm.importar(jogo, z)
    mm.instalar(jogo, "%s/%s" % (pacote.id, pacote.addons[0].id))
    assert _patches(jogo_com_paks)[3] == b"primeiro" and _patches(jogo_com_paks)[4] == b"segundo"


def test_desinstalar_do_meio_desce_os_de_cima_sem_buraco(mm, arm, jogo, jogo_com_paks, tmp_path):
    a, b, c = (_mod_pak(mm, jogo, tmp_path, n) for n in "ABC")
    for chave in (a, b, c):
        mm.instalar(jogo, chave)
    assert _patches(jogo_com_paks) == {1: b"oficial 1", 2: b"oficial 2", 3: b"A", 4: b"B", 5: b"C"}

    mm.desinstalar(jogo, b)

    assert _patches(jogo_com_paks) == {1: b"oficial 1", 2: b"oficial 2", 3: b"A", 4: b"C"}
    estado = arm.carregar_estado(jogo)
    assert [x.caminho for x in estado.registros[c].arquivos] == [f"{SUB}.patch_004.pak"]
    # o registro acompanhou: desinstalar o C agora tira o arquivo certo
    mm.desinstalar(jogo, c)
    assert _patches(jogo_com_paks) == {1: b"oficial 1", 2: b"oficial 2", 3: b"A"}


def test_atualizacao_do_jogo_no_mesmo_numero_nunca_e_apagada(mm, jogo, jogo_com_paks, tmp_path):
    chave = _mod_pak(mm, jogo, tmp_path, "Mod")
    mm.instalar(jogo, chave)
    (jogo_com_paks / f"{SUB}.patch_003.pak").write_bytes(b"oficial 3 da atualizacao")  # a Steam escreveu por cima

    avisos = mm.desinstalar(jogo, chave)

    assert _patches(jogo_com_paks)[3] == b"oficial 3 da atualizacao"
    assert avisos and "mantido" in avisos[0]


def test_nunca_renomeia_pak_de_outro_dono(mm, jogo, jogo_com_paks, tmp_path):
    a = _mod_pak(mm, jogo, tmp_path, "A")
    mm.instalar(jogo, a)
    (jogo_com_paks / f"{SUB}.patch_004.pak").write_bytes(b"do Fluffy")  # outro gerenciador, depois do nosso

    avisos = mm.desinstalar(jogo, a)

    assert _patches(jogo_com_paks) == {1: b"oficial 1", 2: b"oficial 2", 4: b"do Fluffy"}
    assert any("buraco" in x for x in avisos)


def test_troca_de_nome_interrompida_e_concluida_na_proxima_operacao(mm, arm, jogo, jogo_com_paks, tmp_path):
    a = _mod_pak(mm, jogo, tmp_path, "A")
    mm.instalar(jogo, a)
    # simula queda de energia entre renomear o arquivo e gravar o registro
    velho, novo = f"{SUB}.patch_003.pak", f"{SUB}.patch_009.pak"
    fs.gravar_json_atomico(arm.arquivo_diario(jogo).with_name("renomear_pak.json"), {"de": velho, "para": novo})
    (jogo_com_paks / velho).rename(jogo_com_paks / novo)

    mm.desinstalar(jogo, a)  # a recuperação acerta o registro antes; o arquivo certo sai

    assert _patches(jogo_com_paks) == {1: b"oficial 1", 2: b"oficial 2"}
    assert not arm.arquivo_diario(jogo).with_name("renomear_pak.json").exists()


def test_falha_no_meio_da_instalacao_tira_o_pak_novo(mm, jogo, jogo_com_paks, tmp_path, monkeypatch):
    z = criar_zip(tmp_path / "m.zip", {"natives/STM/a.tex": b"a", "mod.pak": b"pak"})
    pacote = mm.importar(jogo, z)
    original = fs.copiar
    chamadas = []

    def copiar_quebrando(origem, destino):
        chamadas.append(destino)
        if len(chamadas) == 2:
            raise OSError("disco cheio")
        return original(origem, destino)

    monkeypatch.setattr(fs, "copiar", copiar_quebrando)
    with pytest.raises(OSError):
        mm.instalar(jogo, "%s/%s" % (pacote.id, pacote.addons[0].id))
    assert _patches(jogo_com_paks) == {1: b"oficial 1", 2: b"oficial 2"}
    assert not (jogo_com_paks / "natives/STM/a.tex").exists()


def test_diagnostico_avisa_pak_de_mod_atras_de_um_oficial_novo(mm, jogo, jogo_com_paks, tmp_path):
    mm.instalar(jogo, _mod_pak(mm, jogo, tmp_path, "Mod"))
    assert not [v for v in mm.verificar(jogo) if ".pak" in v.titulo]
    (jogo_com_paks / f"{SUB}.patch_004.pak").write_bytes(b"atualizacao")

    (aviso,) = [v for v in mm.verificar(jogo) if ".pak" in v.titulo]
    assert aviso.gravidade == Gravidade.AVISO and f"{SUB}.patch_003.pak" in aviso.detalhe


def test_pak_fora_do_re_engine_continua_recusado():
    from bestafera_modmanager.dominio import seguranca
    from bestafera_modmanager.dominio.modelos import DefinicaoJogo, Motor

    ue = DefinicaoJogo(
        "ue_teste", "UE", ("ue.exe",), None, motor=Motor.UNREAL, pastas_de_mod=("ue/content/paks/~mods/",)
    )
    regras = seguranca.regras_do_jogo(ue)
    assert seguranca.classificar("mod.pak", regras) == seguranca.Categoria.RAIZ_PROIBIDA
    assert seguranca.classificar("mod.pak") == seguranca.Categoria.PAK
    assert seguranca.classificar("natives/x.pak") == seguranca.Categoria.DADOS  # dentro de pasta: arquivo comum


def test_previa_liga_a_analise_ao_destino_numerado(mm, jogo, jogo_com_paks, tmp_path):
    plano = mm.prever(jogo, [_mod_pak(mm, jogo, tmp_path, "Mod")], [])
    (arq,) = plano.itens[0].arquivos
    assert arq.analisado is not None and arq.analisado.tamanho == 3
