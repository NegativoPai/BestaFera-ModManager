"""Aba Frameworks (jogos fora do RE Engine, como o Cyberpunk 2077): CET, RED4ext, redscript...

Mesma ideia da aba REFramework: só a release oficial de cada um, com o SHA-256 publicado
conferido, e instalação com backup. Aqui não existe "instalar de um zip": sem a release
oficial conferida, nada entra (nucleo/frameworks.py)."""

from __future__ import annotations

from PySide6.QtWidgets import QListWidget, QListWidgetItem, QProgressBar, QVBoxLayout, QWidget

from ...aplicacao import Download, ModManager, ResultadoInstalacao, SituacaoFramework
from ...dominio.modelos import JogoInstalado
from ...i18n import marcar, t
from ...nucleo import frameworks
from .. import dialogos
from ..executor import Executor
from ..widgets import Cartao, abrir_link, botao, linha, rotulo, tamanho_legivel
from .base import Pagina

_SITUACOES = {
    frameworks.AUSENTE: marcar("não instalado"),
    frameworks.CONFERIDO: marcar("instalado e conferido"),
    frameworks.SEM_CONFERENCIA: marcar("instalado, mas o código mudou depois da conferência"),
    frameworks.POR_FORA: marcar("instalado por fora do Mod Manager (origem não conferida)"),
}


