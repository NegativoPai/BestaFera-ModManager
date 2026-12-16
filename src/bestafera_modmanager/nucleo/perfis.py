"""Perfis: combinações de addons ligados, com nome, para trocar de uma vez.

Aplicar um perfil não mexe no jogo direto: `diferenca` diz o que entra e o que sai,
e a interface passa isso pela mesma prévia transparente da aba Mods.
"""

from __future__ import annotations

from ..dominio import seguranca
from ..dominio.erros import ModManagerErro
from ..dominio.modelos import JogoInstalado, Perfil
from ..i18n import t
from ..infra.armazenamento import Armazenamento


def entra_em_perfil(chave: str) -> bool:
    """O REFramework e os frameworks são a base de tudo: perfil nunca liga nem desliga eles."""
    return not seguranca.id_reservado(chave.partition("/")[0])


class GerenciadorPerfis:
    def __init__(self, armazenamento: Armazenamento):
        self._arm = armazenamento

    def listar(self, jogo: JogoInstalado) -> list[Perfil]:
        return self._arm.carregar_perfis(jogo)

    def salvar_atual(self, jogo: JogoInstalado, nome: str) -> Perfil:
        nome = nome.strip()
        if not nome:
            raise ModManagerErro(t("Dê um nome ao perfil."))
        ativos = sorted(c for c in self._arm.carregar_estado(jogo).registros if entra_em_perfil(c))
        perfis = [p for p in self.listar(jogo) if p.nome != nome]
        perfil = Perfil(nome, ativos)
        perfis.append(perfil)
        self._arm.salvar_perfis(jogo, sorted(perfis, key=lambda p: p.nome.lower()))
        return perfil

    def remover(self, jogo: JogoInstalado, nome: str) -> None:
        self._arm.salvar_perfis(jogo, [p for p in self.listar(jogo) if p.nome != nome])

    def diferenca(self, jogo: JogoInstalado, nome: str) -> tuple[list[str], list[str]]:
        """(instalar, remover) para o jogo ficar igual ao perfil."""
        perfil = next((p for p in self.listar(jogo) if p.nome == nome), None)
        if not perfil:
            raise ModManagerErro(t("Perfil não encontrado: {nome}", nome=nome))
        ativos = {c for c in self._arm.carregar_estado(jogo).registros if entra_em_perfil(c)}
        desejados = {c for c in perfil.addons if entra_em_perfil(c)}
        return sorted(desejados - ativos), sorted(ativos - desejados)
