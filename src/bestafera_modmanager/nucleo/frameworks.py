"""Frameworks de jogos fora do RE Engine (Cyberpunk 2077: CET, RED4ext, redscript, ArchiveXL...;
PAYDAY 2: SuperBLT e BeardLib).

São programas que rodam dentro do jogo e carregam os mods de script. Por isso NUNCA entram
como mod comum (o leitor de pacotes recusa os arquivos deles) e só são instalados por aqui,
com a mesma confiança em camadas do REFramework, só que mais estrita:

1. Origem: só o repositório oficial de cada um no GitHub, por HTTPS (`infra/rede.py`), e só
   um zip com o nome esperado da release mais recente.
2. Integridade: a release PRECISA publicar o SHA-256 do zip ("digest"). Sem ele, nada é
   instalado (o REFramework antigo ainda pergunta; aqui não há exceção).
3. Conteúdo: cada DLL, ASI ou EXE do zip tem de estar na lista exata do framework, e todo
   o resto tem de ficar nas pastas dele. Um arquivo fora disso recusa o zip inteiro. Um
   arquivo que cairia numa pasta de mod do jogo também (a pasta do framework tem de estar
   dentro dela, como red4ext/plugins/archivexl/).
4. Instalação pelo mesmo Instalador dos mods (pacote "fw-<id>"): backup, diário e
   desinstalação limpa. A cópia fica em <biblioteca>/.frameworks/, fora da lista de mods.

Único EXE que entra no jogo: o compilador do redscript (engine/tools/scc.exe). Quem o roda é
o próprio jogo, com o RED4ext; o Mod Manager nunca executa nada.

Parte extra (SuperBLT): a DLL vem da release oficial como os outros, mas o basemod (os scripts
em mods/base) não tem release no GitHub e o SuperBLT o baixaria de outro site sem conferir
assinatura. O app baixa o zip de um commit FIXO do repositório oficial no GitHub e confere o
SHA-256 de CADA arquivo com a lista em recursos/<lista> (o zip que o GitHub monta pode mudar
de bytes; os arquivos de um commit não). Arquivo a mais, a menos ou diferente recusa tudo.

Só commit fixo (BeardLib): framework sem release nenhuma no GitHub (asset vazio). Tudo vem da
parte extra, do commit de uma tag oficial, e não tem DLL/EXE. A versão só muda quando o Mod
Manager muda o commit (e a lista), nunca sozinha.
"""

from __future__ import annotations

import hashlib
import logging
import re
import shutil
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ..dominio import seguranca
from ..dominio.erros import ModManagerErro, PacoteBloqueadoErro, RedeErro
from ..dominio.modelos import Addon, DefinicaoJogo, EstadoJogo, JogoInstalado, RegistroAddon, chave_addon
from ..i18n import marcar, t
from ..infra import arquivos as fs
from ..infra import recursos, rede
from . import leitor_pacote
from .reframework import AUSENTE, CONFERIDO, NAO_CONFERIDO, OFICIAL, POR_FORA, SEM_CONFERENCIA, Download

log = logging.getLogger(__name__)

__all__ = [
    "AUSENTE",
    "CONFERIDO",
    "NAO_CONFERIDO",
    "OFICIAL",
    "POR_FORA",
    "SEM_CONFERENCIA",
    "Framework",
    "frameworks_do_jogo",
]

_API_ULTIMA = "https://api.github.com/repos/%s/releases/latest"
TETO_DOWNLOAD = 100 * 1024**2  # o maior (CET) tem ~35 MB
TETO_EXTRA = 10 * 1024**2  # o basemod do SuperBLT tem ~0,3 MB zipado
PASTA_COPIAS = ".frameworks"  # dentro da biblioteca do jogo; começa com "." para a lista de mods ignorar
_EXT_CODIGO = frozenset({".dll", ".asi", ".exe"})


