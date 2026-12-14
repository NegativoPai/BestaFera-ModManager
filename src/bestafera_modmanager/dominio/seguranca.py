"""Política de segurança dos pacotes: o que nunca entra no jogo e o que exige atenção.

Só regras puras (sem disco). Quem lê pacotes (`leitor_pacote`) e quem mostra a
prévia (`analise`) consultam daqui, para a regra existir num lugar só.

Por que cada lista existe:
- BLOQUEADAS: um mod de RE Engine nunca precisa de programa ou script do Windows.
  Se aparece um, ou o pacote está errado ou é malicioso; nos dois casos, não instala.
- NATIVAS: DLL roda com as mesmas permissões do jogo. É legítimo (REFramework e seus
  plugins), mas o usuário precisa ver e confirmar.
- RAIZ_PERMITIDA: a raiz do jogo tem o executável, os .pak e as DLLs da loja. Um mod
  só pode gravar ali os arquivos conhecidos do REFramework; o resto vai em pastas.
"""

from __future__ import annotations

from enum import Enum
from pathlib import PurePosixPath

EXTENSOES_BLOQUEADAS = frozenset(
    {
        # programas e instaladores
        ".exe",
        ".com",
        ".scr",
        ".pif",
        ".cpl",
        ".msi",
        ".msp",
        ".msix",
        ".appx",
        ".application",
        ".appref-ms",
        ".sys",
        ".inf",
        ".jar",
        ".xll",
        ".msc",
        ".diagcab",
        # scripts do Windows
        ".bat",
        ".cmd",
        ".ps1",
        ".psm1",
        ".psd1",
        ".vbs",
        ".vbe",
        ".js",
        ".jse",
        ".wsf",
        ".wsh",
        ".wsc",
        ".sct",
        ".hta",
        ".reg",
        ".py",
        ".pyw",
        ".chm",
        # arquivos que o Explorer processa só de abrir a pasta (podem vazar a senha da rede via ícone remoto)
        ".lnk",
        ".url",
        ".scf",
        ".library-ms",
        ".searchconnector-ms",
        ".settingcontent-ms",
        ".theme",
        ".themepack",
    }
)
EXTENSOES_NATIVAS = frozenset({".dll", ".asi"})
EXTENSOES_SCRIPT = frozenset({".lua"})
# Únicos arquivos que um mod pode gravar soltos na raiz do jogo (todos do REFramework).
RAIZ_PERMITIDA = frozenset({"dinput8.dll", "reframework_revision.txt", "openvr_api.dll", "openxr_loader.dll"})
# Documentação que costuma vir solta no zip: não vai para o jogo (sujaria a raiz).
_DOC_NA_RAIZ = frozenset({".txt", ".md", ".pdf", ".html", ".htm", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ini"})
# DLL só onde o REFramework carrega: raiz (lista acima) e reframework/plugins. Em qualquer
# outro lugar (ex.: "re2.exe.local/", que o Windows usa para trocar DLLs do sistema) é recusada.
_PASTAS_DE_DLL = ("reframework/plugins/",)
# Ids de pacote que só o próprio Mod Manager cria (um mod comum não pode se passar pelo REFramework).
IDS_RESERVADOS = frozenset({"reframework"})
CARREGADOR = "dinput8.dll"

# Limites contra "zip bomba" (zip pequeno que explode em gigas ao extrair).
MAX_ARQUIVOS = 50_000
MAX_TOTAL_BYTES = 8 * 1024**3
MAX_TAXA_COMPRESSAO = 200  # 1 MB que vira 200 MB só acontece de propósito
TAXA_MINIMO_BYTES = 64 * 1024**2  # arquivos pequenos comprimem muito e é normal


class Categoria(str, Enum):
    DADOS = "dados"  # texturas, malhas, configs: o jogo só lê
    SCRIPT = "script"  # Lua do REFramework
    NATIVO = "nativo"  # DLL: código que roda dentro do jogo
    DOC = "doc"  # documentação solta na raiz: ignorada
    BLOQUEADO = "bloqueado"  # programa/script do Windows: nunca instala
    RAIZ_PROIBIDA = "raiz_proibida"  # arquivo solto na raiz fora da lista


def classificar(rel: str) -> Categoria:
    """Categoria de um arquivo do pacote, pelo caminho relativo à raiz do jogo."""
    caminho = PurePosixPath(rel.lower())
    ext = caminho.suffix
    if ext in EXTENSOES_BLOQUEADAS:
        return Categoria.BLOQUEADO
    na_raiz = len(caminho.parts) == 1
    if na_raiz and caminho.name not in RAIZ_PERMITIDA:
        return Categoria.DOC if ext in _DOC_NA_RAIZ else Categoria.RAIZ_PROIBIDA
    if ext in EXTENSOES_NATIVAS:
        lugar_certo = na_raiz or str(caminho).startswith(_PASTAS_DE_DLL)
        return Categoria.NATIVO if lugar_certo else Categoria.BLOQUEADO
    if ext in EXTENSOES_SCRIPT:
        return Categoria.SCRIPT
    return Categoria.DADOS


def extensao_bloqueada(nome: str) -> bool:
    """Para arquivos fora dos addons (raiz do zip, capa): nem na biblioteca eles ficam."""
    return PurePosixPath(nome.lower()).suffix in EXTENSOES_BLOQUEADAS


def taxa_suspeita(tamanho: int, comprimido: int) -> bool:
    return tamanho >= TAXA_MINIMO_BYTES and tamanho > MAX_TAXA_COMPRESSAO * max(comprimido, 1)
