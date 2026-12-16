"""Site (docs/index.html): a lista de jogos tem de ser a do catálogo do app, sempre.

A lista é gerada por ferramentas/gerar_site.py. Estes testes falham se alguém mudar o catálogo
sem rodar o script, editar a lista à mão ou deixar um jogo novo sem grupo.
"""

import importlib.util
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from bestafera_modmanager.dominio import catalogo

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("gerar_site", RAIZ / "ferramentas" / "gerar_site.py")
gerar_site = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gerar_site)


def _pagina() -> str:
    return (RAIZ / "docs" / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")


class _Itens(HTMLParser):
    """Junta o texto de cada <li data-busca> do trecho gerado."""

    def __init__(self) -> None:
        super().__init__()
        self.itens: list[str] = []
        self._dentro = False

    def handle_starttag(self, tag, attrs):
        if tag == "li" and any(nome == "data-busca" for nome, _ in attrs):
            self._dentro = True
            self.itens.append("")

    def handle_endtag(self, tag):
        if tag == "li":
            self._dentro = False

    def handle_data(self, data):
        if self._dentro:
            self.itens[-1] += data


def test_site_em_dia_com_o_catalogo():
    pagina = _pagina()
    assert gerar_site.aplicar(pagina) == pagina, "Rode: python ferramentas/gerar_site.py"


def test_site_lista_cada_jogo_do_catalogo_uma_vez():
    leitor = _Itens()
    leitor.feed(gerar_site.gerar_trecho())
    assert sorted(leitor.itens) == sorted(j.nome for j in catalogo.JOGOS)


def test_cada_jogo_em_exatamente_um_grupo():
    ids = [jogo_id for _, grupo in gerar_site.GRUPOS for jogo_id in grupo]
    assert sorted(ids) == sorted(j.id for j in catalogo.JOGOS)


def test_grupos_traduzidos_nos_tres_idiomas():
    for titulo, _ in gerar_site.GRUPOS:
        assert set(titulo) == {"pt", "en", "es"}
        assert all(texto.strip() for texto in titulo.values())


def test_jogo_sem_grupo_quebra_a_geracao(monkeypatch):
    novo = catalogo.JOGOS[0].__class__("jogo_novo", "Jogo Novo", ("novo.exe",), None)
    monkeypatch.setattr(gerar_site, "JOGOS", (*catalogo.JOGOS, novo))
    with pytest.raises(SystemExit, match="sem grupo"):
        gerar_site.gerar_trecho()


def test_nome_com_html_nao_vira_html(monkeypatch):
    perigoso = catalogo.JOGOS[0].__class__("re2", '<img src=x onerror="alert(1)"> & Co', ("re2.exe",), None)
    monkeypatch.setattr(gerar_site, "JOGOS", (perigoso, *catalogo.JOGOS[1:]))
    trecho = gerar_site.gerar_trecho()
    assert "<img" not in trecho and 'onerror="' not in trecho
    assert "&lt;img" in trecho and "&amp; Co" in trecho


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("Dragon's Dogma 2", "dragons dogma 2"),
        ("Kunitsu-Gami: Path of the Goddess", "kunitsu gami path of the goddess"),
        ("  Ação  RÁPIDA ", "acao rapida"),
        ("Onimusha 2: Samurai\N{RIGHT SINGLE QUOTATION MARK}s Destiny", "onimusha 2 samurais destiny"),
    ],
)
def test_normalizar_igual_ao_filtro_da_pagina(texto, esperado):
    assert gerar_site.normalizar(texto) == esperado


def test_marcadores_faltando_ou_repetidos_sao_recusados():
    with pytest.raises(SystemExit):
        gerar_site.aplicar("<html></html>")
    dobrado = gerar_site.MARCA_INICIO + gerar_site.MARCA_FIM
    with pytest.raises(SystemExit):
        gerar_site.aplicar(dobrado + dobrado)
    with pytest.raises(SystemExit):
        gerar_site.aplicar(gerar_site.MARCA_FIM + gerar_site.MARCA_INICIO)


def test_pagina_continua_sem_recurso_de_fora():
    """A página promete não carregar nada de outro site (fonte, script, imagem, rastreador)."""
    # Links (<a href>) para fora são permitidos: só abrem se a pessoa clicar. O que não pode é a
    # página buscar sozinha algo de outro endereço ao abrir.
    padrao = r'<(?:script|img|link|iframe|source|video|audio)\b[^>]*\b(?:src|href|srcset)="(?:https?:)?//'
    carregados = re.findall(padrao, _pagina())
    assert not carregados, carregados