@dataclass(frozen=True)
class Framework:
    id: str
    nome: str
    repositorio: str  # dono/projeto no GitHub
    asset: str  # regex do nome do zip na release (inteiro, com ^ e $)
    nativos: frozenset[str]  # DLL/ASI/EXE (minúsculas) que o zip TEM de trazer, e os únicos aceitos
    permitidos: tuple[str, ...]  # pastas ("x/") ou arquivos exatos (minúsculas) onde o resto pode ficar
    descricao: str = ""  # marcada para tradução
    depende: tuple[str, ...] = ()  # ids de outros frameworks que precisam estar instalados
    usado_por: tuple[str, ...] = ()  # pastas de mod cujos mods precisam deste framework
    # Leia-me e imagens soltos na raiz do zip (o SuperBLT traz README.txt e capturas): ficam de fora
    # em vez de recusar o zip. Só documentação (seguranca.e_documentacao) e só na raiz.
    descartar_docs_na_raiz: bool = False
    # Parte que não tem release: zip de um commit fixo de outro repositório oficial no GitHub, com o
    # SHA-256 de cada arquivo conferido com recursos/<extra_lista> (veja ferramentas/lista_sha256_commit.py).
    extra_repositorio: str = ""
    extra_commit: str = ""
    extra_lista: str = ""
    destino_extra: str = ""
    # Só funciona com este executável na pasta do jogo (ex.: o SuperBLT 64-bit só no PAYDAY2.exe).
    # Com o link, o motivo é de versão que o app não instala; sem link, é só a versão errada aqui.
    executavel: str = ""
    motivo_sem_executavel: str = ""  # marcado para tradução
    # Página oficial (https) onde o usuário acha a versão que o Mod Manager não instala. Só vira
    # botão; o app nunca baixa nada dela (rede.py segue só com o GitHub).
    link_sem_executavel: str = ""
    # Tag do commit fixo (mostrada ao usuário). Obrigatória no modo "só commit fixo" (asset vazio).
    extra_versao: str = ""

    def __post_init__(self) -> None:
        # Fixo no código: um erro aqui quebra a importação e o CI, nunca o usuário.
        regras_ok = all(
            n == n.lower() and PurePosixPath(n).suffix in _EXT_CODIGO and _relativo(n) for n in self.nativos
        ) and all(p == p.lower() and _relativo(p.rstrip("/")) for p in self.permitidos)
        if not (self.id.isascii() and self.id.isalnum() and self.id == self.id.lower()) or not regras_ok:
            raise ValueError("framework mal definido: %s" % self.id)
        if (not self.nativos and not self.so_commit) or not all(_permitido(self, n) for n in self.nativos):
            raise ValueError("framework sem arquivo principal ou com nativo fora das pastas: %s" % self.id)
        if self.so_commit and (
            self.nativos or not self.extra_commit or not self.extra_versao or self.extra_repositorio != self.repositorio
        ):
            raise ValueError("framework só de commit mal definido: %s" % self.id)
        extra = (self.extra_repositorio, self.extra_commit, self.extra_lista, self.destino_extra)
        if any(extra) and not (
            all(extra)
            and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", self.extra_repositorio)
            and re.fullmatch(r"[0-9a-f]{40}", self.extra_commit)
            and self.destino_extra.endswith("/")
            and _relativo(self.destino_extra.rstrip("/"))
            and _permitido(self, self.destino_extra + "x")
        ):
            raise ValueError("framework com parte extra mal definida: %s" % self.id)
        if bool(self.executavel) != bool(self.motivo_sem_executavel) or self.executavel != self.executavel.lower():
            raise ValueError("framework com executável mal definido: %s" % self.id)
        if self.link_sem_executavel and not (
            self.executavel and re.fullmatch(r"https://[a-z0-9.-]+/[^\s]*", self.link_sem_executavel)
        ):
            raise ValueError("framework com link mal definido: %s" % self.id)

    @property
    def so_commit(self) -> bool:
        """Sem release: tudo vem do zip de um commit fixo (veja o topo do módulo)."""
        return not self.asset

    @property
    def pacote_id(self) -> str:
        return seguranca.PREFIXO_FRAMEWORK + self.id

    @property
    def chave(self) -> str:
        return chave_addon(self.pacote_id, self.id)

    @property
    def pagina(self) -> str:
        return "https://github.com/%s" % self.repositorio

    @property
    def url_extra(self) -> str:
        """Zip do commit fixo (o GitHub redireciona para codeload.github.com, também da lista)."""
        if not self.extra_commit:
            return ""
        return "https://github.com/%s/archive/%s.zip" % (self.extra_repositorio, self.extra_commit)


def _relativo(caminho: str) -> bool:
    if not caminho or "\\" in caminho or ":" in caminho:
        return False
    return all(p not in ("", ".", "..") for p in caminho.split("/"))


def _permitido(fw: Framework, rel_minusculo: str) -> str:
    """A entrada de `permitidos` que cobre este arquivo (a mais comprida), ou ""."""
    achados = [p for p in fw.permitidos if rel_minusculo == p or (p.endswith("/") and rel_minusculo.startswith(p))]
    return max(achados, key=len) if achados else ""


_REDSCRIPT_DEPS = ("red4ext", "redscript")

