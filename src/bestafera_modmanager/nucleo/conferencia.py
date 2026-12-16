"""Conferir arquivos dos mods: o que está no jogo e nos backups ainda é o que o Mod Manager gravou?

O Diagnóstico normal só vê se cada arquivo de mod existe (rápido, roda sempre). Esta
conferência lê tudo e compara com o SHA-256 guardado na instalação:
- cada arquivo de mod no jogo (sumiu? foi trocado por fora, por exemplo por uma atualização?);
- cada original no backup (sumiu? está danificado e não serviria para devolver o jogo?).

Só lê. Consertar passa pela prévia normal ("Reinstalar afetados"): nada no jogo muda aqui.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum

from ..dominio import seguranca
from ..dominio.erros import CaminhoInseguroErro
from ..dominio.modelos import JogoInstalado
from ..i18n import t
from ..infra import arquivos as fs
from ..infra.armazenamento import Armazenamento

Progresso = Callable[[int, int], None]


class Problema(str, Enum):
    SUMIU = "sumiu"  # arquivo do mod não está mais no jogo
    ALTERADO = "alterado"  # está no jogo, mas não é o que o Mod Manager gravou
    BACKUP_SUMIU = "backup_sumiu"  # o original guardado não está mais na pasta de backup
    BACKUP_DANIFICADO = "backup_danificado"  # o original guardado não bate com o hash anotado


@dataclass(frozen=True)
class Achado:
    chave: str
    nome: str  # nome do addon
    caminho: str  # relativo à raiz do jogo
    problema: Problema


@dataclass
class RelatorioConferencia:
    arquivos: int = 0  # quantos arquivos do jogo foram conferidos
    backups: int = 0  # quantos originais no backup foram conferidos
    achados: list[Achado] = field(default_factory=list)

    @property
    def tudo_certo(self) -> bool:
        return not self.achados

    def contar(self, problema: Problema) -> int:
        return sum(1 for a in self.achados if a.problema == problema)

    def resumo(self, limite: int = 6) -> str:
        """Texto simples (nunca HTML) para a caixa de resultado."""
        if self.tudo_certo:
            return t(
                "Tudo certo, conferido pelo SHA-256. Arquivos de mod: {arquivos}. Originais no backup: {backups}.",
                arquivos=self.arquivos,
                backups=self.backups,
            )
        textos = {
            Problema.SUMIU: t("Sumiram do jogo"),
            Problema.ALTERADO: t("Foram trocados por fora (atualização do jogo ou outro programa)"),
            Problema.BACKUP_SUMIU: t("Original sumiu do backup"),
            Problema.BACKUP_DANIFICADO: t("Original danificado no backup"),
        }
        linhas = []
        for problema, titulo in textos.items():
            deste = [a for a in self.achados if a.problema == problema]
            if deste:
                linhas.append("%s (%d):" % (titulo, len(deste)))
                linhas += ["  • %s  (%s)" % (a.caminho, a.nome) for a in deste[:limite]]
                if len(deste) > limite:
                    linhas.append("  ...")
        if self.contar(Problema.BACKUP_SUMIU) or self.contar(Problema.BACKUP_DANIFICADO):
            linhas.append("")
            linhas.append(
                t(
                    "Um original perdido no backup não volta reinstalando o mod. Antes de desinstalar esse "
                    "mod, use 'Verificar arquivos' na loja do jogo (Steam, Xbox, Epic ou GOG)."
                )
            )
        return "\n".join(linhas)

    @property
    def para_reinstalar(self) -> list[str]:
        """Addons que voltam ao normal reinstalando (arquivo sumido ou trocado no jogo).
        Backup ruim não se conserta reinstalando: o original verdadeiro vem da loja do jogo."""
        vistos: dict[str, None] = {}
        for a in self.achados:
            if a.problema in (Problema.SUMIU, Problema.ALTERADO):
                vistos.setdefault(a.chave, None)
        return list(vistos)


def conferir(arm: Armazenamento, jogo: JogoInstalado, progresso: Progresso | None = None) -> RelatorioConferencia:
    estado = arm.carregar_estado(jogo)
    tarefas = [
        (chave, reg, arq)
        for chave, reg in sorted(estado.registros.items())
        if not seguranca.id_reservado(chave.partition("/")[0])  # REFramework e frameworks têm conferência própria
        for arq in reg.arquivos
    ]
    rel = RelatorioConferencia()
    for feito, (chave, reg, arq) in enumerate(tarefas, start=1):
        if progresso:
            progresso(feito, len(tarefas))
        try:
            destino = fs.juntar_seguro(jogo.pasta, arq.caminho)
        except CaminhoInseguroErro:
            continue  # estado.json mexido à mão: o instalador nunca grava fora do jogo, a conferência também não lê
        if not destino.is_file():
            rel.achados.append(Achado(chave, reg.nome, arq.caminho, Problema.SUMIU))
        else:
            rel.arquivos += 1
            if fs.hash_arquivo(destino) != arq.hash:
                rel.achados.append(Achado(chave, reg.nome, arq.caminho, Problema.ALTERADO))
        if arq.backup and arq.hash_original:
            try:
                backup = fs.juntar_seguro(arm.pasta_backup(jogo, chave), arq.backup)
            except CaminhoInseguroErro:
                continue
            if not backup.is_file():
                rel.achados.append(Achado(chave, reg.nome, arq.caminho, Problema.BACKUP_SUMIU))
                continue
            rel.backups += 1
            if fs.hash_arquivo(backup) != arq.hash_original:
                rel.achados.append(Achado(chave, reg.nome, arq.caminho, Problema.BACKUP_DANIFICADO))
    return rel
