"""Pacote de mods FICTÍCIOS para as capturas de tela do site e do README.

    python ferramentas/pacote_demo.py saida.zip

Nenhum destes mods existe: nomes, autores e imagens são inventados, para as capturas não
mostrarem (nem parecerem divulgar) o trabalho de alguém. Os arquivos dentro do zip são só
marcadores de poucos bytes; nenhum é DLL e o único .lua é um comentário. As capas são desenhadas
aqui mesmo com o Qt (sem baixar nada).
"""

from __future__ import annotations

import os
import sys
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# (pasta, nome, autor, versão, descrição, cor da capa, arquivo dentro do jogo)
MODS: tuple[tuple[str, str, str, str, str, str, str], ...] = (
    (
        "neon_flashlight",
        "Neon Flashlight",
        "LuaLab",
        "2.1",
        "Flashlight with a soft neon glow and adjustable color.",
        "#1f6feb",
        "reframework/autorun/neon_flashlight.lua",
    ),
    (
        "classic_jacket",
        "Classic Leather Jacket",
        "Rafa Mods",
        "1.4",
        "Worn leather jacket with new stitching and wrinkles.",
        "#8b5e3c",
        "natives/STM/character/jacket_classic.pak",
    ),
    (
        "sharp_textures",
        "Sharp Textures 4K",
        "PixelForge",
        "3.0",
        "Sharper streets, walls and signs. No change to performance.",
        "#2f855a",
        "natives/STM/texture/city_4k.pak",
    ),
    (
        "no_film_grain",
        "No Film Grain",
        "Kumo",
        "1.0",
        "Removes the film grain filter for a cleaner image.",
        "#4a5568",
        "natives/STM/post/no_grain.pak",
    ),
    (
        "minimal_hud",
        "Minimal HUD",
        "NightOwl",
        "1.2",
        "Hides the HUD until you aim or take damage.",
        "#805ad5",
        "natives/STM/gui/hud_minimal.pak",
    ),
    (
        "orchestral_ost",
        "Orchestral Soundtrack",
        "Dona Trilha",
        "1.1",
        "Safe room theme rearranged for strings.",
        "#b7791f",
        "natives/STM/sound/saferoom_orchestral.pak",
    ),
    (
        "wider_camera",
        "Wider Camera",
        "Kumo",
        "1.3",
        "Pulls the camera a little further back over the shoulder.",
        "#2c7a7b",
        "natives/STM/camera/wider.pak",
    ),
    (
        "zombie_variety",
        "Zombie Variety Pack",
        "PixelForge",
        "2.0",
        "Twelve new outfits for common enemies.",
        "#9b2c2c",
        "natives/STM/enemy/variety.pak",
    ),
    (
        "realistic_rain",
        "Realistic Rain",
        "NightOwl",
        "1.5",
        "Heavier rain with puddles that reflect the lights.",
        "#2b6cb0",
        "natives/STM/weather/rain.pak",
    ),
    (
        "rescue_uniform",
        "Rescue Uniform",
        "Rafa Mods",
        "1.0",
        "Bright rescue team uniform with reflective strips.",
        "#c05621",
        "natives/STM/character/rescue.pak",
    ),
    (
        "tactical_backpack",
        "Tactical Backpack",
        "Dona Trilha",
        "1.2",
        "Adds a small backpack model. Cosmetic only.",
        "#276749",
        "natives/STM/character/backpack.pak",
    ),
    (
        "night_lighting",
        "Night City Lighting",
        "LuaLab",
        "1.8",
        "Warmer street lamps and darker alleys at night.",
        "#2a4365",
        "natives/STM/light/night.pak",
    ),
)


def _capa(nome: str, cor: str) -> bytes:
    """PNG 320x170 com gradiente e o nome do mod."""
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRect, Qt
    from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter
    from PySide6.QtWidgets import QApplication

    _ = QApplication.instance() or QApplication([])  # o mesmo app que a captura usa depois
    imagem = QImage(320, 170, QImage.Format.Format_RGB32)
    p = QPainter(imagem)
    gradiente = QLinearGradient(0, 0, 320, 170)
    gradiente.setColorAt(0, QColor(cor).lighter(130))
    gradiente.setColorAt(1, QColor(cor).darker(220))
    p.fillRect(imagem.rect(), gradiente)
    fonte = QFont("Segoe UI")
    fonte.setPixelSize(26)
    fonte.setBold(True)
    p.setFont(fonte)
    p.setPen(QColor("#ffffff"))
    p.drawText(
        QRect(18, 0, 284, 170),
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap,
        nome,
    )
    p.end()
    dados = QByteArray()
    buffer = QBuffer(dados)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    imagem.save(buffer, "PNG")
    return bytes(dados)


def gerar(destino: Path) -> Path:
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for pasta, nome, autor, versao, descricao, cor, arquivo in MODS:
            z.writestr(
                "%s/modinfo.ini" % pasta,
                "name=%s\nauthor=%s\nversion=%s\ndescription=%s\nscreenshot=screenshot.png\n"
                % (nome, autor, versao, descricao),
            )
            z.writestr("%s/screenshot.png" % pasta, _capa(nome, cor))
            conteudo = b"-- mod ficticio para capturas de tela\n" if arquivo.endswith(".lua") else b"demo" * 64
            z.writestr("%s/%s" % (pasta, arquivo), conteudo)
    return destino


if __name__ == "__main__":
    print(gerar(Path(sys.argv[1])))