# Layouts conferidos nos zips oficiais (dez/2026), versões antigas e as mais novas: CET 1.37.1 e 1.39.2,
# RED4ext 1.30.0 e 1.32.0, redscript 0.5.32 e 1.0.5, ArchiveXL 1.28.0 e 1.29.1, TweakXL 1.12.0 e 1.13.1, Codeware
# 1.21.1 e 1.22.1. O nome do zip também muda (o CET passou de cet_1.37.1.zip para CET_1_39_2.zip).
# Versão nova com arquivo de código em outro lugar é recusada com a lista dos arquivos; aí este
# mapa precisa ser revisto (fail closed).
FRAMEWORKS: dict[str, tuple[Framework, ...]] = {
    "cyberpunk2077": (
        Framework(
            "cet",
            "Cyber Engine Tweaks",
            "maximegmd/CyberEngineTweaks",
            r"^(?i:cet)_[0-9][0-9._]*\.zip$",  # cet_1.37.1.zip, CET_1_39_2.zip
            frozenset({"bin/x64/version.dll", "bin/x64/plugins/cyber_engine_tweaks.asi"}),
            (
                "bin/x64/version.dll",
                "bin/x64/global.ini",
                "bin/x64/license",
                "bin/x64/license-exception",
                "bin/x64/license-mit",
                "bin/x64/plugins/cyber_engine_tweaks.asi",
                "bin/x64/plugins/cyber_engine_tweaks/",
            ),
            marcar("Roda mods em Lua e abre um console dentro do jogo."),
            usado_por=("bin/x64/plugins/cyber_engine_tweaks/mods/",),
        ),
        Framework(
            "red4ext",
            "RED4ext",
            "wopss/RED4ext",
            r"^red4ext-[0-9][0-9.]*\.zip$",  # "red4ext-symbols-..." (depuração) fica de fora
            frozenset({"bin/x64/winmm.dll", "red4ext/red4ext.dll"}),
            ("bin/x64/winmm.dll", "red4ext/"),
            marcar("Carrega os plugins em DLL (red4ext/plugins). Base do ArchiveXL, TweakXL e Codeware."),
            usado_por=("red4ext/plugins/",),
        ),
        Framework(
            "redscript",
            "redscript",
            "jac3km4/redscript",
            r"^redscript-v[0-9][0-9.]*-windows\.zip$",
            frozenset({"engine/tools/scc.exe", "engine/tools/scc_lib.dll"}),
            ("engine/tools/", "engine/config/base/scripts.ini", "r6/config/cybercmd/"),
            marcar("Compila os mods .reds de r6/scripts quando o jogo abre."),
            usado_por=("r6/scripts/",),
        ),
        Framework(
            "archivexl",
            "ArchiveXL",
            "psiberx/cp2077-archive-xl",
            r"^ArchiveXL-[0-9][0-9.]*\.zip$",
            frozenset({"red4ext/plugins/archivexl/archivexl.dll"}),
            ("red4ext/plugins/archivexl/", "r6/config/redsuserhints/"),
            marcar("Deixa mods .archive adicionarem itens e roupas novos (arquivos .xl)."),
            depende=_REDSCRIPT_DEPS,
        ),
        Framework(
            "tweakxl",
            "TweakXL",
            "psiberx/cp2077-tweak-xl",
            r"^TweakXL-[0-9][0-9.]*\.zip$",
            frozenset({"red4ext/plugins/tweakxl/tweakxl.dll"}),
            ("red4ext/plugins/tweakxl/", "r6/config/redsuserhints/"),
            marcar("Aplica os ajustes de r6/tweaks (.yaml e .tweak)."),
            depende=_REDSCRIPT_DEPS,
            usado_por=("r6/tweaks/",),
        ),
        Framework(
            "codeware",
            "Codeware",
            "psiberx/cp2077-codeware",
            r"^Codeware-[0-9][0-9.]*\.zip$",
            frozenset({"red4ext/plugins/codeware/codeware.dll"}),
            ("red4ext/plugins/codeware/", "r6/config/redsuserhints/"),
            marcar("Biblioteca que muitos mods de redscript pedem."),
            depende=_REDSCRIPT_DEPS,
        ),
    ),
}


