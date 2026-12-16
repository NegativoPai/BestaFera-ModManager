"""Versão nova do Mod Manager: avisa e, quando o usuário pede, baixa, confere e abre o instalador.

Nada acontece sozinho. A consulta só roda com "consultar ao abrir" ligado nas Configurações (ou
com "Verificar agora"), e o download só começa quando o usuário clica em "Atualizar agora".

Antes de abrir o instalador:
1. Origem: só a release mais recente de github.com/NegativoPai/BestaFera-ModManager, por HTTPS e
   nos endereços de `infra/rede.py`. Os links são montados aqui, nunca copiados da resposta.
2. Nome e versão: o arquivo tem de ser BestaFera-ModManager-<versão>-Setup.exe, com a versão da
   tag, e a versão tem de ser maior que a instalada (nada de voltar para uma versão antiga).
3. Autenticidade: o SHA256SUMS.txt tem de vir com SHA256SUMS.txt.sig, assinado pela chave do
   mantenedor que está fixa no app (`nucleo/assinatura.py`). Essa chave não fica no GitHub, então
   uma release adulterada por quem tomou a conta ou um token não passa daqui.
4. Integridade: o SHA-256 que o GitHub publica do arquivo ("digest") tem de ser o mesmo do
   SHA256SUMS.txt assinado, e o arquivo baixado tem de ter esse hash e o tamanho publicado.
   Faltando qualquer um, o app não atualiza e manda para a página da release.
5. O hash é conferido de novo logo antes de abrir o instalador.

O instalador roda com /SILENT /NOCANCEL: mostra só a barra de progresso (sem Cancelar), mantém
o idioma e as opções da instalação anterior e, com /ATUALIZACAO=1, reabre o app no fim. Mods, backups e configurações
ficam na pasta de dados, que a instalação não toca.
"""

from __future__ import annotations

import re
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ..dominio.erros import ModManagerErro, RedeErro
from ..i18n import t
from ..infra import arquivos as fs
from ..infra import rede
from . import app_instalado, assinatura

REPOSITORIO = "NegativoPai/BestaFera-ModManager"
_API = "https://api.github.com/repos/%s/releases/latest" % REPOSITORIO
PAGINA = "https://github.com/%s" % REPOSITORIO
SOMAS = "SHA256SUMS.txt"
ASSINATURA = SOMAS + ".sig"  # gerado por: ssh-keygen -Y sign -n bestafera-modmanager-release
TETO_INSTALADOR = 300 * 1024 * 1024
TETO_SOMAS = 64 * 1024
LIMITE_NOVIDADES = 20_000  # caracteres das notas mostrados no aviso
# /NOCANCEL: a atualização apaga os arquivos do programa antigo antes de copiar os novos;
# cancelar no meio deixaria o app sem arquivos
ARGUMENTOS_INSTALADOR = ("/SILENT", "/NOCANCEL", "/NORESTART", "/CLOSEAPPLICATIONS", "/ATUALIZACAO=1")
_SHA = re.compile(r"^[0-9a-f]{64}$")
_TAG = re.compile(r"^v?\d+\.\d+\.\d+$")


@dataclass(frozen=True)
class ArquivoSetup:
    """O Setup.exe de uma release, com o que é preciso para conferir o download."""

    nome: str
    url: str
    tamanho: int
    sha256: str  # publicado pelo GitHub e igual ao do SHA256SUMS.txt assinado
    url_somas: str
    url_assinatura: str


@dataclass(frozen=True)
class NovaVersao:
    versao: str
    pagina: str
    novidades: str = ""  # notas da release (markdown), para ler antes de atualizar
    instalador: ArquivoSetup | None = None  # None: a release não tem o que o atualizador precisa


def comparavel(versao: str) -> tuple[int, ...]:
    """'v0.10.2' -> (0, 10, 2). Pedaços não numéricos (ex.: '-beta') são ignorados."""
    return tuple(int(n) for n in re.findall(r"\d+", versao.split("-")[0])[:3])


def nome_instalador(versao: str) -> str:
    return "BestaFera-ModManager-%s-Setup.exe" % versao.removeprefix("v")


def pagina_da_release(tag: str) -> str:
    return "%s/releases/tag/%s" % (PAGINA, urllib.parse.quote(tag, safe=""))


def _url_do_arquivo(tag: str, nome: str) -> str:
    return "%s/releases/download/%s/%s" % (PAGINA, urllib.parse.quote(tag, safe=""), urllib.parse.quote(nome))


