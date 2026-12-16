"""Caixas de mensagem padronizadas e traduzidas.

Sempre texto puro: mensagens podem conter nome de mod ou de arquivo, e o QMessageBox
interpretaria HTML sozinho.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QInputDialog, QMessageBox, QWidget

from ..i18n import t


def _caixa(pai: QWidget | None, icone: QMessageBox.Icon, titulo: str, texto: str) -> QMessageBox:
    caixa = QMessageBox(icone, titulo, "", parent=pai)
    caixa.setTextFormat(Qt.TextFormat.PlainText)
    caixa.setText(texto)
    return caixa


def erro(pai: QWidget | None, mensagem: str) -> None:
    _caixa(pai, QMessageBox.Icon.Critical, t("Não deu certo"), mensagem).exec()


def info(pai: QWidget | None, mensagem: str, titulo: str = "") -> None:
    _caixa(pai, QMessageBox.Icon.Information, titulo or t("Pronto"), mensagem).exec()


def aviso(pai: QWidget | None, mensagem: str, titulo: str = "") -> None:
    _caixa(pai, QMessageBox.Icon.Warning, titulo or t("Atenção"), mensagem).exec()


def confirmar(pai: QWidget | None, pergunta: str, titulo: str = "", sim: str = "") -> bool:
    caixa = _caixa(pai, QMessageBox.Icon.Question, titulo or t("Confirmar"), pergunta)
    botao_sim = caixa.addButton(sim or t("Continuar"), QMessageBox.ButtonRole.AcceptRole)
    caixa.addButton(t("Cancelar"), QMessageBox.ButtonRole.RejectRole)
    caixa.exec()
    return caixa.clickedButton() is botao_sim


def pedir_texto(pai: QWidget, titulo: str, rotulo: str, padrao: str = "") -> str | None:
    texto, ok = QInputDialog.getText(pai, titulo, rotulo, text=padrao)
    return texto.strip() if ok and texto.strip() else None