# SuperBLT do PAYDAY 2 64-bit (Diesel 3.0). Conferido no zip oficial SuperBLT-4.0.6-beta.zip (dez/2026):
# WSOCK32.dll (assinada pela Microsoft Trusted Signing no CI do projeto), WSOCK32.dll.sig (usada pelo
# atualizador do próprio SuperBLT), README.txt e duas imagens de instrução. As releases são todas
# "beta" e cada atualização do jogo pode pedir uma nova (muda a tabela de assinaturas de funções).
FRAMEWORKS["payday2"] = (
    Framework(
        "superblt",
        "SuperBLT",
        "diesel-modding/PAYDAY2-SuperBLT",
        r"^SuperBLT-[0-9][0-9.]*(?:-beta)?\.zip$",
        frozenset({"wsock32.dll"}),
        ("wsock32.dll", "wsock32.dll.sig", "mods/base/"),
        marcar("Carrega os mods Lua (pastas mods/ e maps/). O basemod (mods/base) vem junto, conferido."),
        usado_por=("mods/", "maps/"),
        descartar_docs_na_raiz=True,
        # Basemod: tag v1.5.3 de PAYDAY2-SuperBLT-Lua (MIT), a mesma versão que o SuperBLT baixaria.
        extra_repositorio="diesel-modding/PAYDAY2-SuperBLT-Lua",
        extra_commit="21d14bc42a5792f71275a8501e317378e71ed81f",
        extra_lista="superblt-basemod.sha256",
        destino_extra="mods/base/",
        executavel="payday2.exe",
        motivo_sem_executavel=marcar(
            "Só para o PAYDAY 2 atual (64-bit). Esta é a versão antiga (32-bit): o SuperBLT dela não sai pelo "
            "GitHub, então o Mod Manager não instala. Baixe pelo botão Abrir o site oficial (seção Legacy "
            "Branch) e siga o passo a passo de lá. Os mods de mod_overrides funcionam sem ele."
        ),
        # Site oficial do SuperBLT (linkado no README do repositório no GitHub). A versão 32-bit só
        # sai por ele; o código dela fica em gitlab.com/znixian/payday2-superblt.
        link_sem_executavel="https://superblt.znix.xyz/#legacy-branch-32-bit-payday-2",
    ),
)


# BeardLib: biblioteca Lua (sem DLL) que muitos mods e todos os mapas customizados usam. Não tem
# release no GitHub (o download oficial é no ModWorkshop), então vem do commit da tag oficial,
# conferido arquivo por arquivo (ferramentas/lista_sha256_commit.py). Da 5.1.0 em diante só roda
# no PAYDAY 2 64-bit; o legacy (32-bit) fica na 5.0.6.
def _beardlib(versao: str, commit: str, lista: str, executavel: str, motivo: str) -> Framework:
    return Framework(
        "beardlib",
        "BeardLib",
        "diesel-modding/PAYDAY-2-BeardLib",
        "",  # sem release: só commit fixo
        frozenset(),
        ("mods/beardlib/",),
        marcar("Biblioteca Lua que muitos mods e os mapas customizados (pasta maps/) precisam."),
        depende=("superblt",),
        usado_por=("maps/",),
        extra_repositorio="diesel-modding/PAYDAY-2-BeardLib",
        extra_commit=commit,
        extra_lista=lista,
        destino_extra="mods/beardlib/",
        extra_versao=versao,
        executavel=executavel,
        motivo_sem_executavel=motivo,
    )


_BEARDLIB_64 = _beardlib(
    "5.1.3",
    "7e88140ef9176231ec2db819e0089a4687e2a4f3",
    "beardlib-64bit.sha256",
    "payday2.exe",
    marcar("O BeardLib 5.1 em diante só roda no PAYDAY 2 atual (64-bit). Esta pasta tem a versão antiga (32-bit)."),
)
_BEARDLIB_32 = _beardlib(
    "5.0.6",
    "dc11c923ee289cb1144d46cb1987acb23040f228",
    "beardlib-32bit.sha256",
    "payday2_win32_release.exe",
    marcar("Esta é a versão do BeardLib para o PAYDAY 2 legacy (32-bit). Esta pasta tem a versão atual (64-bit)."),
)
FRAMEWORKS["payday2"] = (*FRAMEWORKS["payday2"], _BEARDLIB_64)
# A versão antiga (32-bit) é outra entrada do catálogo: o SuperBLT aparece com o motivo e o link
# (indisponivel olha o executável no disco, não o id) e o BeardLib é o da 5.0.6.
FRAMEWORKS["payday2_legacy"] = (FRAMEWORKS["payday2"][0], _BEARDLIB_32)


# Frameworks suspensos: continuam na aba (com o motivo), mas não instalam, e um mod que cairia na
# pasta deles é recusado na importação. Para reativar, apague a linha (o teste
# test_frameworks.py::test_cet_suspenso diz o que muda junto).
SUSPENSOS: dict[str, str] = {
    # O Windows Defender acusa o CET_1_39_2.zip (dez/2026); fica fora até a resposta
    # dos mantenedores (issue #45 aqui; github.com/maximegmd/CyberEngineTweaks/issues/1102 lá).
    "cet": marcar(
        "Suspenso por enquanto: o Windows Defender e alguns antivírus acusam a versão 1.39.2 e os "
        "mantenedores ainda não responderam. Volta quando houver resposta."
    ),
}