def _instalador_de(release: dict, tag: str) -> ArquivoSetup | None:
    assets = {a.get("name"): a for a in release.get("assets", []) if isinstance(a, dict)}
    nome = nome_instalador(tag)
    exe = assets.get(nome)
    if not exe or SOMAS not in assets or ASSINATURA not in assets or not assinatura.tem_chave():
        return None
    digest = str(exe.get("digest") or "")
    sha = digest.removeprefix("sha256:").lower()
    tamanho = int(exe.get("size") or 0)
    if not digest.startswith("sha256:") or not _SHA.match(sha) or not 0 < tamanho <= TETO_INSTALADOR:
        return None
    return ArquivoSetup(
        nome, _url_do_arquivo(tag, nome), tamanho, sha, _url_do_arquivo(tag, SOMAS), _url_do_arquivo(tag, ASSINATURA)
    )


def verificar(versao_atual: str, abrir: rede.Abrir | None = None) -> NovaVersao | None:
    release = rede.baixar_json(_API, abrir)
    tag = str(release.get("tag_name") or "")
    if release.get("draft") or release.get("prerelease") or not _TAG.match(tag):
        return None
    if comparavel(tag) <= comparavel(versao_atual):
        return None
    novidades = str(release.get("body") or "")[:LIMITE_NOVIDADES]
    return NovaVersao(tag, pagina_da_release(tag), novidades, _instalador_de(release, tag))


def ler_somas(texto: str) -> dict[str, str]:
    """SHA256SUMS.txt: '<hash>  <nome>' por linha ('*' antes do nome, do modo binário, também vale)."""
    somas: dict[str, str] = {}
    for linha in texto.splitlines():
        partes = linha.strip().split(maxsplit=1)
        if len(partes) == 2 and _SHA.match(partes[0].lower()):
            somas[partes[1].lstrip("*").strip()] = partes[0].lower()
    return somas


def _esvaziar(pasta: Path) -> None:
    """Apaga downloads antigos. Só arquivos soltos: a pasta é do Mod Manager e não tem subpastas."""
    pasta.mkdir(parents=True, exist_ok=True)
    for item in pasta.iterdir():
        if item.is_file() or item.is_symlink():
            try:
                item.unlink()
            except OSError:  # instalador ainda aberto: fica para a próxima vez
                pass


def limpar(pasta: Path) -> None:
    if pasta.is_dir():
        _esvaziar(pasta)


def baixar(
    nova: NovaVersao,
    pasta: Path,
    progresso: Callable[[int, int], None] | None = None,
    abrir: rede.Abrir | None = None,
) -> Path:
    """Baixa o instalador da versão nova para `pasta` e confere. Devolve o caminho do arquivo."""
    inst = nova.instalador
    if inst is None:
        raise ModManagerErro(
            t(
                "Esta versão não traz um instalador assinado que o Mod Manager consiga conferir, então não dá para "
                "atualizar por aqui. Não instale um arquivo baixado por fora sem conferir a assinatura "
                "(docs/ASSINATURA.md no GitHub)."
            )
        )
    _esvaziar(pasta)
    texto_somas = rede.baixar_bytes(inst.url_somas, abrir, TETO_SOMAS)
    assinatura_somas = rede.baixar_bytes(inst.url_assinatura, abrir, assinatura.TETO_ASSINATURA)
    # a assinatura vale para os bytes exatos que chegaram; só depois disso o conteúdo é lido
    if not assinatura.conferir(texto_somas, assinatura_somas):
        raise RedeErro(
            t(
                "A assinatura do SHA256SUMS.txt não confere com a chave do mantenedor: esta release pode ter sido "
                "adulterada. Atualização cancelada. Não instale esta versão por fora e avise o mantenedor na aba "
                "Security do GitHub."
            )
        )
    somas = ler_somas(texto_somas.decode("utf-8-sig", errors="replace"))
    if somas.get(inst.nome) != inst.sha256:
        raise RedeErro(t("O SHA-256 do instalador não bate com o SHA256SUMS.txt da release. Atualização cancelada."))
    destino = pasta / inst.nome
    rede.baixar_arquivo(inst.url, destino, inst.tamanho, progresso, abrir)
    if destino.stat().st_size != inst.tamanho or fs.hash_arquivo(destino) != inst.sha256:
        destino.unlink(missing_ok=True)
        raise RedeErro(
            t("O instalador baixado não confere com o SHA-256 publicado. Ele foi apagado e nada foi instalado.")
        )
    return destino


def iniciar(instalador: Path, sha256: str) -> None:
    """Confere o hash de novo (o arquivo ficou no disco até agora) e abre o instalador."""
    if not instalador.is_file() or fs.hash_arquivo(instalador) != sha256:
        raise RedeErro(t("O instalador mudou depois do download. Nada foi instalado; tente atualizar de novo."))
    app_instalado.iniciar([str(instalador), *ARGUMENTOS_INSTALADOR])
