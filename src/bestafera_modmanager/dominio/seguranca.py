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
- Regras por motor: as listas acima são do RE Engine. Jogos de outros motores não têm
  carregador conhecido, então lá a regra é mais fechada: nada na raiz, nenhuma DLL e só as
  pastas de mod do catálogo (`DefinicaoJogo.pastas_de_mod`). Abrir uma exceção exige uma
  regra nova aqui, com teste; nunca uma exceção global.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import PurePosixPath

from .modelos import DefinicaoJogo, Motor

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
# Frameworks de outros motores (CET, RED4ext...) ficam como "fw-<id>" (nucleo/frameworks.py).
PREFIXO_FRAMEWORK = "fw-"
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
    FORA_DA_PASTA_DE_MOD = "fora_da_pasta_de_mod"  # outro motor: fora das pastas de mod do jogo
    PAK = "pak"  # .pak de mod (RE Engine): dados, patch numerado ou pak_mods/ (nucleo/paks.py)


@dataclass(frozen=True)
class Regras:
    """O que um mod pode gravar num jogo. Uma por motor (no RE Engine) ou por jogo (nos outros,
    porque as pastas de mod mudam de jogo para jogo)."""

    raiz_permitida: frozenset[str]  # arquivos que podem ir soltos na raiz do jogo
    pastas_de_dll: tuple[str, ...]  # onde DLL/ASI é aceita (com prévia reforçada); vazio = nunca
    marcas_raiz: tuple[str, ...]  # nomes que mostram que uma pasta do pacote é a raiz do jogo
    # Vazio = qualquer pasta (RE Engine). Preenchido = todo arquivo tem de estar dentro de uma delas.
    pastas_de_mod: tuple[str, ...] = ()
    # Só o RE Engine: .pak na raiz do addon é mod de "patch pak". Vai para a raiz do jogo com o
    # próximo número livre, ou para pak_mods/<addon>/ nos jogos com pak_mods (nucleo/paks.py).
    aceita_pak: bool = False
    # Arquivos soltos no pacote (só estas extensões) que a importação põe nesta pasta de mod.
    pasta_para_soltos: str = ""
    extensoes_soltas: frozenset[str] = frozenset()
    # (pasta, nome): carregadores conhecidos sem suporte, para a mensagem de recusa dizer o que são.
    pastas_sem_suporte: tuple[tuple[str, str], ...] = ()
    # (pasta, nome): pastas dos frameworks do jogo, que só a aba Frameworks instala.
    pastas_de_framework: tuple[tuple[str, str], ...] = ()
    extensoes_script: frozenset[str] = EXTENSOES_SCRIPT
    # Pastas soltas que a importação põe na pasta de mod certa (veja DefinicaoJogo).
    pastas_por_arquivo: tuple[tuple[str, str, str], ...] = ()
    pasta_para_pastas_soltas: str = ""
    pastas_de_conteudo: frozenset[str] = frozenset()


REGRAS_RE_ENGINE = Regras(
    raiz_permitida=RAIZ_PERMITIDA,
    pastas_de_dll=_PASTAS_DE_DLL,
    marcas_raiz=("reframework", "natives", CARREGADOR),
    aceita_pak=True,
)


def regras_do_jogo(definicao: DefinicaoJogo) -> Regras:
    """Regras de um jogo do catálogo. Fora do RE Engine: nada na raiz, nenhuma DLL (os
    carregadores desses jogos, como CET e UE4SS, ainda não têm regra própria) e só as pastas
    de mod do catálogo."""
    if definicao.motor == Motor.RE_ENGINE:
        return REGRAS_RE_ENGINE
    # As pastas sem suporte também marcam a raiz: assim um pacote só de CET é reconhecido e
    # recusado com o nome certo, em vez de "não reconheci o pacote".
    conhecidas = (*definicao.pastas_sem_suporte, *definicao.pastas_de_framework)
    pastas = (*definicao.pastas_de_mod, *(pasta for pasta, _ in conhecidas))
    marcas = tuple(dict.fromkeys(p.split("/", 1)[0] for p in pastas))
    return Regras(
        raiz_permitida=frozenset(),
        pastas_de_dll=definicao.pastas_de_dll,
        marcas_raiz=marcas,
        pastas_de_mod=definicao.pastas_de_mod,
        pasta_para_soltos=definicao.pasta_para_soltos,
        extensoes_soltas=frozenset(definicao.extensoes_soltas),
        pastas_sem_suporte=definicao.pastas_sem_suporte,
        pastas_de_framework=definicao.pastas_de_framework,
        # Lua conta sempre como código, em qualquer motor.
        extensoes_script=EXTENSOES_SCRIPT | frozenset(definicao.extensoes_script),
        pastas_por_arquivo=definicao.pastas_por_arquivo,
        pasta_para_pastas_soltas=definicao.pasta_para_pastas_soltas,
        pastas_de_conteudo=frozenset(definicao.pastas_de_conteudo),
    )