def suspenso(fw: Framework) -> str:
    """Motivo (texto-fonte, traduzir com t()) se o framework está suspenso, ou ""."""
    return SUSPENSOS.get(fw.id, "")


def conferir_ativo(fw: Framework) -> None:
    if suspenso(fw):
        raise ModManagerErro(t("{nome}: {motivo}", nome=fw.nome, motivo=t(suspenso(fw))))


def suspenso_para(definicao: DefinicaoJogo, arquivos: list[str]) -> Framework | None:
    """O framework suspenso de que um mod com estes arquivos depende (pela pasta de mod dele)."""
    for fw in frameworks_do_jogo(definicao):
        if suspenso(fw) and fw.usado_por and any(a.lower().startswith(fw.usado_por) for a in arquivos):
            return fw
    return None


def indisponivel(jogo: JogoInstalado, fw: Framework) -> str:
    """Motivo (texto-fonte, traduzir com t()) se o framework não serve para esta instalação, ou ""."""
    if fw.executavel and _no_disco(jogo.pasta_executavel, fw.executavel) is None:
        return fw.motivo_sem_executavel
    return ""


def link_indisponivel(jogo: JogoInstalado, fw: Framework) -> str:
    """Página oficial para o usuário instalar por conta própria quando o framework não serve aqui."""
    return fw.link_sem_executavel if indisponivel(jogo, fw) else ""


def conferir_serve(jogo: JogoInstalado, fw: Framework) -> None:
    conferir_ativo(fw)
    if indisponivel(jogo, fw):
        raise ModManagerErro(t("{nome}: {motivo}", nome=fw.nome, motivo=t(indisponivel(jogo, fw))))


def frameworks_do_jogo(definicao: DefinicaoJogo) -> tuple[Framework, ...]:
    return FRAMEWORKS.get(definicao.id, ())


def achar(definicao: DefinicaoJogo, framework_id: str) -> Framework:
    fw = next((f for f in frameworks_do_jogo(definicao) if f.id == framework_id), None)
    if fw is None:
        raise ModManagerErro(t("{id} não é um framework de {jogo}.", id=framework_id, jogo=definicao.nome))
    return fw


# ---- situação -------------------------------------------------------------------------
def _no_disco(pasta: Path, rel_minusculo: str) -> Path | None:
    """O arquivo `rel_minusculo` dentro de `pasta`, sem ligar para maiúsculas (o zip traz
    "red4ext/RED4ext.dll"; no Windows tanto faz, mas assim vale igual em qualquer sistema)."""
    atual = pasta
    for parte in rel_minusculo.split("/"):
        direto = atual / parte
        if direto.exists():
            atual = direto
            continue
        try:
            atual = next(p for p in atual.iterdir() if p.name.lower() == parte)
        except (OSError, StopIteration):
            return None
    return atual if atual.is_file() and not fs.e_link(atual) else None


def _principais(fw: Framework) -> list[str]:
    """Arquivos que dizem se o framework está no jogo e que entram na assinatura: as DLL/EXE ou,
    no modo só commit (sem nativo), todos os arquivos da lista do commit."""
    if fw.nativos:
        return sorted(fw.nativos)
    return sorted((fw.destino_extra + rel).lower() for rel in lista_extra(fw))


def presente(jogo: JogoInstalado, fw: Framework) -> bool:
    if fw.so_commit:  # qualquer versão, até uma instalada por fora, conta como presente
        return any(_no_disco(jogo.pasta, n) is not None for n in _principais(fw))
    return all(_no_disco(jogo.pasta, n) is not None for n in fw.nativos)


def assinatura_nativos(pasta: Path, fw: Framework) -> str:
    """Um SHA-256 só para todos os arquivos de código do framework: muda se qualquer um mudar."""
    h = hashlib.sha256()
    for nome in _principais(fw):
        arquivo = _no_disco(pasta, nome)
        h.update(("%s:%s\n" % (nome, fs.hash_arquivo(arquivo) if arquivo else "-")).encode())
    return h.hexdigest()


def registro(estado: EstadoJogo, fw: Framework) -> RegistroAddon | None:
    return estado.registros.get(fw.chave)


