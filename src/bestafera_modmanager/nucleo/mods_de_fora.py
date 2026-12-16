"""Mods que estão no jogo mas não foram instalados pelo BestaFera Mod Manager.

Vêm de outro gerenciador de mods ou de instalação à mão. O Mod Manager nunca apaga
nem move esses arquivos: só avisa (Diagnóstico e prévia) e, se um mod daqui precisar
substituir um deles, ele vai para o backup como qualquer original e volta ao desinstalar.

O que conta como "de fora", sem chute:
- scripts e plugins do REFramework (reframework/autorun, reframework/plugins): o REFramework
  oficial não traz nenhum, então qualquer um que não seja nosso veio de algum mod;
- arquivos soltos em natives/: a Steam, a Epic e o GOG instalam o jogo só com .pak, então ali
  são de mod. Na versão do Game Pass a pasta natives/ pode ser do próprio jogo, então ela não conta.
- jogos de outros motores: as pastas de mod do catálogo (ex.: archive/pc/mod no Cyberpunk), que o
  jogo instala vazias. REFramework e natives/ não existem neles.
"""

from __future__ import annotations

import os
from pathlib import Path

from ..dominio.modelos import EstadoJogo, JogoInstalado, Loja, Motor

AREAS_SEMPRE = ("reframework/autorun/", "reframework/plugins/")
AREA_NATIVES = "natives/"
LIMITE = 5000  # arquivos examinados no máximo: o aviso não precisa da lista inteira


def areas(jogo: JogoInstalado) -> tuple[str, ...]:
    if jogo.definicao.motor != Motor.RE_ENGINE:
        return jogo.definicao.pastas_de_mod
    return AREAS_SEMPRE if jogo.loja == Loja.GAME_PASS else (*AREAS_SEMPRE, AREA_NATIVES)


def e_area_de_mod(jogo: JogoInstalado, caminho_rel: str) -> bool:
    return caminho_rel.replace("\\", "/").casefold().startswith(areas(jogo))


def procurar(jogo: JogoInstalado, estado: EstadoJogo) -> list[str]:
    """Caminhos (relativos, com "/") dos arquivos de mod no jogo que não são do Mod Manager."""
    achados: list[str] = []
    vistos = 0
    donos = estado.indice_donos()
    for area in areas(jogo):
        base = jogo.pasta / area
        if not base.is_dir():
            continue
        for raiz, pastas, arquivos in os.walk(base, followlinks=False):
            pastas[:] = [p for p in pastas if not os.path.islink(os.path.join(raiz, p))]
            for nome in arquivos:
                vistos += 1
                if vistos > LIMITE:
                    return achados
                rel = Path(raiz, nome).relative_to(jogo.pasta).as_posix()
                if rel.casefold() not in donos:
                    achados.append(rel)
    return achados
