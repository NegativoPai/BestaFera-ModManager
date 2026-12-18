"""Site (docs/index.html): a lista de jogos tem de ser a do catálogo do app, sempre.

A lista é gerada por ferramentas/gerar_site.py. Estes testes falham se alguém mudar o catálogo
sem rodar o script, editar a lista à mão ou deixar um jogo novo sem grupo.
"""

import importlib.util
import re
from dataclasses import replace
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
    assert sorted(leitor.itens) == sorted(j.nome for j in gerar_site.jogos_do_site())
    assert "PAYDAY 2 (legacy)" not in leitor.itens  # versão do mesmo jogo: uma linha só


def test_busca_pela_versao_acha_o_jogo_principal():
    assert 'data-busca="payday 2 payday2 payday 2 legacy payday2 legacy">PAYDAY 2<' in gerar_site.gerar_trecho()


def test_cada_jogo_em_exatamente_um_grupo():
    ids = [jogo_id for _, grupo in gerar_site.GRUPOS for jogo_id in grupo]
    assert sorted(ids) == sorted(j.id for j in gerar_site.jogos_do_site())


def test_grupos_traduzidos_nos_tres_idiomas():
    for titulo, _ in gerar_site.GRUPOS:
        assert set(titulo) == {"pt", "en", "es"}
        assert all(texto.strip() for texto in titulo.values())


def test_jogo_sem_grupo_quebra_a_geracao(monkeypatch):
    novo = replace(catalogo.JOGOS[0], id="jogo_novo", nome="Jogo Novo", executaveis=("novo.exe",), steam_appid=None)
    monkeypatch.setattr(gerar_site, "JOGOS", (*catalogo.JOGOS, novo))
    with pytest.raises(SystemExit, match="sem grupo"):
        gerar_site.gerar_trecho()


def test_nome_com_html_nao_vira_html(monkeypatch):
    perigoso = replace(catalogo.JOGOS[0], nome='<img src=x onerror="alert(1)"> & Co')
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
@pytest.mark.parametrize("jogo", gerar_site.jogos_do_site(), ids=lambda j: j.id)
def test_cada_jogo_tem_capa_jpeg_valida(jogo):
    capa = gerar_site.PASTA_CAPAS / ("%s.jpg" % jogo.id)
    assert capa.is_file(), "Falta a capa. Rode: python ferramentas/baixar_capas.py"
    dados = capa.read_bytes()
    assert len(dados) <= baixar_capas.TAMANHO_MAXIMO
    assert baixar_capas.dimensoes_jpeg(dados) == (baixar_capas.LARGURA, baixar_capas.ALTURA)


def test_pasta_de_capas_so_tem_capas_do_catalogo():
    if not gerar_site.PASTA_CAPAS.exists():
        return
    esperados = {"%s.jpg" % j.id for j in gerar_site.jogos_do_site()}  # versões usam a capa do principal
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
    assert trecho.count('alt=""') == 4 * len(gerar_site.jogos_do_site())  # 2 faixas, cada uma repete as capas
    assert trecho.count("faixa ao-contrario") == 1  # duas faixas, em sentidos opostos
    assert "payday2_legacy.jpg" not in trecho  # mesma capa do PAYDAY 2: não repete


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
    assert re.findall(r"data-total-jogos>(\d+)<", pagina) == [str(len(gerar_site.jogos_do_site()))]
    velha = pagina.replace('<span class="versao-app">%s</span>' % __version__, '<span class="versao-app">0.0.1</span>')
    assert gerar_site.aplicar(velha) == pagina  # o gerador conserta sozinho


def test_icones_sao_svg_da_propria_pagina():
    """Ícones em SVG embutido: nada de fonte de ícones ou imagem de outro site."""
    pagina = _pagina()
    assert pagina.count('<svg class="icone"') >= 4
    assert "<use" not in pagina and "xlink:href" not in pagina


_CHANGELOG_EXEMPLO = """# Changelog

## Próxima versão
- Coisa que ainda não saiu.

## 9.9.9
**Uso**
- Botão novo: faz algo útil. Mais detalhes aqui.
- Item quebrado
  em duas linhas.

**Segurança**
- Confere `SHA256SUMS.txt` antes: sempre.
- Veja [o guia](docs/ASSINATURA.md). Nada mais.

## 9.9.8
- Item de outra versão.
"""