def situacao(jogo: JogoInstalado, fw: Framework, estado: EstadoJogo) -> str:
    """CONFERIDO só se foi o Mod Manager que instalou da release oficial conferida E os arquivos
    de código no jogo ainda são exatamente aqueles."""
    if not presente(jogo, fw):
        return AUSENTE
    reg = registro(estado, fw)
    if reg is None:
        return POR_FORA
    if reg.verificacao == OFICIAL and reg.sha_verificado == assinatura_nativos(jogo.pasta, fw):
        return CONFERIDO
    return SEM_CONFERENCIA


def faltando_para_mods(jogo: JogoInstalado, estado: EstadoJogo) -> list[tuple[Framework, str]]:
    """(framework, mod) para cada framework que um mod instalado usa e que não está no jogo."""
    achados = []
    for fw in frameworks_do_jogo(jogo.definicao):
        if not fw.usado_por or presente(jogo, fw):
            continue
        dono = next(
            (
                r.nome
                for r in estado.registros.values()
                if not seguranca.id_reservado(r.pacote_id)
                and any(a.caminho.lower().startswith(fw.usado_por) for a in r.arquivos)
            ),
            None,
        )
        if dono:
            achados.append((fw, dono))
    return achados


# ---- release oficial --------------------------------------------------------------------
def ultima_versao(fw: Framework, abrir: rede.Abrir | None = None) -> Download:
    """O zip da release mais recente. Exige um único zip com o nome esperado e com SHA-256 publicado.
    No modo só commit não consulta nada: a versão é a do commit fixo no código."""
    if fw.so_commit:
        return _download_do_commit(fw)
    release = rede.baixar_json(_API_ULTIMA % fw.repositorio, abrir)
    if not isinstance(release, dict) or not isinstance(release.get("assets", []), list):
        # resposta fora do formato da API (erro, limite de uso): erro de rede legível, não AttributeError
        raise RedeErro(t("O GitHub respondeu num formato inesperado. Tente de novo mais tarde."))
    tag = str(release.get("tag_name") or "")
    todos = [a for a in release.get("assets", []) if isinstance(a, dict)]
    # fullmatch: com match e "$", um nome terminado em "\n" passaria
    assets = [a for a in todos if re.fullmatch(fw.asset, str(a.get("name", "")))]
    if len(assets) != 1:
        # Os nomes ajudam a ver se o projeto mudou o padrão (o mapa daqui precisa ser revisto).
        nomes = [str(a.get("name", ""))[:80] for a in todos]
        raise RedeErro(
            t(
                "A release {versao} de github.com/{repo} não tem o zip esperado. Arquivos da release: {lista}",
                versao=tag,
                repo=fw.repositorio,
                lista=", ".join(nomes[:6]) or "-",
            )
        )
    asset = assets[0]
    digest = str(asset.get("digest") or "")
    if not digest.startswith("sha256:") or not re.fullmatch(r"[0-9a-f]{64}", digest[7:].lower()):
        raise RedeErro(
            t(
                "A release {versao} de github.com/{repo} não publicou o SHA-256 do zip. Sem ele o Mod Manager "
                "não instala o framework.",
                versao=tag,
                repo=fw.repositorio,
            )
        )
    return Download(
        nome=str(asset.get("name", "")),
        url=str(asset.get("browser_download_url", "")),
        tamanho=asset["size"] if isinstance(asset.get("size"), int) else 0,  # 0 é recusado em validar_download
        repositorio=fw.repositorio,
        versao=tag,
        sha256=digest[7:].lower(),
        publicado=str(release.get("published_at") or ""),
        # montada aqui, nunca copiada da resposta: o link que o usuário abre é sempre do repositório oficial
        pagina="https://github.com/%s/releases/tag/%s" % (fw.repositorio, urllib.parse.quote(tag, safe="")),
    )


def _download_do_commit(fw: Framework) -> Download:
    """Montado só com o que está no código (nada vem de resposta de rede). Sem SHA-256 do zip:
    quem confere é a lista de cada arquivo (_juntar_extra)."""
    return Download(
        nome="%s-%s.zip" % (fw.repositorio.split("/")[1], fw.extra_versao),
        url=fw.url_extra,
        tamanho=0,
        repositorio=fw.repositorio,
        versao=fw.extra_versao,
        sha256=None,
        pagina="https://github.com/%s/tree/%s" % (fw.repositorio, fw.extra_commit),
    )


