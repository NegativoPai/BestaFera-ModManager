"""Aba Mods: biblioteca de pacotes. Marcar e desmarcar só agenda; "Revisar e aplicar" mostra a
prévia transparente e só então mexe no jogo."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QBrush, QColor, QDragEnterEvent, QDropEvent, QImage, QImageReader, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...aplicacao import AnaliseAddon, ModManager, SituacaoAddon
from ...dominio.modelos import JogoInstalado
from ...i18n import marcar, t
from .. import dialogos, tema
from ..executor import Executor
from ..widgets import EstadoVazio, Selo, abrir_pasta, botao, dica_segura, rotulo, tamanho_legivel
from .base import Pagina

_PAPEL_CHAVE = Qt.ItemDataRole.UserRole
_PAPEL_PACOTE = Qt.ItemDataRole.UserRole + 1
_COL_NOME, _COL_VERSAO, _COL_AUTOR, _COL_ESTADO = range(4)
_MAX_CAPA = 4096  # lado máximo em pixels: imagem gigante de propósito não trava a tela


def _ler_capa(caminho: Path) -> QImage | None:
    """Capa vem de pacote de terceiros: só PNG/JPG, formato pela extensão (nunca adivinhado
    pelo conteúdo, que abriria outros decodificadores) e tamanho limitado."""
    formato = {".png": b"png", ".jpg": b"jpg", ".jpeg": b"jpg"}.get(caminho.suffix.lower())
    if not formato:
        return None
    leitor = QImageReader(str(caminho), formato)
    leitor.setDecideFormatFromContent(False)
    tamanho = leitor.size()
    if not tamanho.isValid() or max(tamanho.width(), tamanho.height()) > _MAX_CAPA:
        return None
    imagem = leitor.read()
    return None if imagem.isNull() else imagem


FILTRO_TODOS, FILTRO_INSTALADOS, FILTRO_NAO_INSTALADOS, FILTRO_ATUALIZACAO, FILTRO_PENDENTES = range(5)


class PaginaMods(Pagina):
    titulo = marcar("Mods")

    def __init__(self, mm: ModManager, executor: Executor, parent: QWidget | None = None):
        super().__init__(mm, executor, parent)
        self.setAcceptDrops(True)
        self._situacoes: dict[str, SituacaoAddon] = {}
        self._desejado: dict[str, bool] = {}  # chave -> instalado? (só o que difere do jogo)
        self._atualizar_chaves: set[str] = set()
        self._analises: dict[str, AnaliseAddon] = {}
        self._montar()

    # ---- montagem ------------------------------------------------------------------
    def _montar(self) -> None:
        importar = botao(t("Importar mod"), "primario")
        menu = QMenu(importar)
        menu.addAction(t("Arquivo .zip..."), self._importar_zip)
        menu.addAction(t("Pasta..."), self._importar_pasta)
        importar.setMenu(menu)
        self.busca = QLineEdit()
        self.busca.setPlaceholderText(t("Buscar por nome ou autor"))
        self.busca.setClearButtonEnabled(True)
        self.busca.setMinimumWidth(240)
        self.busca.setMaximumWidth(320)
        self.busca.textChanged.connect(self._filtrar)
        self.filtro = QComboBox()
        self.filtro.addItems(
            [t("Todos"), t("Instalados"), t("Não instalados"), t("Com atualização"), t("Mudanças pendentes")]
        )
        self.filtro.currentIndexChanged.connect(self._filtrar)
        topo = QHBoxLayout()
        topo.addWidget(importar)
        topo.addSpacing(8)
        topo.addWidget(self.busca)
        topo.addWidget(self.filtro)
        topo.addStretch(1)
        topo.addWidget(rotulo(t("Dica: arraste um .zip para esta janela"), "apagado"))

        self.arvore = QTreeWidget()
        self.arvore.setHeaderLabels([t("Mod"), t("Versão"), t("Autor"), t("Estado")])
        self.arvore.setAlternatingRowColors(True)
        cab = self.arvore.header()
        cab.setStretchLastSection(False)
        cab.setSectionResizeMode(_COL_NOME, QHeaderView.ResizeMode.Stretch)
        for col in (_COL_VERSAO, _COL_AUTOR, _COL_ESTADO):
            cab.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.arvore.itemChanged.connect(self._ao_marcar)
        self.arvore.currentItemChanged.connect(lambda atual, _ant: self._mostrar_detalhes(atual))
        self.arvore.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.arvore.customContextMenuRequested.connect(self._menu_contexto)

        divisor = QSplitter()
        divisor.addWidget(self.arvore)
        divisor.addWidget(self._painel_detalhes())
        divisor.setSizes([640, 320])
        divisor.setChildrenCollapsible(False)

        vazio = EstadoVazio(
            t("Nenhum mod importado para este jogo"),
            t(
                "Importe um .zip (formato do Fluffy Mod Manager ou pastas reframework/ e natives/) "
                "ou arraste o arquivo para esta janela. Importar não mexe no jogo: só guarda o "
                "pacote na biblioteca do Mod Manager."
            ),
            [self._botao_importar_vazio()],
        )
        self.pilha = QStackedWidget()
        self.pilha.addWidget(vazio)
        self.pilha.addWidget(divisor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addLayout(topo)
        layout.addWidget(self.pilha, 1)
        layout.addWidget(self._barra_pendente())

    def _botao_importar_vazio(self) -> QPushButton:
        b = botao(t("Importar .zip..."), "primario")
        b.clicked.connect(self._importar_zip)
        return b

    def _painel_detalhes(self) -> QWidget:
        lado = QWidget()
        lv = QVBoxLayout(lado)
        lv.setContentsMargins(12, 0, 0, 0)
        lv.setSpacing(8)
        self.capa = QLabel()
        self.capa.setFixedHeight(170)
        self.capa.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.nome = rotulo("", "secao", quebra=True)
        self.autor = rotulo("", "fraco", quebra=True)
        self.selos = QHBoxLayout()
        self.selos.setSpacing(6)
        self.selo_estado, self.selo_dll, self.selo_lua = Selo(), Selo(), Selo()
        for s in (self.selo_estado, self.selo_dll, self.selo_lua):
            self.selos.addWidget(s)
        self.selos.addStretch(1)
        self.descricao = rotulo("", quebra=True)
        self.descricao.setTextFormat(Qt.TextFormat.PlainText)  # texto do modinfo.ini de terceiros: nunca vira HTML
        self.descricao.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.rodape = rotulo("", "apagado", quebra=True)
        lv.addWidget(self.capa)
        lv.addWidget(self.nome)
        lv.addWidget(self.autor)
        lv.addLayout(self.selos)
        lv.addWidget(self.descricao, 1)
        lv.addWidget(self.rodape)
        return lado

    def _barra_pendente(self) -> QFrame:
        self.pendente = QFrame()
        self.pendente.setObjectName("barraPendente")
        h = QHBoxLayout(self.pendente)
        h.setContentsMargins(14, 8, 8, 8)
        self.texto_pendente = rotulo("")
        descartar = botao(t("Descartar"))
        descartar.clicked.connect(self._descartar)
        aplicar = botao(t("Revisar e aplicar..."), "primario")
        aplicar.clicked.connect(self._revisar)
        h.addWidget(self.texto_pendente, 1)
        h.addWidget(descartar)
        h.addWidget(aplicar)
        self.pendente.hide()
        return self.pendente

    # ---- dados ----------------------------------------------------------------------
    def definir_jogo(self, jogo: JogoInstalado | None) -> None:
        if jogo != self.jogo:
            self._descartar(recarregar=False)
            self._analises.clear()
        super().definir_jogo(jogo)

    def atualizar(self) -> None:
        """Lê a biblioteca fora da thread da interface e preenche a árvore no fim."""
        jogo = self.jogo
        if not jogo:
            self._preencher([])
            return
        self.rodar(
            t("Carregando mods..."),
            lambda: self.mm.situacao(jogo),
            ao_concluir=lambda linhas: self._preencher(linhas if self.jogo == jogo else []),
            recarregar=False,
        )

    def _preencher(self, linhas: list[SituacaoAddon]) -> None:
        atual = self.arvore.currentItem()
        selecionada = atual.data(0, _PAPEL_CHAVE) if atual else None
        self._situacoes = {s.chave: s for s in linhas}
        self._desejado = {
            c: d for c, d in self._desejado.items() if c in self._situacoes and d != self._situacoes[c].instalado
        }
        self._atualizar_chaves &= set(self._situacoes)
        self.arvore.blockSignals(True)
        self.arvore.clear()
        pais: dict[str, QTreeWidgetItem] = {}
        for s in linhas:
            pai = pais.get(s.pacote.id)
            if pai is None:
                pai = QTreeWidgetItem([s.pacote.nome])
                pai.setData(0, _PAPEL_PACOTE, s.pacote.id)
                pai.setFlags(pai.flags() | Qt.ItemFlag.ItemIsAutoTristate | Qt.ItemFlag.ItemIsUserCheckable)
                fonte = pai.font(0)
                fonte.setBold(True)
                pai.setFont(0, fonte)
                self.arvore.addTopLevelItem(pai)
                pais[s.pacote.id] = pai
            item = QTreeWidgetItem([s.addon.nome, s.addon.versao, s.addon.autor, ""])
            item.setData(0, _PAPEL_CHAVE, s.chave)
            item.setData(0, _PAPEL_PACOTE, s.pacote.id)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            if s.addon.e_opcional:
                item.setToolTip(0, dica_segura(t("Addon de {base}", base=s.addon.addon_de)))
            pai.addChild(item)
            item.setCheckState(0, Qt.CheckState.Checked if self._quer(s.chave) else Qt.CheckState.Unchecked)
            self._pintar_estado(item)
            if s.chave == selecionada:
                self.arvore.setCurrentItem(item)  # mantém a seleção depois de recarregar
        self.arvore.expandAll()
        self.arvore.blockSignals(False)
        self.pilha.setCurrentIndex(1 if linhas else 0)
        self._filtrar()
        self._atualizar_barra()
        self._mostrar_detalhes(self.arvore.currentItem())

    def _quer(self, chave: str) -> bool:
        return self._desejado.get(chave, self._situacoes[chave].instalado)

    def _pintar_estado(self, item: QTreeWidgetItem) -> None:
        chave = item.data(0, _PAPEL_CHAVE)
        s = self._situacoes[chave]
        quer = self._quer(chave)
        if chave in self._atualizar_chaves:
            texto, cor = t("será atualizado"), tema.DESTAQUE
        elif quer and not s.instalado:
            texto, cor = t("será instalado"), tema.DESTAQUE
        elif not quer and s.instalado:
            texto, cor = t("será removido"), tema.DESTAQUE
        elif s.orfao:
            texto, cor = t("instalado, pacote removido"), tema.AVISO
        elif s.tem_atualizacao:
            texto, cor = t("atualização disponível"), tema.AVISO
        elif s.instalado:
            texto, cor = t("instalado"), tema.OK
        else:
            texto, cor = "", tema.TEXTO_FRACO
        item.setText(_COL_ESTADO, texto)
        item.setForeground(_COL_ESTADO, QBrush(QColor(cor)))
        fonte = item.font(_COL_ESTADO)
        fonte.setItalic(cor == tema.DESTAQUE)
        item.setFont(_COL_ESTADO, fonte)

    # ---- marcar, filtrar, pendências ------------------------------------------------------
    def _ao_marcar(self, item: QTreeWidgetItem, coluna: int) -> None:
        chave = item.data(0, _PAPEL_CHAVE)
        if coluna != 0 or not chave or chave not in self._situacoes:
            return
        quer = item.checkState(0) == Qt.CheckState.Checked
        if quer == self._situacoes[chave].instalado:
            self._desejado.pop(chave, None)
        else:
            self._desejado[chave] = quer
            self._atualizar_chaves.discard(chave)
        self.arvore.blockSignals(True)
        self._pintar_estado(item)
        self.arvore.blockSignals(False)
        self._atualizar_barra()

    def _filtrar(self) -> None:
        texto, filtro = self.busca.text().strip().lower(), self.filtro.currentIndex()
        for i in range(self.arvore.topLevelItemCount()):
            pai = self.arvore.topLevelItem(i)
            visiveis = 0
            for j in range(pai.childCount()):
                filho = pai.child(j)
                s = self._situacoes[filho.data(0, _PAPEL_CHAVE)]
                bate_texto = (
                    not texto
                    or texto in s.addon.nome.lower()
                    or texto in s.addon.autor.lower()
                    or texto in s.pacote.nome.lower()
                )
                oculto = not (bate_texto and self._passa_filtro(s, filtro))
                filho.setHidden(oculto)
                visiveis += not oculto
            pai.setHidden(visiveis == 0)

    def _passa_filtro(self, s: SituacaoAddon, filtro: int) -> bool:
        pendente = s.chave in self._desejado or s.chave in self._atualizar_chaves
        return {
            FILTRO_TODOS: True,
            FILTRO_INSTALADOS: s.instalado,
            FILTRO_NAO_INSTALADOS: not s.instalado,
            FILTRO_ATUALIZACAO: s.tem_atualizacao,
            FILTRO_PENDENTES: pendente,
        }[filtro]

    def _listas_pendentes(self) -> tuple[list[str], list[str]]:
        instalar = sorted({c for c, d in self._desejado.items() if d} | self._atualizar_chaves)
        remover = sorted(c for c, d in self._desejado.items() if not d)
        return instalar, remover

    def _atualizar_barra(self) -> None:
        instalar, remover = self._listas_pendentes()
        self.pendente.setVisible(bool(instalar or remover))
        self.texto_pendente.setText(
            t(
                "Mudanças pendentes: {i} para instalar ou atualizar, {r} para remover. Nada mudou no jogo ainda.",
                i=len(instalar),
                r=len(remover),
            )
        )

    def _descartar(self, recarregar: bool = True) -> None:
        self._desejado.clear()
        self._atualizar_chaves.clear()
        if recarregar and self._situacoes:
            self._preencher(list(self._situacoes.values()))

    def _revisar(self) -> None:
        jogo = self.jogo
        instalar, remover = self._listas_pendentes()
        if jogo and (instalar or remover):
            self.revisar_e_aplicar(
                lambda: self.mm.prever(jogo, instalar, remover), ao_terminar=lambda: self._descartar(recarregar=False)
            )

    # ---- detalhes --------------------------------------------------------------------------
    def _mostrar_detalhes(self, item: QTreeWidgetItem | None) -> None:
        s = self._situacoes.get(item.data(0, _PAPEL_CHAVE)) if item else None
        for w in (self.selo_estado, self.selo_dll, self.selo_lua):
            w.definir("")
        if not s:
            self.capa.clear()
            self.nome.setText(t("Selecione um mod") if self._situacoes else "")
            for w in (self.autor, self.descricao, self.rodape):
                w.setText("")
            return
        a = s.addon
        imagem = _ler_capa(a.capa) if a.capa else None
        if imagem is not None:
            self.capa.setPixmap(
                QPixmap.fromImage(imagem).scaled(
                    320, 170, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
            )
        else:
            self.capa.clear()
        self.nome.setText("%s  %s" % (a.nome, a.versao))
        partes = [t("por {autor}", autor=a.autor)] if a.autor else []
        if a.addon_de:
            partes.append(t("addon de {base}", base=a.addon_de))
        self.autor.setText(" · ".join(partes))
        if s.instalado:
            self.selo_estado.definir(t("instalado"), "ok" if not s.tem_atualizacao else "aviso")
        self.descricao.setText(a.descricao)
        self.rodape.setText(t("{n} arquivo(s)", n=len(a.arquivos)))
        if not s.orfao:
            self._carregar_analise(s)

    def _carregar_analise(self, s: SituacaoAddon) -> None:
        jogo = self.jogo
        if s.chave in self._analises:
            self._mostrar_analise(s.chave)
        elif jogo:
            self.executor.rodar(
                t("Conferindo arquivos..."),
                lambda: self.mm.analisar(jogo, s.chave),
                lambda a: (self._analises.__setitem__(s.chave, a), self._mostrar_analise(s.chave)),
                lambda _msg: None,
            )

    def _mostrar_analise(self, chave: str) -> None:
        atual = self.arvore.currentItem()
        if not atual or atual.data(0, _PAPEL_CHAVE) != chave:
            return
        a = self._analises[chave]
        if a.nativos:
            self.selo_dll.definir(t("{n} DLL", n=len(a.nativos)), "erro")
            self.selo_dll.setToolTip(t("Código nativo: roda dentro do jogo com as mesmas permissões dele."))
        if a.scripts:
            self.selo_lua.definir(t("{n} script(s) Lua", n=len(a.scripts)), "aviso" if a.com_sinais else "neutro")
        self.rodape.setText(t("{n} arquivo(s), {tamanho}", n=len(a.arquivos), tamanho=tamanho_legivel(a.tamanho_total)))

    # ---- menu de contexto e ações --------------------------------------------------------------
    def _menu_contexto(self, pos: QPoint) -> None:
        item = self.arvore.itemAt(pos)
        if not item or not self.jogo:
            return
        chave, pacote_id = item.data(0, _PAPEL_CHAVE), item.data(0, _PAPEL_PACOTE)
        s = self._situacoes.get(chave) if chave else None
        menu = QMenu(self)
        if s:
            if s.tem_atualizacao:
                menu.addAction(
                    t("Atualizar para {versao}", versao=s.addon.versao), lambda: self._agendar_atualizacao(chave)
                )
            menu.addAction(
                t("Remover do jogo") if self._quer(chave) else t("Instalar no jogo"),
                lambda: item.setCheckState(0, Qt.CheckState.Unchecked if self._quer(chave) else Qt.CheckState.Checked),
            )
            menu.addSeparator()
        if pacote_id and not (s and s.orfao):
            menu.addAction(
                t("Abrir pasta do pacote"), lambda: abrir_pasta(self.mm.pasta_do_pacote(self.jogo, pacote_id))
            )
            menu.addAction(t("Tirar o pacote da biblioteca..."), lambda: self._remover_pacote(pacote_id))
        if s and s.instalado:
            avancado = menu.addMenu(t("Avançado"))
            avancado.addAction(t("Esquecer registro (não mexe no jogo)..."), lambda: self._esquecer(s))
        menu.exec(self.arvore.viewport().mapToGlobal(pos))

    def _agendar_atualizacao(self, chave: str) -> None:
        self._desejado.pop(chave, None)
        self._atualizar_chaves.add(chave)
        self._preencher(list(self._situacoes.values()))

    def _importar_zip(self) -> None:
        caminho, _ = QFileDialog.getOpenFileName(self, t("Escolha o mod"), "", t("Pacotes de mod (*.zip)"))
        if caminho:
            self.importar(Path(caminho))

    def _importar_pasta(self) -> None:
        caminho = QFileDialog.getExistingDirectory(self, t("Escolha a pasta do mod"))
        if caminho:
            self.importar(Path(caminho))

    def importar(self, origem: Path) -> None:
        jogo = self.jogo
        if jogo:
            self.rodar(
                t("Importando {nome}...", nome=origem.name),
                lambda: self.mm.importar(jogo, origem),
                ao_concluir=lambda p: self.mensagem.emit(
                    t("{nome} importado. Marque os addons e clique em Revisar e aplicar.", nome=p.nome)
                ),
            )

    def _remover_pacote(self, pacote_id: str) -> None:
        jogo = self.jogo
        if jogo and dialogos.confirmar(
            self,
            t(
                "Tirar o pacote '{pacote}' da biblioteca? O jogo não é alterado; "
                "para usar de novo, importe o arquivo outra vez.",
                pacote=pacote_id,
            ),
        ):
            self.rodar(t("Removendo pacote..."), lambda: self.mm.remover_pacote(jogo, pacote_id))

    def _esquecer(self, s: SituacaoAddon) -> None:
        jogo = self.jogo
        if jogo and dialogos.confirmar(
            self,
            t(
                "Use só se desinstalar não funciona.\n\nO Mod Manager vai parar de controlar '{nome}'. Os "
                "arquivos ficam no jogo como estão e os backups vão para a pasta 'alterados'.",
                nome=s.addon.nome,
            ),
            sim=t("Esquecer registro"),
        ):
            self.rodar(
                t("Esquecendo registro..."),
                lambda: self.mm.esquecer_registro(jogo, s.chave),
                ao_concluir=lambda msg: (dialogos.info(self, msg), self.jogo_alterado.emit()),
            )

    # ---- arrastar e soltar ------------------------------------------------------------------
    def dragEnterEvent(self, evento: QDragEnterEvent) -> None:
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()

    def dropEvent(self, evento: QDropEvent) -> None:
        for url in evento.mimeData().urls():
            caminho = Path(url.toLocalFile())
            if caminho.suffix.lower() == ".zip" or caminho.is_dir():
                self.importar(caminho)
                break
