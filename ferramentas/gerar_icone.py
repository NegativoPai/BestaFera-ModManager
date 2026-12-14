"""Gera a marca e o ícone do app.

    pip install cairocffi pillow
    python ferramentas/gerar_icone.py

A marca é um B entre chaves de programação: { B }. O B é uma haste com dois ">" (código),
a barriga de baixo um pouco maior; as chaves têm o mesmo traço reto e as quinas vivas.
Cor neutra de propósito: a marca não depende da cor de destaque, que o usuário poderá trocar.

Dois arquivos, cada um para um tipo de fundo:
- ícone (recursos/icone.ico, recursos/icone.png, docs/assets/icone.png): símbolo claro sobre uma
  placa grafite. Vai onde o fundo pode ser claro ou escuro: barra de tarefas, atalho, instalador,
  janela e aba do navegador;
- marca (recursos/marca.png, docs/assets/marca.png): só o símbolo claro, para fundos escuros que
  o próprio app controla (barra lateral e cabeçalho do site).
Em 16 e 24 px as chaves espremem o B, então esses tamanhos do ícone usam só o B.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path

import cairocffi as cairo
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
RECURSOS = RAIZ / "recursos"
PAGINA = RAIZ / "docs" / "assets"
SIMBOLO = (0xE8, 0xEA, 0xED)
PLACA = (0x2A, 0x2E, 0x35)
TAMANHOS = (16, 24, 32, 48, 64, 128, 256)
SO_O_B_ATE = 24  # px: até este tamanho, sem as chaves

# Geometria numa grade de 256 x 256.
RAIO_PLACA = 0.18  # fração do lado: cantos levemente arredondados
SIMBOLO_NA_PLACA = 0.78  # fração do lado ocupada pelo símbolo
ESCALA_B_COM_CHAVES = 0.6
ESCALA_B_SOZINHO = 0.98
AJUSTE_OTICO = 10  # a chave da direita chega mais perto: o lado direito do B termina em ponta

Desenho = Callable[[cairo.Context], None]


def _poligono(c: cairo.Context, pontos: list[tuple[float, float]]) -> None:
    c.move_to(*pontos[0])
    for p in pontos[1:]:
        c.line_to(*p)
    c.close_path()
    c.fill()


def _b(c: cairo.Context) -> None:
    """Haste + dois ">" sólidos; ocupa x 36..230 e y 20..236."""
    topo, base, meio = 20, 236, 128
    c.rectangle(36, topo, 46, base - topo)
    c.fill()
    x, esp = 36 + 46 + 16, 48
    for y0, y1, ponta in ((topo, meio, 206), (meio, base, 230)):
        ym = (y0 + y1) / 2
        _poligono(c, [(x, y0), (x + esp, y0), (ponta, ym), (x + esp, y1), (x, y1), (ponta - esp, ym)])


def _b_centrado(c: cairo.Context, escala: float) -> None:
    c.save()
    c.translate(128 - 133 * escala, 128 - 128 * escala)  # 133 e 128: centro da caixa do B
    c.scale(escala, escala)
    _b(c)
    c.restore()


def _chave(c: cairo.Context, x: float, lado: int) -> None:
    """'{' (lado=1) ou '}' (lado=-1): traço de espessura constante, quinas vivas, bico no meio."""
    topo, base, esp, braco, bico = 18, 238, 24, 58, 22
    meio, h = (topo + base) / 2, esp / 2
    linha = [
        (braco, topo + h),
        (bico + h, topo + h),
        (bico + h, meio - bico),
        (h, meio),
        (bico + h, meio + bico),
        (bico + h, base - h),
        (braco, base - h),
    ]
    c.new_path()
    c.move_to(x + lado * linha[0][0], linha[0][1])
    for px, py in linha[1:]:
        c.line_to(x + lado * px, py)
    c.set_line_width(esp)
    c.set_line_join(cairo.LINE_JOIN_MITER)
    c.set_miter_limit(10)
    c.set_line_cap(cairo.LINE_CAP_BUTT)
    c.stroke()


def marca_completa(c: cairo.Context) -> None:
    c.save()
    c.translate(AJUSTE_OTICO / 2, 0)  # recentraliza depois de aproximar a chave da direita
    _chave(c, 6, 1)
    _chave(c, 250 - AJUSTE_OTICO, -1)
    _b_centrado(c, ESCALA_B_COM_CHAVES)
    c.restore()


def so_o_b(c: cairo.Context) -> None:
    _b_centrado(c, ESCALA_B_SOZINHO)


def _forma(desenho: Desenho, tamanho: int) -> Image.Image:
    """Máscara (canal alfa) do desenho no tamanho pedido."""
    superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, tamanho, tamanho)
    c = cairo.Context(superficie)
    c.scale(tamanho / 256, tamanho / 256)
    c.set_source_rgb(1, 1, 1)
    desenho(c)
    superficie.flush()
    dados = bytes(superficie.get_data())
    return Image.frombuffer("RGBA", (tamanho, tamanho), dados, "raw", "BGRA", 0, 1).getchannel("A")


def _simbolo(desenho: Desenho, tamanho: int) -> Image.Image:
    imagem = Image.new("RGBA", (tamanho, tamanho), (*SIMBOLO, 0))
    imagem.putalpha(_forma(desenho, tamanho))
    return imagem


def _placa(tamanho: int) -> Image.Image:
    superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, tamanho, tamanho)
    c = cairo.Context(superficie)
    r = tamanho * RAIO_PLACA
    c.new_path()
    c.arc(tamanho - r, r, r, -math.pi / 2, 0)
    c.arc(tamanho - r, tamanho - r, r, 0, math.pi / 2)
    c.arc(r, tamanho - r, r, math.pi / 2, math.pi)
    c.arc(r, r, r, math.pi, 3 * math.pi / 2)
    c.close_path()
    c.set_source_rgb(*(v / 255 for v in PLACA))
    c.fill()
    superficie.flush()
    dados = bytes(superficie.get_data())
    return Image.frombuffer("RGBA", (tamanho, tamanho), dados, "raw", "BGRA", 0, 1).copy()


def icone(tamanho: int) -> Image.Image:
    """Símbolo claro centrado numa placa grafite."""
    imagem = _placa(tamanho)
    interno = round(tamanho * SIMBOLO_NA_PLACA)
    desenho = so_o_b if tamanho <= SO_O_B_ATE else marca_completa
    deslocamento = (tamanho - interno) // 2
    imagem.alpha_composite(_simbolo(desenho, interno), (deslocamento, deslocamento))
    return imagem


def main() -> None:
    icones = {n: icone(n) for n in TAMANHOS}
    marca = _simbolo(marca_completa, 256)
    for pasta in (RECURSOS, PAGINA):
        icones[256].save(pasta / "icone.png")
        marca.save(pasta / "marca.png")
    icones[256].save(
        RECURSOS / "icone.ico",
        sizes=[(n, n) for n in TAMANHOS],
        append_images=[icones[n] for n in TAMANHOS if n != 256],
    )
    print("ícone e marca gerados em", RECURSOS, "e", PAGINA)


if __name__ == "__main__":
    main()
