"""Única porta do Mod Manager para a internet. Nenhum outro módulo abre conexão.

Regras:
- Só HTTPS, com o certificado conferido pelo Windows (contexto SSL padrão).
- Só os endereços da lista HOSTS_PERMITIDOS, inclusive nos redirecionamentos
  (o GitHub redireciona downloads para outro domínio dele; nada fora da lista passa).
- Download com teto de tamanho, gravado num arquivo ".parcial" e só renomeado no fim.
- Cada conexão fica anotada em `historico()` para a tela Sobre mostrar ao usuário.
"""

from __future__ import annotations

import json
import logging
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..dominio.erros import RedeErro
from ..i18n import t

log = logging.getLogger(__name__)

HOSTS_PERMITIDOS = frozenset(
    {
        "api.github.com",
        "github.com",
        "codeload.github.com",  # zip de um commit (github.com/<repo>/archive/<commit>.zip redireciona para cá)
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
    }
)
AGENTE = "BestaFera-ModManager"
_BLOCO = 256 * 1024


@dataclass(frozen=True)
class Conexao:
    quando: float
    host: str
    caminho: str


_historico: list[Conexao] = []


def historico() -> list[Conexao]:
    return list(_historico)


def conferir_url(url: str) -> None:
    partes = urllib.parse.urlsplit(url)
    if partes.scheme != "https" or (partes.hostname or "").lower() not in HOSTS_PERMITIDOS:
        raise RedeErro(t("Endereço fora da lista permitida, bloqueado: {host}", host=partes.hostname or url))


class _RedirecionamentoSeguro(urllib.request.HTTPRedirectHandler):
    def redirect_request(  # assinatura definida pelo urllib
        self, req: urllib.request.Request, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> urllib.request.Request | None:
        conferir_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _abridor() -> urllib.request.OpenerDirector:
    contexto = ssl.create_default_context()
    # build_opener entende que estes substituem os padrões; sem proxy de FTP nem arquivo local
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=contexto), _RedirecionamentoSeguro())


Abrir = Callable[..., Any]


def _abrir(url: str, timeout: float, abrir: Abrir | None) -> Any:
    conferir_url(url)
    partes = urllib.parse.urlsplit(url)
    _historico.append(Conexao(time.time(), partes.hostname or "", partes.path))
    log.info("rede: GET https://%s%s", partes.hostname, partes.path)
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "application/json, */*"})
    try:
        return (abrir or _abridor().open)(req, timeout=timeout)
    except RedeErro:
        raise
    except urllib.error.HTTPError as e:
        raise RedeErro(t("O servidor respondeu com erro {codigo}. Tente de novo mais tarde.", codigo=e.code)) from e
    except (urllib.error.URLError, OSError) as e:
        raise RedeErro(t("Sem conexão com {host}. Confira a internet.", host=partes.hostname)) from e


def baixar_bytes(url: str, abrir: Abrir | None = None, teto: int = 5 * 1024 * 1024) -> bytes:
    """Resposta pequena inteira na memória (JSON, lista de hashes)."""
    with _abrir(url, 15, abrir) as resp:
        dados = resp.read(teto + 1)
    if len(dados) > teto:
        raise RedeErro(t("Resposta grande demais de {host}.", host=urllib.parse.urlsplit(url).hostname))
    return dados


def baixar_json(url: str, abrir: Abrir | None = None, teto: int = 5 * 1024 * 1024) -> Any:
    return json.loads(baixar_bytes(url, abrir, teto).decode("utf-8"))


def baixar_arquivo(
    url: str, destino: Path, teto: int, progresso: Callable[[int, int], None] | None = None, abrir: Abrir | None = None
) -> Path:
    """Baixa para `destino` sem nunca deixar um arquivo pela metade com o nome final."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parcial")
    try:
        with _abrir(url, 60, abrir) as resp, open(parcial, "wb") as f:
            total = int(resp.headers.get("Content-Length") or 0)
            if total > teto:
                raise RedeErro(t("O arquivo é maior que o esperado ({mb} MB). Download cancelado.", mb=total // 10**6))
            feito = 0
            while bloco := resp.read(_BLOCO):
                feito += len(bloco)
                if feito > teto:
                    raise RedeErro(t("O arquivo passou do tamanho esperado. Download cancelado."))
                f.write(bloco)
                if progresso:
                    progresso(feito, total)
        parcial.replace(destino)
    except BaseException:
        parcial.unlink(missing_ok=True)
        raise
    return destino
