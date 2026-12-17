"""Frameworks do Cyberpunk (issue #41): só a release oficial, com SHA-256 publicado e conferido,
e só os arquivos esperados de cada framework. Os layouts dos zips falsos abaixo copiam os zips
oficiais conferidos em dez/2026 (CET 1.37.1, RED4ext 1.30.0, redscript 0.5.32, ArchiveXL 1.28.0)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest
from conftest import criar_zip
from test_reframework import _servidor

from bestafera_modmanager.aplicacao import ModManager
from bestafera_modmanager.dominio import catalogo, seguranca
from bestafera_modmanager.dominio.erros import ModManagerErro, PacoteBloqueadoErro, RedeErro
from bestafera_modmanager.dominio.modelos import Gravidade, JogoInstalado, Loja
from bestafera_modmanager.infra.armazenamento import Armazenamento
from bestafera_modmanager.nucleo import frameworks
from bestafera_modmanager.nucleo.frameworks import Framework
from bestafera_modmanager.nucleo.reframework import Download

CP = catalogo.por_id("cyberpunk2077")
SUSPENSOS_REAIS = dict(frameworks.SUSPENSOS)
FW = {f.id: f for f in frameworks.frameworks_do_jogo(CP)}

ARQUIVOS = {
    "cet": {
        "bin/x64/global.ini": "x",
        "bin/x64/LICENSE": "x",
        "bin/x64/LICENSE-EXCEPTION": "x",
        "bin/x64/LICENSE-MIT": "x",
        "bin/x64/version.dll": b"MZ cet",
        "bin/x64/plugins/cyber_engine_tweaks.asi": b"MZ asi",
        "bin/x64/plugins/cyber_engine_tweaks/fonts/NotoSans-Regular.ttf": b"f",
        "bin/x64/plugins/cyber_engine_tweaks/scripts/json/json.lua": "x",
        "bin/x64/plugins/cyber_engine_tweaks/tweakdb/usedhashes.kark": b"k",
    },
    "red4ext": {
        "bin/x64/winmm.dll": b"MZ winmm",
        "red4ext/LICENSE.txt": "x",
        "red4ext/RED4ext.dll": b"MZ red4ext",
        "red4ext/THIRD_PARTY_LICENSES.txt": "x",
    },
    "redscript": {
        "engine/config/base/scripts.ini": "x",
        "engine/tools/scc.exe": b"MZ scc",
        "engine/tools/scc_lib.dll": b"MZ lib",
        "r6/config/cybercmd/scc.toml": "x",
    },
    "archivexl": {
        "r6/config/redsUserHints/ArchiveXL.toml": "",
        "red4ext/plugins/ArchiveXL/ArchiveXL.dll": b"MZ axl",
        "red4ext/plugins/ArchiveXL/Bundle/ArchiveXL.archive": b"a",
        "red4ext/plugins/ArchiveXL/Scripts/ArchiveXL.reds": "x",
    },
}


def _jogo(tmp_path: Path) -> JogoInstalado:
    raiz = tmp_path / "Cyberpunk 2077"
    (raiz / "bin" / "x64").mkdir(parents=True)
    (raiz / "bin" / "x64" / "Cyberpunk2077.exe").write_bytes(b"exe")
    (raiz / "archive" / "pc" / "mod").mkdir(parents=True)
    return JogoInstalado(CP, raiz, Loja.STEAM)


def _download(fw: Framework, dados: bytes, nome_zip: str, **troca) -> Download:
    campos = {
        "nome": nome_zip,
        "url": "https://github.com/%s/releases/download/v1/%s" % (fw.repositorio, nome_zip),
        "tamanho": len(dados),
        "repositorio": fw.repositorio,
        "versao": "v1",
        "sha256": hashlib.sha256(dados).hexdigest(),
    }
    campos.update(troca)
    return Download(**campos)


# ---- definição ------------------------------------------------------------------------------
def test_definicoes_do_catalogo():
    assert list(FW) == ["cet", "red4ext", "redscript", "archivexl", "tweakxl", "codeware"]
    assert frameworks.frameworks_do_jogo(catalogo.por_id("re2")) == ()
    for fw in FW.values():
        assert seguranca.id_reservado(fw.pacote_id)
        assert all(d in FW for d in fw.depende)
        assert fw.pagina == "https://github.com/" + fw.repositorio
    # o único EXE que algum framework pode pôr no jogo
    exes = [n for fw in FW.values() for n in fw.nativos if n.endswith(".exe")]
    assert exes == ["engine/tools/scc.exe"]


@pytest.mark.parametrize(
    "campos",
    [
        {"nativos": frozenset({"bin/x64/Version.dll"})},  # maiúscula
        {"nativos": frozenset({"bin/x64/version.txt"})},  # não é código
        {"nativos": frozenset({"../version.dll"})},
        {"nativos": frozenset({"outra/version.dll"})},  # fora das pastas permitidas
        {"nativos": frozenset()},
        {"permitidos": ("bin/x64/version.dll", "C:/x/")},
        {"id": "Cet"},
    ],
)
def test_definicao_mal_feita_quebra_no_ci(campos):
    base = {
        "id": "cet",
        "nome": "CET",
        "repositorio": "a/b",
        "asset": r"^x\.zip$",
        "nativos": frozenset({"bin/x64/version.dll"}),
        "permitidos": ("bin/x64/version.dll",),
    }
    with pytest.raises(ValueError):
        Framework(**{**base, **campos})


# ---- release oficial ------------------------------------------------------------------------
def _release(fw: Framework, assets: list[dict]) -> bytes:
    return json.dumps({"tag_name": "v1.30.0", "published_at": "2026-12-01", "assets": assets}).encode()


def _asset(fw: Framework, nome: str, dados: bytes = b"zip", digest: bool = True) -> dict:
    a = {
        "name": nome,
        "size": len(dados),
        "browser_download_url": "https://github.com/%s/releases/download/v1.30.0/%s" % (fw.repositorio, nome),
    }
    if digest:
        a["digest"] = "sha256:" + hashlib.sha256(dados).hexdigest()
    return a


def test_ultima_versao_pega_so_o_zip_certo():
    fw = FW["red4ext"]
    abrir = _servidor(
        {
            "https://api.github.com/repos/wopss/RED4ext/releases/latest": _release(
                fw, [_asset(fw, "red4ext-1.30.0.zip"), _asset(fw, "red4ext-symbols-1.30.0.zip")]
            )
        }
    )
    d = frameworks.ultima_versao(fw, abrir)
    assert (d.nome, d.versao, d.repositorio) == ("red4ext-1.30.0.zip", "v1.30.0", "wopss/RED4ext")
    assert d.pagina == "https://github.com/wopss/RED4ext/releases/tag/v1.30.0"
    assert abrir.pedidos == ["https://api.github.com/repos/wopss/RED4ext/releases/latest"]


@pytest.mark.parametrize(
    ("fw_id", "nome"),
    [
        ("cet", "cet_1.37.1.zip"),
        ("cet", "CET_1_39_2.zip"),  # o padrão mudou na v1.39.2
        ("red4ext", "red4ext-1.30.0.zip"),
        ("redscript", "redscript-v0.5.32-windows.zip"),
        ("archivexl", "ArchiveXL-1.28.0.zip"),
        ("tweakxl", "TweakXL-1.12.0.zip"),
        ("codeware", "Codeware-1.21.1.zip"),
    ],
)
def test_nomes_de_zip_das_releases_oficiais(fw_id, nome):
    fw = FW[fw_id]
    assert [f.id for f in FW.values() if re.match(f.asset, nome)] == [fw_id]
    for errado in ("pdb_" + nome, nome.replace(".zip", "-pdb.zip"), nome.replace(".zip", ".7z")):
        assert not re.match(fw.asset, errado)


def test_zip_inesperado_diz_o_que_a_release_tem():
    fw = FW["cet"]
    abrir = _servidor({"https://api.github.com/": _release(fw, [_asset(fw, "outro_nome.zip")])})
    with pytest.raises(RedeErro, match=r"outro_nome\.zip"):
        frameworks.ultima_versao(fw, abrir)


@pytest.mark.parametrize("resposta", [b"[]", b'{"assets": "x"}', b'"limite de uso"'])
def test_resposta_fora_do_formato_vira_erro_de_rede(resposta):
    """Antes: AttributeError ('list' object has no attribute 'get') em vez de uma mensagem."""
    abrir = _servidor({"https://api.github.com/": resposta})
    with pytest.raises(RedeErro, match="formato inesperado"):
        frameworks.ultima_versao(FW["red4ext"], abrir)


def test_nome_do_zip_com_quebra_de_linha_no_fim_nao_passa():
    """re.match com "$" aceita "x.zip\n"; o nome vira caminho em downloads/ e vai para o log."""
    fw = FW["red4ext"]
    abrir = _servidor({"https://api.github.com/": _release(fw, [_asset(fw, "red4ext-1.30.0.zip\n")])})
    with pytest.raises(RedeErro):
        frameworks.ultima_versao(fw, abrir)
    d = Download(
        nome="red4ext-1.30.0.zip\n",
        url="https://github.com/wopss/RED4ext/releases/download/v1.30.0/red4ext-1.30.0.zip",
        tamanho=3,
        repositorio=fw.repositorio,
        versao="v1.30.0",
        sha256="0" * 64,
        publicado="",
        pagina="",
    )
    with pytest.raises(ModManagerErro):
        frameworks.validar_download(fw, d)


@pytest.mark.parametrize(
    "assets",
    [
        [],  # nada
        ["sem digest"],
        ["red4ext-1.30.0.zip", "red4ext-1.30.1.zip"],  # dois candidatos: não adivinha
    ],
)
def test_ultima_versao_falha_fechado(assets):
    fw = FW["red4ext"]
    lista = (
        [_asset(fw, "red4ext-1.30.0.zip", digest=False)]
        if assets == ["sem digest"]
        else [_asset(fw, nome) for nome in assets]
    )
    abrir = _servidor({"https://api.github.com/": _release(fw, lista)})
    with pytest.raises(RedeErro):
        frameworks.ultima_versao(fw, abrir)


@pytest.mark.parametrize(
    "troca",
    [
        {"repositorio": "outro/RED4ext"},
        {"url": "https://github.com/outro/RED4ext/releases/download/v1/red4ext-1.30.0.zip"},
        {"url": "https://example.com/wopss/RED4ext/releases/download/v1/red4ext-1.30.0.zip"},
        {"nome": "red4ext-symbols-1.30.0.zip"},
        {"sha256": None},
        {"tamanho": 0},
        {"tamanho": frameworks.TETO_DOWNLOAD + 1},
    ],
)
def test_validar_download_recusa(troca):
    fw = FW["red4ext"]
    with pytest.raises(ModManagerErro):
        frameworks.validar_download(fw, _download(fw, b"zip", "red4ext-1.30.0.zip", **troca))


def test_baixar_confere_o_hash(tmp_path):
    fw = FW["red4ext"]
    d = _download(fw, b"zip oficial", "red4ext-1.30.0.zip")
    assert frameworks.baixar(d, tmp_path / "a.zip", abrir=_servidor({"https://github.com/": b"zip oficial"}))
    with pytest.raises(RedeErro):
        frameworks.baixar(d, tmp_path / "b.zip", abrir=_servidor({"https://github.com/": b"zip trocado"}))
    assert not (tmp_path / "b.zip").exists()


# ---- conteúdo ------------------------------------------------------------------------------
@pytest.mark.parametrize("fw_id", list(ARQUIVOS))
def test_zips_oficiais_passam(tmp_path, fw_id):
    fw = FW[fw_id]
    zip_path = criar_zip(tmp_path / "fw.zip", ARQUIVOS[fw_id])
    addon = frameworks.preparar(fw, _jogo(tmp_path), zip_path, tmp_path / "biblioteca", "v1")
    assert sorted(addon.arquivos) == sorted(ARQUIVOS[fw_id])
    assert addon.pasta_origem == tmp_path / "biblioteca" / ".frameworks" / fw.pacote_id
    assert [p.name for p in (tmp_path / "biblioteca" / ".frameworks").iterdir()] == [fw.pacote_id]


@pytest.mark.parametrize(
    ("fw_id", "extra"),
    [
        ("cet", {"bin/x64/outro.dll": b"MZ"}),  # DLL fora da lista
        ("cet", {"bin/x64/plugins/cyber_engine_tweaks/x.asi": b"MZ"}),  # ASI dentro da pasta permitida
        ("cet", {"bin/x64/plugins/cyber_engine_tweaks/mods/brinde/init.lua": "x"}),  # mod escondido
        ("cet", {"bin/x64/plugins/cyber_engine_tweaks/instalar.bat": "x"}),
        ("red4ext", {"red4ext/plugins/Brinde/Brinde.dll": b"MZ"}),  # cairia na pasta de mod
        ("red4ext", {"red4ext/plugins/Brinde/config.json": "{}"}),  # mod sem DLL também não
        ("redscript", {"engine/tools/outro.exe": b"MZ"}),
        ("redscript", {"r6/scripts/brinde.reds": "x"}),
        ("archivexl", {"archive/pc/mod/brinde.archive": b"a"}),
        ("archivexl", {"red4ext/plugins/Codeware/Codeware.dll": b"MZ"}),  # outro framework junto
        ("archivexl", {"Pasta/red4ext/plugins/ArchiveXL/ArchiveXL.dll": b"MZ"}),  # pasta a mais
    ],
)
def test_arquivo_fora_do_esperado_recusa_o_zip_inteiro(tmp_path, fw_id, extra):
    fw = FW[fw_id]
    zip_path = criar_zip(tmp_path / "fw.zip", {**ARQUIVOS[fw_id], **extra})
    with pytest.raises(PacoteBloqueadoErro, match="fora do esperado"):
        frameworks.preparar(fw, _jogo(tmp_path), zip_path, tmp_path / "biblioteca", "v1")
    assert not any((tmp_path / "biblioteca" / ".frameworks").iterdir())


def test_zip_sem_o_arquivo_principal(tmp_path):
    fw = FW["red4ext"]
    sem = {k: v for k, v in ARQUIVOS["red4ext"].items() if k != "bin/x64/winmm.dll"}
    with pytest.raises(PacoteBloqueadoErro, match=r"winmm\.dll"):
        frameworks.preparar(fw, _jogo(tmp_path), criar_zip(tmp_path / "fw.zip", sem), tmp_path / "b", "v1")


def test_zip_de_outro_framework(tmp_path):
    zip_path = criar_zip(tmp_path / "fw.zip", ARQUIVOS["red4ext"])
    with pytest.raises(PacoteBloqueadoErro):
        frameworks.preparar(FW["cet"], _jogo(tmp_path), zip_path, tmp_path / "b", "v1")


# ---- de ponta a ponta ----------------------------------------------------------------------
@pytest.fixture
def mm_jogo(tmp_path, monkeypatch):
    jogo = _jogo(tmp_path)
    arm = Armazenamento(tmp_path / "dados")
    arm.salvar_jogos([jogo])
    servidos: dict[str, bytes] = {}

    def baixar_arquivo(url, destino, teto, progresso=None, abrir=None):
        dados = servidos[url]
        assert len(dados) <= teto
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(dados)
        return destino

    monkeypatch.setattr(frameworks.rede, "baixar_arquivo", baixar_arquivo)
    # A instalação é testada com todos ativos (o CET volta um dia); a suspensão tem teste próprio.
    monkeypatch.setattr(frameworks, "SUSPENSOS", {})

    def oficial(fw_id: str, arquivos: dict | None = None) -> Download:
        fw = FW[fw_id]
        dados = criar_zip(tmp_path / ("%s.zip" % fw_id), arquivos or ARQUIVOS[fw_id]).read_bytes()
        nome = {
            "cet": "cet_1.37.1.zip",
            "red4ext": "red4ext-1.30.0.zip",
            "redscript": "redscript-v0.5.32-windows.zip",
            "archivexl": "ArchiveXL-1.28.0.zip",
        }[fw_id]
        d = _download(fw, dados, nome)
        servidos[d.url] = dados
        return d

    return ModManager(arm), jogo, oficial


def test_instala_confere_e_desinstala(mm_jogo):
    mm, jogo, oficial = mm_jogo
    (jogo.pasta / "bin/x64/global.ini").write_text("do usuário")  # já existia: vai para o backup
    mm.baixar_e_instalar_framework(jogo, "cet", oficial("cet"))
    assert (jogo.pasta / "bin/x64/version.dll").read_bytes() == b"MZ cet"
    linha = next(s for s in mm.frameworks(jogo) if s.framework.id == "cet")
    assert (linha.situacao, linha.versao_instalada) == (frameworks.CONFERIDO, "v1")
    # não aparece na lista de mods, não entra em "desinstalar todos" nem em atualizações
    assert mm.situacao(jogo) == [] and mm.mods_instalados(jogo) == []
    assert not list((jogo.pasta.parent / "dados").rglob("downloads/*.zip"))  # o zip baixado foi apagado

    # trocou o código por fora: deixa de ser "conferido" e o diagnóstico avisa
    (jogo.pasta / "bin/x64/version.dll").write_bytes(b"MZ outro")
    assert mm.frameworks(jogo)[0].situacao == frameworks.SEM_CONFERENCIA
    assert any(v.titulo == "Frameworks sem origem conferida" for v in mm.verificar(jogo))
    (jogo.pasta / "bin/x64/version.dll").write_bytes(b"MZ cet")

    mm.desinstalar_framework(jogo, "cet")
    assert not (jogo.pasta / "bin/x64/version.dll").exists()
    assert (jogo.pasta / "bin/x64/global.ini").read_text() == "do usuário"
    assert mm.frameworks(jogo)[0].situacao == frameworks.AUSENTE


def test_reinstalar_atualiza_sem_conflito(mm_jogo):
    mm, jogo, oficial = mm_jogo
    mm.baixar_e_instalar_framework(jogo, "red4ext", oficial("red4ext"))
    novo = {**ARQUIVOS["red4ext"], "red4ext/RED4ext.dll": b"MZ red4ext 2"}
    mm.baixar_e_instalar_framework(jogo, "red4ext", oficial("red4ext", novo))
    assert (jogo.pasta / "red4ext/RED4ext.dll").read_bytes() == b"MZ red4ext 2"
    assert next(s for s in mm.frameworks(jogo) if s.framework.id == "red4ext").situacao == frameworks.CONFERIDO


def test_instalado_por_fora_e_dependencias(mm_jogo):
    mm, jogo, _ = mm_jogo
    (jogo.pasta / "red4ext").mkdir()
    (jogo.pasta / "red4ext/RED4ext.dll").write_bytes(b"MZ")
    (jogo.pasta / "bin/x64/winmm.dll").write_bytes(b"MZ")
    linhas = {s.framework.id: s for s in mm.frameworks(jogo)}
    assert linhas["red4ext"].situacao == frameworks.POR_FORA
    assert linhas["archivexl"].faltam == ("redscript",)  # o RED4ext por fora conta como presente
    with pytest.raises(ModManagerErro):
        mm.desinstalar_framework(jogo, "red4ext")  # não foi o Mod Manager que instalou


def test_download_de_outro_lugar_nunca_e_instalado(mm_jogo):
    mm, jogo, oficial = mm_jogo
    d = oficial("cet")
    falso = Download(d.nome, d.url.replace("maximegmd", "outro"), d.tamanho, "outro/CyberEngineTweaks", "v1", d.sha256)
    with pytest.raises(ModManagerErro):
        mm.baixar_e_instalar_framework(jogo, "cet", falso)
    with pytest.raises(ModManagerErro):
        mm.baixar_e_instalar_framework(jogo, "naoexiste", d)
    assert not (jogo.pasta / "bin/x64/version.dll").exists()


def test_diagnostico_aponta_framework_que_falta(mm_jogo, tmp_path):
    mm, jogo, _ = mm_jogo
    mm.importar(jogo, criar_zip(tmp_path / "MeuMod.zip", {"r6/scripts/MeuMod/x.reds": "x"}))
    (chave,) = [s.chave for s in mm.situacao(jogo)]
    assert mm.aplicar(jogo, mm.prever(jogo, [chave], [])).feitos
    erro = next(v for v in mm.verificar(jogo) if v.gravidade == Gravidade.ERRO)
    assert "redscript" in erro.detalhe and "MeuMod" in erro.detalhe


def test_mod_com_nome_reservado_e_recusado(mm_jogo, tmp_path):
    mm, jogo, _ = mm_jogo
    with pytest.raises(ModManagerErro, match="reservado"):
        mm.importar(jogo, criar_zip(tmp_path / "fw-cet.zip", {"archive/pc/mod/x.archive": b"a"}))


def test_antivirus_bloqueando_o_download_vira_explicacao(mm_jogo, monkeypatch):
    """No Windows o Defender bloqueia o zip do CET logo depois do download (winerror 225) e o Python
    só diz "[Errno 22] Invalid argument". Agora a mensagem explica."""
    mm, jogo, oficial = mm_jogo
    d = oficial("red4ext")
    original = frameworks.fs.hash_arquivo

    def bloqueado(caminho):
        if str(caminho).endswith(".zip"):
            erro = OSError(22, "Invalid argument", str(caminho))
            erro.winerror = 225
            raise erro
        return original(caminho)

    monkeypatch.setattr(frameworks.fs, "hash_arquivo", bloqueado)
    with pytest.raises(ModManagerErro, match="antivírus") as erro:
        mm.baixar_e_instalar_framework(jogo, "red4ext", d)
    assert d.sha256 in str(erro.value) and "wopss/RED4ext" in str(erro.value)
    assert not (jogo.pasta / "bin/x64/winmm.dll").exists()


def test_outro_erro_de_disco_continua_sendo_o_original(mm_jogo, monkeypatch):
    mm, jogo, oficial = mm_jogo
    d = oficial("red4ext")
    monkeypatch.setattr(frameworks.fs, "hash_arquivo", lambda _c: (_ for _ in ()).throw(PermissionError(13, "x")))
    with pytest.raises(PermissionError):
        mm.baixar_e_instalar_framework(jogo, "red4ext", d)


def test_cet_suspenso(mm_jogo, monkeypatch, tmp_path):
    """O Defender acusa o CET 1.39.2 (dez/2026): fica de fora até os mantenedores
    responderem. Para reativar: tirar "cet" de frameworks.SUSPENSOS e apagar este teste."""
    mm, jogo, oficial = mm_jogo
    monkeypatch.setattr(frameworks, "SUSPENSOS", SUSPENSOS_REAIS)
    assert set(SUSPENSOS_REAIS) == {"cet"}
    linha = next(s for s in mm.frameworks(jogo) if s.framework.id == "cet")
    assert "Defender" in linha.suspenso
    with pytest.raises(ModManagerErro, match="Suspenso"):
        mm.framework_ultima_versao(jogo, "cet")
    with pytest.raises(ModManagerErro, match="Suspenso"):
        mm.baixar_e_instalar_framework(jogo, "cet", oficial("cet"))
    assert not (jogo.pasta / "bin/x64/version.dll").exists()

    # mods Lua do CET também ficam de fora, com o motivo; os outros mods seguem normais
    lua = criar_zip(tmp_path / "Lanterna.zip", {"bin/x64/plugins/cyber_engine_tweaks/mods/lanterna/init.lua": "x"})
    with pytest.raises(PacoteBloqueadoErro, match="suspenso"):
        mm.importar(jogo, lua)
    mm.importar(jogo, criar_zip(tmp_path / "Script.zip", {"r6/scripts/Meu/x.reds": "x"}))
    assert [s.pacote.nome for s in mm.situacao(jogo)] == ["Script"]
    # os outros frameworks continuam instalando
    mm.baixar_e_instalar_framework(jogo, "red4ext", oficial("red4ext"))


def test_zip_baixado_nao_fica_em_downloads(mm_jogo):
    """A cópia conferida fica na biblioteca; o zip baixado sobrava em downloads/ quando o
    conteúdo era recusado (e, no REFramework, sempre)."""
    mm, jogo, oficial = mm_jogo
    downloads = mm._arm.pasta_jogo(jogo) / "downloads"
    mm.baixar_e_instalar_framework(jogo, "red4ext", oficial("red4ext"))
    with pytest.raises(PacoteBloqueadoErro):
        mm.baixar_e_instalar_framework(jogo, "redscript", oficial("redscript", {"engine/tools/outro.exe": b"MZ"}))
    assert not list(downloads.glob("*"))
