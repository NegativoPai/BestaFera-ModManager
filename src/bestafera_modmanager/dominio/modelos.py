"""Modelos do domínio: dados puros, sem nenhum acesso a disco ou rede.

Glossário
---------
Jogo       um jogo suportado instalado numa pasta do PC.
Pacote     o que o usuário baixa (zip ou pasta). Pode ter vários addons.
Addon      uma parte instalável de um pacote (quando há modinfo.ini, cada pasta com ele).
Registro   o que o Mod Manager instalou de um addon: cada arquivo, hash e backup.
Perfil     uma lista de addons ligados, com nome, para trocar de uma vez.
Atividade  histórico do que o Mod Manager fez, para o usuário conferir.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Loja(str, Enum):
    GAME_PASS = "game_pass"  # app Xbox no PC
    STEAM = "steam"
    EPIC = "epic"
    GOG = "gog"
    MANUAL = "manual"  # pasta indicada pelo usuário, de loja não reconhecida


class Motor(str, Enum):
    """Motor gráfico do jogo. Decide o que faz sentido oferecer: o REFramework, a pasta
    natives/ e os pacotes com modinfo.ini só existem no RE Engine. Um motor novo entra aqui e no
    catálogo, e a interface esconde o que não se aplica a ele."""

    RE_ENGINE = "re_engine"
    REDENGINE = "redengine"  # Cyberpunk 2077
    UNREAL = "unreal"  # Unreal Engine 4/5 com mods .pak
    DIESEL = "diesel"  # PAYDAY 2 (mod_overrides e mods Lua do SuperBLT)
    OUTRO = "outro"  # só arquivos soltos, sem carregador de scripts


@dataclass(frozen=True)
class DefinicaoJogo:
    """O que o Mod Manager sabe sobre um jogo suportado (vem do catálogo)."""

    id: str
    nome: str
    executaveis: tuple[str, ...]
    steam_appid: int | None
    motor: Motor = Motor.OUTRO
    prefixo_reframework: str = ""  # prefixo dos zips antigos por jogo no GitHub (ex.: "RE3")
    # Pasta do executável relativa à raiz do jogo, com "/" (ex.: "bin/x64" no Cyberpunk).
    # Vazia = o executável fica na própria raiz, como em todo jogo do RE Engine.
    subpasta_executavel: str = ""
    # Únicas pastas (relativas à raiz, em minúsculas, terminando em "/") onde um mod pode gravar.
    # Obrigatória fora do RE Engine: lá não há lista de arquivos conhecidos, então o que não
    # cair numa destas pastas é recusado. No RE Engine fica vazia (as regras são as do motor).
    pastas_de_mod: tuple[str, ...] = ()
    # Mods que costumam vir só com o arquivo, sem as pastas (ex.: "roupa.archive" solto no zip):
    # na importação eles vão para esta pasta de mod. Só arquivos com as extensões abaixo.
    pasta_para_soltos: str = ""
    extensoes_soltas: tuple[str, ...] = ()
    # Pastas conhecidas de carregadores que o app ainda não instala (ex.: ("red4ext/", "RED4ext")):
    # o pacote continua recusado, mas a mensagem diz o que ele é em vez de só listar arquivos.
    pastas_sem_suporte: tuple[tuple[str, str], ...] = ()
    # Pastas dos frameworks do jogo (ex.: ("red4ext/", "RED4ext")): um pacote que traz arquivos
    # ali é recusado como mod e a mensagem manda instalar pela aba Frameworks.
    pastas_de_framework: tuple[tuple[str, str], ...] = ()
    # Onde um mod pode trazer DLL (sempre com confirmação reforçada). Dentro de uma pasta de mod.
    pastas_de_dll: tuple[str, ...] = ()
    # Extensões que contam como script (código) além de .lua, para a prévia destacar.
    extensoes_script: tuple[str, ...] = ()
    # Só RE Engine: o REFramework deste jogo carrega .pak de mod da pasta pak_mods/ (recurso
    # "PAK Directory Loading", TDB 81 ou mais novo). Aí o .pak de mod vai para lá com o nome dele,
    # em vez de virar o próximo patch numerado na raiz (veja nucleo/paks.py).
    pak_mods: bool = False
    # Mods que vêm como uma pasta solta, sem as pastas do jogo (no PAYDAY 2, "Meu Mod/mod.txt" que
    # vai inteira para mods/). (arquivo, pasta de mod, marca): a pasta do pacote que tem este
    # arquivo vai, com o nome dela, para dentro desta pasta de mod. Se a marca não for vazia, só
    # quando o arquivo contém esse texto. Vale a primeira entrada que servir.
    pastas_por_arquivo: tuple[tuple[str, str, str], ...] = ()
    # Pasta do pacote que tem uma destas subpastas (ex.: "units", "guis") é um mod só de arquivos e
    # vai, com o nome dela, para `pasta_para_pastas_soltas` (no PAYDAY 2, assets/mod_overrides/).
    pasta_para_pastas_soltas: str = ""
    pastas_de_conteudo: tuple[str, ...] = ()
    # Site onde a comunidade publica os mods do jogo (botão "Baixar mods" na aba Mods; só abre no
    # navegador, e o host precisa estar em ui/widgets._SITES_PERMITIDOS).
    site_de_mods: str = ""

    def __post_init__(self) -> None:
        # O catálogo é fixo no código: um erro aqui quebra a importação do módulo e o CI,
        # nunca chega ao usuário como uma regra de segurança frouxa.
        if self.site_de_mods and not self.site_de_mods.startswith("https://"):
            raise ValueError("site_de_mods sem https em %s" % self.id)
        if self.subpasta_executavel and not _caminho_relativo_simples(self.subpasta_executavel):
            raise ValueError("subpasta_executavel inválida em %s: %r" % (self.id, self.subpasta_executavel))
        for pasta in self.pastas_de_mod:
            if pasta != pasta.lower() or not pasta.endswith("/") or not _caminho_relativo_simples(pasta[:-1]):
                raise ValueError("pasta de mod inválida em %s: %r" % (self.id, pasta))
        if self.motor != Motor.RE_ENGINE and not self.pastas_de_mod:
            raise ValueError("%s não é do RE Engine e precisa de pastas_de_mod" % self.id)
        if self.pak_mods and self.motor != Motor.RE_ENGINE:
            raise ValueError("%s: pak_mods é recurso do REFramework, só no RE Engine" % self.id)
        if self.motor == Motor.RE_ENGINE and (self.pastas_de_mod or self.subpasta_executavel):
            raise ValueError("%s é do RE Engine: as regras de pasta vêm do motor" % self.id)
        if bool(self.pasta_para_soltos) != bool(self.extensoes_soltas) or (
            self.pasta_para_soltos and self.pasta_para_soltos not in self.pastas_de_mod
        ):
            raise ValueError("%s: pasta_para_soltos precisa ser uma das pastas_de_mod e ter extensões" % self.id)
        for ext in self.extensoes_soltas:
            if ext != ext.lower() or not ext.startswith(".") or not ext[1:].isalnum():
                raise ValueError("extensão solta inválida em %s: %r" % (self.id, ext))
        for pasta, nome in self.pastas_sem_suporte:
            # Uma pasta "sem suporte" dentro de uma pasta de mod (ou o contrário) deixaria a regra ambígua.
            sobrepoe = any(pasta.startswith(m) or m.startswith(pasta) for m in self.pastas_de_mod)
            if not _pasta_valida(pasta) or sobrepoe or not nome:
                raise ValueError("pasta sem suporte inválida em %s: %r" % (self.id, pasta))
        for pasta, nome in self.pastas_de_framework:
            # Pode ficar dentro de uma pasta de mod (red4ext/plugins/archivexl/ é do ArchiveXL, o resto
            # de red4ext/plugins/ é de mod): seguranca.de_framework só a usa nesse caso exato.
            if not _pasta_valida(pasta) or not nome:
                raise ValueError("pasta de framework inválida em %s: %r" % (self.id, pasta))
        for pasta in self.pastas_de_dll:
            if not _pasta_valida(pasta) or not any(pasta.startswith(m) for m in self.pastas_de_mod):
                raise ValueError("pasta de DLL inválida em %s: %r" % (self.id, pasta))
        for ext in self.extensoes_script:
            if ext != ext.lower() or not ext.startswith(".") or not ext[1:].isalnum():
                raise ValueError("extensão de script inválida em %s: %r" % (self.id, ext))
        for arquivo, pasta, _marca in self.pastas_por_arquivo:
            if arquivo != arquivo.lower() or not _caminho_relativo_simples(arquivo) or "/" in arquivo:
                raise ValueError("arquivo de pasta de mod inválido em %s: %r" % (self.id, arquivo))
            if pasta not in self.pastas_de_mod:
                raise ValueError("%s: pastas_por_arquivo precisa apontar para uma das pastas_de_mod" % self.id)
        if bool(self.pasta_para_pastas_soltas) != bool(self.pastas_de_conteudo) or (
            self.pasta_para_pastas_soltas and self.pasta_para_pastas_soltas not in self.pastas_de_mod
        ):
            raise ValueError("%s: pasta_para_pastas_soltas precisa ser uma das pastas_de_mod e ter pastas" % self.id)
        for nome in self.pastas_de_conteudo:
            if nome != nome.lower() or not _caminho_relativo_simples(nome) or "/" in nome:
                raise ValueError("pasta de conteúdo inválida em %s: %r" % (self.id, nome))

    @property
    def usa_reframework(self) -> bool:
        return self.motor == Motor.RE_ENGINE


def _pasta_valida(pasta: str) -> bool:
    return pasta == pasta.lower() and pasta.endswith("/") and _caminho_relativo_simples(pasta[:-1])


def _caminho_relativo_simples(caminho: str) -> bool:
    """Caminho do tipo a/b/c: sem "..", ".", barra invertida, letra de unidade nem barra nas pontas."""
    if not caminho or "\\" in caminho or ":" in caminho:
        return False
    return all(p and p not in (".", "..") for p in caminho.split("/"))


@dataclass(frozen=True)
class JogoInstalado:
    definicao: DefinicaoJogo
    # Raiz do jogo (no Game Pass, a "Content"). Todo caminho de mod é relativo a ela. No RE
    # Engine é também a pasta do executável; em outros motores o exe fica em subpasta_executavel.
    pasta: Path
    loja: Loja
    id_loja: str = ""  # Epic: AppName; GOG: gameID. Usado só para abrir o jogo pelo launcher

    @property
    def pasta_executavel(self) -> Path:
        sub = self.definicao.subpasta_executavel
        return self.pasta.joinpath(*sub.split("/")) if sub else self.pasta

    @property
    def executavel(self) -> Path:
        return self.pasta_executavel / self.definicao.executaveis[0]

    @property
    def id(self) -> str:
        return self.definicao.id

    @property
    def chave(self) -> str:
        """Identifica ESTA pasta: o mesmo jogo pode estar em duas lojas ou em duas cópias.
        Cada uma tem estado e backups próprios."""
        marca = hashlib.sha1(str(self.pasta).lower().encode("utf-8")).hexdigest()[:8]
        return "%s-%s-%s" % (self.definicao.id, self.loja.value, marca)


@dataclass(frozen=True)
class Addon:
    """Uma parte instalável. `arquivos` são caminhos relativos à raiz do jogo."""

    id: str
    nome: str
    pasta_origem: Path
    arquivos: tuple[str, ...]
    autor: str = ""
    versao: str = ""
    descricao: str = ""
    addon_de: str = ""  # AddonFor do modinfo.ini: nome do mod base
    capa: Path | None = None

    @property
    def e_opcional(self) -> bool:
        return bool(self.addon_de)


def chave_addon(pacote_id: str, addon_id: str) -> str:
    """Identificador único de um addon dentro de um jogo."""
    return "%s/%s" % (pacote_id, addon_id)


@dataclass(frozen=True)
class Pacote:
    id: str
    nome: str
    addons: tuple[Addon, ...]

    def addon(self, addon_id: str) -> Addon | None:
        return next((a for a in self.addons if a.id == addon_id), None)


@dataclass
class ArquivoInstalado:
    caminho: str  # relativo a raiz do jogo, sempre com "/"
    hash: str  # sha256 do arquivo que o Mod Manager escreveu
    backup: str | None = None  # relativo à pasta de backup, se havia original
    hash_original: str | None = None  # do original que foi para o backup: conferido antes de voltar


@dataclass
class RegistroAddon:
    addon_id: str
    pacote_id: str
    nome: str
    versao: str
    arquivos: list[ArquivoInstalado] = field(default_factory=list)
    pastas_criadas: list[str] = field(default_factory=list)
    transacao: str = ""  # id do diário que instalou: diz se uma instalação chegou ao fim
    verificacao: str = ""  # só no REFramework: "oficial", "zip_oficial" ou "nao_conferido"
    sha_verificado: str = ""  # SHA-256 do dinput8.dll no momento da verificação

    @property
    def chave(self) -> str:
        return chave_addon(self.pacote_id, self.addon_id)


@dataclass
class EstadoJogo:
    """Tudo que o Mod Manager instalou num jogo. E a fonte da verdade para desinstalar."""

    registros: dict[str, RegistroAddon] = field(default_factory=dict)
    hash_executavel: str = ""
    assinatura_executavel: str = ""  # "tamanho:mtime" do exe quando o hash foi calculado
    # Pastas que o Mod Manager criou e não pôde apagar ainda (outro addon usava). Tenta de novo
    # a cada desinstalação; sem isso, sobrariam pastas vazias no jogo.
    pastas_pendentes: list[str] = field(default_factory=list)

    def dono_de(self, caminho: str) -> str | None:
        """Chave do addon que instalou este arquivo (comparação sem diferenciar maiúsculas,
        como o Windows faz). Para muitas consultas seguidas, use `indice_donos`."""
        alvo = caminho.casefold()
        for chave, reg in self.registros.items():
            if any(a.caminho.casefold() == alvo for a in reg.arquivos):
                return chave
        return None

    def indice_donos(self) -> dict[str, str]:
        """Caminho (casefold) -> chave do addon, montado na hora. Consultar o dicionário é
        constante; `dono_de` percorre todos os arquivos a cada chamada. O índice é uma foto:
        quem muda os registros monta outro. Se dois registros dissessem o mesmo caminho
        (não deveria acontecer), vence o primeiro, igual a `dono_de`."""
        indice: dict[str, str] = {}
        for chave, reg in self.registros.items():
            for a in reg.arquivos:
                indice.setdefault(a.caminho.casefold(), chave)
        return indice


@dataclass
class ResultadoInstalacao:
    registro: RegistroAddon
    avisos: list[str] = field(default_factory=list)


@dataclass
class Perfil:
    nome: str
    addons: list[str] = field(default_factory=list)  # ids no formato "pacote_id/addon_id"


@dataclass
class PontoRestauracao:
    """O que estava instalado num jogo logo antes de um Aplicar (para "Desfazer a última aplicação")."""

    quando: float  # time.time()
    addons: dict[str, str] = field(default_factory=dict)  # chave "pacote/addon" -> versão instalada


class Gravidade(str, Enum):
    OK = "ok"
    AVISO = "aviso"
    ERRO = "erro"


@dataclass(frozen=True)
class Verificacao:
    """Resultado de uma checagem do diagnóstico."""

    titulo: str
    gravidade: Gravidade
    detalhe: str
    corrigivel: bool = False
    codigo: str = ""  # usado para pedir a correção automática


ESCALAS = (90, 100, 110, 125, 150)  # tamanhos de interface oferecidos, em %


@dataclass
class Configuracao:
    """Preferências do usuário (config.json). Campos novos sempre com valor padrão."""

    idioma: str = ""  # vazio = idioma do sistema
    verificar_atualizacoes: bool = False  # nada de rede sem o usuário ligar
    geometria: str = ""  # tamanho e posição da janela (hex do Qt)
    ultimo_jogo: str = ""  # JogoInstalado.chave
    boas_vindas_vista: bool = False
    cor_destaque: str = "azul"  # chave de ui/tema.DESTAQUES
    ao_jogar: str = "nada"  # "nada", "minimizar" ou "fechar" o Mod Manager quando o jogo abre
    escala: int = 100  # tamanho da interface, em % (um de ESCALAS)


@dataclass(frozen=True)
class EventoAtividade:
    """Uma linha do histórico. `texto` é o texto-fonte em português e `valores` os
    campos dele: a tela traduz na hora de mostrar, no idioma escolhido."""

    quando: float
    jogo: str  # nome do jogo, ou vazio para eventos do app
    texto: str
    valores: dict[str, str] = field(default_factory=dict)
