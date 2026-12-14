"""Ponto de entrada: `python -m bestafera_modmanager` ou o .exe gerado."""

from __future__ import annotations

import argparse
import configparser
import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import TracebackType

from . import NOME_APP, __version__
from .dominio.modelos import ESCALAS
from .i18n import IDIOMAS, definir_idioma, idioma_atual, t
from .infra import instancia
from .infra.armazenamento import Armazenamento


def configurar_log(arm: Armazenamento) -> None:
    pasta = arm.pasta_logs()
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = RotatingFileHandler(pasta / "modmanager.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    logging.basicConfig(
        level=logging.INFO, handlers=[arquivo], format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    logging.getLogger(__name__).info("%s %s iniciando", NOME_APP, __version__)


def _instalar_excepthook() -> None:
    """Erro não tratado num botão: vai para o log e aparece numa caixa (o .exe não tem console)."""
    import traceback

    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QMessageBox

    def gancho(tipo: type[BaseException], valor: BaseException, tb: TracebackType | None) -> None:
        logging.getLogger(__name__).error("erro nao tratado:\n%s", "".join(traceback.format_exception(tipo, valor, tb)))
        caixa = QMessageBox(QMessageBox.Icon.Critical, t("Erro inesperado"), "")
        caixa.setTextFormat(Qt.TextFormat.PlainText)  # a mensagem pode trazer nome de mod ou de arquivo
        caixa.setText(t("{erro}\n\nOs detalhes estão no log (Configurações > Abrir logs).", erro=valor))
        caixa.exec()

    sys.excepthook = gancho


def _argumentos(argv: list[str]) -> argparse.Namespace:
    """Opções usadas pelo instalador; o Qt ignora o que não conhece."""
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--desinstalar", action="store_true")  # chamado pelo desinstalador do Windows
    p.add_argument("--silencioso", action="store_true")  # desinstalação sem janela (winget, /SILENT)
    return p.parse_known_args(argv)[0]


def idioma_do_instalador(pasta_app: Path) -> str | None:
    """Idioma escolhido no instalador (instalador.ini ao lado do .exe), usado só na primeira vez."""
    ini = pasta_app / "instalador.ini"
    try:
        bruto = ini.read_bytes()
    except OSError:
        return None
    texto = bruto.decode("utf-16") if bruto.startswith(b"\xff\xfe") else bruto.decode("latin-1")
    leitor = configparser.ConfigParser()
    try:
        leitor.read_string(texto)
    except configparser.Error:
        return None
    codigo = leitor.get("instalador", "idioma", fallback="").strip()
    return codigo if codigo in IDIOMAS else None


def _desinstalar(arm: Armazenamento, silencioso: bool) -> int:
    """Decide o que acontece com os jogos e com os dados antes de o Windows apagar o app."""
    from .aplicacao import ModManager, SaidaDesinstalacao

    log = logging.getLogger(__name__)
    if instancia.aberta():
        log.warning("desinstalacao com o app aberto: dados mantidos")
        return SaidaDesinstalacao.APP_ABERTO
    mm = ModManager(arm)
    instalado = mm.instalado_nos_jogos()
    if not instalado:
        return SaidaDesinstalacao.APAGAR_DADOS
    if silencioso:  # sem ninguém para perguntar: o caminho que não deixa nada para trás nem perde original
        falhas = mm.restaurar_todos().falhas
        for falha in falhas:
            log.warning("restauracao falhou: %s", falha)
        return SaidaDesinstalacao.MANTER_DADOS if falhas else SaidaDesinstalacao.APAGAR_DADOS

    from PySide6.QtWidgets import QApplication

    from .ui import tema, traducao_qt
    from .ui.desinstalacao import DialogoDesinstalacao

    app = QApplication(sys.argv)
    app.setStyleSheet(tema.qss())
    traducao_qt.instalar(app)
    dialogo = DialogoDesinstalacao(mm, instalado)
    dialogo.exec()
    log.info("desinstalacao: saida %s", dialogo.saida.name)
    return dialogo.saida


def _aplicar_escala(escala: int) -> None:
    """Tamanho da interface: o Qt lê a variável ao criar o QApplication (por isso vale ao reabrir).
    Se a pessoa já definiu QT_SCALE_FACTOR no Windows, a escolha dela vence."""
    if escala in ESCALAS and escala != 100 and "QT_SCALE_FACTOR" not in os.environ:
        os.environ["QT_SCALE_FACTOR"] = str(escala / 100)


def main() -> int:
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from .aplicacao import ModManager
    from .ui import dialogos, tema, traducao_qt
    from .ui.boas_vindas import DialogoBoasVindas
    from .ui.janela import JanelaPrincipal
    from .ui.recursos import caminho

    args = _argumentos(sys.argv[1:])
    arm = Armazenamento()
    configurar_log(arm)
    config = arm.carregar_config()
    primeira_vez = not config.boas_vindas_vista
    do_instalador = idioma_do_instalador(Path(sys.executable).parent) if getattr(sys, "frozen", False) else None
    definir_idioma(do_instalador if primeira_vez and do_instalador else config.idioma)
    tema.definir_destaque(config.cor_destaque)
    if args.desinstalar:
        return _desinstalar(arm, args.silencioso)

    _aplicar_escala(config.escala)
    app = QApplication(sys.argv)
    app.setApplicationName(NOME_APP)
    app.setStyleSheet(tema.qss())
    traducao_qt.instalar(app)
    _instalar_excepthook()
    icone = caminho("icone.png")
    if icone.exists():
        app.setWindowIcon(QIcon(str(icone)))
    trava = instancia.segurar()  # guardada até o fim: o instalador usa para saber se o app está aberto
    if trava is None:
        dialogos.info(None, t("O BestaFera Mod Manager já está aberto."), NOME_APP)
        return 0
    if primeira_vez:
        DialogoBoasVindas().exec()
        traducao_qt.instalar(app)
        config.boas_vindas_vista = True
        config.idioma = idioma_atual()
        arm.salvar_config(config)
    janela = JanelaPrincipal(ModManager(arm))
    janela.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
