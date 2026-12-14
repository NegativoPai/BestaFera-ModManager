"""REFramework: saber se está instalado, listar os downloads oficiais e instalar com segurança.

Confiança, em camadas:
1. Origem: só os repositórios oficiais do praydog no GitHub (REPOSITORIOS), por HTTPS
   e só para os endereços permitidos em `infra/rede.py`.
2. Integridade: o GitHub publica o SHA-256 de cada arquivo da release ("digest").
   O download só é instalado se o hash calculado aqui for igual ao publicado.
3. Conteúdo: o zip precisa ter o dinput8.dll e só arquivos do REFramework.
4. Zip escolhido pelo usuário: o hash é comparado com os das releases oficiais;
   se não bater, a tela avisa com destaque antes de instalar.

O nightly atual publica um REFramework.zip UNIVERSAL (um dinput8.dll para todos os
jogos). Releases antigas tinham um zip por jogo (RE2.zip, RE3_TDB67.zip): os dois
formatos são aceitos.

O REFramework é instalado pelo mesmo Instalador dos mods (pacote "reframework"),
então ganha backup e desinstalação limpa.
"""

from __future__ import annotations

import hashlib
import logging
import re
import urllib.parse
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ..dominio import seguranca
from ..dominio.erros import ModManagerErro, RedeErro
from ..dominio.modelos import EstadoJogo, JogoInstalado, Pacote, ResultadoInstalacao
from ..i18n import t
from ..infra import arquivos as fs
from ..infra import rede
from .biblioteca import Biblioteca
from .instalador import Instalador

log = logging.getLogger(__name__)

PACOTE_ID = "reframework"
NOME_ADDON = "REFramework"
REPOSITORIOS = ("praydog/REFramework-nightly", "praydog/REFramework")
ZIP_UNIVERSAL = "reframework.zip"  # comparado sempre em minúsculas
_API_ULTIMA = "https://api.github.com/repos/%s/releases/latest"
_API_LISTA = "https://api.github.com/repos/%s/releases?per_page=30"
TETO_DOWNLOAD = 200 * 1024**2  # o zip universal tem ~13 MB; folga grande, mas finita
ARQUIVO_REVISAO = "reframework_revision.txt"
_NOME_ZIP = re.compile(r"^[A-Za-z0-9_.-]+\.zip$")

# Como o REFramework instalado foi conferido (guardado no registro dele).
OFICIAL = "oficial"  # baixado aqui, SHA-256 igual ao publicado pelo GitHub
ZIP_OFICIAL = "zip_oficial"  # zip escolhido pelo usuário, idêntico a uma release oficial
NAO_CONFERIDO = "nao_conferido"  # sem hash publicado ou zip que não bate com nenhuma release

# Situação mostrada ao usuário.
AUSENTE, CONFERIDO, SEM_CONFERENCIA, POR_FORA = "ausente", "conferido", "sem_conferencia", "por_fora"
assert PACOTE_ID in seguranca.IDS_RESERVADOS  # um mod comum nunca pode usar este id


@dataclass(frozen=True)
class Download:
    nome: str
    url: str
    tamanho: int
    repositorio: str
    versao: str  # tag da release
    sha256: str | None  # publicado pelo GitHub; None em releases antigas sem digest
    publicado: str = ""  # data ISO da release
    pagina: str = ""  # página da release, para o usuário conferir

    @property
    def universal(self) -> bool:
        return self.nome.lower() == ZIP_UNIVERSAL

    @property
    def nightly(self) -> bool:
        return self.repositorio.endswith("-nightly")


def presente(jogo: JogoInstalado) -> bool:
    return (jogo.pasta / seguranca.CARREGADOR).exists()


def revisao_instalada(jogo: JogoInstalado) -> str:
    arquivo = jogo.pasta / ARQUIVO_REVISAO
    try:
        return arquivo.read_text(encoding="utf-8", errors="replace").strip()[:80] if arquivo.exists() else ""
    except OSError:
        return ""


def hash_carregador(jogo: JogoInstalado) -> str:
    dll = jogo.pasta / seguranca.CARREGADOR
    return fs.hash_arquivo(dll) if dll.exists() else ""


def situacao(jogo: JogoInstalado, estado: EstadoJogo) -> str:
    """ "Conferido" só se foi o Mod Manager que instalou a partir de algo conferido E o
    dinput8.dll de agora ainda é exatamente aquele."""
    if not presente(jogo):
        return AUSENTE
    registro = next((r for c, r in estado.registros.items() if c.startswith(PACOTE_ID + "/")), None)
    if registro is None:
        return POR_FORA
    if registro.verificacao in (OFICIAL, ZIP_OFICIAL) and registro.sha_verificado == hash_carregador(jogo):
        return CONFERIDO
    return SEM_CONFERENCIA


def hash_dll_no_zip(zip_path: Path) -> str:
    """SHA-256 do dinput8.dll de dentro do zip conferido (para comparar com o que foi instalado)."""
    with zipfile.ZipFile(zip_path) as z:
        nome = next((n for n in z.namelist() if n.lower() == seguranca.CARREGADOR), None)
        if nome is None:
            return ""
        h = hashlib.sha256()
        with z.open(nome) as f:
            for bloco in iter(lambda: f.read(1024 * 1024), b""):
                h.update(bloco)
        return h.hexdigest()


# ---- listar -----------------------------------------------------------------
def serve_para(nome: str, jogo: JogoInstalado) -> bool:
    """O zip universal serve para todos; os antigos, só para o jogo do prefixo."""
    if not jogo.definicao.usa_reframework or not _NOME_ZIP.match(nome):
        return False
    base = nome.lower().removesuffix(".zip")
    prefixo = jogo.definicao.prefixo_reframework.lower()
    return nome.lower().endswith(".zip") and (
        nome.lower() == ZIP_UNIVERSAL or (bool(prefixo) and (base == prefixo or base.startswith(prefixo + "_")))
    )


