"""RE9, MH Wilds e MH Stories 3: o .pak de mod vai para pak_mods/<addon>/, que o REFramework carrega.

No RE9 o patch numerado na raiz não carregava (skin .pak instalada pelo app não aparecia no jogo).
O REFramework desses jogos lê qualquer .pak de pak_mods/ e dá o número sozinho, sem mexer nos
arquivos do jogo (IntegrityCheckBypass.cpp, "PAK Directory Loading").
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest
from conftest import criar_zip

from bestafera_modmanager.aplicacao import ModManager
from bestafera_modmanager.dominio import catalogo
from bestafera_modmanager.dominio.modelos import DefinicaoJogo, Gravidade, JogoInstalado, Loja, Motor
from bestafera_modmanager.infra.armazenamento import Armazenamento
from bestafera_modmanager.nucleo import paks

SUB = "re_chunk_000.pak.sub_000.pak"
# Os .pak que o RE9 da Steam tem hoje (lista do dono, 16/12/2026).
OFICIAIS = (
    "re_chunk_000.pak",
    *("re_chunk_000.pak.patch_%03d.pak" % n for n in range(1, 6)),
    SUB,
    *("%s.patch_%03d.pak" % (SUB, n) for n in range(1, 7)),
)


@pytest.fixture
def pasta_re9(tmp_path: Path) -> Path:
    pasta = tmp_path / "RESIDENT EVIL requiem BIOHAZARD requiem"
    pasta.mkdir()
    (pasta / "re9.exe").write_bytes(b"exe")
    for nome in OFICIAIS:
        (pasta / nome).write_bytes(b"oficial " + nome.encode())
    return pasta


@pytest.fixture
def re9(pasta_re9: Path) -> JogoInstalado:
    return JogoInstalado(catalogo.por_id("re9"), pasta_re9, Loja.STEAM)


@pytest.fixture
def mm9(tmp_path: Path, re9: JogoInstalado) -> ModManager:
    arm = Armazenamento(tmp_path / "dados9")
    arm.salvar_jogos([re9])
    return ModManager(arm)


def _foto(pasta: Path) -> dict[str, bytes]:
    return {p.relative_to(pasta).as_posix(): p.read_bytes() for p in pasta.rglob("*") if p.is_file()}


def _skin(mm, jogo, tmp_path, nome="Ada Suit", arquivo="AdaSuitMK3.pak", conteudo=b"skin"):
    """Como a skin do dono: modinfo.ini + um .pak + miniatura, no formato do Fluffy."""
    z = criar_zip(
        tmp_path / f"{nome}.zip",
        {
            f"{nome}/modinfo.ini": f"name={nome}\nversion=3.0\nscreenshot=Miniatura.png\n",
            f"{nome}/{arquivo}": conteudo,
            f"{nome}/Miniatura.png": b"\x89PNG",
        },
    )
    pacote = mm.importar(jogo, z)
    return "%s/%s" % (pacote.id, pacote.addons[0].id)


def _oficiais_intactos(pasta: Path) -> bool:
    return all((pasta / n).read_bytes() == b"oficial " + n.encode() for n in OFICIAIS)


def test_catalogo_marca_so_os_jogos_com_pak_mods_no_reframework():
    com = {d.id for d in catalogo.JOGOS if d.pak_mods}
    assert com == {"re9", "mhwilds", "mhstories3"}


def test_pak_mods_fora_do_re_engine_e_erro_no_catalogo():
    with pytest.raises(ValueError, match="pak_mods"):
        DefinicaoJogo("x", "X", ("x.exe",), None, Motor.UNREAL, pastas_de_mod=("a/",), pak_mods=True)


def test_skin_vai_para_pak_mods_com_o_nome_dela_e_a_raiz_fica_igual(mm9, re9, pasta_re9, tmp_path):
    antes = {n for n in _foto(pasta_re9) if "/" not in n}
    chave = _skin(mm9, re9, tmp_path)

    mm9.instalar(re9, chave)

    pak = pasta_re9 / paks.PastaPakMods().destino(chave, "AdaSuitMK3.pak")
    assert pak.parent.parent == pasta_re9 / "pak_mods"
    assert pak.name == "AdaSuitMK3.pak" and pak.read_bytes() == b"skin"
    assert {n for n in _foto(pasta_re9) if "/" not in n} == antes  # nada novo nem renomeado na raiz
    assert _oficiais_intactos(pasta_re9)


def test_previa_mostra_o_destino_em_pak_mods(mm9, re9, tmp_path):
    chave = _skin(mm9, re9, tmp_path)
    plano = mm9.prever(re9, [chave], [])
    (arq,) = plano.itens[0].arquivos
    assert arq.destino.startswith("pak_mods/") and arq.destino.endswith("/AdaSuitMK3.pak")
    assert arq.analisado is not None and not plano.itens[0].impedimento


def test_desinstalar_tira_o_pak_e_as_pastas_vazias(mm9, re9, pasta_re9, tmp_path):
    chave = _skin(mm9, re9, tmp_path)
    mm9.instalar(re9, chave)
    mm9.desinstalar(re9, chave)
    assert not (pasta_re9 / "pak_mods").exists()
    assert _oficiais_intactos(pasta_re9)


def test_dois_mods_com_o_mesmo_nome_de_pak_nao_se_atropelam(mm9, re9, pasta_re9, tmp_path):
    a = _skin(mm9, re9, tmp_path, "Skin A", "skin.pak", b"A")
    b = _skin(mm9, re9, tmp_path, "Skin B", "skin.pak", b"B")
    mm9.instalar(re9, a)
    mm9.instalar(re9, b)
    conteudos = sorted(p.read_bytes() for p in (pasta_re9 / "pak_mods").rglob("*.pak"))
    assert conteudos == [b"A", b"B"]


def test_nome_de_patch_numerado_vira_nome_neutro(mm9, re9, pasta_re9, tmp_path):
    """Em pak_mods, "<família>.patch_002.pak" pede ao REFramework o número 2 exato, que é de um
    .pak oficial: ele pularia o mod. O nome troca para um sem ".patch_"."""
    chave = _skin(mm9, re9, tmp_path, "Velha", f"{SUB}.patch_002.pak", b"mod")
    mm9.instalar(re9, chave)
    (pak,) = [p for p in (pasta_re9 / "pak_mods").rglob("*") if p.is_file()]
    assert ".patch_" not in pak.name.lower() and pak.suffix == ".pak" and pak.read_bytes() == b"mod"
    assert _oficiais_intactos(pasta_re9)


def test_extensao_sai_minuscula():
    destino = paks.PastaPakMods().destino("pacote/addon", "Roupa.PAK")
    assert destino == "pak_mods/pacote-addon/Roupa.pak"


def test_atualizar_mod_antigo_numerado_leva_para_pak_mods(mm9, re9, pasta_re9, tmp_path):
    """Quem instalou antes desta versão tem o .pak como patch numerado na raiz. O diagnóstico
    avisa, e reinstalar tira o numerado e põe em pak_mods."""
    antigo = dataclasses.replace(re9, definicao=dataclasses.replace(re9.definicao, pak_mods=False))
    chave = _skin(mm9, re9, tmp_path)
    mm9.instalar(antigo, chave)  # como a versão anterior do app fazia
    numerado = pasta_re9 / ("%s.patch_007.pak" % SUB)
    assert numerado.read_bytes() == b"skin"

    (aviso,) = [v for v in mm9.verificar(re9) if "lugar antigo" in v.titulo]
    assert aviso.gravidade == Gravidade.AVISO and "Ada Suit" in aviso.detalhe

    mm9.desinstalar(re9, chave)
    mm9.instalar(re9, chave)
    assert not numerado.exists()
    assert [p.name for p in (pasta_re9 / "pak_mods").rglob("*.pak")] == ["AdaSuitMK3.pak"]
    assert not [v for v in mm9.verificar(re9) if "lugar antigo" in v.titulo]
    assert _oficiais_intactos(pasta_re9)


def test_diagnostico_acusa_pak_mods_desligado_no_reframework(mm9, re9, pasta_re9, tmp_path):
    mm9.instalar(re9, _skin(mm9, re9, tmp_path))
    assert not [v for v in mm9.verificar(re9) if "pak_mods" in v.titulo]
    (pasta_re9 / "re9_fw_config.txt").write_text("Foo=true\nIntegrityCheckBypass_LoadPakDirectory=false\n")

    (erro,) = [v for v in mm9.verificar(re9) if "pak_mods" in v.titulo]
    assert erro.gravidade == Gravidade.ERRO and "Enable" in erro.detalhe


def test_sem_reframework_pak_mods_conta_como_erro(mm9, re9, tmp_path):
    mm9.instalar(re9, _skin(mm9, re9, tmp_path))
    (v,) = [v for v in mm9.verificar(re9) if v.titulo == "REFramework não instalado"]
    assert v.gravidade == Gravidade.ERRO and "pak_mods" in v.detalhe


def test_jogo_sem_pak_mods_continua_numerando(mm, jogo, pasta_jogo, tmp_path):
    (pasta_jogo / "re_chunk_000.pak").write_bytes(b"base")
    mm.instalar(jogo, _skin(mm, jogo, tmp_path))
    assert (pasta_jogo / "re_chunk_000.pak.patch_001.pak").read_bytes() == b"skin"
    assert not (pasta_jogo / "pak_mods").exists()
