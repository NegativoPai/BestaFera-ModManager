"""Categoria de um addon, deduzida dos arquivos dele.

Vale para todos os jogos. Os arquivos da RE Engine têm a versão do formato depois da extensão
(`pl0000.mesh.2109108288`, `ch.tex.30`, `som.bnk.2.x64`), então a extensão é procurada
entre os pedaços do nome, não só no fim. A ordem decide quando um mod tem de tudo:
um mod de personagem com malha e textura é "Modelos"; com script junto, é "Scripts".
O usuário pode trocar a categoria à mão (fica guardada por jogo).
"""

from __future__ import annotations

from enum import Enum

from ..i18n import marcar


class Categoria(str, Enum):
    SCRIPTS = "scripts"
    MODELOS = "modelos"
    TEXTURAS = "texturas"
    SONS = "sons"
    TEXTOS = "textos"
    OUTROS = "outros"


NOMES = {
    Categoria.SCRIPTS: marcar("Scripts"),
    Categoria.MODELOS: marcar("Modelos"),
    Categoria.TEXTURAS: marcar("Texturas"),
    Categoria.SONS: marcar("Sons"),
    Categoria.TEXTOS: marcar("Textos"),
    Categoria.OUTROS: marcar("Outros"),
}

# extensão (sem a versão) -> categoria, na ordem de prioridade acima. Vale para todos os motores:
# RE Engine (mesh, tex, msg...), Diesel/PAYDAY 2 (model, texture, stream, strings) e o que é comum.
_EXTENSOES = {
    Categoria.MODELOS: {"mesh", "mdf2", "chain", "clsp", "fbxskel", "skeleton", "rbs", "model"},
    Categoria.TEXTURAS: {"tex", "dds", "texture"},
    Categoria.SONS: {"bnk", "pck", "sbnk", "spck", "wem", "stream", "ogg"},
    Categoria.TEXTOS: {"msg", "strings"},
}
# Código de mod em qualquer pasta: Lua (REFramework, SuperBLT, CET), redscript, Wren (SuperBLT).
_EXT_SCRIPT = (".lua", ".reds", ".wren")
# Plugins em DLL só contam nas pastas de plugin dos carregadores (REFramework, RED4ext).
_PASTAS_DE_PLUGIN = ("reframework/", "red4ext/plugins/")


def _extensoes(caminho: str) -> set[str]:
    nome = caminho.rsplit("/", 1)[-1].lower()
    return set(nome.split(".")[1:])


def deduzir(arquivos: tuple[str, ...] | list[str]) -> Categoria:
    """Categoria de um addon pelos caminhos dos arquivos dele (relativos à raiz do jogo)."""
    caminhos = [a.replace("\\", "/").lower() for a in arquivos]
    if any(c.endswith(_EXT_SCRIPT) or (c.endswith(".dll") and c.startswith(_PASTAS_DE_PLUGIN)) for c in caminhos):
        return Categoria.SCRIPTS
    todas = set().union(*(_extensoes(c) for c in caminhos)) if caminhos else set()
    for categoria, extensoes in _EXTENSOES.items():
        if todas & extensoes:
            return categoria
    return Categoria.OUTROS
