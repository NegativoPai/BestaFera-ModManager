"""Baixa a capa (imagem "header" da loja Steam) de cada jogo do catálogo para docs/assets/capas/.

    python ferramentas/baixar_capas.py            # baixa só as que faltam
    python ferramentas/baixar_capas.py --forcar   # baixa todas de novo

Ferramenta de quem mantém o site, rodada à mão. NÃO faz parte do app: o app continua só falando
com o GitHub (infra/rede.py). As capas ficam no repositório e o site as serve do próprio GitHub
Pages, então quem visita a página nunca fala com a Steam (nem manda IP para ela).

Cuidados:
- Só HTTPS e só para os endereços da Steam abaixo, inclusive depois de redirecionamento.
- Resposta limitada a TAMANHO_MAXIMO; o arquivo só é gravado se for JPEG de verdade (assinatura
  e dimensões lidas do próprio arquivo), com tamanho de capa.
- Grava num temporário e troca no fim: uma falha no meio não deixa capa pela metade.
- As capas são arte das empresas donas dos jogos. O site as usa só para identificar cada jogo, com
  aviso de marca no rodapé. Se um dono pedir a remoção, desligue USAR_CAPAS em gerar_site.py.
"""

from __future__ import annotations

import argparse
import json
import os
import ssl
import struct
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from bestafera_modmanager.dominio.catalogo import JOGOS, VERSOES  # noqa: E402

PASTA = RAIZ / "docs" / "assets" / "capas"
API = "https://store.steampowered.com/api/appdetails?appids=%d&filters=basic"
HOSTS = frozenset({"store.steampowered.com", "shared.akamai.steamstatic.com", "shared.fastly.steamstatic.com"})
TAMANHO_MAXIMO = 512 * 1024
LARGURA, ALTURA = 460, 215  # capa "header" da Steam
_AGENTE = "BestaFera-ModManager-site/1.0"


def _url_permitida(url: str) -> bool:
    partes = urllib.parse.urlsplit(url)
    return partes.scheme == "https" and partes.hostname in HOSTS and partes.port in (None, 443)


class _SoHostsDaSteam(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # assinatura definida pelo urllib
        if not _url_permitida(newurl):
            raise OSError("Redirecionamento recusado para %s" % newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_ABRIDOR = urllib.request.build_opener(
    urllib.request.HTTPSHandler(context=ssl.create_default_context()), _SoHostsDaSteam()
)


def baixar(url: str) -> bytes:
    if not _url_permitida(url):
        raise OSError("Endereço fora da lista permitida: %s" % url)
    pedido = urllib.request.Request(url, headers={"User-Agent": _AGENTE})
    with _ABRIDOR.open(pedido, timeout=20) as resposta:
        dados = resposta.read(TAMANHO_MAXIMO + 1)
    if len(dados) > TAMANHO_MAXIMO:
        raise OSError("Resposta maior que %d bytes: %s" % (TAMANHO_MAXIMO, url))
    return dados


def dimensoes_jpeg(dados: bytes) -> tuple[int, int]:
    """(largura, altura) lidas do marcador SOF do JPEG. Erro se não for JPEG válido."""
    if not dados.startswith(b"\xff\xd8\xff"):
        raise ValueError("não é JPEG")
    i = 2
    while i + 4 <= len(dados):
        if dados[i] != 0xFF:
            raise ValueError("JPEG malformado")
        marcador = dados[i + 1]
        if marcador in (0xD8, 0x01) or 0xD0 <= marcador <= 0xD7:  # sem tamanho
            i += 2
            continue
        (tamanho,) = struct.unpack(">H", dados[i + 2 : i + 4])
        if tamanho < 2:
            raise ValueError("JPEG malformado")
        if marcador in (0xC0, 0xC1, 0xC2) and i + 9 <= len(dados):
            altura, largura = struct.unpack(">HH", dados[i + 5 : i + 9])
            return largura, altura
        i += 2 + tamanho
    raise ValueError("JPEG sem dimensões")


def url_da_capa(appid: int) -> str:
    """A loja muda o caminho das imagens de jogos novos, então o endereço vem da própria API."""
    resposta = json.loads(baixar(API % appid).decode("utf-8"))
    dados = resposta.get(str(appid), {})
    if not dados.get("success"):
        raise OSError("A Steam não respondeu sobre o appid %d" % appid)
    url = dados.get("data", {}).get("header_image", "")
    if not isinstance(url, str) or not _url_permitida(url):
        raise OSError("Endereço de capa inesperado para o appid %d: %r" % (appid, url))
    return url


def gravar(destino: Path, dados: bytes) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    fd, temporario = tempfile.mkstemp(dir=destino.parent, prefix=".capa-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(dados)
        os.replace(temporario, destino)
    except BaseException:
        Path(temporario).unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--forcar", action="store_true", help="baixa de novo mesmo as que já existem")
    args = parser.parse_args(argv)
    falhas = 0
    for jogo in JOGOS:
        if jogo.id in VERSOES:  # versão do mesmo jogo: usa a capa do principal
            continue
        destino = PASTA / ("%s.jpg" % jogo.id)
        if jogo.steam_appid is None:
            print("- %s: sem appid da Steam; ponha a capa à mão em %s" % (jogo.id, destino.relative_to(RAIZ)))
            continue
        if destino.exists() and not args.forcar:
            continue
        try:
            dados = baixar(url_da_capa(jogo.steam_appid))
            if dimensoes_jpeg(dados) != (LARGURA, ALTURA):
                raise ValueError("tamanho %dx%d, esperado %dx%d" % (*dimensoes_jpeg(dados), LARGURA, ALTURA))
            gravar(destino, dados)
            print("ok %s (%d KB)" % (jogo.id, len(dados) // 1024))
        except (OSError, ValueError) as erro:
            falhas += 1
            print("ERRO %s: %s" % (jogo.id, erro), file=sys.stderr)
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
