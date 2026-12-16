"""Base comum das abas: acesso ao Mod Manager, ao executor e ao jogo selecionado."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QDialog, QWidget

from ...aplicacao import ModManager, Plano, ResultadoAplicacao
from ...dominio.modelos import JogoInstalado
from ...i18n import t, tn
from .. import dialogos
from ..executor import Executor
from ..previa import DialogoPrevia


class Pagina(QWidget):
    titulo = ""
    mensagem = Signal(str)  # texto curto para a barra de status
    jogo_alterado = Signal()  # algo mudou no jogo (a janela atualiza selos e outras abas)

    def __init__(self, mm: ModManager, executor: Executor, parent: QWidget | None = None):
        super().__init__(parent)
        self.mm = mm
        self.executor = executor
        self.jogo: JogoInstalado | None = None

    @classmethod
    def titulo_traduzido(cls) -> str:
        """Título traduzido da aba (o atributo `titulo` é o texto-fonte)."""
        return t(cls.titulo)

    def aplica_a(self, jogo: JogoInstalado | None) -> bool:
        """A aba faz sentido para este jogo? (ex.: REFramework só no RE Engine)"""
        return True

    def definir_jogo(self, jogo: JogoInstalado | None) -> None:
        """Chamado pela janela ao trocar de jogo. Abas com dados do jogo anterior limpam aqui."""
        self.jogo = jogo
        self.setEnabled(jogo is not None)

    def atualizar(self) -> None:
        """Recarrega o que a aba mostra. Cada aba implementa."""

    def se_ainda_for(self, jogo: JogoInstalado, funcao: Callable[..., Any]) -> Callable[..., None]:
        """Embrulha a resposta de uma tarefa em segundo plano: se o usuário trocou de jogo
        enquanto ela rodava, a resposta é descartada em vez de aparecer (ou agir) no jogo errado."""

        def talvez(*valores: Any) -> None:
            if self.jogo == jogo:
                funcao(*valores)

        return talvez

    def rodar(
        self,
        descricao: str,
        funcao: Callable[..., Any],
        ao_concluir: Callable[[Any], None] | None = None,
        recarregar: bool = True,
        com_progresso: bool = False,
        cancelar: threading.Event | None = None,
    ) -> None:
        """Roda em segundo plano; mostra erro em caixa e recarrega a aba no fim.
        Com `com_progresso`, `funcao` recebe `progresso(feito, total, nome)` e o rodapé mostra a barra."""

        def ok(resultado: Any) -> None:
            if ao_concluir:
                ao_concluir(resultado)
            if recarregar:
                self.atualizar()

        def falha(msg: str) -> None:
            dialogos.erro(self, msg)
            if recarregar:
                self.atualizar()

        self.executor.rodar(descricao, funcao, ok, falha, com_progresso=com_progresso, cancelar=cancelar)

    def revisar_e_aplicar(
        self,
        gerar_plano: Callable[[], Plano],
        ao_terminar: Callable[[], None] | None = None,
        aplicar: Callable[[Plano], ResultadoAplicacao] | None = None,
    ) -> None:
        """Fluxo único de mudança no jogo: monta o plano, mostra a prévia e só aplica se o usuário confirmar."""
        jogo = self.jogo
        if not jogo:
            return

        def mostrar(plano: Plano) -> None:
            if not plano.itens:
                self.mensagem.emit(t("Nada para mudar."))
                return
            if DialogoPrevia(plano, self).exec() != QDialog.DialogCode.Accepted:
                return
            self.rodar(
                t("Aplicando mudanças..."),
                lambda: aplicar(plano) if aplicar else self.mm.aplicar(jogo, plano),
                ao_concluir=lambda r: (self._relatar(r), ao_terminar and ao_terminar(), self.jogo_alterado.emit()),
            )

        self.rodar(t("Preparando a prévia..."), gerar_plano, ao_concluir=mostrar, recarregar=False)

    def _relatar(self, r: ResultadoAplicacao) -> None:
        if r.falhas or r.avisos:
            partes = []
            if r.feitos:
                partes.append(t("Aplicado: {lista}", lista=", ".join(r.feitos)))
            if r.falhas:
                partes.append(t("Não aplicado:") + "\n" + "\n".join(r.falhas))
            if r.avisos:
                partes.append(t("Avisos:") + "\n" + "\n".join(r.avisos))
            (dialogos.erro if r.falhas else dialogos.info)(self, "\n\n".join(partes))
        else:
            self.mensagem.emit(tn("{n} mudança aplicada.", "{n} mudanças aplicadas.", len(r.feitos), n=len(r.feitos)))
