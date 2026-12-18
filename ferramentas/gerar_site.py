"""Gera a lista de jogos suportados do site (docs/index.html) a partir do catálogo do app.

    python ferramentas/gerar_site.py             # reescreve o trecho entre os marcadores
    python ferramentas/gerar_site.py --conferir  # só confere (sai com erro se estiver desatualizado)

O catálogo (dominio/catalogo.py) é a única fonte da verdade: um jogo novo entra lá, este script
é rodado e o site acompanha. O teste tests/test_site.py falha na CI se alguém esquecer, então a
página nunca anuncia um jogo que o app não conhece (nem esconde um que ele conhece).

Só os trechos entre marcadores (jogos, capas, novidades), a versão e a CSP são tocados; o resto
da página fica como está. Todo texto que vem do catálogo ou do CHANGELOG.md passa por
html.escape: um nome com "<" ou "&" não vira HTML.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from bestafera_modmanager import __version__  # noqa: E402
from bestafera_modmanager.dominio.catalogo import JOGOS, VERSOES  # noqa: E402

PAGINA = RAIZ / "docs" / "index.html"
# Capas dos jogos no carrossel. São arte dos donos dos jogos, usadas só para identificar cada um
# (aviso de marca no rodapé). Se um dono pedir a remoção: USAR_CAPAS = False, rode o script e
# apague docs/assets/capas/. A lista de jogos não depende disto.
USAR_CAPAS = True
PASTA_CAPAS = RAIZ / "docs" / "assets" / "capas"
SEGUNDOS_POR_CAPA = 6  # devagar de propósito: cerca de 40 px por segundo

MARCA_INICIO = "<!-- jogos:inicio (gerado por ferramentas/gerar_site.py a partir do catálogo; não edite à mão) -->"
MARCA_FIM = "<!-- jogos:fim -->"
CAPAS_INICIO = "<!-- capas:inicio (gerado por ferramentas/gerar_site.py; não edite à mão) -->"
CAPAS_FIM = "<!-- capas:fim -->"
NOVIDADES_INICIO = (
    "<!-- novidades:inicio (gerado por ferramentas/gerar_site.py a partir do CHANGELOG.md; não edite à mão) -->"
)
NOVIDADES_FIM = "<!-- novidades:fim -->"

# Novidades da versão atual: a seção "## <versão>" do CHANGELOG.md, um cartão por grupo
# ("**Uso**", "**Segurança**"...) com a primeira frase de cada item. Mudou o changelog ou a
# versão, rode este script (o teste da CI cobra).
CHANGELOG = RAIZ / "CHANGELOG.md"
ITENS_POR_GRUPO = 5
LIMITE_RESUMO = 100  # caracteres por item no cartão
TITULOS_NOVIDADES: dict[str, dict[str, str]] = {
    "Uso": {"pt": "Uso", "en": "Using the app", "es": "Uso"},
    "Interface": {"pt": "Interface", "en": "Interface", "es": "Interfaz"},
    "Desempenho": {"pt": "Desempenho", "en": "Performance", "es": "Rendimiento"},
    "Segurança": {"pt": "Segurança", "en": "Security", "es": "Seguridad"},
}

# Grupos do site, na ordem em que aparecem. Cada id do catálogo tem de estar em exatamente um
# grupo (o teste confere): um jogo novo sem grupo quebra a CI em vez de sumir da página.
# Nomes de série são nomes próprios e não se traduzem; só o grupo genérico tem tradução.
GRUPOS: tuple[tuple[dict[str, str], tuple[str, ...]], ...] = (
    ({"pt": "Resident Evil", "en": "Resident Evil", "es": "Resident Evil"}, ("re2", "re3", "re4", "re7", "re8", "re9")),
    ({"pt": "Monster Hunter", "en": "Monster Hunter", "es": "Monster Hunter"}, ("mhrise", "mhwilds", "mhstories3")),
    ({"pt": "Onimusha", "en": "Onimusha", "es": "Onimusha"}, ("onimusha2", "onimusha_wots")),
    (
        {"pt": "Outros jogos da RE Engine", "en": "Other RE Engine games", "es": "Otros juegos de RE Engine"},
        ("dmc5", "sf6", "dd2", "drdr", "ggr", "gs456", "kunitsu", "starforce"),
    ),
    ({"pt": "Outros motores", "en": "Other engines", "es": "Otros motores"}, ("cyberpunk2077", "payday2")),
)

_IDIOMAS = ("pt", "en", "es")


def _rotulo(textos: dict[str, str]) -> str:
    """Um texto por idioma; se for igual nos três, sai um só (sem spans repetidos)."""
    if len(set(textos.values())) == 1:
        return html.escape(textos["pt"])
    return "".join('<span lang="%s">%s</span>' % (i, html.escape(textos[i])) for i in _IDIOMAS)


def jogos_do_site() -> tuple:
    """Uma linha e uma capa por jogo: versões do mesmo jogo (catalogo.VERSOES, ex.: PAYDAY 2 e o
    legacy) ficam só no principal, e a busca pelo nome da versão acha ele."""
    return tuple(j for j in JOGOS if j.id not in VERSOES)


def _ids_por_grupo_validos() -> None:
    nos_grupos = [jogo_id for _, ids in GRUPOS for jogo_id in ids]
    repetidos = sorted({i for i in nos_grupos if nos_grupos.count(i) > 1})
    catalogo = {j.id for j in jogos_do_site()}
    sem_grupo = sorted(catalogo - set(nos_grupos))
    fora_do_catalogo = sorted(set(nos_grupos) - catalogo)
    problemas = []
    if repetidos:
        problemas.append("em mais de um grupo: " + ", ".join(repetidos))
    if sem_grupo:
        problemas.append("sem grupo (acrescente em GRUPOS): " + ", ".join(sem_grupo))
    if fora_do_catalogo:
        problemas.append("em GRUPOS mas não no catálogo: " + ", ".join(fora_do_catalogo))
    if problemas:
        raise SystemExit("ferramentas/gerar_site.py: " + "; ".join(problemas))


def normalizar(texto: str) -> str:
    """Mesma regra do filtro em JavaScript da página: minúsculas, sem acento, sem apóstrofo e
    qualquer outro sinal vira espaço. Assim "dragons dogma", "Dragon's" e "DRAGON" acham o jogo."""
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c))
    sem_apostrofo = sem_acento.replace("'", "").replace("\u2019", "")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem_apostrofo).split())


def termos_busca(jogo_id: str, nome: str) -> str:
    """Nome normalizado mais o id do catálogo, que costuma ser a sigla (re4, dmc5, sf6, dd2)."""
    return normalizar(nome) + " " + normalizar(jogo_id.replace("_", " "))


def gerar_trecho() -> str:
    """HTML da lista (sem os marcadores), com indentação igual à da página."""
    _ids_por_grupo_validos()
    nomes = {j.id: j.nome for j in JOGOS}
    linhas = ['      <div class="jogos-grupos" id="lista-jogos" data-total="%d">' % len(jogos_do_site())]
    for titulo, ids in GRUPOS:
        linhas.append('        <div class="jogos-grupo">')
        linhas.append('          <h3>%s <span class="contagem">%d</span></h3>' % (_rotulo(titulo), len(ids)))
        linhas.append('          <ul class="jogos">')
        for jogo_id in ids:
            nome = nomes[jogo_id]
            versoes = [v for v, principal in VERSOES.items() if principal == jogo_id]
            busca = html.escape(" ".join(termos_busca(i, nomes[i]) for i in [jogo_id, *versoes]))
            linhas.append('            <li data-busca="%s">%s</li>' % (busca, html.escape(nome)))
        linhas.append("          </ul>")
        linhas.append("        </div>")
    linhas.append("      </div>")
    return "\n".join(linhas)


MIN_CAPAS_DUAS_FAIXAS = 10  # abaixo disso, cada metade não enche a largura da página


def gerar_capas() -> str:
    """Carrossel de capas em duas faixas: a de cima anda para a esquerda e a de baixo para a
    direita, cada uma com metade dos jogos (nenhuma capa aparece nas duas). Com poucos jogos sai
    uma faixa só. Cada faixa traz as capas dela duas vezes seguidas, para a animação dar a volta
    sem pulo.

    Tudo fica com aria-hidden: é enfeite, e a lista logo abaixo já diz os mesmos jogos para
    leitor de tela. As imagens vêm do próprio site (assets/capas), nunca de fora.
    """
    if not USAR_CAPAS:
        return ""
    jogos = jogos_do_site()
    if len(jogos) >= MIN_CAPAS_DUAS_FAIXAS:
        meio = (len(jogos) + 1) // 2
        faixas = [(jogos[:meio], "faixa"), (jogos[meio:], "faixa ao-contrario")]
    else:
        faixas = [(jogos, "faixa")]
    linhas = ['      <div class="carrossel" id="carrossel" aria-hidden="true">']
    for grupo, classe in faixas:
        imagens = [
            '<img src="assets/capas/%s.jpg" width="460" height="215" alt="" decoding="async">' % html.escape(j.id)
            for j in grupo
        ]
        linhas.append('        <div class="%s" style="--duracao: %ds">' % (classe, SEGUNDOS_POR_CAPA * len(grupo)))
        linhas += ["          " + img for img in imagens + imagens]
        linhas.append("        </div>")
    linhas.append("      </div>")
    return "\n".join(linhas)


def _secao_do_changelog(texto: str, versao: str) -> list[str]:
    """Linhas entre "## <versao>" e o próximo "## ". Sem a seção, para com erro: a página nunca
    anuncia novidades de outra versão, nem fica sem elas em silêncio."""
    linhas = texto.replace("\r\n", "\n").split("\n")
    cabecalho = "## " + versao
    try:
        inicio = next(i for i, linha in enumerate(linhas) if linha.strip() == cabecalho)
    except StopIteration:
        raise SystemExit("CHANGELOG.md não tem a seção %r (versão do app)." % cabecalho) from None
    fim = next((i for i in range(inicio + 1, len(linhas)) if linhas[i].startswith("## ")), len(linhas))
    return linhas[inicio + 1 : fim]


def novidades(texto: str, versao: str) -> list[tuple[str, list[str]]]:
    """Grupos ("**Uso**", "**Segurança**"...) da seção da versão, cada um com seus itens ("- ")."""
    grupos: list[tuple[str, list[str]]] = []
    for linha in _secao_do_changelog(texto, versao):
        limpa = linha.strip()
        grupo = re.fullmatch(r"\*\*(.+?)\*\*", limpa)
        if grupo:
            grupos.append((grupo.group(1), []))
        elif limpa.startswith("- "):
            if not grupos:
                grupos.append(("", []))
            grupos[-1][1].append(limpa[2:])
        elif limpa and grupos and grupos[-1][1]:
            grupos[-1][1][-1] += " " + limpa  # item quebrado em mais de uma linha
    grupos = [(nome, itens) for nome, itens in grupos if itens]
    if not grupos:
        raise SystemExit("A seção ## %s do CHANGELOG.md não tem nenhum item." % versao)
    return grupos


def resumo(item: str) -> str:
    """Só a primeira frase do item: até o primeiro ": " ou ". " fora de aspas e de `código`.

    No changelog cada item já começa pelo que mudou ("Atualizar mods de verdade: a versão
    nova..."), então isso basta para o site; o texto inteiro fica na página da release.
    """
    frase = item.rstrip(".")
    aspas = codigo = False
    for i, c in enumerate(item):
        if c == "`":
            codigo = not codigo
        elif c == '"' and not codigo:
            aspas = not aspas
        elif c in ":." and not aspas and not codigo and item[i + 1 : i + 2] == " ":
            frase = item[:i]
            break
    if len(frase) <= LIMITE_RESUMO or frase.count("`") % 2:
        return frase
    # Frase longa demais para um cartão: fica até a última vírgula que cabe; sem vírgula, corta
    # na última palavra inteira e põe reticências.
    virgula = frase.rfind(", ", 0, LIMITE_RESUMO)
    if virgula > 0 and frase[:virgula].count("`") % 2 == 0:
        return frase[:virgula]
    espaco = frase.rfind(" ", 0, LIMITE_RESUMO)
    return frase[: espaco if espaco > 0 else LIMITE_RESUMO].rstrip(",;") + "…"


def _markdown_em_linha(texto: str) -> str:
    """O pouco de Markdown que o changelog usa numa linha, já escapado: `código` vira <code>,
    [texto](link) vira só o texto e **negrito** perde os asteriscos. Nada do arquivo vira HTML
    por conta própria: tudo passa por html.escape antes."""
    texto = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", texto)
    texto = texto.replace("**", "")
    partes = texto.split("`")
    if len(partes) % 2 == 0:  # crase sem par: trata tudo como texto comum
        return html.escape(texto.replace("`", ""))
    return "".join(html.escape(p) if i % 2 == 0 else "<code>%s</code>" % html.escape(p) for i, p in enumerate(partes))


def gerar_novidades(texto_changelog: str | None = None) -> str:
    """Cartões com o resumo das novidades da versão atual, um por grupo do changelog.

    O changelog é escrito em português; em inglês e espanhol o site diz isso em vez de esconder.
    """
    if texto_changelog is None:
        texto_changelog = CHANGELOG.read_text(encoding="utf-8")
    linhas = ['      <div class="grade novidades" lang="pt-BR">']
    for nome, itens in novidades(texto_changelog, __version__):
        titulo = _rotulo(TITULOS_NOVIDADES.get(nome, {i: nome for i in _IDIOMAS})) if nome else ""
        linhas.append('        <div class="cartao"><div class="marcador"></div>')
        if titulo:
            linhas.append("          <h3>%s</h3>" % titulo)
        linhas.append('          <ul class="lista">')
        for item in itens[:ITENS_POR_GRUPO]:
            linhas.append("            <li>%s</li>" % _markdown_em_linha(resumo(item)))
        linhas.append("          </ul>")
        linhas.append("        </div>")
    linhas.append("      </div>")
    return "\n".join(linhas)


def _trocar(pagina: str, inicio: str, fim: str, conteudo: str) -> str:
    if pagina.count(inicio) != 1 or pagina.count(fim) != 1:
        raise SystemExit("docs/index.html precisa ter exatamente um par de marcadores %r/%r." % (inicio, fim))
    if pagina.index(fim) < pagina.index(inicio):
        raise SystemExit("Marcadores fora de ordem em docs/index.html.")
    antes, resto = pagina.split(inicio)
    _, depois = resto.split(fim)
    return antes + inicio + "\n" + (conteudo + "\n" if conteudo else "") + "      " + fim + depois


_INSTALADOR = re.compile(r"BestaFera-ModManager-\d+\.\d+\.\d+-Setup\.exe")
_VERSAO_APP = re.compile(r'(<span class="versao-app">)[^<]*(</span>)')
_TAG_RELEASE = re.compile(r"/releases/tag/v\d+\.\d+\.\d+")
_TOTAL_JOGOS = re.compile(r"(<span class=\"contagem\" data-total-jogos>)\d*(</span>)")
_SCRIPT = re.compile(r"<script>(.*?)</script>", re.S)
_CSP = re.compile(r'<meta http-equiv="Content-Security-Policy" content="[^"]*">')


def politica_de_seguranca(pagina: str) -> str:
    """Content-Security-Policy da página: nada de fora, e só os scripts que estão nela agora.

    Cada <script> entra pelo SHA-256 do próprio texto. Um script injetado (ou um editado sem
    rodar este gerador) não roda, e o teste da CI acusa a diferença. Estilo inline continua
    liberado: o <style> da página e o tempo do carrossel (style="--duracao") usam isso, e CSS não
    executa código. Imagens só do próprio site; sem formulário, sem <base>, sem objeto.
    """
    hashes = sorted(
        "'sha256-%s'" % base64.b64encode(hashlib.sha256(corpo.encode("utf-8")).digest()).decode("ascii")
        for corpo in _SCRIPT.findall(pagina)
    )
    return "; ".join(
        (
            "default-src 'none'",
            "img-src 'self'",
            "style-src 'unsafe-inline'",
            "script-src " + " ".join(hashes),
            "base-uri 'none'",
            "form-action 'none'",
        )
    )


def aplicar(pagina: str) -> str:
    """A página com os trechos gerados em dia: lista de jogos, capas, novidades da versão (do
    CHANGELOG.md), versão do app (comandos de conferência, rodapé e link da release), total de
    jogos e a política de segurança, que vem por último porque depende do texto final dos scripts."""
    pagina = _trocar(pagina, MARCA_INICIO, MARCA_FIM, gerar_trecho())
    pagina = _trocar(pagina, CAPAS_INICIO, CAPAS_FIM, gerar_capas())
    pagina = _trocar(pagina, NOVIDADES_INICIO, NOVIDADES_FIM, gerar_novidades())
    pagina = _INSTALADOR.sub("BestaFera-ModManager-%s-Setup.exe" % __version__, pagina)
    pagina = _VERSAO_APP.sub(r"\g<1>%s\g<2>" % __version__, pagina)
    pagina = _TAG_RELEASE.sub("/releases/tag/v%s" % __version__, pagina)
    pagina = _TOTAL_JOGOS.sub(r"\g<1>%d\g<2>" % len(jogos_do_site()), pagina)
    if len(_CSP.findall(pagina)) != 1:
        raise SystemExit("docs/index.html precisa ter exatamente uma meta Content-Security-Policy.")
    meta = '<meta http-equiv="Content-Security-Policy" content="%s">' % politica_de_seguranca(pagina)
    return _CSP.sub(lambda _: meta, pagina)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--conferir", action="store_true", help="só confere; não grava nada")
    args = parser.parse_args(argv)
    # newline="" preserva o fim de linha que o arquivo já tem (o git pode trocar no Windows)
    with PAGINA.open(encoding="utf-8", newline="") as f:
        atual = f.read()
    novo = aplicar(atual.replace("\r\n", "\n"))
    if "\r\n" in atual:
        novo = novo.replace("\n", "\r\n")
    if novo == atual:
        print("docs/index.html já está em dia com o catálogo (%d jogos)." % len(jogos_do_site()))
        return 0
    if args.conferir:
        print("docs/index.html está desatualizado. Rode: python ferramentas/gerar_site.py", file=sys.stderr)
        return 1
    with PAGINA.open("w", encoding="utf-8", newline="") as f:
        f.write(novo)
    print("docs/index.html atualizado (%d jogos)." % len(jogos_do_site()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
