"""Pacotes importados de um jogo (a "estante" de mods, instalados ou não)."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from ..dominio import seguranca
from ..dominio.erros import ModManagerErro
from ..dominio.modelos import JogoInstalado, Pacote
from ..i18n import t
from ..infra.armazenamento import Armazenamento
from ..infra.arquivos import e_link, juntar_seguro, ler_json
from . import leitor_pacote

log = logging.getLogger(__name__)


class Biblioteca:
    def __init__(self, armazenamento: Armazenamento):
        self._arm = armazenamento

    def importar(
        self,
        jogo: JogoInstalado,
        origem: Path,
        pacote_id: str | None = None,
        nome: str | None = None,
        validar: leitor_pacote.Validador | None = None,
    ) -> Pacote:
        """Importa sem nunca deixar um addon instalado sem a sua origem na biblioteca."""
        instalados = set(self._arm.carregar_estado(jogo).registros)

        def checar(pacote: Pacote) -> None:
            if pacote_id is None and pacote.id in seguranca.IDS_RESERVADOS:
                raise ModManagerErro(
                    t(
                        "Este pacote parece ser o REFramework. Instale-o pela aba REFramework, que "
                        "confere a origem e o SHA-256."
                    )
                )
            instalados_dele = [c for c in instalados if c.partition("/")[0] == pacote.id]
            anterior = ler_json(self._arm.pasta_biblioteca(jogo) / pacote.id / leitor_pacote.METADADOS, {})
            if (
                instalados_dele
                and pacote_id is None
                and not leitor_pacote.id_vem_do_mod_base(pacote)
                and anterior.get("origem") not in (None, origem.name)
            ):
                raise ModManagerErro(
                    t(
                        "Já existe um pacote diferente com o mesmo id ('{id}', vindo de {origem}) e com "
                        "addons instalados. Renomeie o arquivo antes de importar.",
                        id=pacote.id,
                        origem=anterior.get("origem"),
                    )
                )
            ids_novos = {a.id for a in pacote.addons}
            perdidos = [
                c for c in instalados if c.partition("/")[0] == pacote.id and c.partition("/")[2] not in ids_novos
            ]
            if perdidos:
                raise ModManagerErro(
                    t(
                        "Esta versão do pacote não tem addons que estão instalados ({lista}). "
                        "Desinstale-os antes de importar.",
                        lista=", ".join(sorted(perdidos)),
                    )
                )
            if validar:
                validar(pacote)

        pasta = self._arm.pasta_biblioteca(jogo)
        pasta.mkdir(parents=True, exist_ok=True)
        pacote = leitor_pacote.importar(origem, pasta, pacote_id, nome, checar)
        log.info("importado %s com %d addon(s)", pacote.id, len(pacote.addons))
        return pacote

    def listar(self, jogo: JogoInstalado) -> list[Pacote]:
        pasta = self._arm.pasta_biblioteca(jogo)
        if not pasta.exists():
            return []
        self._recuperar_trocas(pasta)
        pacotes = []
        for sub in sorted(p for p in pasta.iterdir() if p.is_dir() and not p.name.startswith(".") and not e_link(p)):
            try:
                pacotes.append(leitor_pacote.ler(sub, sub.name))
            except ModManagerErro as e:
                log.warning("pacote ignorado %s: %s", sub.name, e)
        return pacotes

    @staticmethod
    def _recuperar_trocas(pasta: Path) -> None:
        """Se o programa caiu no meio de uma troca de versão, devolve a cópia antiga."""
        for antigo in pasta.glob(".antigo_*"):
            destino = pasta / antigo.name.removeprefix(".antigo_")
            if destino.exists():
                shutil.rmtree(antigo, ignore_errors=True)
            else:
                antigo.rename(destino)

    def pacote(self, jogo: JogoInstalado, pacote_id: str) -> Pacote | None:
        """Lê só a pasta deste pacote. Antes relia a biblioteca inteira a cada addon da prévia
        e do Aplicar (com 40 pacotes, 20 mods levavam 7,8 s só na prévia).

        Mesmo resultado de procurar em `listar`: id que não é um nome de pasta seguro, pasta
        oculta (começa com "."), link ou pacote ilegível devolvem None."""
        pasta = self._arm.pasta_biblioteca(jogo)
        if not pasta.is_dir() or not pacote_id or pacote_id.startswith("."):
            return None
        self._recuperar_trocas(pasta)
        try:
            sub = juntar_seguro(pasta, pacote_id)
        except ModManagerErro:
            return None
        if sub.parent != pasta.resolve() or sub.name != pacote_id or not sub.is_dir() or e_link(pasta / pacote_id):
            return None  # "a/b", outra caixa de letras ou link: listar() também não devolveria
        try:
            return leitor_pacote.ler(sub, sub.name)
        except ModManagerErro as e:
            log.warning("pacote ignorado %s: %s", pacote_id, e)
            return None

    def remover(self, jogo: JogoInstalado, pacote_id: str) -> None:
        """Tira o pacote da estante. Quem chama garante que nenhum addon dele está instalado."""
        pasta = self._arm.pasta_biblioteca(jogo) / pacote_id
        if pasta.exists():
            shutil.rmtree(pasta)
