"""Roda operações demoradas (instalar, baixar, verificar) fora da thread da interface.

Uma operação por vez (fila): enquanto houver tarefa na fila, a janela fica bloqueada.
O resultado (ou o erro) volta para a thread da interface por sinal do Qt.
Tarefas com progresso recebem `progresso(feito, total, nome="")`; além do retorno da própria
tarefa, o executor repassa o progresso no sinal `progresso`, que a janela mostra no rodapé.
Tarefas que aceitam cancelar recebem um `threading.Event` de quem as criou; `cancelar()` liga
os eventos de todas as tarefas canceláveis da fila, e cada uma para no próximo ponto seguro.
"""

from __future__ import annotations

import logging
import threading
import traceback
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, SignalInstance

from ..dominio.erros import ModManagerErro
from ..i18n import t

log = logging.getLogger(__name__)


class _Sinais(QObject):
    concluido = Signal(object)
    falhou = Signal(str)
    progresso = Signal(object, object, str)  # object: total em bytes pode passar de 2 GB (int do Qt é 32 bits)


class _Tarefa(QRunnable):
    def __init__(self, funcao: Callable[..., Any], sinais: _Sinais, com_progresso: bool):
        super().__init__()
        self._funcao = funcao
        self._sinais = sinais
        self._com_progresso = com_progresso

    def run(self) -> None:
        try:
            if self._com_progresso:
                resultado = self._funcao(
                    lambda feito, total, nome="": self._emitir(self._sinais.progresso, feito, total, nome)
                )
            else:
                resultado = self._funcao()
            self._emitir(self._sinais.concluido, resultado)
        except ModManagerErro as e:
            self._emitir(self._sinais.falhou, str(e))
        except BaseException as e:  # qualquer outra coisa: log com detalhes e a UI nunca fica travada
            log.error("erro inesperado: %s\n%s", e, traceback.format_exc())
            self._emitir(
                self._sinais.falhou,
                t("Erro inesperado: {erro}. Os detalhes estão no log (Configurações > Abrir logs).", erro=e),
            )

    @staticmethod
    def _emitir(sinal: SignalInstance, *valores: object) -> None:
        try:
            sinal.emit(*valores)
        except RuntimeError:  # a janela foi fechada enquanto a tarefa rodava: ninguém espera o resultado
            log.info("resultado descartado: a janela ja tinha sido fechada")


class Executor(QObject):
    ocupado = Signal(bool, str)  # (ocupado?, descrição)
    progresso = Signal(object, object, str)  # (feito, total, texto do item atual ou "") da tarefa que está rodando
    cancelavel = Signal(bool)  # há tarefa na fila que aceita cancelar (o rodapé mostra o botão)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)
        self._ativos: list[_Sinais] = []  # uma entrada por tarefa na fila ou rodando
        self._eventos: dict[int, threading.Event] = {}  # id(sinais) -> evento, só das canceláveis
        self._pool_solto = QThreadPool(self)
        self._pool_solto.setMaxThreadCount(1)
        self._soltos: list[_Sinais] = []

    def rodar(
        self,
        descricao: str,
        funcao: Callable[..., Any],
        ao_concluir: Callable[[Any], None] | None = None,
        ao_falhar: Callable[[str], None] | None = None,
        ao_progredir: Callable[[int, int], None] | None = None,
        com_progresso: bool = False,
        cancelar: threading.Event | None = None,
    ) -> None:
        """`com_progresso=True` passa o callback de progresso para `funcao` mesmo sem `ao_progredir`
        (o progresso aparece só no rodapé da janela). `cancelar`: o mesmo evento que `funcao`
        consulta; com ele, o rodapé mostra o botão Cancelar enquanto a tarefa estiver na fila."""
        sinais = _Sinais()
        self._ativos.append(sinais)  # mantém vivo até o fim
        if cancelar is not None:
            self._eventos[id(sinais)] = cancelar

        def fim() -> None:
            self._ativos.remove(sinais)
            if self._eventos.pop(id(sinais), None) is not None:
                self.cancelavel.emit(self.pode_cancelar)
            if not self._ativos:  # só libera a tela quando a fila inteira acabou
                self.ocupado.emit(False, "")

        sinais.concluido.connect(lambda r: (fim(), ao_concluir and ao_concluir(r)))
        sinais.falhou.connect(lambda m: (fim(), ao_falhar and ao_falhar(m)))
        if ao_progredir:
            sinais.progresso.connect(lambda feito, total, _nome: ao_progredir(feito, total))
        sinais.progresso.connect(self.progresso)
        self.ocupado.emit(True, descricao)
        if cancelar is not None:
            self.cancelavel.emit(self.pode_cancelar)
        self._pool.start(_Tarefa(funcao, sinais, com_progresso or ao_progredir is not None))

    @property
    def trabalhando(self) -> bool:
        return bool(self._ativos)

    @property
    def pode_cancelar(self) -> bool:
        return any(not e.is_set() for e in self._eventos.values())

    def cancelar(self) -> None:
        """Pede para as tarefas canceláveis pararem. Não espera: cada uma limpa o que fez e
        termina pelo caminho normal (concluido/falhou), que libera a tela."""
        for evento in self._eventos.values():
            evento.set()
        self.cancelavel.emit(False)

    def rodar_sem_bloquear(
        self, funcao: Callable[[], Any], ao_concluir: Callable[[Any], None], ao_falhar: Callable[[str], None]
    ) -> None:
        """Para consultas em segundo plano (ex.: versão nova): não trava a janela nem entra na fila."""
        sinais = _Sinais()
        self._soltos.append(sinais)
        sinais.concluido.connect(lambda r: (self._soltos.remove(sinais), ao_concluir(r)))
        sinais.falhou.connect(lambda m: (self._soltos.remove(sinais), ao_falhar(m)))
        self._pool_solto.start(_Tarefa(funcao, sinais, False))
