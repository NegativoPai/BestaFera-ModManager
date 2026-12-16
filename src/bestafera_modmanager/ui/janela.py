"""Janela principal: jogos na lateral, cabeçalho do jogo, abas e barra de status com a versão
e, durante tarefas longas (importar vários mods, conferir arquivos, baixar), a barra de progresso."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, QFileInfo, QModelIndex, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QCloseEvent, QColor, QDragEnterEvent, QDropEvent, QFont, QFontMetrics, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFileIconProvider,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QProgressBar,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .. import NOME_APP, __version__
from ..aplicacao import ModManager, NovaVersao
from ..dominio import catalogo
from ..dominio.erros import ModManagerErro
from ..dominio.modelos import JogoInstalado
from ..i18n import marcar, t, tn
from ..nucleo import reframework
from . import dialogos, tema
from .atualizacao import DialogoAtualizacao
from .executor import Executor
from .paginas.atividade import PaginaAtividade
from .paginas.base import Pagina
from .paginas.configuracoes import PaginaConfiguracoes
from .paginas.diagnostico import PaginaDiagnostico
from .paginas.frameworks import PaginaFrameworks
from .paginas.mods import PaginaMods
from .paginas.perfis import PaginaPerfis
from .paginas.reframework import PaginaREFramework
from .recursos import caminho as caminho_recurso
from .widgets import Selo, abrir_pasta, botao, dica_segura, nome_loja, rotulo

# Dados de cada linha da lista de jogos: índice em JanelaPrincipal._jogos (None num cabeçalho de
# série) e o nome da loja, desenhado menor embaixo do nome do jogo.
_PAPEL_INDICE = Qt.ItemDataRole.UserRole
_PAPEL_LOJA = Qt.ItemDataRole.UserRole + 1
_OUTROS_JOGOS = marcar("Outros jogos")
# A partir de quantos jogos a lista ganha cabeçalhos de série. Com poucos, os cabeçalhos só
# ocupariam espaço; com muitos (o catálogo tem 19), eles ajudam a achar o jogo.
AGRUPAR_A_PARTIR_DE = 5


class _DelegadoJogos(QStyledItemDelegate):
    """Nome do jogo em cima e a loja embaixo, menor e mais apagada; cabeçalho de série em versalete."""

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        cabecalho = index.data(_PAPEL_INDICE) is None
        return QSize(0, 30 if cabecalho else 54)  # largura 0: a lista nunca ganha barra de rolagem lateral

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        painter.save()
        r = option.rect
        if index.data(_PAPEL_INDICE) is None:  # cabeçalho de série
            fonte = QFont(option.font)
            fonte.setPointSizeF(max(fonte.pointSizeF() * 0.82, 7.0))
            fonte.setBold(True)
            fonte.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.0)
            painter.setFont(fonte)
            painter.setPen(QColor(tema.TEXTO_APAGADO))
            texto = r.adjusted(10, 8, -6, 0)
            painter.drawText(texto, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, index.data().upper())
            painter.restore()
            return
        # fundo de seleção e hover pelo próprio estilo (respeita o QSS), sem o texto padrão
        opcao = QStyleOptionViewItem(option)
        self.initStyleOption(opcao, index)
        opcao.text = ""
        opcao.icon = type(opcao.icon)()
        estilo = option.widget.style() if option.widget else None
        if estilo:
            estilo.drawControl(QStyle.ControlElement.CE_ItemViewItem, opcao, painter, option.widget)
        x = r.left() + 10
        icone = index.data(Qt.ItemDataRole.DecorationRole)
        if icone is not None and not icone.isNull():
            icone.paint(painter, QRect(x, r.top() + (r.height() - 32) // 2, 32, 32))
            x += 42
        largura = r.right() - x - 6
        fonte = QFont(option.font)
        painter.setFont(fonte)
        painter.setPen(QColor(tema.TEXTO))
        metricas = painter.fontMetrics()
        nome = metricas.elidedText(index.data(), Qt.TextElideMode.ElideRight, largura)
        painter.drawText(
            QRect(x, r.top() + 8, largura, r.height() // 2 - 6),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            nome,
        )
        pequena = QFont(option.font)
        pequena.setPointSizeF(max(pequena.pointSizeF() * 0.88, 7.0))
        painter.setFont(pequena)
        painter.setPen(QColor(tema.TEXTO_APAGADO))
        loja = painter.fontMetrics().elidedText(index.data(_PAPEL_LOJA) or "", Qt.TextElideMode.ElideRight, largura)
        painter.drawText(
            QRect(x, r.top() + r.height() // 2, largura, r.height() // 2 - 8),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            loja,
        )
        painter.restore()


class JanelaPrincipal(QMainWindow):
    def __init__(self, mm: ModManager):
        super().__init__()
        self.mm = mm
        self.executor = Executor(self)
        self.executor.ocupado.connect(self._ocupado)
        self.executor.progresso.connect(self._progredir)
        self.executor.cancelavel.connect(self._mostrar_cancelar)
        self._descricao_ocupado = ""
        self._jogos: list[JogoInstalado] = []
        self._nova_versao: NovaVersao | None = None
        self.setWindowTitle(NOME_APP)
        self.setMinimumSize(980, 620)
        self.resize(1240, 780)
        self.setAcceptDrops(True)
        self._montar()
        self._restaurar_janela()
        self.executor.rodar(
            t("Conferindo instalações interrompidas..."),
            self.mm.recuperar_pendencias,
            self._avisar_recuperacao,
            lambda m: dialogos.erro(self, m),
        )
        self._carregar_jogos(detectar=not self.mm.jogos())
        try:
            self.mm.limpar_atualizacao_baixada()  # instalador da última atualização, se ainda estiver lá
        except OSError:
            pass
        if self.mm.config().verificar_atualizacoes:
            self._checar_atualizacao(automatico=True)

    # ---- montagem -----------------------------------------------------------------------
    def _montar(self) -> None:
        self.mods = PaginaMods(self.mm, self.executor)
        self.config = PaginaConfiguracoes(self.mm, self.executor)
        self.paginas: list[Pagina] = [
            self.mods,
            PaginaPerfis(self.mm, self.executor),
            PaginaREFramework(self.mm, self.executor),
            PaginaFrameworks(self.mm, self.executor),
            PaginaDiagnostico(self.mm, self.executor),
            PaginaAtividade(self.mm, self.executor),
            self.config,
        ]
        self.abas = QTabWidget()
        self.abas.setDocumentMode(True)
        self.abas.tabBar().setDrawBase(False)
        for p in self.paginas:
            self.abas.addTab(p, p.titulo_traduzido())
            p.mensagem.connect(lambda m: self.statusBar().showMessage(m, 8000))
            p.jogo_alterado.connect(self._jogo_alterado)
        self.abas.currentChanged.connect(lambda i: self.paginas[i].atualizar())
        self.config.verificar_atualizacao.connect(lambda: self._checar_atualizacao(automatico=False))
        self.config.desinstalar_app.connect(self._desinstalar_app)

        corpo = QWidget()
        cv = QVBoxLayout(corpo)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(0)
        cv.addWidget(self._cabecalho())
        cv.addWidget(self.abas, 1)

        raiz = QWidget()
        rh = QHBoxLayout(raiz)
        rh.setContentsMargins(0, 0, 0, 0)
        rh.setSpacing(0)
        rh.addWidget(self._barra_lateral())
        rh.addWidget(corpo, 1)
        self.setCentralWidget(raiz)

        self.statusBar().addWidget(self._barra_progresso())  # widget comum: fica à esquerda
        self.versao = botao("v" + __version__, "link")
        self.versao.clicked.connect(self._clicar_versao)
        self.statusBar().addPermanentWidget(self.versao)
        self._pintar_versao(None)

    def _barra_progresso(self) -> QWidget:
        """Rodapé, à esquerda: nome do item atual + barra, como a cópia de arquivos do Windows.
        Fica escondida fora de tarefas com progresso."""
        caixa = QWidget()
        caixa.setObjectName("progressoRodape")
        h = QHBoxLayout(caixa)
        h.setContentsMargins(8, 0, 8, 0)
        h.setSpacing(8)
        self.progresso_texto = QLabel()
        self.progresso_texto.setTextFormat(Qt.TextFormat.PlainText)  # nome de arquivo de terceiros: nunca HTML
        self.progresso_texto.setFixedWidth(320)
        self.progresso_barra = QProgressBar()
        self.progresso_barra.setTextVisible(False)
        self.progresso_barra.setFixedWidth(180)
        self.progresso_barra.setAccessibleName(t("Progresso"))
        self.cancelar = botao(t("Cancelar"), "link", dica=t("Para a importação sem deixar nada pela metade"))
        self.cancelar.clicked.connect(self._cancelar)
        self.cancelar.hide()
        h.addWidget(self.progresso_texto)
        h.addWidget(self.progresso_barra)
        h.addWidget(self.cancelar)
        caixa.hide()
        self._progresso = caixa
        return caixa

    def _mostrar_cancelar(self, pode: bool) -> None:
        self.cancelar.setVisible(pode)
        self.cancelar.setEnabled(pode)
        self.cancelar.setText(t("Cancelar"))
        if pode and not self._progresso.isVisible():
            self.statusBar().clearMessage()
            self._progresso.show()

    def _cancelar(self) -> None:
        self.executor.cancelar()
        self.cancelar.show()
        self.cancelar.setEnabled(False)
        self.cancelar.setText(t("Cancelando..."))  # o pacote atual ainda está sendo limpo

    def _progredir(self, feito: int, total: int, texto: str) -> None:
        if total <= 0:
            self.progresso_barra.setRange(0, 0)  # total desconhecido: barra "andando"
        else:
            self.progresso_barra.setRange(0, 1000)  # em milésimos: total em bytes não estoura o int do Qt
            self.progresso_barra.setValue(min(feito, total) * 1000 // total)
        texto = texto or self._descricao_ocupado
        # Reticências no meio: o começo e a extensão do nome são o que distingue um mod do outro.
        self.progresso_texto.setText(
            QFontMetrics(self.progresso_texto.font()).elidedText(
                texto, Qt.TextElideMode.ElideMiddle, self.progresso_texto.width()
            )
        )
        self.progresso_texto.setToolTip(dica_segura(texto))
        self.progresso_barra.setAccessibleDescription(texto)
        if not self._progresso.isVisible():
            self.statusBar().clearMessage()  # mensagem temporária esconde os widgets comuns do rodapé
            self._progresso.show()

    def _barra_lateral(self) -> QFrame:
        barra = QFrame()
        self.barra_lateral = barra
        barra.setObjectName("barraLateral")
        barra.setFixedWidth(260)
        self.lista_jogos = QListWidget()
        self.lista_jogos.setObjectName("listaJogos")
        self.lista_jogos.setIconSize(QSize(32, 32))
        self.lista_jogos.setItemDelegate(_DelegadoJogos(self.lista_jogos))
        self.lista_jogos.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)  # nome longo: reticências
        self.lista_jogos.currentItemChanged.connect(lambda atual, _anterior: self._selecionar_jogo(self._indice(atual)))
        self.lista_jogos.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.lista_jogos.customContextMenuRequested.connect(self._menu_jogo)
        detectar = botao(
            t("Procurar jogos"), dica=t("Procura jogos suportados na Steam, no Game Pass, na Epic e no GOG.")
        )
        detectar.clicked.connect(lambda: self._carregar_jogos(detectar=True))
        adicionar = botao(t("Adicionar pasta..."), dica=t("Para jogos em outra pasta ou de outra loja."))
        adicionar.clicked.connect(self._adicionar_pasta)
        v = QVBoxLayout(barra)
        v.setContentsMargins(14, 18, 14, 14)
        v.setSpacing(8)
        marca = QHBoxLayout()
        marca.setSpacing(10)
        icone = rotulo("")
        arquivo_icone = caminho_recurso("marca.png")  # só o símbolo: a barra lateral já é escura
        if arquivo_icone.exists():
            icone.setPixmap(
                QPixmap(str(arquivo_icone)).scaled(
                    40, 40, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
            )
        nomes = QVBoxLayout()
        nomes.setSpacing(0)
        nomes.addWidget(rotulo("BESTA FERA", "marca"))
        nomes.addWidget(rotulo("MOD MANAGER", "marcaSub"))
        marca.addWidget(icone)
        marca.addLayout(nomes, 1)
        v.addLayout(marca)
        v.addSpacing(14)
        v.addWidget(rotulo(t("JOGOS"), "rotuloLateral"))
        v.addWidget(self.lista_jogos, 1)
        v.addWidget(detectar)
        v.addWidget(adicionar)
        return barra

    def _cabecalho(self) -> QFrame:
        cab = QFrame()
        cab.setObjectName("cabecalho")
        self.titulo = rotulo(t("Nenhum jogo selecionado"), "titulo")
        self.subtitulo = rotulo("", "fraco")
        self.selo_rf = Selo()
        self.selo_rf.setCursor(Qt.CursorShape.PointingHandCursor)
        self.selo_rf.mousePressEvent = lambda _e: self.abas.setCurrentWidget(self.paginas[2])
        textos = QVBoxLayout()
        textos.setSpacing(2)
        topo = QHBoxLayout()
        topo.setSpacing(10)
        topo.addWidget(self.titulo)
        topo.addWidget(self.selo_rf)
        topo.addStretch(1)
        textos.addLayout(topo)
        textos.addWidget(self.subtitulo)
        self.abrir_pasta = botao(t("Abrir pasta do jogo"))
        self.abrir_pasta.clicked.connect(lambda: self._jogo_atual() and abrir_pasta(self._jogo_atual().pasta))
        self.jogar = botao(t("Jogar"), "primario")
        self.jogar.setMinimumWidth(130)
        self.jogar.clicked.connect(self._jogar)
        h = QHBoxLayout(cab)
        h.setContentsMargins(22, 16, 22, 16)
        h.addLayout(textos, 1)
        h.addWidget(self.abrir_pasta)
        h.addWidget(self.jogar)
        return cab

    # ---- jogos ---------------------------------------------------------------------------
    def _carregar_jogos(self, detectar: bool) -> None:
        if detectar:
            self.executor.rodar(
                t("Procurando jogos..."),
                self.mm.detectar_jogos,
                lambda jogos: self._mostrar_jogos(jogos, avisar=True),
                lambda m: dialogos.erro(self, m),
            )
        else:
            self._mostrar_jogos(self.mm.jogos())

    def _mostrar_jogos(self, jogos: list[JogoInstalado], avisar: bool = False, selecionar: str = "") -> None:
        anterior = self._jogo_atual()
        alvo = selecionar or (anterior.chave if anterior else self.mm.config().ultimo_jogo)
        series = {catalogo.ordem_da_serie(j.id) for j in jogos}
        agrupar = len(jogos) >= AGRUPAR_A_PARTIR_DE and len(series) > 1
        if agrupar:  # por série e, dentro dela, pelo nome; a ordem salva não muda
            jogos = sorted(jogos, key=lambda j: (catalogo.ordem_da_serie(j.id), j.definicao.nome.casefold()))
        self._jogos = jogos
        self.lista_jogos.blockSignals(True)
        self.lista_jogos.clear()
        icones = QFileIconProvider()
        item_alvo: QListWidgetItem | None = None
        serie_atual: int | None = None
        for i, j in enumerate(jogos):
            if agrupar and catalogo.ordem_da_serie(j.id) != serie_atual:
                serie_atual = catalogo.ordem_da_serie(j.id)
                cabecalho = QListWidgetItem(catalogo.serie(j.id) or t(_OUTROS_JOGOS))
                cabecalho.setFlags(Qt.ItemFlag.NoItemFlags)  # não seleciona nem recebe foco
                cabecalho.setData(_PAPEL_INDICE, None)
                self.lista_jogos.addItem(cabecalho)
            item = QListWidgetItem(j.definicao.nome)
            item.setData(_PAPEL_INDICE, i)
            item.setData(_PAPEL_LOJA, nome_loja(j.loja))
            item.setData(Qt.ItemDataRole.AccessibleTextRole, "%s, %s" % (j.definicao.nome, nome_loja(j.loja)))
            exe = j.executavel
            if exe.exists():
                item.setIcon(icones.icon(QFileInfo(str(exe))))
            item.setToolTip(dica_segura(str(j.pasta)))
            self.lista_jogos.addItem(item)
            if item_alvo is None or j.chave == alvo:  # o jogo de antes, ou o primeiro da lista
                item_alvo = item
        self.lista_jogos.blockSignals(False)
        if item_alvo is not None:
            self.lista_jogos.setCurrentItem(item_alvo)
            self._selecionar_jogo(self._indice(item_alvo))
        else:
            self._selecionar_jogo(-1)
        if avisar:
            self.statusBar().showMessage(
                tn("{n} jogo encontrado.", "{n} jogos encontrados.", len(jogos), n=len(jogos))
                if jogos
                else t("Nenhum jogo encontrado. Use 'Adicionar pasta...'."),
                8000,
            )

    def _adicionar_pasta(self) -> None:
        caminho = QFileDialog.getExistingDirectory(
            self, t("Pasta do jogo (no Game Pass, a pasta do jogo ou a Content)")
        )
        if caminho:
            self.executor.rodar(
                t("Adicionando jogo..."),
                lambda: self.mm.adicionar_jogo(Path(caminho)),
                lambda jogo: self._mostrar_jogos(self.mm.jogos(), selecionar=jogo.chave),
                lambda m: dialogos.erro(self, m),
            )

    @staticmethod
    def _indice(item: QListWidgetItem | None) -> int:
        """Índice do jogo em self._jogos (-1 para nenhum item ou cabeçalho de série)."""
        indice = item.data(_PAPEL_INDICE) if item is not None else None
        return indice if isinstance(indice, int) else -1

    def _jogo_atual(self) -> JogoInstalado | None:
        linha = self._indice(self.lista_jogos.currentItem())
        return self._jogos[linha] if 0 <= linha < len(self._jogos) else None

    def _selecionar_jogo(self, linha: int) -> None:
        jogo = self._jogos[linha] if 0 <= linha < len(self._jogos) else None
        self.titulo.setText(
            jogo.definicao.nome
            if jogo
            else (t("Nenhum jogo selecionado") if self._jogos else t("Nenhum jogo encontrado"))
        )
        self.subtitulo.setText(
            "%s  ·  %s" % (nome_loja(jogo.loja), jogo.pasta)
            if jogo
            else t("Clique em Procurar jogos ou em Adicionar pasta.")
        )
        for w in (self.jogar, self.abrir_pasta):
            w.setEnabled(jogo is not None)
        for i, p in enumerate(self.paginas):
            p.definir_jogo(jogo)
            self.abas.setTabVisible(i, p.aplica_a(jogo))
        self._pintar_selo_rf(jogo)
        if jogo:
            config = self.mm.config()
            config.ultimo_jogo = jogo.chave
            self.mm.salvar_config(config)
        self.paginas[self.abas.currentIndex()].atualizar()

    def _pintar_selo_rf(self, jogo: JogoInstalado | None) -> None:
        situacao = self.mm.reframework_situacao(jogo) if jogo and jogo.definicao.usa_reframework else ""
        if not situacao:
            self.selo_rf.definir("")
        elif situacao != reframework.AUSENTE:
            self.selo_rf.definir("REFramework", "ok" if situacao == reframework.CONFERIDO else "aviso")
            self.selo_rf.setToolTip(t("REFramework instalado. Clique para ver detalhes."))
        else:
            self.selo_rf.definir(t("sem REFramework"), "neutro")
            self.selo_rf.setToolTip(t("Mods de script precisam do REFramework. Clique para instalar."))

    def _jogo_alterado(self) -> None:
        self._pintar_selo_rf(self._jogo_atual())
        atual = self.paginas[self.abas.currentIndex()]
        if atual is not self.mods:
            self.mods.atualizar()
        atual.atualizar()

    def _menu_jogo(self, pos: QPoint) -> None:
        indice = self._indice(self.lista_jogos.itemAt(pos))
        if not 0 <= indice < len(self._jogos):  # fora de um jogo ou num cabeçalho de série
            return
        jogo = self._jogos[indice]
        menu = QMenu(self)
        menu.addAction(t("Abrir pasta do jogo"), lambda: abrir_pasta(jogo.pasta))
        menu.addAction(t("Tirar da lista..."), lambda: self._tirar_da_lista(jogo))
        menu.exec(self.lista_jogos.viewport().mapToGlobal(pos))

    def _tirar_da_lista(self, jogo: JogoInstalado) -> None:
        if dialogos.confirmar(
            self,
            t(
                "Tirar {jogo} da lista? O jogo não é alterado; 'Procurar jogos' acha ele de novo.",
                jogo=jogo.definicao.nome,
            ),
            sim=t("Tirar da lista"),
        ):
            try:
                self.mm.remover_jogo_da_lista(jogo)
            except ModManagerErro as e:
                dialogos.erro(self, str(e))
                return
            self._mostrar_jogos(self.mm.jogos())

    def _jogar(self) -> None:
        jogo = self._jogo_atual()
        if not jogo:
            return
        try:
            self.mm.lancar(jogo)
            self.statusBar().showMessage(t("Abrindo {jogo}...", jogo=jogo.definicao.nome), 5000)
        except (ModManagerErro, OSError) as e:  # abrir depende do Windows e do launcher: vira aviso
            dialogos.erro(self, str(e))
            return
        ao_jogar = self.mm.config().ao_jogar
        if ao_jogar == "minimizar":
            self.showMinimized()
        elif ao_jogar == "fechar" and not self.executor.trabalhando:
            self.close()

    def _avisar_recuperacao(self, feitos: list[str]) -> None:
        if feitos:
            dialogos.info(self, "\n".join(feitos), t("Recuperação"))

    # ---- versão ----------------------------------------------------------------------------
    def _checar_atualizacao(self, automatico: bool) -> None:
        def ok(nova: NovaVersao | None) -> None:
            self._pintar_versao(nova, conferido=True)
            if automatico:
                return
            if nova:
                self._mostrar_atualizacao(nova)
            else:
                dialogos.info(self, t("Você está na versão mais recente."))

        def falha(msg: str) -> None:
            if not automatico:
                dialogos.erro(self, msg)

        self.executor.rodar_sem_bloquear(self.mm.verificar_atualizacao, ok, falha)

    def _pintar_versao(self, nova: NovaVersao | None, conferido: bool = False) -> None:
        self._nova_versao = nova
        if nova:
            cor, dica = (
                tema.ERRO,
                t(
                    "Desatualizado: a versão {v} está disponível. Clique para ver as novidades e atualizar.",
                    v=nova.versao,
                ),
            )
        elif conferido:
            cor, dica = tema.OK, t("Você está na versão mais recente.")
        else:
            cor, dica = tema.TEXTO_APAGADO, t("Versão instalada. Clique para verificar se há uma nova.")
        self.versao.setStyleSheet("QPushButton#link { color: %s; font-weight: 600; padding: 0 8px; }" % cor)
        self.versao.setToolTip(dica_segura(dica))

    def _clicar_versao(self) -> None:
        if self._nova_versao:
            self._mostrar_atualizacao(self._nova_versao)
        else:
            self._checar_atualizacao(automatico=False)

    def _mostrar_atualizacao(self, nova: NovaVersao) -> None:
        dialogo = DialogoAtualizacao(self.mm, self.executor, nova, self)
        if not dialogo.exec() or dialogo.instalador is None:
            return
        try:
            self.mm.abrir_instalador(nova, dialogo.instalador)
        except ModManagerErro as e:
            dialogos.erro(self, str(e))
            return
        self.close()  # o instalador espera o app fechar e abre a versão nova no fim

    # ---- desinstalar o próprio app -------------------------------------------------------------
    def _desinstalar_app(self) -> None:
        if self.executor.trabalhando:
            dialogos.info(self, t("Espere a operação em andamento terminar para desinstalar."))
            return
        if not dialogos.confirmar(
            self,
            t(
                "O Mod Manager vai fechar e abrir o desinstalador do Windows. Lá você escolhe se devolve os "
                "jogos ao original ou mantém os mods instalados. Continuar?"
            ),
            t("Desinstalar o BestaFera Mod Manager"),
            sim=t("Desinstalar"),
        ):
            return
        try:
            self.mm.abrir_desinstalador()
        except ModManagerErro as e:
            dialogos.erro(self, str(e))
            return
        self.close()

    # ---- estado ocupado, janela e arrastar ---------------------------------------------------
    def _ocupado(self, ocupado: bool, descricao: str) -> None:
        for w in (self.abas, self.barra_lateral, self.jogar, self.abrir_pasta):
            w.setEnabled(not ocupado)
        if not ocupado:
            jogo = self._jogo_atual()
            for w in (self.jogar, self.abrir_pasta):
                w.setEnabled(jogo is not None)
        self.setCursor(Qt.CursorShape.BusyCursor if ocupado else Qt.CursorShape.ArrowCursor)
        if ocupado:
            self._descricao_ocupado = descricao
            if not self._progresso.isVisible():
                self.statusBar().showMessage(descricao)
        else:
            self._descricao_ocupado = ""
            self._progresso.hide()
            self.cancelar.hide()
            self.progresso_barra.reset()
            self.statusBar().clearMessage()

    def _restaurar_janela(self) -> None:
        geometria = self.mm.config().geometria
        if geometria:
            self.restoreGeometry(QByteArray.fromHex(geometria.encode("ascii")))

    def closeEvent(self, evento: QCloseEvent) -> None:
        if self.executor.trabalhando:  # fechar no meio de uma instalação: o diário desfaria, mas é melhor esperar
            evento.ignore()
            self.statusBar().showMessage(t("Espere a operação em andamento terminar para fechar."), 6000)
            return
        config = self.mm.config()
        config.geometria = bytes(self.saveGeometry().toHex()).decode("ascii")
        self.mm.salvar_config(config)
        super().closeEvent(evento)

    def dragEnterEvent(self, evento: QDragEnterEvent) -> None:
        if evento.mimeData().hasUrls() and self._jogo_atual():
            evento.acceptProposedAction()

    def dropEvent(self, evento: QDropEvent) -> None:
        self.abas.setCurrentWidget(self.mods)
        self.mods.dropEvent(evento)