def test_novidades_le_so_a_secao_da_versao():
    grupos = gerar_site.novidades(_CHANGELOG_EXEMPLO, "9.9.9")
    assert [nome for nome, _ in grupos] == ["Uso", "Segurança"]
    assert grupos[0][1] == ["Botão novo: faz algo útil. Mais detalhes aqui.", "Item quebrado em duas linhas."]
    assert all("outra versão" not in i and "ainda não saiu" not in i for _, itens in grupos for i in itens)


def test_novidades_sem_a_secao_da_versao_param_a_geracao():
    with pytest.raises(SystemExit, match=r"9\.9\.7"):
        gerar_site.novidades(_CHANGELOG_EXEMPLO, "9.9.7")


@pytest.mark.parametrize(
    ("item", "esperado"),
    [
        ("Botão novo: faz algo útil.", "Botão novo"),
        ("Instalar lê menos. Antes lia mais.", "Instalar lê menos"),
        ('"Atualizar todos (N)..." na aba Mods: leva tudo.', '"Atualizar todos (N)..." na aba Mods'),
        ("Aceita `a.b: c` agora. Fim.", "Aceita `a.b: c` agora"),
        ("Sem ponto final nenhum", "Sem ponto final nenhum"),
        ("Primeira parte curta, " + "x" * 120, "Primeira parte curta"),
    ],
)
def test_resumo_fica_com_a_primeira_frase(item, esperado):
    assert gerar_site.resumo(item) == esperado


def test_resumo_longo_sem_virgula_corta_na_palavra():
    resumo = gerar_site.resumo("palavra " * 30)
    assert len(resumo) <= gerar_site.LIMITE_RESUMO + 1 and resumo.endswith("…") and "palavr…" not in resumo


def test_novidades_nao_viram_html():
    texto = "## %s\n**Uso**\n- <img src=x onerror=alert(1)> e `<b>` e [link](javascript:alert(1)).\n"
    from bestafera_modmanager import __version__

    trecho = gerar_site.gerar_novidades(texto % __version__)
    assert "<img" not in trecho and "<b>" not in trecho and "javascript:" not in trecho
    assert "&lt;img" in trecho and "<code>&lt;b&gt;</code>" in trecho


def test_site_mostra_as_novidades_da_versao_atual():
    from bestafera_modmanager import __version__

    changelog = (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")
    grupos = gerar_site.novidades(changelog, __version__)
    pagina = _pagina()
    for _, itens in grupos:
        for item in itens[: gerar_site.ITENS_POR_GRUPO]:
            assert gerar_site._markdown_em_linha(gerar_site.resumo(item)) in pagina


@pytest.mark.parametrize(
    ("arquivo", "labels"),
    [
        ("pedir-jogo.yml", {"enhancement", "status: needs triage"}),
        ("problema.yml", {"bug", "status: needs triage"}),
    ],
)
def test_formularios_de_issue_do_site_existem_e_tem_labels_do_repo(arquivo, labels):
    """Os links do site ("Peça aqui", "Algo não funcionou") abrem estes formulários; sem eles o
    GitHub mostra uma issue em branco.

    Conferido como texto (a CI não tem PyYAML, e uma dependência nova só para isto não vale).
    """
    caminho = RAIZ / ".github" / "ISSUE_TEMPLATE" / arquivo
    assert "issues/new?template=%s" % arquivo in _pagina()
    texto = caminho.read_text(encoding="utf-8")
    assert re.search(r"^name: \S", texto, re.M) and re.search(r"^description: \S", texto, re.M)
    achadas = re.search(r"^labels: \[(.*)\]$", texto, re.M).group(1)
    assert set(re.findall(r'"([^"]+)"', achadas)) == labels
    assert texto.count("required: true") == 1  # só um campo obrigatório: pedir ajuda tem de ser fácil
    assert "\t" not in texto


def test_todo_formulario_linkado_no_site_existe():
    pasta = RAIZ / ".github" / "ISSUE_TEMPLATE"
    for nome in set(re.findall(r"issues/new\?template=([\w.-]+)", _pagina())):
        assert (pasta / nome).is_file(), nome
