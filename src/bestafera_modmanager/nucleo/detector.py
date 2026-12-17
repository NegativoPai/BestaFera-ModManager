"""Acha os jogos suportados instalados no PC ou numa pasta indicada.

Lojas reconhecidas:
- Game Pass (app Xbox): pasta de jogos de cada unidade (.GamingRoot ou XboxGames).
  A pasta do jogo tem appxmanifest.xml.
- Steam: bibliotecas listadas em libraryfolders.vdf. A pasta tem steam_api64.dll ou fica em steamapps.
- Epic: manifestos do launcher em %ProgramData%\\Epic\\EpicGamesLauncher\\Data\\Manifests.
  A pasta do jogo tem a subpasta .egstore, com o AppName nos arquivos .mancpn.
- GOG: registro do Windows (HKLM\\SOFTWARE\\WOW6432Node\\GOG.com\\Games). A pasta tem goggame-<id>.info.

Uma pasta adicionada à mão também ganha a loja certa pelas marcas acima; sem marca, é "manual".
Tudo que vem de arquivo de launcher é tratado como entrada externa: tamanho limitado e
identificadores conferidos por formato antes de serem usados para abrir o jogo.
"""

from __future__ import annotations

import json
import logging
import os
import re
import string
from pathlib import Path

from ..dominio import catalogo
from ..dominio.erros import JogoInvalidoErro
from ..dominio.modelos import DefinicaoJogo, JogoInstalado, Loja
from ..i18n import t

log = logging.getLogger(__name__)

_MARCAS_GAME_PASS = ("appxmanifest.xml", "MicrosoftGame.config")
_MAX_MANIFESTO = 1024 * 1024  # manifesto de launcher maior que isso não é lido
ID_EPIC = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
ID_GOG = re.compile(r"^\d{1,20}$")


def identificar_pasta(pasta: Path) -> JogoInstalado:
    """Aceita a raiz do jogo, a pasta acima dela (no Game Pass, a que contém 'Content') ou,
    em jogos com o executável numa subpasta (ex.: bin/x64 no Cyberpunk), a própria subpasta.
    O JogoInstalado sempre sai com a RAIZ: é dela que saem os caminhos dos mods."""
    candidatas = [pasta, pasta / "Content"]
    for c in candidatas:
        if not c.is_dir():
            continue
        achado = _jogo_com_exe_na_pasta(c) or _jogo_com_exe_em_subpasta(c)
        if achado:
            definicao, raiz = achado
            loja, id_loja = _loja_da_pasta(raiz, JogoInstalado(definicao, raiz, Loja.MANUAL).pasta_executavel)
            return JogoInstalado(definicao, raiz, loja, id_loja)
    raise JogoInvalidoErro(t("Nenhum jogo suportado em {pasta} (procurei {lista}).", pasta=pasta, lista=_executaveis()))


def _jogo_com_exe_na_pasta(pasta: Path) -> tuple[DefinicaoJogo, Path] | None:
    """Exe do catálogo direto nesta pasta. Se o jogo espera o exe numa subpasta, a raiz é a pasta
    acima dela, e só se o caminho bater com o do catálogo: um exe com o mesmo nome em outro
    lugar não é o jogo (e a raiz errada mandaria os mods para a pasta errada).
    Com mais de um exe do catálogo na pasta (ex.: PAYDAY 2 64-bit e o 32-bit que sobrou de um
    branch antigo), vence o que vem primeiro no catálogo, e não a ordem em que o disco lista."""
    achados: list[tuple[DefinicaoJogo, Path]] = []
    for arq in pasta.iterdir():
        definicao = catalogo.por_executavel(arq.name) if arq.is_file() else None
        if definicao is None:
            continue
        sub = definicao.subpasta_executavel
        if not sub:
            achados.append((definicao, pasta))
            continue
        partes = [p.casefold() for p in sub.split("/")]
        if len(pasta.parts) > len(partes) and [p.casefold() for p in pasta.parts[-len(partes) :]] == partes:
            achados.append((definicao, pasta.parents[len(partes) - 1]))
    return min(achados, key=lambda a: catalogo.JOGOS.index(a[0]), default=None)