def _download_de(asset: dict, release: dict, repo: str) -> Download:
    digest = asset.get("digest") or ""
    tag = str(release.get("tag_name") or "")
    return Download(
        nome=asset.get("name", ""),
        url=asset.get("browser_download_url", ""),
        tamanho=int(asset.get("size") or 0),
        repositorio=repo,
        versao=tag,
        sha256=digest.removeprefix("sha256:").lower() if digest.startswith("sha256:") else None,
        publicado=release.get("published_at") or "",
        # montada aqui, nunca copiada da resposta: o link que o usuário abre é sempre do repositório oficial
        pagina="https://github.com/%s/releases/tag/%s" % (repo, urllib.parse.quote(tag, safe="")),
    )


def listar_downloads(jogo: JogoInstalado, abrir: rede.Abrir | None = None) -> list[Download]:
    """Downloads do jogo nas releases mais recentes. Recomendado primeiro (universal do nightly)."""
    achados, falhas = [], []
    for repo in REPOSITORIOS:
        try:
            release = rede.baixar_json(_API_ULTIMA % repo, abrir)
        except RedeErro as e:
            falhas.append(str(e))
            log.warning("falha ao consultar %s: %s", repo, e)
            continue
        achados += [
            _download_de(a, release, repo) for a in release.get("assets", []) if serve_para(a.get("name", ""), jogo)
        ]
    if not achados:
        raise RedeErro(
            falhas[0] if falhas else t("Nenhuma versão do REFramework para este jogo nas releases oficiais.")
        )
    return sorted(achados, key=lambda d: (not d.universal, not d.nightly, d.nome.lower()))


def validar_download(jogo: JogoInstalado, download: Download) -> None:
    """Nunca instala de outro repositório, de outro endereço ou de outro jogo."""
    rede.conferir_url(download.url)
    caminho = urllib.parse.urlsplit(download.url).path.lower()
    da_release = caminho.startswith("/%s/releases/download/" % download.repositorio.lower())
    if (
        download.repositorio not in REPOSITORIOS
        or not da_release
        or not _NOME_ZIP.match(download.nome)
        or not serve_para(download.nome, jogo)
    ):
        raise ModManagerErro(
            t("{nome} não é um REFramework oficial para {jogo}.", nome=download.nome, jogo=jogo.definicao.nome)
        )


# ---- baixar e conferir ------------------------------------------------------------
def baixar(
    download: Download,
    destino: Path,
    progresso: Callable[[int, int], None] | None = None,
    abrir: rede.Abrir | None = None,
) -> str:
    """Baixa e confere tamanho e SHA-256 com o que o GitHub publicou. Devolve o hash calculado."""
    teto = download.tamanho if download.tamanho > 0 else TETO_DOWNLOAD
    rede.baixar_arquivo(download.url, destino, min(teto, TETO_DOWNLOAD), progresso, abrir)
    calculado = fs.hash_arquivo(destino)
    if download.tamanho and destino.stat().st_size != download.tamanho:
        destino.unlink(missing_ok=True)
        raise RedeErro(t("O arquivo baixado não tem o tamanho publicado no GitHub. Nada foi instalado."))
    if download.sha256 and calculado != download.sha256:
        destino.unlink(missing_ok=True)
        raise RedeErro(t("O SHA-256 do arquivo baixado não confere com o publicado no GitHub. Nada foi instalado."))
    log.info("REFramework %s baixado, sha256 %s (publicado: %s)", download.nome, calculado, download.sha256)
    return calculado


def conferir_zip_oficial(zip_path: Path, abrir: rede.Abrir | None = None) -> Download | None:
    """Procura o hash do zip nas releases oficiais. None = não é nenhum zip oficial conhecido."""
    alvo = fs.hash_arquivo(zip_path)
    consultou = False
    for repo in REPOSITORIOS:
        try:
            releases = rede.baixar_json(_API_LISTA % repo, abrir)
        except RedeErro as e:
            log.warning("falha ao listar releases de %s: %s", repo, e)
            continue
        consultou = True
        for release in releases:
            for asset in release.get("assets", []):
                d = _download_de(asset, release, repo)
                if d.sha256 == alvo:
                    return d
    if not consultou:
        raise RedeErro(t("Sem internet: não deu para comparar o zip com as releases oficiais."))
    return None


# ---- instalar -----------------------------------------------------------------------
def _validar_zip(pacote: Pacote) -> None:
    arquivos = [a.lower() for addon in pacote.addons for a in addon.arquivos]
    if seguranca.CARREGADOR not in arquivos:
        raise ModManagerErro(t("Esse zip não parece ser o REFramework (não tem o dinput8.dll na raiz)."))
    estranhos = [a for a in arquivos if len(PurePosixPath(a).parts) > 1 and not a.startswith("reframework/")]
    if estranhos:
        raise ModManagerErro(
            t("Esse zip tem arquivos que não são do REFramework: {lista}", lista=", ".join(estranhos[:5]))
        )


def instalar_zip(
    jogo: JogoInstalado, zip_path: Path, biblioteca: Biblioteca, instalador: Instalador
) -> ResultadoInstalacao:
    """Id fixo ("reframework/reframework"): trocar de versão é atualizar o mesmo addon,
    não um conflito. O zip é validado antes de substituir a cópia da biblioteca."""
    pacote = biblioteca.importar(jogo, zip_path, pacote_id=PACOTE_ID, nome=NOME_ADDON, validar=_validar_zip)
    return instalador.instalar(jogo, PACOTE_ID, pacote.addons[0])
