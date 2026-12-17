"""Análise de um addon antes de instalar: o que ele grava, o que é código, o que merece atenção.

Alimenta a prévia transparente. Não decide nada sozinha: o que é proibido já foi
recusado na importação (`leitor_pacote`); aqui só se descreve o que vai acontecer.

Os sinais em Lua são heurística, não garantia: um script pode esconder o que faz.
A tela diz isso com todas as letras.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from ..dominio import seguranca
from ..dominio.modelos import Addon, Loja
from ..i18n import marcar, t
from ..infra import arquivos as fs
from .instalador import destino_no_jogo

_MAX_LUA = 2 * 1024 * 1024  # script maior que isso nem é lido para sinais

_SINAIS_LUA: tuple[tuple[re.Pattern[bytes], str], ...] = (
    (re.compile(rb"\bos\s*\.\s*execute\b|\bio\s*\.\s*popen\b"), marcar("pode abrir programas do Windows")),
    (
        # blt.load_native: plugin em DLL do SuperBLT (PAYDAY 2)
        re.compile(
            rb"\bpackage\s*\.\s*loadlib\b|\bpackage\s*\.\s*cpath\b|require\s*\(?\s*[\"']ffi[\"']"
            rb"|\bblt\s*\.\s*load_native\b"
        ),
        marcar("pode carregar DLL"),
    ),
    (re.compile(rb"\bos\s*\.\s*remove\b|\bos\s*\.\s*rename\b"), marcar("pode apagar ou renomear arquivos")),
    # dohttpreq: pedido HTTP da API do SuperBLT (PAYDAY 2)
    (re.compile(rb"\bdohttpreq\b"), marcar("pode acessar a internet")),
    # padrão de mods com vírus: chamar o PowerShell (ou parentes) com um endereço escondido
    (
        re.compile(
            rb"(?i)\b(?:powershell|pwsh|cmd\.exe|rundll32|regsvr32|mshta|certutil|bitsadmin|wscript|cscript|schtasks)\b"
        ),
        marcar("cita programas do Windows usados por vírus (PowerShell, cmd...)"),
    ),
    # código escondido: montado de números, texto codificado gigante ou carregado de uma string
    (
        re.compile(rb"\bloadstring\b|\bload\s*\(\s*string\s*\.\s*char|(?:\d{1,3}\s*,\s*){80,}|[A-Za-z0-9+/]{400,}"),
        marcar("tem código escondido (ofuscado)"),
    ),
)


@dataclass(frozen=True)
class ArquivoAnalisado:
    destino: str  # relativo à raiz do jogo, já na pasta da loja
    origem: str  # relativo à pasta do addon na biblioteca
    categoria: seguranca.Categoria
    tamanho: int
    sha256: str = ""  # só para código (DLL e Lua): é o que vale conferir
    sinais: tuple[str, ...] = ()


@dataclass
class AnaliseAddon:
    arquivos: list[ArquivoAnalisado] = field(default_factory=list)

    @property
    def tamanho_total(self) -> int:
        return sum(a.tamanho for a in self.arquivos)

    @property
    def nativos(self) -> list[ArquivoAnalisado]:
        return [a for a in self.arquivos if a.categoria == seguranca.Categoria.NATIVO]

    @property
    def scripts(self) -> list[ArquivoAnalisado]:
        return [a for a in self.arquivos if a.categoria == seguranca.Categoria.SCRIPT]

    @property
    def com_sinais(self) -> list[ArquivoAnalisado]:
        return [a for a in self.arquivos if a.sinais]

    @property
    def substitui_carregador(self) -> bool:
        return any(a.destino.lower() == seguranca.CARREGADOR for a in self.arquivos)


def analisar(
    addon: Addon,
    loja: Loja,
    regras: seguranca.Regras = seguranca.REGRAS_RE_ENGINE,
    destinos: dict[str, str] | None = None,
) -> AnaliseAddon:
    """`destinos`: origem -> destino já planejado (o .pak de mod só tem nome na hora de planejar)."""
    analise = AnaliseAddon()
    destinos = destinos or {}
    for rel in addon.arquivos:
        origem = addon.pasta_origem / rel
        categoria = seguranca.classificar(rel, regras)
        codigo = categoria in (seguranca.Categoria.NATIVO, seguranca.Categoria.SCRIPT)
        analise.arquivos.append(
            ArquivoAnalisado(
                destino=destinos.get(rel) or destino_no_jogo(rel, loja),
                origem=rel,
                categoria=categoria,
                tamanho=origem.stat().st_size,
                sha256=fs.hash_arquivo(origem) if codigo else "",
                sinais=_sinais_lua(origem) if categoria == seguranca.Categoria.SCRIPT else (),
            )
        )
    return analise


def _sinais_lua(caminho: Path) -> tuple[str, ...]:
    if caminho.stat().st_size > _MAX_LUA:
        return (t("script grande demais para conferir"),)
    conteudo = caminho.read_bytes()
    return tuple(t(rotulo) for padrao, rotulo in _SINAIS_LUA if padrao.search(conteudo))


def link_virustotal(sha256: str) -> str:
    """Consulta pelo hash: o arquivo não é enviado a lugar nenhum."""
    return "https://www.virustotal.com/gui/file/%s" % sha256