def sem_suporte(rel: str, regras: Regras) -> str:
    """Nome do carregador sem suporte a que este caminho pertence, ou ""."""
    caminho = rel.lower()
    return next((nome for pasta, nome in regras.pastas_sem_suporte if caminho.startswith(pasta)), "")


def id_reservado(pacote_id: str) -> bool:
    """Ids que só o próprio Mod Manager cria: o REFramework e os frameworks ("fw-...")."""
    return pacote_id in IDS_RESERVADOS or pacote_id.startswith(PREFIXO_FRAMEWORK)


def de_framework(rel: str, regras: Regras) -> str:
    """Nome do framework (instalado pela aba Frameworks) a que este caminho pertence, ou "".

    Dentro de uma pasta de mod, só vale a pasta de framework que também está dentro dela:
    red4ext/plugins/archivexl/ é do ArchiveXL, mas red4ext/plugins/outro/ é mod, mesmo
    começando com red4ext/ (que é do RED4ext). Vence a pasta mais comprida."""
    caminho = rel.lower()
    mods = [m for m in regras.pastas_de_mod if caminho.startswith(m)]
    achados = [
        (pasta, nome)
        for pasta, nome in regras.pastas_de_framework
        if caminho.startswith(pasta) and all(pasta.startswith(m) for m in mods)
    ]
    return max(achados, key=lambda a: len(a[0]))[1] if achados else ""


def classificar(rel: str, regras: Regras = REGRAS_RE_ENGINE) -> Categoria:
    """Categoria de um arquivo do pacote, pelo caminho relativo à raiz do jogo."""
    caminho = PurePosixPath(rel.lower())
    ext = caminho.suffix
    if ext in EXTENSOES_BLOQUEADAS:
        return Categoria.BLOQUEADO
    na_raiz = len(caminho.parts) == 1
    if na_raiz and ext == ".pak" and regras.aceita_pak:
        return Categoria.PAK
    if na_raiz and caminho.name not in regras.raiz_permitida:
        return Categoria.DOC if ext in _DOC_NA_RAIZ else Categoria.RAIZ_PROIBIDA
    if regras.pastas_de_mod and not na_raiz and not str(caminho).startswith(regras.pastas_de_mod):
        # Recusa até .ini e .txt: num desses jogos, um .ini fora da pasta de mod pode ser ajuste
        # do motor (ex.: engine/config/), e ignorar em silêncio deixaria o mod pela metade.
        return Categoria.FORA_DA_PASTA_DE_MOD
    if ext in EXTENSOES_NATIVAS:
        lugar_certo = na_raiz or str(caminho).startswith(regras.pastas_de_dll)
        return Categoria.NATIVO if lugar_certo else Categoria.BLOQUEADO
    if ext in regras.extensoes_script:
        return Categoria.SCRIPT
    return Categoria.DADOS


def e_documentacao(nome: str) -> bool:
    """Leia-me, imagem de capa, .ini de instruções: o que costuma vir solto junto do mod."""
    return PurePosixPath(nome.lower()).suffix in _DOC_NA_RAIZ


def extensao_bloqueada(nome: str) -> bool:
    """Para arquivos fora dos addons (raiz do zip, capa): nem na biblioteca eles ficam."""
    return PurePosixPath(nome.lower()).suffix in EXTENSOES_BLOQUEADAS


def taxa_suspeita(tamanho: int, comprimido: int) -> bool:
    return tamanho >= TAXA_MINIMO_BYTES and tamanho > MAX_TAXA_COMPRESSAO * max(comprimido, 1)