class PaginaFrameworks(Pagina):
    titulo = marcar("Frameworks")

    def __init__(self, mm: ModManager, executor: Executor, parent: QWidget | None = None):
        super().__init__(mm, executor, parent)
        self._linhas: list[SituacaoFramework] = []

        confianca = Cartao()
        confianca.corpo.addWidget(rotulo(t("Como o Mod Manager confere os frameworks"), "secao"))
        confianca.corpo.addWidget(
            rotulo(
                t(
                    "Frameworks rodam código dentro do jogo e carregam os mods de script. Por isso:\n"
                    "1. Só baixa da release mais recente do projeto oficial de cada um no GitHub, por HTTPS.\n"
                    "2. Só instala se a release publicou o SHA-256 e o download for igual a ele.\n"
                    "3. Confere que cada DLL do zip é a esperada e que nada cai fora das pastas do framework.\n"
                    "4. Instala com backup: desinstalar devolve o que havia antes.\n"
                    "Um framework nunca entra pela aba Mods."
                ),
                "fraco",
                quebra=True,
            )
        )

        self.lista = QListWidget()
        self.lista.setWordWrap(True)
        self.lista.currentRowChanged.connect(lambda _: self._habilitar())
        self.instalar = botao(
            t("Instalar ou atualizar"),
            "primario",
            dica=t("Consulta a release mais recente no GitHub e mostra a versão e o SHA-256 antes de instalar."),
        )
        self.instalar.clicked.connect(self._consultar)
        self.desinstalar = botao(t("Desinstalar"), "perigo")
        self.desinstalar.clicked.connect(self._desinstalar)
        self.projeto = botao(t("Ver o projeto oficial no GitHub"), "link")
        self.projeto.clicked.connect(self._abrir_projeto)
        self.barra = QProgressBar()
        self.barra.setTextVisible(False)
        self.barra.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addWidget(confianca)
        layout.addWidget(rotulo(t("Frameworks deste jogo (instale na ordem da lista)"), "secao"))
        layout.addLayout(linha(self.instalar, self.desinstalar, self.projeto))
        layout.addWidget(self.barra)
        layout.addWidget(self.lista, 1)

    def aplica_a(self, jogo: JogoInstalado | None) -> bool:
        return bool(jogo and frameworks.frameworks_do_jogo(jogo.definicao))

    # ---- estado ----------------------------------------------------------------------
    def atualizar(self) -> None:
        jogo = self.jogo
        if not jogo or not self.aplica_a(jogo):
            return
        atual = self.lista.currentRow()
        self._linhas = self.mm.frameworks(jogo)
        self.lista.clear()
        for s in self._linhas:
            partes = [
                "%s  ·  %s" % (s.framework.nome, t(_SITUACOES[s.situacao]))
                + (" (%s)" % s.versao_instalada if s.versao_instalada else ""),
                t(s.framework.descricao),
            ]
            if s.suspenso:
                partes.append(t(s.suspenso))
            if s.faltam:
                partes.append(t("Precisa também de: {lista}", lista=", ".join(s.faltam)))
            partes.append(s.link.removeprefix("https://") if s.link else "github.com/%s" % s.framework.repositorio)
            self.lista.addItem(QListWidgetItem("\n".join(partes)))
        self.lista.setCurrentRow(min(max(atual, 0), len(self._linhas) - 1))
        self._habilitar()

    def _selecionado(self) -> SituacaoFramework | None:
        n = self.lista.currentRow()
        return self._linhas[n] if 0 <= n < len(self._linhas) else None

    def _habilitar(self) -> None:
        s = self._selecionado()
        self.instalar.setEnabled(s is not None and not s.suspenso)
        self.projeto.setEnabled(s is not None)
        self.projeto.setText(t("Abrir o site oficial") if s and s.link else t("Ver o projeto oficial no GitHub"))
        # só desinstala o que o Mod Manager instalou (o resto ele não sabe de onde veio)
        self.desinstalar.setEnabled(bool(s and s.versao_instalada))

    def _abrir_projeto(self) -> None:
        s = self._selecionado()
        if s:
            abrir_link(s.link or s.framework.pagina)

    # ---- instalar ----------------------------------------------------------------------
    def _consultar(self) -> None:
        s, jogo = self._selecionado(), self.jogo
        if s and jogo:
            self.executor.rodar(
                t("Consultando o GitHub..."),
                lambda: self.mm.framework_ultima_versao(jogo, s.framework.id),
                self.se_ainda_for(jogo, lambda d: self._confirmar(s, d)),
                lambda msg: dialogos.erro(self, msg),
            )

    def _confirmar(self, s: SituacaoFramework, download: Download) -> None:
        jogo = self.jogo
        if not jogo:
            return
        partes = [
            t(
                "Instalar {nome} {versao} de github.com/{repo}?",
                nome=s.framework.nome,
                versao=download.versao,
                repo=download.repositorio,
            ),
        ]
        if s.framework.so_commit:
            partes.append(t("Commit fixo {commit}.", commit=s.framework.extra_commit[:12]))
            partes.append(t("Cada arquivo é conferido pelo SHA-256 da lista que vem com o Mod Manager."))
        else:
            partes.append("%s · %s" % (download.nome, tamanho_legivel(download.tamanho)))
            partes.append(t("SHA-256 publicado: {h}", h=download.sha256 or ""))
        if s.versao_instalada == download.versao:
            partes.append(t("Essa versão já está instalada; instalar de novo repõe os arquivos."))
        if s.situacao == frameworks.POR_FORA:
            partes.append(t("Os arquivos instalados por fora vão para o backup e voltam se você desinstalar por aqui."))
        if s.faltam:
            partes.append(t("Ele precisa também de: {lista}.", lista=", ".join(s.faltam)))
        partes.append(t("Ele roda código dentro do jogo, com as mesmas permissões do jogo."))
        if dialogos.confirmar(self, "\n\n".join(partes), sim=t("Instalar")):
            self._baixar(s, download)

    def _baixar(self, s: SituacaoFramework, download: Download) -> None:
        jogo = self.jogo
        if not jogo:
            return
        self.barra.setValue(0)
        self.barra.show()

        def progresso(feito: int, total: int) -> None:
            self.barra.setMaximum(max(total, 1))
            self.barra.setValue(feito)

        def fim(resultado: ResultadoInstalacao) -> None:
            self.barra.hide()
            self.atualizar()
            self.jogo_alterado.emit()
            extra = ("\n\n" + "\n".join(resultado.avisos)) if resultado.avisos else ""
            dialogos.info(self, t("{nome} instalado e conferido.", nome=s.framework.nome) + extra)

        def falha(msg: str) -> None:
            self.barra.hide()
            dialogos.erro(self, msg)

        self.executor.rodar(
            t("Baixando {nome}...", nome=download.nome),
            lambda p: self.mm.baixar_e_instalar_framework(jogo, s.framework.id, download, p),
            fim,
            falha,
            progresso,
        )

    def _desinstalar(self) -> None:
        s, jogo = self._selecionado(), self.jogo
        if (
            s
            and jogo
            and dialogos.confirmar(
                self,
                t("Desinstalar o {nome}? Os mods que dependem dele param de funcionar.", nome=s.framework.nome),
                sim=t("Desinstalar"),
            )
        ):
            self.rodar(
                t("Desinstalando {nome}...", nome=s.framework.nome),
                lambda: self.mm.desinstalar_framework(jogo, s.framework.id),
                ao_concluir=lambda _r: self.jogo_alterado.emit(),
            )
