"""Gera a lista de jogos suportados do site (docs/index.html) a partir do catálogo do app.

    python ferramentas/gerar_site.py             # reescreve o trecho entre os marcadores
    python ferramentas/gerar_site.py --conferir  # só confere (sai com erro se estiver desatualizado)

O catálogo (dominio/catalogo.py) é a única fonte da verdade: um jogo novo entra lá, este script
é rodado e o site acompanha. O teste tests/test_site.py falha na CI se alguém esquecer, então a
página nunca anuncia um jogo que o app não conhece (nem esconde um que ele conhece).

Só o trecho entre MARCA_INICIO e MARCA_FIM é tocado; o resto da página fica como está.
Todo texto que vem do catálogo passa por html.escape: um nome com "<" ou "&" não vira HTML.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from bestafera_modmanager.dominio.catalogo import JOGOS  # noqa: E402

PAGINA = RAIZ / "docs" / "index.html"
MARCA_INICIO = "<!-- jogos:inicio (gerado por ferramentas/gerar_site.py a partir do catálogo; não edite à mão) -->"
MARCA_FIM = "<!-- jogos:fim -->"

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
)

_IDIOMAS = ("pt", "en", "es")


def _rotulo(textos: dict[str, str]) -> str:
    """Um texto por idioma; se for igual nos três, sai um só (sem spans repetidos)."""
    if len(set(textos.values())) == 1:
        return html.escape(textos["pt"])
    return "".join('<span lang="%s">%s</span>' % (i, html.escape(textos[i])) for i in _IDIOMAS)


def _ids_por_grupo_validos() -> None:
    nos_grupos = [jogo_id for _, ids in GRUPOS for jogo_id in ids]
    repetidos = sorted({i for i in nos_grupos if nos_grupos.count(i) > 1})
    catalogo = {j.id for j in JOGOS}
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
    linhas = ['      <div class="jogos-grupos" id="lista-jogos" data-total="%d">' % len(JOGOS)]
    for titulo, ids in GRUPOS:
        linhas.append('        <div class="jogos-grupo">')
        linhas.append('          <h3>%s <span class="contagem">%d</span></h3>' % (_rotulo(titulo), len(ids)))
        linhas.append('          <ul class="jogos">')
        for jogo_id in ids:
            nome = nomes[jogo_id]
            busca = html.escape(termos_busca(jogo_id, nome))
            linhas.append('            <li data-busca="%s">%s</li>' % (busca, html.escape(nome)))
        linhas.append("          </ul>")
        linhas.append("        </div>")
    linhas.append("      </div>")
    return "\n".join(linhas)


def aplicar(pagina: str) -> str:
    """A página com o trecho entre os marcadores trocado pela lista gerada agora."""
    if pagina.count(MARCA_INICIO) != 1 or pagina.count(MARCA_FIM) != 1:
        raise SystemExit("docs/index.html precisa ter exatamente um par de marcadores jogos:inicio/jogos:fim.")
    if pagina.index(MARCA_FIM) < pagina.index(MARCA_INICIO):
        raise SystemExit("Marcadores fora de ordem em docs/index.html.")
    antes, resto = pagina.split(MARCA_INICIO)
    _, depois = resto.split(MARCA_FIM)
    return antes + MARCA_INICIO + "\n" + gerar_trecho() + "\n      " + MARCA_FIM + depois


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
        print("docs/index.html já está em dia com o catálogo (%d jogos)." % len(JOGOS))
        return 0
    if args.conferir:
        print("docs/index.html está desatualizado. Rode: python ferramentas/gerar_site.py", file=sys.stderr)
        return 1
    with PAGINA.open("w", encoding="utf-8", newline="") as f:
        f.write(novo)
    print("docs/index.html atualizado (%d jogos)." % len(JOGOS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