def _jogo_com_exe_em_subpasta(raiz: Path) -> tuple[DefinicaoJogo, Path] | None:
    """Raiz de um jogo com o exe em subpasta: confere o caminho exato do catálogo (sem varrer
    a pasta inteira, que pode ter dezenas de milhares de arquivos)."""
    for definicao in catalogo.JOGOS:
        if not definicao.subpasta_executavel:
            continue
        pasta_exe = raiz.joinpath(*definicao.subpasta_executavel.split("/"))
        if not pasta_exe.is_dir():
            continue
        # Compara o nome em minúsculas, como por_executavel: no Windows tanto faz, mas no Linux
        # (Proton) "Cyberpunk2077.exe" e "cyberpunk2077.exe" são arquivos diferentes.
        if any(a.name.lower() in definicao.executaveis and a.is_file() for a in pasta_exe.iterdir()):
            return definicao, raiz
    return None


def detectar(
    raizes_xbox: list[Path] | None = None,
    bibliotecas_steam: list[Path] | None = None,
    pastas_epic: list[Path] | None = None,
    pastas_gog: list[Path] | None = None,
) -> list[JogoInstalado]:
    """Cada lista pode ser passada pelos testes; None = procurar no Windows."""
    raizes_xbox = _raizes_xbox() if raizes_xbox is None else raizes_xbox
    bibliotecas_steam = _bibliotecas_steam() if bibliotecas_steam is None else bibliotecas_steam
    pastas_epic = pastas_instaladas_epic() if pastas_epic is None else pastas_epic
    pastas_gog = _pastas_gog() if pastas_gog is None else pastas_gog
    candidatos = (
        _varrer(raizes_xbox)
        + _varrer([b / "steamapps" / "common" for b in bibliotecas_steam])
        + _identificar_todas(pastas_epic)
        + _identificar_todas(pastas_gog)
    )
    achados: dict[str, JogoInstalado] = {}
    for jogo in candidatos:
        achados.setdefault(str(jogo.pasta).lower(), jogo)
    return sorted(achados.values(), key=lambda j: (j.definicao.nome, j.loja.value))


# ---- varredura -------------------------------------------------------------------
def _varrer(raizes: list[Path]) -> list[JogoInstalado]:
    jogos = []
    for raiz in raizes:
        if not raiz.is_dir():
            continue
        try:
            subpastas = [p for p in raiz.iterdir() if p.is_dir()]
        except OSError:
            continue
        jogos += _identificar_todas(subpastas)
    return jogos


def _identificar_todas(pastas: list[Path]) -> list[JogoInstalado]:
    jogos = []
    for pasta in pastas:
        try:
            jogos.append(identificar_pasta(pasta))
        except (JogoInvalidoErro, OSError):
            pass  # não é um jogo suportado
    return jogos


def _loja_da_pasta(pasta: Path, pasta_exe: Path | None = None) -> tuple[Loja, str]:
    if any((pasta / m).exists() for m in _MARCAS_GAME_PASS):
        return Loja.GAME_PASS, ""
    if (pasta / ".egstore").is_dir():
        return Loja.EPIC, _app_name_epic(pasta / ".egstore")
    gog = _id_gog(pasta)
    if gog is not None:
        return Loja.GOG, gog
    # Em jogos com o exe em subpasta, a DLL da Steam fica ao lado do exe, não na raiz.
    steam_api = [pasta / "steam_api64.dll"] + ([pasta_exe / "steam_api64.dll"] if pasta_exe else [])
    if any(p.exists() for p in steam_api) or "steamapps" in (p.lower() for p in pasta.parts):
        return Loja.STEAM, ""
    return Loja.MANUAL, ""


def _executaveis() -> str:
    return ", ".join(e for j in catalogo.JOGOS for e in j.executaveis)


