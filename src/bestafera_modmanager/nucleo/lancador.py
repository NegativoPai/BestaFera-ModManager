"""Abre o jogo pelo launcher da loja: Steam (steam://), Epic (com.epicgames.launcher://),
Game Pass (AppsFolder do Windows). GOG e pasta manual abrem o executável direto
(jogos do GOG não exigem launcher).

No Game Pass o executável não abre direto; o Windows exige o "Package Family Name"
(Identity Name + "_" + hash do Publisher) e o Id da aplicação, que estão no
appxmanifest.xml. O hash do Publisher e calculado aqui (algoritmo oficial do Windows:
sha256 do Publisher em UTF-16LE, 8 primeiros bytes, base32 Crockford, 13 letras).
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from ..dominio.erros import ModManagerErro
from ..dominio.modelos import JogoInstalado, Loja
from ..i18n import t
from .detector import ID_EPIC

_BASE32 = "0123456789abcdefghjkmnpqrstvwxyz"
# Formato exato de um AppUserModelId: o manifesto vem da pasta do jogo, então nada fora
# disso chega ao explorer.exe (evita abrir outra coisa com um manifesto adulterado).
_AUMID = re.compile(r"^[A-Za-z0-9.\-]{1,64}_[0-9a-z]{13}![A-Za-z][A-Za-z0-9.\-]{0,63}$")


def hash_publisher(publisher: str) -> str:
    resumo = hashlib.sha256(publisher.encode("utf-16-le")).digest()[:8]
    bits = int.from_bytes(resumo, "big") << 1  # 64 bits + 1 bit zero = 65 = 13 x 5
    return "".join(_BASE32[(bits >> (60 - 5 * i)) & 0x1F] for i in range(13))


def app_user_model_id(pasta_content: Path) -> str:
    """Ex.: F024294D.GAMEResidentEvil2biohazard2_<hash>!re2"""
    manifesto = pasta_content / "appxmanifest.xml"
    if not manifesto.exists():
        raise ModManagerErro(t("appxmanifest.xml não encontrado em {pasta}", pasta=pasta_content))
    raiz = ET.parse(manifesto).getroot()
    ns = {"m": raiz.tag.split("}")[0].strip("{")} if raiz.tag.startswith("{") else {"m": ""}
    ident = raiz.find("m:Identity", ns)
    app = raiz.find("m:Applications/m:Application", ns)
    if ident is None or app is None:
        raise ModManagerErro(t("O appxmanifest.xml do jogo está incompleto."))
    familia = "%s_%s" % (ident.get("Name"), hash_publisher(ident.get("Publisher", "")))
    aumid = "%s!%s" % (familia, app.get("Id"))
    if not _AUMID.match(aumid):
        raise ModManagerErro(t("O appxmanifest.xml do jogo tem um identificador inesperado; o jogo não foi aberto."))
    return aumid


def alvo_lancamento(jogo: JogoInstalado) -> str:
    """O que o Windows precisa abrir: URL da Steam, AppsFolder do Game Pass ou o exe."""
    if jogo.loja == Loja.STEAM and jogo.definicao.steam_appid:
        return "steam://rungameid/%d" % jogo.definicao.steam_appid
    if jogo.loja == Loja.GAME_PASS:
        return "shell:AppsFolder\\" + app_user_model_id(jogo.pasta)
    if jogo.loja == Loja.EPIC and ID_EPIC.match(jogo.id_loja):  # formato conferido: nada estranho na URL
        return "com.epicgames.launcher://apps/%s?action=launch&silent=true" % jogo.id_loja
    return str(jogo.pasta / jogo.definicao.executaveis[0])


def lancar(jogo: JogoInstalado) -> None:
    if os.name != "nt":
        raise ModManagerErro(t("Abrir o jogo só funciona no Windows."))
    alvo = alvo_lancamento(jogo)
    if jogo.loja == Loja.GAME_PASS:
        # caminho absoluto: um "explorer.exe" na pasta atual nunca é o que roda
        explorer = os.path.join(os.environ.get("SystemRoot") or r"C:\Windows", "explorer.exe")
        subprocess.Popen([explorer, alvo], close_fds=True)
    elif alvo.startswith(("steam://", "com.epicgames.launcher://")):
        os.startfile(alvo)  # o Windows entrega a URL ao launcher; sem janela de console piscando
    else:
        subprocess.Popen([alvo], cwd=str(jogo.pasta), close_fds=True)
