"""Tradução de tudo que o usuário lê.

O português do Brasil é o idioma-fonte: o próprio texto em português é a chave.
`t("Arquivo não encontrado: {caminho}", caminho=x)` devolve o texto no idioma ativo.
Texto sem tradução cai no português em vez de quebrar a tela, e o teste
`test_i18n.py` garante que nenhum texto do código ficou sem tradução.

Logs internos (`logging`) não passam por aqui: ficam em português para diagnóstico.
"""

from __future__ import annotations

import locale
import logging

from .idiomas import en_us, es_419

log = logging.getLogger(__name__)

PADRAO = "pt_BR"
IDIOMAS: dict[str, str] = {
    "pt_BR": "Português (Brasil)",
    "en_US": "English (US)",
    "es_419": "Español (Latinoamérica)",
}
CATALOGOS: dict[str, dict[str, str]] = {"pt_BR": {}, "en_US": en_us.TEXTOS, "es_419": es_419.TEXTOS}

_atual = PADRAO


def idioma_do_sistema() -> str:
    """Português ou espanhol se o Windows estiver num deles; inglês para qualquer outro idioma."""
    try:
        codigo = (locale.getlocale()[0] or "").lower()
    except ValueError:  # locale inválido no ambiente: segue o padrão
        codigo = ""
    if codigo.startswith(("pt", "portuguese")):
        return "pt_BR"
    if codigo.startswith(("es", "spanish")):
        return "es_419"
    return "en_US"


def definir_idioma(codigo: str) -> str:
    """Ativa o idioma (código desconhecido vira o do sistema). Devolve o idioma ativo."""
    global _atual
    _atual = codigo if codigo in IDIOMAS else idioma_do_sistema()
    log.info("idioma ativo: %s", _atual)
    return _atual


def idioma_atual() -> str:
    return _atual


def marcar(texto: str) -> str:
    """Marca um texto para tradução sem traduzir agora (rótulos em constantes de módulo,
    que existem antes de o idioma ser escolhido). Traduza na hora de mostrar, com t()."""
    return texto


def marcar_n(singular: str, plural: str, quantidade: int, /) -> str:
    """Escolhe entre singular e plural sem traduzir agora (para textos guardados e traduzidos
    depois, como os da Atividade). Mesma regra de tn()."""
    return singular if quantidade == 1 else plural


def tn(singular: str, plural: str, quantidade: int, /, **valores: object) -> str:
    """Texto no singular ou no plural, já traduzido: `tn("{n} arquivo", "{n} arquivos", n, n=n)`.

    Português, inglês e espanhol usam a mesma regra (só 1 é singular; 0 é plural), então os dois
    textos bastam e cada um é uma chave comum do catálogo. Idioma com outra regra de plural
    precisaria de mais formas aqui."""
    return t(marcar_n(singular, plural, quantidade), **valores)


def t(texto: str, **valores: object) -> str:
    traduzido = CATALOGOS[_atual].get(texto, texto)
    if not valores:
        return traduzido
    try:
        return traduzido.format(**valores)
    except (KeyError, IndexError, ValueError):  # tradução com campo errado: mostra o original
        log.warning("traducao com campos invalidos: %r", texto)
        return texto.format(**valores)
