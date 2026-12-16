"""Aba Diagnóstico: checagens antes de jogar (cada uma com sua correção), erros do log do
REFramework e a saída "Restaurar jogo original".

Cada jogo tem o seu diagnóstico: o último resultado fica guardado por jogo, então trocar de jogo
mostra na hora o diagnóstico dele (e verifica de novo em segundo plano), e uma verificação que
termina depois da troca nunca aparece no jogo errado."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QScrollArea, QVBoxLayout, QWidget

from ...aplicacao import EntradaLog, ModManager, RelatorioConferencia
from ...dominio.modelos import JogoInstalado, Verificacao
from ...i18n import marcar, t, tn
from .. import dialogos, tema
from ..executor import Executor
from ..widgets import Cartao, botao, dica_segura, linha, rotulo
from .base import Pagina

_ROTULO_CORRECAO = {
    "loose": marcar("Liberar arquivos soltos"),
    "atualizacao_vista": marcar("Marcar como visto"),
    "descartar_diario": marcar("Descartar pendência..."),
}


Resultado = tuple[list[Verificacao], list[EntradaLog]]


class PaginaDiagnostico(Pagina):
    titulo = marcar("Diagnóstico")

    def __init__(self, mm: ModManager, executor: Executor, parent: QWidget | None = None):
        super().__init__(mm, executor, parent)
        self._por_jogo: dict[str, Resultado] = {}  # último diagnóstico de cada jogo, pela chave do jogo
        verificar = botao(t("Verificar de novo"), "primario")
        verificar.clicked.connect(self.atualizar)
        restaurar = botao(
            t("Restaurar jogo original..."),
            "perigo",
            t("Remove tudo que o Mod Manager instalou neste jogo e devolve os arquivos originais."),
        )
        restaurar.clicked.connect(self._restaurar)
        conferir = botao(
            t("Conferir arquivos dos mods"),
            dica=t(
                "Lê cada arquivo de mod no jogo e cada original no backup e compara com o SHA-256 da "
                "instalação. Não muda nada. Pode demorar em mods grandes."
            ),
        )
        conferir.clicked.connect(self._conferir_arquivos)

        self.cartoes = QWidget()
        self.lista_cartoes = QVBoxLayout(self.cartoes)
        self.lista_cartoes.setContentsMargins(0, 0, 4, 0)
        self.lista_cartoes.setSpacing(8)
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QScrollArea.Shape.NoFrame)
        rolagem.setWidget(self.cartoes)

        self.log = QListWidget()
        self.log.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addLayout(linha(verificar, conferir, restaurar))
        layout.addWidget(rolagem, 3)
        # O log é do REFramework: nos outros motores a seção some (não existe esse log lá).
        self.titulo_log = rotulo(t("Erros recentes no log do REFramework"), "secao")
        layout.addWidget(self.titulo_log)
        layout.addWidget(self.log, 2)

    def definir_jogo(self, jogo: JogoInstalado | None) -> None:
        if jogo != self.jogo:
            guardado = self._por_jogo.get(jogo.chave) if jogo else None
            if guardado:
                self._mostrar(guardado)
            else:
                self._limpar(t("Verificando...") if jogo else "")
        tem_log = bool(jogo and jogo.definicao.usa_reframework)
        self.titulo_log.setVisible(tem_log)
        self.log.setVisible(tem_log)
        super().definir_jogo(jogo)

    def atualizar(self) -> None:
        jogo = self.jogo
        if jogo:
            self.rodar(
                t("Verificando..."),
                lambda: (self.mm.verificar(jogo), self.mm.erros_do_log(jogo)),
                ao_concluir=lambda resultado: self._guardar(jogo, resultado),
                recarregar=False,
            )

    def _guardar(self, jogo: JogoInstalado, resultado: Resultado) -> None:
        """Guarda o resultado no jogo dele; só mostra se esse jogo ainda é o selecionado."""
        self._por_jogo[jogo.chave] = resultado
        self.se_ainda_for(jogo, self._mostrar)(resultado)

    def _esvaziar(self) -> None:
        while self.lista_cartoes.count():
            w = self.lista_cartoes.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.log.clear()

    def _limpar(self, aviso: str) -> None:
        """Tela sem diagnóstico (jogo ainda não verificado nesta sessão, ou nenhum jogo)."""
        self._esvaziar()
        if aviso:
            self.lista_cartoes.addWidget(rotulo(aviso, "fraco"))
        self.lista_cartoes.addStretch(1)

    def _mostrar(self, resultado: Resultado) -> None:
        verificacoes, erros = resultado
        self._esvaziar()
        # Problemas primeiro, um cartão cada (com a correção). O que passou vai junto num cartão só,
        # compacto: assim um aviso não se perde no meio de quatro cartões verdes.
        problemas = [v for v in verificacoes if v.gravidade.value != "ok"]
        problemas.sort(key=lambda v: ["erro", "aviso"].index(v.gravidade.value))
        for v in problemas:
            self.lista_cartoes.addWidget(self._cartao(v))
        sem_problema = [v for v in verificacoes if v.gravidade.value == "ok"]
        if sem_problema:
            self.lista_cartoes.addWidget(self._cartao_tudo_certo(sem_problema, nenhum_problema=not problemas))
        self.lista_cartoes.addStretch(1)
        if not erros:
            self.log.addItem(t("Nenhum erro no log (ou o jogo ainda não rodou com o REFramework)."))
        for e in reversed(erros):
            item = QListWidgetItem("[%s] %s" % (e.quando, e.mensagem))
            item.setForeground(QColor(tema.ERRO if e.e_script else tema.TEXTO_FRACO))
            self.log.addItem(item)

    def _cartao(self, v: Verificacao) -> Cartao:
        cor = tema.COR_GRAVIDADE[v.gravidade.value]
        c = Cartao(margem=12)
        c.setStyleSheet("QFrame#cartao { border-left: 3px solid %s; }" % cor)
        titulo = rotulo(v.titulo, "secao")
        titulo.setStyleSheet("color: %s;" % cor)
        titulo.setProperty("verificacao", True)  # marca o título de cada checagem (os testes leem por aqui)
        c.corpo.addWidget(titulo)
        if v.detalhe:
            detalhe = rotulo(v.detalhe, "fraco", quebra=True)
            detalhe.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            c.corpo.addWidget(detalhe)
        if v.corrigivel:
            corrigir = botao(t(_ROTULO_CORRECAO.get(v.codigo, marcar("Corrigir"))))
            corrigir.clicked.connect(lambda _=False, codigo=v.codigo: self._corrigir(codigo))
            c.corpo.addLayout(linha(corrigir))
        return c

    def _cartao_tudo_certo(self, verificacoes: list[Verificacao], nenhum_problema: bool) -> Cartao:
        c = Cartao(margem=12)
        c.setStyleSheet("QFrame#cartao { border-left: 3px solid %s; }" % tema.OK)
        c.corpo.setSpacing(4)
        n = len(verificacoes)
        if nenhum_problema:
            texto = tn("Nenhum problema: {n} verificação passou", "Nenhum problema: {n} verificações passaram", n, n=n)
        else:
            texto = tn("{n} verificação passou", "{n} verificações passaram", n, n=n)
        titulo = rotulo(texto, "secao")
        titulo.setStyleSheet("color: %s;" % tema.OK)
        c.corpo.addWidget(titulo)
        for v in verificacoes:
            item = rotulo(v.titulo, "fraco", quebra=True)
            item.setProperty("verificacao", True)
            if v.detalhe:  # o detalhe (caminho, versão) continua à mão, sem ocupar uma linha
                item.setToolTip(dica_segura(v.detalhe))
            c.corpo.addWidget(item)
        return c

    def _corrigir(self, codigo: str) -> None:
        jogo = self.jogo
        if not jogo:
            return
        if codigo == "descartar_diario" and not dialogos.confirmar(
            self,
            t(
                "Descartar a instalação pendente? O jogo não é mexido; o diário e os backups vão para a "
                "pasta 'alterados' dos dados do Mod Manager."
            ),
            sim=t("Descartar"),
        ):
            return
        self.rodar(
            t("Corrigindo..."),
            lambda: self.mm.corrigir(jogo, codigo),
            ao_concluir=lambda msg: (self.mensagem.emit(msg), self.jogo_alterado.emit()),
        )

    def _conferir_arquivos(self) -> None:
        jogo = self.jogo
        if not jogo:
            return
        self.executor.rodar(
            t("Conferindo arquivos dos mods..."),
            lambda progresso: self.mm.conferir_arquivos(jogo, progresso),
            self.se_ainda_for(jogo, self._mostrar_conferencia),
            lambda m: dialogos.erro(self, m),
            lambda feito, total: self.mensagem.emit(
                t("Conferindo arquivo {feito} de {total}...", feito=feito, total=total)
            ),
        )

    def _mostrar_conferencia(self, rel: RelatorioConferencia) -> None:
        jogo = self.jogo
        afetados = rel.para_reinstalar
        if not jogo or not afetados:
            dialogos.info(self, rel.resumo(), t("Conferir arquivos dos mods"))
            return
        pergunta = (
            rel.resumo()
            + "\n\n"
            + tn(
                "Reinstalar {n} mod afetado? Você vê a prévia antes de qualquer arquivo mudar.",
                "Reinstalar {n} mods afetados? Você vê a prévia antes de qualquer arquivo mudar.",
                len(afetados),
                n=len(afetados),
            )
        )
        if dialogos.confirmar(self, pergunta, t("Conferir arquivos dos mods"), sim=t("Ver prévia")):
            self.revisar_e_aplicar(lambda: self.mm.prever_reinstalacao(jogo, afetados), ao_terminar=self.atualizar)

    def _restaurar(self) -> None:
        jogo = self.jogo
        if jogo:
            self.revisar_e_aplicar(lambda: self.mm.restaurar_original(jogo), ao_terminar=self.atualizar)
