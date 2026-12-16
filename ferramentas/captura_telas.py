"""Gera capturas das telas sem abrir janela (Qt offscreen), com um jogo falso. Uso:

    python ferramentas/captura_telas.py <pacote.zip|--demo> <pasta_saida> [pt_BR|en_US|es_419]
    python ferramentas/captura_telas.py --site     # atualiza as capturas do site nos 3 idiomas

--demo usa os mods fictícios de ferramentas/pacote_demo.py (nada de mod real nas imagens).
--site faz isso para pt, en e es e grava mods.png, previa.png e reframework.png em docs/assets/.
"""

import os
import sys
import tempfile
import time
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication

from bestafera_modmanager.aplicacao import ModManager
from bestafera_modmanager.dominio import catalogo
from bestafera_modmanager.dominio.modelos import JogoInstalado, Loja
from bestafera_modmanager.i18n import definir_idioma
from bestafera_modmanager.infra.armazenamento import Armazenamento
from bestafera_modmanager.nucleo.reframework import Download
from bestafera_modmanager.ui import tema
from bestafera_modmanager.ui.boas_vindas import DialogoBoasVindas
from bestafera_modmanager.ui.janela import JanelaPrincipal
from bestafera_modmanager.ui.previa import DialogoPrevia


def esperar(app, segundos=1.0):
    fim = time.time() + segundos
    while time.time() < fim:
        app.processEvents()
        time.sleep(0.02)


def main(pacote: Path, saida: Path, idioma: str) -> None:
    definir_idioma(idioma)
    saida.mkdir(parents=True, exist_ok=True)
    base = Path(tempfile.mkdtemp())
    content = base / "XboxGames" / "RESIDENT EVIL 3" / "Content"
    content.mkdir(parents=True)
    (content / "re3.exe").write_bytes(b"exe")
    (content / "appxmanifest.xml").write_text("<Package/>")
    (content / "re3_fw_config.txt").write_text("LooseFileLoader_Enabled=false\n")
    (content / "re3_framework_log.txt").write_text(
        "[01:00] [REFramework] [error] [ScriptRunner] neon_flashlight.lua:40: attempt to index a nil value\n"
    )
    arm = Armazenamento(base / "dados")
    jogo = JogoInstalado(catalogo.por_id("re3"), content, Loja.GAME_PASS)
    steam = JogoInstalado(catalogo.por_id("re2"), base / "steam", Loja.STEAM)
    arm.salvar_jogos([jogo, steam])
    mm = ModManager(arm)
    rf = base / "REFramework.zip"
    with zipfile.ZipFile(rf, "w") as z:
        z.writestr("dinput8.dll", b"MZ fake")
        z.writestr("reframework_revision.txt", "nightly-01433")
    mm.instalar_reframework_zip(jogo, rf)
    # as capturas mostram o estado de quem baixou o REFramework oficial pela lista (conferido)
    from bestafera_modmanager.nucleo import reframework as rf_mod

    estado = arm.carregar_estado(jogo)
    estado.registros["reframework/reframework"].verificacao = rf_mod.OFICIAL
    arm.salvar_estado(jogo, estado)
    mm.importar(jogo, pacote)
    for s in mm.situacao(jogo)[1:5]:
        mm.instalar(jogo, s.chave)
    mm.salvar_perfil(jogo, "Partida casual")
    falso = [
        Download(
            "REFramework.zip",
            "https://github.com/x",
            13267029,
            "praydog/REFramework-nightly",
            "nightly-01433-d4611ae",
            "b3ff4f497be6f108ef494c2c02156b61b8d04f3171378ecc0dc28c218ee296b3",
            "2026-10-21T04:37:00Z",
        ),
        Download("RE3.zip", "https://github.com/y", 9000000, "praydog/REFramework", "v1.5.9", None, "2024-03-02"),
    ]
    mm.reframework_downloads = lambda _j: falso

    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(tema.qss())
    boas = DialogoBoasVindas()
    boas.show()
    esperar(app, 0.5)
    boas.grab().save(str(saida / "0_boas_vindas.png"))
    boas.close()

    janela = JanelaPrincipal(mm)
    janela.show()
    esperar(app, 2)
    # caminho de exemplo no lugar da pasta temporária (as capturas vão para a página do projeto)
    janela.subtitulo.setText("Game Pass  ·  D:\\XboxGames\\RESIDENT EVIL 3\\Content")
    for i, p in enumerate(janela.paginas):
        janela.abas.setCurrentIndex(i)
        esperar(app, 1.2)
        if p is janela.mods:
            arvore = p.arvore
            arvore.setCurrentItem(arvore.topLevelItem(0).child(2))
            arvore.topLevelItem(0).child(7).setCheckState(0, Qt.CheckState.Checked)
            arvore.topLevelItem(0).child(1).setCheckState(0, Qt.CheckState.Unchecked)
            esperar(app, 1.0)
        janela.grab().save(str(saida / ("%d_%s.png" % (i + 1, type(p).__name__.removeprefix("Pagina").lower()))))

    chaves = [s.chave for s in mm.situacao(jogo)]
    plano = mm.prever(jogo, chaves[5:9], [chaves[1]])
    previa = DialogoPrevia(plano, janela)
    QTimer.singleShot(1200, lambda: (previa.grab().save(str(saida / "9_previa.png")), previa.reject()))
    previa.exec()
    print("capturas em", saida)


# arquivo gerado aqui -> nome usado pelo site em docs/assets/<idioma>/
_PARA_O_SITE = {"1_mods.png": "mods.png", "9_previa.png": "previa.png", "3_reframework.png": "reframework.png"}
_PASTA_IDIOMA = {"pt_BR": "pt", "en_US": "en", "es_419": "es"}


def para_o_site() -> None:
    """Um processo por idioma (o Qt só aceita um QApplication por processo)."""
    import shutil
    import subprocess

    raiz = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as tmp:
        for idioma, pasta in _PASTA_IDIOMA.items():
            saida = Path(tmp) / idioma
            subprocess.run([sys.executable, __file__, "--demo", str(saida), idioma], check=True)
            for gerado, nome in _PARA_O_SITE.items():
                shutil.copyfile(saida / gerado, raiz / "docs" / "assets" / pasta / nome)
    print("capturas do site atualizadas em docs/assets/{pt,en,es}/")


if __name__ == "__main__":
    if sys.argv[1:] == ["--site"]:
        para_o_site()
        raise SystemExit(0)
    if sys.argv[1] == "--demo":
        from pacote_demo import gerar

        pacote = gerar(Path(tempfile.mkdtemp()) / "Demo Pack.zip")
    else:
        pacote = Path(sys.argv[1])
    main(pacote, Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "pt_BR")
