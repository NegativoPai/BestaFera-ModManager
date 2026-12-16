"""Desfazer a última aplicação: um ponto de restauração antes de cada Aplicar.

O ponto guarda só DADOS (quais addons e versões estavam instalados), nunca arquivos do
jogo: os originais já estão no backup de cada addon. Voltar a um ponto é a mesma conta de
um perfil (instalar o que falta, desinstalar o que sobra) e passa pela prévia normal.

Limites honestos:
- a biblioteca guarda uma versão de cada pacote. Se um mod foi atualizado depois do ponto,
  voltar reinstala a versão que está na biblioteca e avisa que a antiga não existe mais;
- o REFramework fica de fora (como nos perfis): ele tem aba própria e conferência de origem.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from ..dominio.modelos import JogoInstalado, PontoRestauracao
from ..infra.armazenamento import Armazenamento
from .perfis import entra_em_perfil

MAXIMO = 10  # por jogo; o mais antigo sai


@dataclass
class Volta:
    """O que "Desfazer" faria agora, antes da prévia."""

    ponto: PontoRestauracao
    instalar: list[str] = field(default_factory=list)
    remover: list[str] = field(default_factory=list)
    versoes_perdidas: list[tuple[str, str, str]] = field(default_factory=list)  # (chave, versão do ponto, atual)
    sem_pacote: list[str] = field(default_factory=list)  # estavam no ponto, mas o pacote saiu da biblioteca

    @property
    def vazia(self) -> bool:
        return not (self.instalar or self.remover)


class GerenciadorPontos:
    def __init__(self, armazenamento: Armazenamento):
        self._arm = armazenamento

    def _instalados(self, jogo: JogoInstalado) -> dict[str, str]:
        return {c: r.versao for c, r in self._arm.carregar_estado(jogo).registros.items() if entra_em_perfil(c)}

    def guardar(self, jogo: JogoInstalado) -> PontoRestauracao:
        """Anota o que está instalado agora. Igual ao último ponto: não repete."""
        ponto = PontoRestauracao(time.time(), self._instalados(jogo))
        pontos = self._arm.carregar_pontos(jogo)
        if pontos and pontos[-1].addons == ponto.addons:
            return pontos[-1]
        self._arm.salvar_pontos(jogo, ([*pontos, ponto])[-MAXIMO:])
        return ponto

    def ultimo(self, jogo: JogoInstalado) -> PontoRestauracao | None:
        pontos = self._arm.carregar_pontos(jogo)
        return pontos[-1] if pontos else None

    def descartar_ultimo(self, jogo: JogoInstalado, ponto: PontoRestauracao) -> None:
        """Tira o ponto que acabou de ser usado (só se ainda for o último: nada some por engano)."""
        pontos = self._arm.carregar_pontos(jogo)
        if pontos and pontos[-1] == ponto:
            self._arm.salvar_pontos(jogo, pontos[:-1])

    def volta(self, jogo: JogoInstalado, na_biblioteca: dict[str, str]) -> Volta | None:
        """Diferença entre agora e o último ponto. `na_biblioteca`: chave -> versão disponível."""
        ponto = self.ultimo(jogo)
        if ponto is None:
            return None
        agora = self._instalados(jogo)
        v = Volta(ponto)
        for chave, versao in sorted(ponto.addons.items()):
            if chave not in na_biblioteca:
                if chave not in agora:
                    v.sem_pacote.append(chave)
                continue
            if chave not in agora:
                v.instalar.append(chave)
            if versao != na_biblioteca[chave] and versao != agora.get(chave):
                v.versoes_perdidas.append((chave, versao, na_biblioteca[chave]))
        v.remover = sorted(c for c in agora if c not in ponto.addons)
        return v
