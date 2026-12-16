"""Todo texto que o usuário lê tem tradução em cada idioma, com os mesmos campos {x}."""

from __future__ import annotations

import ast
import string
from pathlib import Path

import pytest

from bestafera_modmanager.i18n import CATALOGOS, IDIOMAS, definir_idioma, t

TRADUCOES = {codigo: textos for codigo, textos in CATALOGOS.items() if codigo != "pt_BR"}

RAIZ = Path(__file__).resolve().parents[1] / "src" / "bestafera_modmanager"


def textos_do_codigo() -> dict[str, str]:
    achados = {}
    for arquivo in RAIZ.rglob("*.py"):
        for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
            if not (isinstance(no, ast.Call) and isinstance(no.func, ast.Name)):
                continue
            # t/marcar: o 1º argumento é o texto; tn/marcar_n: os dois primeiros (singular e plural)
            quantos = {"t": 1, "marcar": 1, "tn": 2, "marcar_n": 2}.get(no.func.id, 0)
            for arg in no.args[:quantos]:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    achados[arg.value] = "%s:%d" % (arquivo.relative_to(RAIZ), no.lineno)
    return achados


def _campos(texto: str) -> set[str]:
    return {c[1] for c in string.Formatter().parse(texto) if c[1]}


def test_todo_idioma_tem_catalogo():
    assert set(CATALOGOS) == set(IDIOMAS)


@pytest.mark.parametrize("codigo", sorted(TRADUCOES))
def test_todo_texto_tem_traducao(codigo):
    textos = TRADUCOES[codigo]
    faltando = {texto: onde for texto, onde in textos_do_codigo().items() if texto not in textos}
    assert not faltando, "\n".join("%s  ->  %r" % (onde, texto) for texto, onde in sorted(faltando.items(), key=str))


@pytest.mark.parametrize("codigo", sorted(TRADUCOES))
def test_traducao_tem_os_mesmos_campos(codigo):
    errados = [k for k, v in TRADUCOES[codigo].items() if _campos(k) != _campos(v)]
    assert not errados, errados


@pytest.mark.parametrize("codigo", sorted(TRADUCOES))
def test_sem_traducao_sobrando(codigo):
    sobrando = set(TRADUCOES[codigo]) - set(textos_do_codigo())
    assert not sobrando, sorted(sobrando)


@pytest.mark.parametrize("codigo", sorted(TRADUCOES))
def test_sem_travessao_em_nenhum_texto(codigo):
    textos = TRADUCOES[codigo]
    assert not [k for k in list(textos) + list(textos.values()) if "\u2014" in k]


@pytest.mark.parametrize("codigo", sorted(TRADUCOES))
def test_traducao_nao_ficou_em_portugues(codigo):
    """Pega texto copiado sem traduzir: inglês e espanhol não usam ã, õ, ç, ê, â, ô nem à."""
    so_do_portugues = set("ãõçêâôàÃÕÇÊÂÔÀ")
    sobrou = [v for v in TRADUCOES[codigo].values() if so_do_portugues & set(v)]
    assert not sobrou, sobrou


def test_troca_de_idioma():
    try:
        definir_idioma("en_US")
        assert t("Instalar") == "Install"
        definir_idioma("es_419")
        assert t("Jogar") == "Jugar"
        assert t("Texto que não existe {x}", x=1) == "Texto que não existe 1"  # cai no português
    finally:
        definir_idioma("pt_BR")


def test_plural_escolhe_a_forma_certa():
    from bestafera_modmanager.i18n import tn

    try:
        definir_idioma("pt_BR")
        assert tn("{n} mod", "{n} mods", 1, n=1) == "1 mod"
        assert tn("{n} mod", "{n} mods", 0, n=0) == "0 mods"
        assert tn("{n} mod", "{n} mods", 2, n=2) == "2 mods"
    finally:
        definir_idioma("pt_BR")


def test_nenhum_texto_com_plural_entre_parenteses():
    """ "arquivo(s)" e "mudança(s)" viraram tn(): singular e plural de verdade."""
    import re

    feio = re.compile(r"\w\((s|is|es)\)")
    achados = {texto: onde for texto, onde in textos_do_codigo().items() if feio.search(texto)}
    from bestafera_modmanager.aplicacao import TEXTOS_ANTIGOS_DA_ATIVIDADE

    antigos = set(TEXTOS_ANTIGOS_DA_ATIVIDADE)  # só para registros antigos continuarem traduzidos
    assert not {k: v for k, v in achados.items() if k not in antigos}
