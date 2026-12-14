"""Fixtures: um jogo falso (RE2 Game Pass) e um Mod Manager com dados numa pasta temporaria."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from bestafera_modmanager.aplicacao import ModManager
from bestafera_modmanager.dominio import catalogo
from bestafera_modmanager.dominio.modelos import JogoInstalado, Loja
from bestafera_modmanager.infra.armazenamento import Armazenamento


@pytest.fixture
def pasta_jogo(tmp_path: Path) -> Path:
    content = tmp_path / "XboxGames" / "RESIDENT EVIL 2" / "Content"
    content.mkdir(parents=True)
    (content / "re2.exe").write_bytes(b"exe v1")
    (content / "appxmanifest.xml").write_text("<Package/>")
    return content


@pytest.fixture
def jogo(pasta_jogo: Path) -> JogoInstalado:
    return JogoInstalado(catalogo.por_id("re2"), pasta_jogo, Loja.GAME_PASS)


@pytest.fixture
def arm(tmp_path: Path, jogo: JogoInstalado) -> Armazenamento:
    a = Armazenamento(tmp_path / "dados")
    a.salvar_jogos([jogo])
    return a


@pytest.fixture
def mm(arm: Armazenamento) -> ModManager:
    return ModManager(arm)


def criar_zip(destino: Path, arquivos: dict[str, bytes | str]) -> Path:
    with zipfile.ZipFile(destino, "w") as z:
        for nome, conteudo in arquivos.items():
            z.writestr(nome, conteudo)
    return destino


@pytest.fixture
def zip_fluffy(tmp_path: Path) -> Path:
    """Pacote no formato do Fluffy: base + 2 addons opcionais."""
    return criar_zip(
        tmp_path / "BESTA FERA SCRIPT v9.zip",
        {
            "BESTA FERA SCRIPT/modinfo.ini": "name = BESTA FERA SCRIPT\nauthor = NegativoPai\nversion = v9\n",
            "BESTA FERA SCRIPT/screenshot.jpg": b"jpg",
            "BESTA FERA SCRIPT/reframework/autorun/besta_0_base.lua": "-- base",
            "BF - Hitkill/modinfo.ini": "name = Hitkill\nAddonFor = BESTA FERA SCRIPT\n",
            "BF - Hitkill/reframework/autorun/besta_hitkill.lua": "-- hitkill",
            "BF - Textura/modinfo.ini": "name = Textura\nAddonFor = BESTA FERA SCRIPT\n",
            "BF - Textura/natives/STM/tex/x.tex": b"tex",
        },
    )