def _ler_json_pequeno(arquivo: Path) -> dict:
    try:
        if arquivo.stat().st_size > _MAX_MANIFESTO:
            return {}
        dados = json.loads(arquivo.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


# ---- Epic ----------------------------------------------------------------------------
def _app_name_epic(egstore: Path) -> str:
    """O .mancpn dentro de .egstore guarda o AppName que o launcher usa para abrir o jogo."""
    for arquivo in sorted(egstore.glob("*.mancpn")):
        nome = str(_ler_json_pequeno(arquivo).get("AppName", ""))
        if ID_EPIC.match(nome):
            return nome
    return ""


def pastas_instaladas_epic(pasta_manifestos: Path | None = None) -> list[Path]:
    """InstallLocation de cada manifesto .item do Epic Games Launcher."""
    if pasta_manifestos is None:
        if os.name != "nt":
            return []
        base = os.environ.get("ProgramData") or r"C:\ProgramData"
        pasta_manifestos = Path(base) / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"
    if not pasta_manifestos.is_dir():
        return []
    pastas = []
    for item in sorted(pasta_manifestos.glob("*.item")):
        local = str(_ler_json_pequeno(item).get("InstallLocation", ""))
        if local:
            pastas.append(Path(local))
    return pastas


# ---- GOG -----------------------------------------------------------------------------
def _id_gog(pasta: Path) -> str | None:
    """goggame-<id>.info na pasta do jogo. None = não é um jogo do GOG."""
    for arquivo in pasta.glob("goggame-*.info"):
        numero = arquivo.stem.removeprefix("goggame-")
        if ID_GOG.match(numero):
            return numero
    return None


def _pastas_gog() -> list[Path]:
    """Pastas dos jogos que o GOG (Galaxy ou instalador offline) registrou no Windows."""
    if os.name != "nt":
        return []
    try:
        import winreg
    except ImportError:
        return []
    pastas = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\GOG.com\Games") as raiz:
            for i in range(winreg.QueryInfoKey(raiz)[0]):
                try:
                    with winreg.OpenKey(raiz, winreg.EnumKey(raiz, i)) as jogo:
                        caminho, _ = winreg.QueryValueEx(jogo, "path")
                        pastas.append(Path(str(caminho)))
                except OSError:
                    continue
    except OSError:
        return []
    return pastas


# ---- Game Pass ----------------------------------------------------------------------------
def _raizes_xbox() -> list[Path]:
    """Pasta de jogos do app Xbox em cada unidade: a indicada no .GamingRoot ou XboxGames."""
    if os.name != "nt":
        return []
    raizes = []
    for letra in string.ascii_uppercase:
        unidade = Path("%s:\\" % letra)
        if not unidade.exists():
            continue
        raizes += [unidade / p for p in pastas_gaming_root(unidade / ".GamingRoot")] or [unidade / "XboxGames"]
    return raizes


def pastas_gaming_root(arquivo: Path) -> list[str]:
    """O app Xbox grava em X:\\.GamingRoot a pasta escolhida pelo usuário: cabeçalho 'RGBX',
    um contador e caminhos em UTF-16 terminados em zero. Leitura tolerante: só extrai o texto."""
    try:
        dados = arquivo.read_bytes()
    except OSError:
        return []
    if not dados.startswith(b"RGBX"):
        return []
    texto = dados[8:].decode("utf-16-le", errors="ignore")
    return [p.strip("\\") for p in texto.split("\x00") if p.strip("\\").strip()]


# ---- Steam -------------------------------------------------------------------------------
def _bibliotecas_steam() -> list[Path]:
    steam = _pasta_steam()
    if not steam:
        return []
    libs = [steam]
    vdf = steam / "steamapps" / "libraryfolders.vdf"
    if vdf.exists():
        texto = vdf.read_text(encoding="utf-8", errors="replace")
        libs += [Path(m.replace("\\\\", "\\")) for m in re.findall(r'"path"\s+"([^"]+)"', texto)]
    unicas = {str(p).lower(): p for p in libs}
    return list(unicas.values())


def _pasta_steam() -> Path | None:
    if os.name != "nt":
        return None
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as chave:
            caminho, _ = winreg.QueryValueEx(chave, "SteamPath")
            return Path(caminho)
    except OSError:
        padrao = Path(r"C:\Program Files (x86)\Steam")
        return padrao if padrao.exists() else None
