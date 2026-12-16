"""Andamento de uma operação longa: avisa o progresso e para quando o usuário cancela.

Quem faz o trabalho (extrair zip, copiar pasta) chama `avancar(n_bytes)` a cada bloco. Se o
usuário pediu para cancelar, `avancar` (e `conferir`) levantam `CanceladoErro` ali mesmo, e
quem chamou limpa o que fez, como em qualquer outro erro. Por isso só se confere o
cancelamento ANTES do ponto sem volta (a troca de pastas na biblioteca), nunca depois.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

from ..dominio.erros import CanceladoErro
from ..i18n import t

Aviso = Callable[[int, int], None]  # (feito, total) em bytes


class Andamento:
    def __init__(self, cancelar: threading.Event | None = None, avisar: Aviso | None = None):
        self._cancelar = cancelar
        self._avisar = avisar
        self._total = 0
        self._feito = 0
        self._ultimo_milesimo = -1

    @property
    def cancelado(self) -> bool:
        return self._cancelar is not None and self._cancelar.is_set()

    def conferir(self) -> None:
        if self.cancelado:
            raise CanceladoErro(t("Importação cancelada. Nada deste pacote ficou na biblioteca."))

    def comecar(self, total: int) -> None:
        """Total de bytes da etapa que começa agora (zerar o contador)."""
        self.conferir()
        self._total = max(total, 0)
        self._feito = 0
        self._ultimo_milesimo = -1
        self._emitir()

    def avancar(self, n: int) -> None:
        self.conferir()
        self._feito += n
        self._emitir()

    def _emitir(self) -> None:
        # Só a cada 0,1%: uma extração de 8 GB em blocos de 1 MB seria 8 mil sinais para a tela.
        if not self._avisar or self._total <= 0:
            return
        milesimo = min(self._feito, self._total) * 1000 // self._total
        if milesimo != self._ultimo_milesimo:
            self._ultimo_milesimo = milesimo
            self._avisar(min(self._feito, self._total), self._total)


NULO = Andamento()  # sem cancelamento nem aviso: o comportamento de antes
