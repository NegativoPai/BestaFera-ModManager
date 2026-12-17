"""Aba Configurações: idioma, aparência, o que fazer ao jogar, espaço em disco, aviso de versão
nova, privacidade e sobre. Vale para o app todo."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QScrollArea, QVBoxLayout, QWidget

from ... import __version__
from ...aplicacao import ModManager, PacoteSemUso
from ...dominio.modelos import ESCALAS, JogoInstalado
from ...i18n import IDIOMAS, idioma_atual, marcar, t, tn
from ...nucleo.atualizacoes import PAGINA
from .. import dialogos, tema
from ..executor import Executor
from ..widgets import Cartao, abrir_link, abrir_pasta, botao, linha, quando_legivel, rotulo, tamanho_legivel
from .base import Pagina


class PaginaConfiguracoes(Pagina):
    titulo = marcar("Configurações")
    idioma_trocado = Signal()
    verificar_atualizacao = Signal()
    desinstalar_app = Signal()

    def __init__(self, mm: ModManager, executor: Executor, parent: QWidget | None = None):
        super().__init__(mm, executor, parent)
        conteudo = QWidget()
        v = QVBoxLayout(conteudo)
        v.setContentsMargins(0, 0, 8, 0)
        v.setSpacing(12)
        v.addWidget(self._idioma())
        v.addWidget(self._aparencia())
        v.addWidget(self._ao_jogar())
        v.addWidget(self._espaco())
        v.addWidget(self._atualizacoes())
        v.addWidget(self._privacidade())
        v.addWidget(self._sobre())
        v.addWidget(self._desinstalar())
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

    def _aparencia(self) -> Cartao:
        c = Cartao()
        c.corpo.addWidget(rotulo(t("Aparência"), "secao"))
        config = self.mm.config()
        self.combo_cor = QComboBox()
        for chave, nome in tema.NOMES_DESTAQUE.items():
            self.combo_cor.addItem(t(nome), chave)
        self.combo_cor.setCurrentIndex(max(0, self.combo_cor.findData(config.cor_destaque)))
        self.combo_cor.currentIndexChanged.connect(self._salvar_aparencia)
        self.combo_escala = QComboBox()
        for escala in ESCALAS:
            self.combo_escala.addItem("%d%%" % escala, escala)
        self.combo_escala.setCurrentIndex(max(0, self.combo_escala.findData(config.escala)))
        self.combo_escala.currentIndexChanged.connect(self._salvar_aparencia)
        self.aviso_aparencia = rotulo("", "fraco")
        c.corpo.addLayout(linha(rotulo(t("Cor de destaque")), self.combo_cor))
        c.corpo.addLayout(linha(rotulo(t("Tamanho da interface")), self.combo_escala, self.aviso_aparencia))
        c.corpo.addWidget(
            rotulo(t("A logo não muda: ela é neutra de propósito, para combinar com qualquer cor."), "apagado")
        )
        return c

    def _ao_jogar(self) -> Cartao:
        c = Cartao()
        c.corpo.addWidget(rotulo(t("Ao jogar"), "secao"))
        self.combo_jogar = QComboBox()
        for chave, nome in (
            ("nada", t("Deixar o Mod Manager aberto")),
            ("minimizar", t("Minimizar o Mod Manager")),
            ("fechar", t("Fechar o Mod Manager")),
        ):
            self.combo_jogar.addItem(nome, chave)
        self.combo_jogar.setCurrentIndex(max(0, self.combo_jogar.findData(self.mm.config().ao_jogar)))
        self.combo_jogar.currentIndexChanged.connect(self._salvar_ao_jogar)
        c.corpo.addLayout(linha(rotulo(t("Quando o botão Jogar abrir o jogo:")), self.combo_jogar))
        return c

    def _espaco(self) -> Cartao:
        c = Cartao()
        c.corpo.addWidget(rotulo(t("Espaço em disco"), "secao"))
        self.uso = rotulo(t("Calculando..."), "fraco", quebra=True)
        self.sem_uso = rotulo("", "fraco", quebra=True)
        self.limpar = botao(t("Apagar pacotes sem uso..."))
        self.limpar.setEnabled(False)
        self.limpar.clicked.connect(self._limpar_biblioteca)
        c.corpo.addWidget(self.uso)
        c.corpo.addWidget(self.sem_uso)
        c.corpo.addLayout(linha(self.limpar))
        c.corpo.addWidget(
            rotulo(
                t(
                    "Pacote sem uso é um mod importado que não tem nada instalado em nenhum jogo. Os backups "
                    "nunca são apagados por aqui: eles guardam os arquivos originais dos seus jogos."
                ),
                "apagado",
                quebra=True,
            )
        )
        self._sem_uso: list[PacoteSemUso] = []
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
                    "REFramework) ou verifica e baixa atualizações, e só nos endereços do GitHub.\n"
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
                    "BestaFera Mod Manager {versao}, por NegativoPai. Código aberto, licença GPLv3.",
                    versao="v" + __version__,
                ),
                "fraco",
                quebra=True,
            )
        )
        c.corpo.addWidget(
            rotulo(
                t(
                    "Usa ferramentas de terceiros, como o REFramework de praydog (licença MIT), e o Qt for "
                    "Python (PySide6, licença LGPL). Não é afiliado a nenhuma empresa de jogos."
                ),
                "apagado",
                quebra=True,
            )
        )
        codigo = botao(t("Código-fonte no GitHub"), "link")
        codigo.clicked.connect(lambda: abrir_link(PAGINA))
        c.corpo.addWidget(codigo)
        return c

    def _desinstalar(self) -> Cartao:
        c = Cartao()
        c.corpo.addWidget(rotulo(t("Desinstalar o Mod Manager"), "secao"))
        c.corpo.addWidget(
            rotulo(
                t(
                    "Abre o desinstalador do Windows. Antes de apagar o programa, ele pergunta se você quer "
                    "devolver os jogos ao original ou manter os mods instalados."
                ),
                "fraco",
                quebra=True,
            )
        )
        self.desinstalar = botao(t("Desinstalar o Mod Manager..."), "perigo")
        self.desinstalar.clicked.connect(self.desinstalar_app.emit)
        c.corpo.addLayout(linha(self.desinstalar))
        if not self.mm.instalado_pelo_instalador():
            self.desinstalar.setEnabled(False)
            c.corpo.addWidget(
                rotulo(
                    t(
                        "Esta cópia não foi instalada pelo instalador (roda pelo código-fonte ou de uma pasta "
                        "copiada), então não tem desinstalador. Para removê-la, apague a pasta."
                    ),
                    "apagado",
                    quebra=True,
                )
            )
        return c

    # ---- ações ---------------------------------------------------------------------
    def atualizar(self) -> None:
        conexoes = self.mm.conexoes()
        if conexoes:
            linhas = ["%s  %s%s" % (quando_legivel(c.quando), c.host, c.caminho) for c in conexoes[-6:]]
            self.conexoes.setText(t("Conexões feitas nesta sessão ({n}):", n=len(conexoes)) + "\n" + "\n".join(linhas))
        else:
            self.conexoes.setText(t("Nenhuma conexão feita nesta sessão."))
        self.rodar(
            t("Calculando..."),
            lambda: (self.mm.espaco_ocupado(), self.mm.pacotes_sem_uso()),
            ao_concluir=self._mostrar_espaco,
            recarregar=False,
        )

    def _mostrar_espaco(self, resultado: tuple[dict[str, int], list[PacoteSemUso]]) -> None:
        uso, self._sem_uso = resultado
        self.uso.setText(
            t(
                "Dados do Mod Manager: {total} (biblioteca de mods {biblioteca}, backups {backups}).",
                total=tamanho_legivel(uso["total"]),
                biblioteca=tamanho_legivel(uso["biblioteca"]),
                backups=tamanho_legivel(uso["backups"]),
            )
        )
        livre = sum(p.tamanho for p in self._sem_uso)
        self.sem_uso.setText(
            t("Pacotes sem uso: {n} ({tamanho}).", n=len(self._sem_uso), tamanho=tamanho_legivel(livre))
        )
        self.limpar.setEnabled(bool(self._sem_uso))

    def _limpar_biblioteca(self) -> None:
        if not self._sem_uso:
            return
        livre = tamanho_legivel(sum(p.tamanho for p in self._sem_uso))
        nomes = "\n".join("• %s (%s)" % (p.pacote_id, p.jogo.definicao.nome) for p in self._sem_uso[:12])
        if len(self._sem_uso) > 12:
            nomes += "\n..."
        pergunta = tn(
            "Apagar {n} pacote sem uso e liberar {tamanho}? Nenhum jogo é alterado; para usá-lo de novo, "
            "importe o arquivo outra vez.",
            "Apagar {n} pacotes sem uso e liberar {tamanho}? Nenhum jogo é alterado; para usar um deles "
            "de novo, importe o arquivo outra vez.",
            len(self._sem_uso),
            n=len(self._sem_uso),
            tamanho=livre,
        )
        if dialogos.confirmar(self, pergunta + "\n\n" + nomes, sim=t("Apagar")):
            self.rodar(
                t("Apagando..."),
                self.mm.apagar_pacotes_sem_uso,
                ao_concluir=lambda r: self.mensagem.emit(
                    tn(
                        "{n} pacote apagado, {tamanho} liberados.",
                        "{n} pacotes apagados, {tamanho} liberados.",
                        r[0],
                        n=r[0],
                        tamanho=tamanho_legivel(r[1]),
                    )
                ),
            )

    def _salvar_aparencia(self) -> None:
        config = self.mm.config()
        config.cor_destaque = self.combo_cor.currentData()
        config.escala = self.combo_escala.currentData()
        self.mm.salvar_config(config)
        self.aviso_aparencia.setText(t("Vale ao abrir o Mod Manager de novo."))

    def _salvar_ao_jogar(self) -> None:
        config = self.mm.config()
        config.ao_jogar = self.combo_jogar.currentData()
        self.mm.salvar_config(config)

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
