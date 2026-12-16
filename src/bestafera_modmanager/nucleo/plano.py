"""Prévia transparente: o que vai acontecer no jogo ANTES de qualquer arquivo mudar.

O usuário marca e desmarca addons; o plano junta tudo, diz arquivo por arquivo o que
será gravado, o que ganha backup, o que é código e o que impede a operação.
Aplicar segue a ordem segura: primeiro remove (libera arquivos), depois instala.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum

from ..dominio import seguranca
from ..dominio.erros import ModManagerErro
from ..dominio.modelos import Addon, EstadoJogo, JogoInstalado
from ..i18n import t
from ..infra import arquivos as fs
from ..infra.armazenamento import Armazenamento
from . import analise, mods_de_fora, paks
from .instalador import Instalador, planejar

log = logging.getLogger(__name__)


class Acao(str, Enum):
    INSTALAR = "instalar"
    ATUALIZAR = "atualizar"
    REMOVER = "remover"


class Situacao(str, Enum):
    NOVO = "novo"  # o arquivo não existe no jogo
    SUBSTITUI_ORIGINAL = "substitui_original"  # existe: vai para o backup antes
    SUBSTITUI_DE_FORA = "substitui_de_fora"  # existe e é de outro mod (outro gerenciador): também vai para o backup
    REMOVE = "remove"  # sai do jogo (ou volta o original do backup)


@dataclass(frozen=True)
class ArquivoPrevisto:
    destino: str
    situacao: Situacao
    analisado: analise.ArquivoAnalisado | None = None


@dataclass
class ItemPlano:
    chave: str
    nome: str
    versao: str
    acao: Acao
    arquivos: list[ArquivoPrevisto] = field(default_factory=list)
    analise: analise.AnaliseAddon | None = None
    impedimento: str = ""  # se preenchido, este item não pode ser aplicado


@dataclass
class Plano:
    jogo: JogoInstalado
    itens: list[ItemPlano] = field(default_factory=list)

    @property
    def impedimentos(self) -> list[ItemPlano]:
        return [i for i in self.itens if i.impedimento]

    @property
    def nativos(self) -> list[analise.ArquivoAnalisado]:
        return [a for i in self.itens if i.analise for a in i.analise.nativos]

    @property
    def com_sinais(self) -> list[analise.ArquivoAnalisado]:
        return [a for i in self.itens if i.analise for a in i.analise.com_sinais]

    @property
    def substitui_carregador(self) -> bool:
        return any(i.analise and i.analise.substitui_carregador for i in self.itens)

    @property
    def exige_confirmacao_reforcada(self) -> bool:
        """Código nativo ou carregador trocado: o usuário marca que entendeu o risco."""
        return bool(self.nativos) or self.substitui_carregador

    def contar(self, situacao: Situacao) -> int:
        return sum(1 for i in self.itens for a in i.arquivos if a.situacao == situacao)


@dataclass
class ResultadoAplicacao:
    feitos: list[str] = field(default_factory=list)  # nomes dos addons aplicados
    avisos: list[str] = field(default_factory=list)
    falhas: list[str] = field(default_factory=list)


Localizar = Callable[[JogoInstalado, str], tuple[str, Addon]]


def _conferir_codigo(item: ItemPlano, addon: Addon) -> None:
    """O que vai para o jogo é o que o usuário viu na prévia: o código (DLL e Lua) é
    conferido de novo pelo hash na hora de aplicar, e a lista de arquivos também."""
    if item.analise is None:
        return
    if {a.origem for a in item.analise.arquivos} != set(addon.arquivos):
        raise ModManagerErro(t("O pacote mudou depois da prévia. Abra a prévia de novo."))
    for a in item.analise.arquivos:
        if a.sha256 and fs.hash_arquivo(addon.pasta_origem / a.origem) != a.sha256:
            raise ModManagerErro(t("O pacote mudou depois da prévia. Abra a prévia de novo."))


class Planejador:
    def __init__(self, armazenamento: Armazenamento, instalador: Instalador, localizar: Localizar):
        self._arm = armazenamento
        self._inst = instalador
        self._localizar = localizar  # chave -> (pacote_id, Addon), da biblioteca

    def prever(self, jogo: JogoInstalado, instalar: list[str], remover: list[str]) -> Plano:
        estado = self._arm.carregar_estado(jogo)
        plano = Plano(jogo)
        saindo = set(remover)
        for chave in remover:
            reg = estado.registros.get(chave)
            if reg is None:
                continue
            plano.itens.append(
                ItemPlano(
                    chave,
                    reg.nome,
                    reg.versao,
                    Acao.REMOVER,
                    [ArquivoPrevisto(a.caminho, Situacao.REMOVE) for a in reg.arquivos],
                )
            )
        destinos_do_lote: dict[str, str] = {}
        donos = estado.indice_donos()  # um índice por prévia: consultar arquivo por arquivo era O(n²)
        numerador = paks.destinador(jogo)  # um por prévia: .pak de addons diferentes não repetem número
        for chave in instalar:
            plano.itens.append(self._item_instalar(jogo, estado, chave, saindo, destinos_do_lote, donos, numerador))
        return plano

    def _item_instalar(
        self,
        jogo: JogoInstalado,
        estado: EstadoJogo,
        chave: str,
        saindo: set[str],
        destinos_do_lote: dict[str, str],
        donos: dict[str, str],
        numerador: paks.Numerador | paks.PastaPakMods,
    ) -> ItemPlano:
        try:
            pacote_id, addon = self._localizar(jogo, chave)
        except ModManagerErro as e:
            return ItemPlano(chave, chave, "", Acao.INSTALAR, impedimento=str(e))
        acao = Acao.ATUALIZAR if chave in estado.registros else Acao.INSTALAR
        item = ItemPlano(chave, addon.nome, addon.versao, acao)
        try:
            passos = planejar(addon, jogo.loja, numerador, pacote_id)
            item.analise = analise.analisar(
                addon,
                jogo.loja,
                seguranca.regras_do_jogo(jogo.definicao),
                {p.origem_rel: p.destino_rel for p in passos},
            )
        except (ModManagerErro, OSError) as e:
            item.impedimento = str(e)
            return item
        por_destino = {a.destino.lower(): a for a in item.analise.arquivos}
        meus = {a.caminho.lower() for a in estado.registros[chave].arquivos} if chave in estado.registros else set()
        conflitos = []
        for passo in passos:
            alvo = passo.destino_rel.lower()
            dono = donos.get(passo.destino_rel.casefold())
            if dono and dono != chave and dono not in saindo:
                conflitos.append("%s (%s)" % (passo.destino_rel, dono))
            outro = destinos_do_lote.setdefault(alvo, chave)
            if outro != chave:
                conflitos.append("%s (%s)" % (passo.destino_rel, outro))
            existe = (jogo.pasta / passo.destino_rel).exists() and alvo not in meus
            if not existe:
                situacao = Situacao.NOVO
            elif mods_de_fora.e_area_de_mod(jogo, passo.destino_rel):
                situacao = Situacao.SUBSTITUI_DE_FORA
            else:
                situacao = Situacao.SUBSTITUI_ORIGINAL
            item.arquivos.append(ArquivoPrevisto(passo.destino_rel, situacao, por_destino.get(alvo)))
        if conflitos:
            item.impedimento = t("Conflito com outro addon: {lista}", lista=", ".join(conflitos[:5]))
        return item

    def aplicar(self, jogo: JogoInstalado, plano: Plano) -> ResultadoAplicacao:
        """Erro num addon não interrompe os outros; tudo vai para o resultado."""
        res = ResultadoAplicacao()
        for item in sorted(plano.itens, key=lambda i: i.acao != Acao.REMOVER):
            if item.impedimento:
                res.falhas.append("%s: %s" % (item.nome, item.impedimento))
                continue
            try:
                if item.acao == Acao.REMOVER:
                    res.avisos += self._inst.desinstalar(jogo, item.chave)
                else:
                    pacote_id, addon = self._localizar(jogo, item.chave)
                    _conferir_codigo(item, addon)
                    res.avisos += self._inst.instalar(jogo, pacote_id, addon).avisos
                res.feitos.append(item.nome)
            except (ModManagerErro, OSError) as e:
                log.warning("falha ao aplicar %s: %s", item.chave, e)
                res.falhas.append("%s: %s" % (item.nome, e))
        return res
