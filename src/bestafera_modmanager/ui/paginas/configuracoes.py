"""Aba Configurações: idioma, aviso de versão nova, privacidade e sobre. Vale para o app todo."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QScrollArea, QVBoxLayout, QWidget

from ... import __version__
from ...aplicacao import ModManager
from ...dominio.modelos import JogoInstalado
from ...i18n import IDIOMAS, idioma_atual, marcar, t
from ...nucleo.atualizacoes import PAGINA
from ..executor import Executor
from ..widgets import Cartao, abrir_link, abrir_pasta, botao, linha, quando_legivel, rotulo
from .base import Pagina


class PaginaConfiguracoes(Pagina):
    titulo = marcar("Configurações")
    idioma_trocado = Signal()
    verificar_atualizacao = Signal()

    def __init__(self, mm: ModManager, executor: Executor, parent: QWidget | None = None):
        super().__init__(mm, executor, parent)
        conteudo = QWidget()
        v = QVBoxLayout(conteudo)
        v.setContentsMargins(0, 0, 8, 0)
        v.setSpacing(12)
        v.addWidget(self._idioma())
        v.addWidget(self._atualizacoes())
        v.addWidget(self._privacidade())
        v.addWidget(self._sobre())
        v.addStretch(1)
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QScrollArea.Shape.NoFrame)
        rolagem.setWidget(conteudo)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.addWidget(rolagem)

    def definir_jogo(self, jogo: JogoInstalado | None) -> None:
        self.jogo = jogo  # configurações valem sem jogo selecionado

    # ---- cartões -------------------------------------------------------------------
    def _idioma(self) -> Cartao:
        c = Cartao()
        c.corpo.addWidget(rotulo(t("Idioma"), "secao"))
        self.combo_idioma = QComboBox()
        for codigo, nome in IDIOMAS.items():
            self.combo_idioma.addItem(nome, codigo)
        self.combo_idioma.setCurrentIndex(list(IDIOMAS).index(idioma_atual()))
        self.combo_idioma.currentIndexChanged.connect(self._trocar_idioma)
        self.aviso_idioma = rotulo("", "fraco")
        c.corpo.addLayout(linha(self.combo_idioma, self.aviso_idioma))
        return c

    def _atualizacoes(self) -> Cartao:
        c = Cartao()
        c.corpo.addWidget(rotulo(t("Atualizações do Mod Manager"), "secao"))
        self.auto = QCheckBox(t("Ao abrir, consultar o GitHub se saiu uma versão nova (só avisa, nunca baixa sozinho)"))
        self.auto.setChecked(self.mm.config().verificar_atualizacoes)
        self.auto.toggled.connect(self._salvar_auto)
        agora = botao(t("Verificar agora"))
        agora.clicked.connect(self.verificar_atualizacao.emit)
        pagina = botao(t("Página de releases"), "link")
        pagina.clicked.connect(lambda: abrir_link(PAGINA + "/releases"))
        c.corpo.addWidget(self.auto)
        c.corpo.addLayout(linha(agora, pagina))
        return c

    def _privacidade(self) -> Cartao:
        c = Cartao()
        c.corpo.addWidget(rotulo(t("Privacidade e transparência"), "secao"))
        c.corpo.addWidget(
            rotulo(
                t(
                    "• Sem telemetria, sem conta, sem anúncio. Nada sobre você é enviado.\n"
                    "• O Mod Manager só acessa a internet quando você baixa uma ferramenta de jogo (como o "
                    "REFramework) ou verifica atualizações, e só nos endereços api.github.com e github.com.\n"
                    "• Tudo o que ele fez fica na aba Atividade. Backups, biblioteca e logs ficam na pasta de dados."
                ),
                "fraco",
                quebra=True,
            )
        )
        dados = botao(t("Abrir pasta de dados"))
        dados.clicked.connect(lambda: abrir_pasta(self.mm.pasta_dados))
        logs = botao(t("Abrir logs"))
        logs.clicked.connect(lambda: abrir_pasta(self.mm.pasta_logs))
        c.corpo.addLayout(linha(dados, logs))
        self.conexoes = rotulo("", "apagado", quebra=True)
        c.corpo.addWidget(self.conexoes)
        return c

    def _sobre(self) -> Cartao:
        c = Cartao()
        c.corpo.addWidget(rotulo(t("Sobre"), "secao"))
        c.corpo.addWidget(
            rotulo(
                t(
                    "BestaFera Mod Manager {versao}, por NegativoPai. Código aberto, licença MIT.",
                    versao="v" + __version__,
                ),
                "fraco",
                quebra=True,
            )
        )
        c.corpo.addWidget(
            rotulo(
                t(
                    "Usa o REFramework de praydog (licença MIT) e o Qt for Python (PySide6, licença "
                    "LGPL). Não é afiliado à Capcom."
                ),
                "apagado",
                quebra=True,
            )
        )
        codigo = botao(t("Código-fonte no GitHub"), "link")
        codigo.clicked.connect(lambda: abrir_link(PAGINA))
        c.corpo.addWidget(codigo)
        return c

    # ---- ações ---------------------------------------------------------------------
    def atualizar(self) -> None:
        conexoes = self.mm.conexoes()
        if conexoes:
            linhas = ["%s  %s%s" % (quando_legivel(c.quando), c.host, c.caminho) for c in conexoes[-6:]]
            self.conexoes.setText(t("Conexões feitas nesta sessão ({n}):", n=len(conexoes)) + "\n" + "\n".join(linhas))
        else:
            self.conexoes.setText(t("Nenhuma conexão feita nesta sessão."))

    def _trocar_idioma(self) -> None:
        config = self.mm.config()
        config.idioma = self.combo_idioma.currentData()
        self.mm.salvar_config(config)
        self.aviso_idioma.setText(t("Vale ao abrir o Mod Manager de novo."))
        self.idioma_trocado.emit()

    def _salvar_auto(self, ligado: bool) -> None:
        config = self.mm.config()
        config.verificar_atualizacoes = ligado
        self.mm.salvar_config(config)
