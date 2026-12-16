"""Erros do domínio. A interface mostra a mensagem de cada um direto ao usuário,
por isso toda mensagem passa por `t()` no momento em que o erro nasce."""

from __future__ import annotations

from ..i18n import tn


class ModManagerErro(Exception):
    """Base de todos os erros esperados do Mod Manager."""


class PacoteInvalidoErro(ModManagerErro):
    """O arquivo escolhido não é um pacote de mod que o Mod Manager entenda."""


class PacoteBloqueadoErro(PacoteInvalidoErro):
    """O pacote traz algo que o Mod Manager nunca instala (programa, script do Windows,
    arquivo na raiz do jogo fora da lista permitida, zip bomba)."""


class CaminhoInseguroErro(ModManagerErro):
    """Um caminho tentaria sair da pasta permitida (ex.: '../../Windows' num pacote,
    nome reservado do Windows ou fluxo alternativo 'arquivo:fluxo')."""


class ConflitoErro(ModManagerErro):
    """O addon quer escrever arquivos que pertencem a outro addon instalado."""

    def __init__(self, conflitos: dict[str, str]):
        self.conflitos = conflitos  # caminho relativo -> chave do addon dono
        donos = sorted(set(conflitos.values()))
        super().__init__(
            tn(
                "Conflito com addon já instalado: {donos}. Desinstale-o antes ({n} arquivo em comum).",
                "Conflito com addon já instalado: {donos}. Desinstale-o antes ({n} arquivos em comum).",
                len(conflitos),
                donos=", ".join(donos),
                n=len(conflitos),
            )
        )


class JogoInvalidoErro(ModManagerErro):
    """A pasta indicada não contém um jogo suportado."""


class PermissaoErro(ModManagerErro):
    """O Windows bloqueou a escrita na pasta do jogo (comum no Game Pass)."""


class TransacaoPendenteErro(ModManagerErro):
    """Uma instalação anterior foi interrompida e não pode ser desfeita automaticamente."""


class AddonNaoInstaladoErro(ModManagerErro):
    """Pedido de desinstalar um addon que não está registrado como instalado."""


class RedeErro(ModManagerErro):
    """Falha de download ou consulta (sem internet, endereço fora da lista permitida,
    arquivo maior que o esperado, hash que não confere)."""


class CanceladoErro(ModManagerErro):
    """O usuário cancelou a operação. Quem levanta garante que nada ficou pela metade."""