def validar_download(fw: Framework, download: Download) -> None:
    """Nunca baixa de outro repositório, de outro endereço, outro zip ou sem hash publicado."""
    if fw.so_commit:
        if download != _download_do_commit(fw):
            raise ModManagerErro(t("{nome} não é o zip oficial do {framework}.", nome=download.nome, framework=fw.nome))
        return
    rede.conferir_url(download.url)
    caminho = urllib.parse.urlsplit(download.url).path.lower()
    if (
        download.repositorio != fw.repositorio
        or not caminho.startswith("/%s/releases/download/" % fw.repositorio.lower())
        or not re.fullmatch(fw.asset, download.nome)
        or not download.sha256
        or not 0 < download.tamanho <= TETO_DOWNLOAD
    ):
        raise ModManagerErro(t("{nome} não é o zip oficial do {framework}.", nome=download.nome, framework=fw.nome))


def baixar(
    download: Download,
    destino: Path,
    progresso: Callable[[int, int], None] | None = None,
    abrir: rede.Abrir | None = None,
) -> str:
    """Baixa e confere tamanho e SHA-256 com o publicado. Devolve o hash calculado."""
    rede.baixar_arquivo(download.url, destino, download.tamanho, progresso, abrir)
    calculado = fs.hash_arquivo(destino)
    if destino.stat().st_size != download.tamanho or calculado != download.sha256:
        destino.unlink(missing_ok=True)
        raise RedeErro(t("O SHA-256 do arquivo baixado não confere com o publicado no GitHub. Nada foi instalado."))
    log.info("%s baixado de %s, sha256 %s conferido", download.nome, download.repositorio, calculado)
    return calculado


# ---- conteúdo -----------------------------------------------------------------------------
def conferir_conteudo(fw: Framework, definicao: DefinicaoJogo, arquivos: list[str]) -> None:
    """Regra 3 do topo do módulo. `arquivos` são caminhos relativos (com /) à raiz do jogo."""
    estranhos = []
    for rel in arquivos:
        minusculo = rel.lower()
        ext = PurePosixPath(minusculo).suffix
        entrada = _permitido(fw, minusculo)
        mods = [m for m in definicao.pastas_de_mod if minusculo.startswith(m)]
        codigo_fora = (ext in _EXT_CODIGO or seguranca.extensao_bloqueada(minusculo)) and minusculo not in fw.nativos
        # Cairia numa pasta de mod do jogo sem ser a pasta do próprio framework: seria "mod" escondido.
        em_pasta_de_mod = not all(entrada.startswith(m) for m in mods)
        if not entrada or codigo_fora or em_pasta_de_mod:
            estranhos.append(rel)
    if estranhos:
        raise PacoteBloqueadoErro(
            t(
                "O zip do {framework} tem arquivos fora do esperado: {lista}. Nada foi instalado.",
                framework=fw.nome,
                lista=", ".join(sorted(estranhos)[:5]) + (" ..." if len(estranhos) > 5 else ""),
            )
        )
    faltam = sorted(fw.nativos - {a.lower() for a in arquivos})
    if faltam:
        raise PacoteBloqueadoErro(
            t("O zip do {framework} não tem {lista}. Nada foi instalado.", framework=fw.nome, lista=", ".join(faltam))
        )


def preparar(
    fw: Framework,
    jogo: JogoInstalado,
    zip_path: Path | None,
    biblioteca: Path,
    versao: str,
    zip_extra: Path | None = None,
) -> Addon:
    """Extrai e confere o zip numa pasta temporária; só depois troca a cópia da biblioteca.
    `zip_path` é None só no modo só commit (não há zip de release)."""
    base = biblioteca / PASTA_COPIAS
    base.mkdir(parents=True, exist_ok=True)
    temporario = base / (".importando_" + fw.pacote_id)
    destino = base / fw.pacote_id
    antigo = base / (".antigo_" + fw.pacote_id)
    shutil.rmtree(temporario, ignore_errors=True)
    try:
        if zip_path is not None:
            leitor_pacote.extrair_zip(zip_path, temporario)
        elif fw.so_commit:
            temporario.mkdir()
        else:
            raise ModManagerErro(t("Falta baixar o {nome}.", nome=fw.nome))
        if fw.descartar_docs_na_raiz:
            _descartar_docs(fw, temporario)
        if fw.extra_commit:
            if zip_extra is None:
                raise ModManagerErro(t("Falta baixar o {nome}.", nome=fw.destino_extra))
            _juntar_extra(fw, zip_extra, temporario)
        arquivos = sorted(
            fs.normalizar_relativo(p.relative_to(temporario).as_posix()) for p in temporario.rglob("*") if p.is_file()
        )
        if any(fs.e_link(p) for p in temporario.rglob("*")):
            raise PacoteBloqueadoErro(t("O zip do {framework} tem um link. Nada foi instalado.", framework=fw.nome))
        conferir_conteudo(fw, jogo.definicao, arquivos)
    except BaseException:
        shutil.rmtree(temporario, ignore_errors=True)
        raise
    if antigo.exists():
        shutil.rmtree(antigo)
    if destino.exists():
        destino.rename(antigo)  # troca em dois passos: nunca fica sem nenhuma cópia
    temporario.rename(destino)
    shutil.rmtree(antigo, ignore_errors=True)
    return Addon(
        id=fw.id,
        nome=fw.nome,
        pasta_origem=destino,
        arquivos=tuple(arquivos),
        autor=fw.repositorio.split("/")[0],
        versao=versao,
        descricao=fw.descricao,
    )


