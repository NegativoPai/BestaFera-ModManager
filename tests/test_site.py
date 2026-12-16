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


_spec_capas = importlib.util.spec_from_file_location("baixar_capas", RAIZ / "ferramentas" / "baixar_capas.py")
baixar_capas = importlib.util.module_from_spec(_spec_capas)
_spec_capas.loader.exec_module(baixar_capas)


@pytest.mark.skipif(not gerar_site.USAR_CAPAS, reason="capas desligadas em gerar_site.py")
@pytest.mark.parametrize("jogo", catalogo.JOGOS, ids=lambda j: j.id)
def test_cada_jogo_tem_capa_jpeg_valida(jogo):
    capa = gerar_site.PASTA_CAPAS / ("%s.jpg" % jogo.id)
    assert capa.is_file(), "Falta a capa. Rode: python ferramentas/baixar_capas.py"
    dados = capa.read_bytes()
    assert len(dados) <= baixar_capas.TAMANHO_MAXIMO
    assert baixar_capas.dimensoes_jpeg(dados) == (baixar_capas.LARGURA, baixar_capas.ALTURA)


def test_pasta_de_capas_so_tem_capas_do_catalogo():
    if not gerar_site.PASTA_CAPAS.exists():
        return
    esperados = {"%s.jpg" % j.id for j in catalogo.JOGOS}
    sobrando = {p.name for p in gerar_site.PASTA_CAPAS.iterdir()} - esperados
    assert not sobrando, sobrando


def test_desligar_capas_tira_o_carrossel(monkeypatch):
    monkeypatch.setattr(gerar_site, "USAR_CAPAS", False)
    pagina = gerar_site.aplicar(_pagina())
    assert 'id="carrossel"' not in pagina and "assets/capas/" not in pagina
    assert gerar_site.aplicar(pagina) == pagina  # liga/desliga não estraga os marcadores


def test_carrossel_e_enfeite_escondido_do_leitor_de_tela():
    trecho = gerar_site.gerar_capas()
    assert trecho.count('aria-hidden="true"') == 1
    assert trecho.count('alt=""') == 2 * len(catalogo.JOGOS)


@pytest.mark.parametrize(
    "url",
    [
        "http://shared.akamai.steamstatic.com/a.jpg",
        "https://evil.example/a.jpg",
        "https://shared.akamai.steamstatic.com.evil.example/a.jpg",
        "https://shared.akamai.steamstatic.com:8443/a.jpg",
        "file:///etc/passwd",
    ],
)
def test_baixar_capas_recusa_endereco_fora_da_steam(url):
    assert not baixar_capas._url_permitida(url)
    with pytest.raises(OSError):
        baixar_capas.baixar(url)


def test_dimensoes_jpeg_recusa_o_que_nao_e_jpeg():
    for dados in (b"", b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff\xe0\x00\x01"):
        with pytest.raises(ValueError):
            baixar_capas.dimensoes_jpeg(dados)
    # SOF0 mínimo: altura 215, largura 460
    sof = b"\xff\xd8\xff\xc0\x00\x11\x08" + (215).to_bytes(2, "big") + (460).to_bytes(2, "big") + b"\x03" + b"\x00" * 9
    assert baixar_capas.dimensoes_jpeg(sof) == (460, 215)


def test_csp_so_libera_os_scripts_da_pagina():
    pagina = _pagina()
    csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', pagina).group(1)
    assert csp == gerar_site.politica_de_seguranca(pagina)
    assert "default-src 'none'" in csp and "img-src 'self'" in csp and "base-uri 'none'" in csp
    assert "'unsafe-inline'" not in csp.split("script-src", 1)[1].split(";", 1)[0]
    assert "'unsafe-eval'" not in csp and "http" not in csp
    scripts = re.findall(r"<script>(.*?)</script>", pagina, re.S)
    assert scripts and csp.count("'sha256-") == len(scripts)


def test_script_editado_sem_gerar_e_acusado():
    pagina = _pagina().replace("// Busca na lista de jogos.", "// Busca na lista de jogos (editado).", 1)
    assert gerar_site.aplicar(pagina) != pagina


def test_comandos_de_conferencia_usam_a_versao_atual():
    from bestafera_modmanager import __version__

    nomes = set(re.findall(r"BestaFera-ModManager-\d+\.\d+\.\d+-Setup\.exe", _pagina()))
    assert nomes == {"BestaFera-ModManager-%s-Setup.exe" % __version__}


def test_versao_e_total_de_jogos_saem_do_codigo():
    from bestafera_modmanager import __version__

    pagina = _pagina()
    assert set(re.findall(r'<span class="versao-app">([^<]*)</span>', pagina)) == {__version__}
    assert set(re.findall(r"/releases/tag/v([\d.]+)", pagina)) == {__version__}
    assert re.findall(r"data-total-jogos>(\d+)<", pagina) == [str(len(catalogo.JOGOS))]
    velha = pagina.replace('<span class="versao-app">%s</span>' % __version__, '<span class="versao-app">0.0.1</span>')
    assert gerar_site.aplicar(velha) == pagina  # o gerador conserta sozinho


def test_icones_sao_svg_da_propria_pagina():
    """Ícones em SVG embutido: nada de fonte de ícones ou imagem de outro site."""
    pagina = _pagina()
    assert pagina.count('<svg class="icone"') >= 4
    assert "<use" not in pagina and "xlink:href" not in pagina