def _descartar_docs(fw: Framework, pasta: Path) -> None:
    """Leia-me e imagens soltos na raiz do zip não vão para o jogo (sujariam a raiz dele)."""
    for item in pasta.iterdir():
        doc = item.is_file() and not fs.e_link(item) and seguranca.e_documentacao(item.name)
        if doc and not _permitido(fw, item.name.lower()):
            item.unlink()


def lista_extra(fw: Framework) -> dict[str, str]:
    """caminho relativo -> SHA-256 esperado da parte extra (recursos/<extra_lista>)."""
    erro = PacoteBloqueadoErro(
        t(
            "A lista de SHA-256 do {framework} que vem com o Mod Manager está estragada. Reinstale o Mod Manager.",
            framework=fw.nome,
        )
    )
    esperado: dict[str, str] = {}
    try:
        linhas = recursos.caminho(fw.extra_lista).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:  # lista ilegível ou com bytes que não são UTF-8
        raise erro from e
    for linha in linhas:
        if not linha or linha.startswith("#"):
            continue
        sha, _, rel = linha.partition("  ")
        if not re.fullmatch(r"[0-9a-f]{64}", sha) or not _relativo(rel) or rel in esperado:
            raise erro
        esperado[rel] = sha
    if not esperado:
        raise erro
    return esperado


def baixar_extra(
    fw: Framework, destino: Path, progresso: Callable[[int, int], None] | None = None, abrir: rede.Abrir | None = None
) -> Path:
    """Baixa o zip do commit fixo. Quem confere é `_juntar_extra`, arquivo por arquivo."""
    rede.baixar_arquivo(fw.url_extra, destino, TETO_EXTRA, progresso, abrir)
    log.info("%s baixado de %s, commit %s", destino.name, fw.extra_repositorio, fw.extra_commit)
    return destino


def _juntar_extra(fw: Framework, zip_extra: Path, temporario: Path) -> None:
    """Extrai o zip do commit, confere cada arquivo com a lista e copia para o lugar dele.

    Falha fechado: arquivo a mais, a menos, diferente ou link recusam tudo."""
    destino = temporario.joinpath(*fw.destino_extra.rstrip("/").split("/"))
    if destino.exists():
        # O zip oficial não traz essa pasta; se trouxer, não mistura as duas versões.
        raise PacoteBloqueadoErro(
            t("O zip do {framework} já traz {pasta}. Nada foi instalado.", framework=fw.nome, pasta=fw.destino_extra)
        )
    esperado = lista_extra(fw)
    erro = PacoteBloqueadoErro(
        t(
            "Os arquivos do {pasta} baixados de github.com/{repo} não conferem com o SHA-256 esperado. "
            "Nada foi instalado.",
            pasta=fw.destino_extra,
            repo=fw.extra_repositorio,
        )
    )
    extraido = temporario.parent / (temporario.name + "_extra")
    shutil.rmtree(extraido, ignore_errors=True)
    try:
        try:
            leitor_pacote.extrair_zip(zip_extra, extraido)
        except ModManagerErro as e:
            raise erro from e
        # O GitHub põe tudo numa pasta "<projeto>-<commit>/".
        topo = [p for p in extraido.iterdir()]
        if len(topo) != 1 or not topo[0].is_dir() or not topo[0].name.endswith(fw.extra_commit):
            raise erro
        raiz = topo[0]
        achados: dict[str, Path] = {}
        for item in sorted(raiz.rglob("*")):
            if fs.e_link(item):
                raise erro
            if item.is_file():
                achados[fs.normalizar_relativo(item.relative_to(raiz).as_posix())] = item
        if set(achados) != set(esperado) or any(fs.hash_arquivo(a) != esperado[r] for r, a in achados.items()):
            raise erro
        for rel, arquivo in sorted(achados.items()):
            alvo = destino.joinpath(*rel.split("/"))
            alvo.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(arquivo, alvo)
    finally:
        shutil.rmtree(extraido, ignore_errors=True)
