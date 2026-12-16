"""Diagnóstico antes de jogar. Cada checagem é uma função pequena que devolve Verificacao.

Para acrescentar uma checagem: escreva `_checar_x(ctx) -> Verificacao | None` e
coloque na lista CHECAGENS. Se ela for corrigível, trate o código em `corrigir`.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ..dominio.erros import ModManagerErro
from ..dominio.modelos import EstadoJogo, Gravidade, JogoInstalado, Verificacao
from ..i18n import t, tn
from ..infra import arquivos as fs
from ..infra.armazenamento import Armazenamento
from . import frameworks, mods_de_fora, paks, reframework
from .instalador import Instalador

log = logging.getLogger(__name__)

LOOSE = "LooseFileLoader_Enabled"
_LOOSE_FALSE = re.compile(rb"^(\s*%s\s*=\s*)false(\s*)$" % LOOSE.encode(), re.M | re.I)


@dataclass
class _Contexto:
    jogo: JogoInstalado
    estado: EstadoJogo
    pendencia: bool = False

    def tem_arquivos(self, prefixo: str) -> bool:
        return any(a.caminho.lower().startswith(prefixo) for r in self.estado.registros.values() for a in r.arquivos)


def configs_reframework(pasta: Path) -> list[Path]:
    return sorted(pasta.glob("*_fw_config.txt"))


# ---- checagens ------------------------------------------------------------
def _checar_pendencia(ctx: _Contexto) -> Verificacao | None:
    if not ctx.pendencia:
        return None
    return Verificacao(
        t("Instalação interrompida pendente"),
        Gravidade.ERRO,
        t(
            "Uma instalação ficou pela metade e não pôde ser desfeita sozinha. Feche o jogo e tente instalar "
            "ou desinstalar algo (o Mod Manager tenta desfazer antes). Se continuar, 'Corrigir' descarta a "
            "pendência SEM mexer no jogo e guarda o diário e os backups."
        ),
        corrigivel=True,
        codigo="descartar_diario",
    )


def _checar_escrita(ctx: _Contexto) -> Verificacao:
    if fs.pode_escrever(ctx.jogo.pasta):
        return Verificacao(t("A pasta do jogo aceita escrita"), Gravidade.OK, str(ctx.jogo.pasta))
    return Verificacao(
        t("A pasta do jogo está bloqueada para escrita"),
        Gravidade.ERRO,
        t(
            "O Windows não deixa gravar em {pasta}. No Game Pass, use a pasta 'Content' de um jogo instalado "
            "em XboxGames e confira as permissões da pasta.",
            pasta=ctx.jogo.pasta,
        ),
    )


def _checar_reframework(ctx: _Contexto) -> Verificacao | None:
    if not ctx.jogo.definicao.usa_reframework:
        return None
    situacao = reframework.situacao(ctx.jogo, ctx.estado)
    if situacao == reframework.CONFERIDO:
        return Verificacao(
            t("REFramework instalado e conferido"), Gravidade.OK, reframework.revisao_instalada(ctx.jogo)
        )
    if situacao == reframework.SEM_CONFERENCIA:
        return Verificacao(
            t("REFramework sem origem conferida"),
            Gravidade.AVISO,
            t(
                "O dinput8.dll instalado não é igual a uma release oficial conferida (ou foi trocado depois). Para "
                "ter a origem e o SHA-256 conferidos, instale pela lista da aba REFramework."
            ),
        )
    if situacao == reframework.POR_FORA:
        return Verificacao(
            t("REFramework instalado por fora do Mod Manager"),
            Gravidade.AVISO,
            t(
                "Funciona, mas o Mod Manager não conferiu de onde ele veio. Para ter a origem e o SHA-256 conferidos, "
                "reinstale pela aba REFramework."
            ),
        )
    precisa = ctx.tem_arquivos("reframework/")
    precisa_pak = ctx.tem_arquivos(paks.PASTA_PAK_MODS)
    if precisa_pak and not precisa:
        texto = t("Há mods em .pak na pasta pak_mods, e quem carrega essa pasta é o REFramework.")
    elif precisa:
        texto = t("Há mods de script instalados que não vão rodar sem ele.")
    else:
        texto = t("Necessário para mods de script (Lua). Instale pela aba REFramework.")
    return Verificacao(
        t("REFramework não instalado"), Gravidade.ERRO if precisa or precisa_pak else Gravidade.AVISO, texto
    )


def _checar_frameworks(ctx: _Contexto) -> Verificacao | None:
    """Fora do RE Engine: mod de script instalado sem o framework que o roda, ou framework mexido."""
    faltando = frameworks.faltando_para_mods(ctx.jogo, ctx.estado)
    if faltando:
        return Verificacao(
            t("Mods instalados precisam de frameworks que não estão no jogo"),
            Gravidade.ERRO,
            t(
                "Estes mods não vão rodar sem o framework: {lista}. Instale pela aba Frameworks.",
                lista="; ".join("%s (%s)" % (fw.nome, mod) for fw, mod in faltando[:5]),
            ),
        )
    mexidos = [
        fw.nome
        for fw in frameworks.frameworks_do_jogo(ctx.jogo.definicao)
        if frameworks.situacao(ctx.jogo, fw, ctx.estado) == frameworks.SEM_CONFERENCIA
    ]
    if mexidos:
        return Verificacao(
            t("Frameworks sem origem conferida"),
            Gravidade.AVISO,
            t(
                "Os arquivos de código destes frameworks mudaram depois que o Mod Manager os conferiu: {lista}. "
                "Reinstale pela aba Frameworks.",
                lista=", ".join(mexidos),
            ),
        )
    return None


def _checar_loose(ctx: _Contexto) -> Verificacao | None:
    if not ctx.tem_arquivos("natives/"):
        return None
    for cfg in configs_reframework(ctx.jogo.pasta):
        if _LOOSE_FALSE.search(cfg.read_bytes()):
            return Verificacao(
                t("Arquivos soltos desligados no REFramework"),
                Gravidade.ERRO,
                t("{opcao} está false em {arquivo}: os mods em natives/ não carregam.", opcao=LOOSE, arquivo=cfg.name),
                corrigivel=True,
                codigo="loose",
            )
    return Verificacao(t("Arquivos soltos (natives) liberados"), Gravidade.OK, "")


def _checar_atualizacao(ctx: _Contexto) -> Verificacao | None:
    exe = ctx.jogo.executavel
    if not exe.exists() or not ctx.estado.hash_executavel:
        return None
    protegido = ctx.estado.hash_executavel == SEM_LEITURA
    nota = t("O Windows não deixa ler o executável (comum no Game Pass): comparado pelo tamanho e pela data.")
    if _assinatura(exe) == ctx.estado.assinatura_executavel or (
        not protegido and _hash_exe(exe) == ctx.estado.hash_executavel
    ):
        return Verificacao(t("O jogo está na mesma versão da última checagem"), Gravidade.OK, nota if protegido else "")
    if ctx.jogo.definicao.usa_reframework:
        detalhe = t(
            "Atualizações costumam quebrar o REFramework e mods de script. Se der erro, instale o REFramework "
            "mais novo. Marque como visto para parar este aviso."
        )
    elif frameworks.frameworks_do_jogo(ctx.jogo.definicao):
        detalhe = t(
            "Atualizações costumam quebrar os frameworks e os mods de script. Se der erro, atualize os frameworks "
            "pela aba Frameworks. Marque como visto para parar este aviso."
        )
    else:
        detalhe = t("Atualizações podem quebrar mods. Se der erro, procure versões novas deles. Marque como visto.")
    return Verificacao(
        t("O jogo foi atualizado"), Gravidade.AVISO, detalhe, corrigivel=True, codigo="atualizacao_vista"
    )


def _checar_integridade(ctx: _Contexto) -> Verificacao | None:
    if not ctx.estado.registros:
        return None
    faltando = [
        a.caminho
        for r in ctx.estado.registros.values()
        for a in r.arquivos
        if not fs.juntar_seguro(ctx.jogo.pasta, a.caminho).exists()
    ]
    if not faltando:
        return Verificacao(t("Arquivos dos mods no lugar"), Gravidade.OK, "")
    return Verificacao(
        tn("{n} arquivo de mod sumiu", "{n} arquivos de mod sumiram", len(faltando), n=len(faltando)),
        Gravidade.AVISO,
        t(
            "Provavelmente uma atualização do jogo apagou. Reinstale os addons afetados: {lista}",
            lista=", ".join(faltando[:5]) + (" ..." if len(faltando) > 5 else ""),
        ),
    )


# Gravado no lugar do hash quando o Windows não deixa ler o exe (Game Pass protege o re2.exe):
# aí a versão é comparada só pelo tamanho e pela data.
SEM_LEITURA = "sem-leitura"


def _hash_exe(exe: Path) -> str | None:
    try:
        return fs.hash_arquivo(exe)
    except OSError as e:
        log.info("nao deu para ler %s (%s); a versao sera comparada por tamanho e data", exe, e)
        return None


def _assinatura(exe: Path) -> str:
    """Tamanho e data do exe: se não mudaram, nem precisa recalcular o hash (exe tem dezenas de MB)."""
    st = exe.stat()
    return "%d:%d" % (st.st_size, st.st_mtime_ns)


def _checar_mods_de_fora(ctx: _Contexto) -> Verificacao:
    achados = mods_de_fora.procurar(ctx.jogo, ctx.estado)
    if not achados:
        return Verificacao(t("Nenhum mod de outro gerenciador no jogo"), Gravidade.OK, "")
    exemplos = ", ".join(achados[:4]) + (" ..." if len(achados) > 4 else "")
    return Verificacao(
        tn(
            "{n} arquivo de mod instalado por fora do Mod Manager",
            "{n} arquivos de mod instalados por fora do Mod Manager",
            len(achados),
            n=len(achados),
        ),
        Gravidade.AVISO,
        t(
            "Vieram de outro gerenciador de mods ou foram copiados à mão: {lista}. O Mod Manager não "
            "mexe neles. Se um mod daqui precisar substituir um deles, ele vai para o backup e volta ao "
            "desinstalar. Para evitar confusão, desinstale-os pelo gerenciador que os instalou.",
            lista=exemplos,
        ),
    )


_PAK_MODS_DESLIGADO = re.compile(r"^\s*IntegrityCheckBypass_LoadPakDirectory\s*=\s*false\s*$", re.I | re.M)


def _checar_pak_mods(ctx: _Contexto) -> Verificacao | None:
    """Jogos em que o REFramework carrega os .pak de pak_mods/: a opção desligada na config dele,
    ou .pak de mod que ficou na raiz com número (instalado antes desta versão) e não carrega."""
    if not ctx.jogo.definicao.pak_mods:
        return None
    if ctx.tem_arquivos(paks.PASTA_PAK_MODS):
        for config in configs_reframework(ctx.jogo.pasta):
            try:
                desligado = _PAK_MODS_DESLIGADO.search(config.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
            if desligado:
                return Verificacao(
                    t("REFramework com a pasta pak_mods desligada"),
                    Gravidade.ERRO,
                    t(
                        "Os mods em .pak estão em pak_mods, mas a opção que carrega essa pasta está desligada. "
                        "No jogo, abra o menu do REFramework (Insert), PAK Directory Loading, marque Enable e "
                        "reinicie o jogo."
                    ),
                )
    antigos = paks.na_raiz(ctx.estado)
    if not antigos:
        return None
    return Verificacao(
        t("Mod em .pak no lugar antigo"),
        Gravidade.AVISO,
        t(
            "{lista} foi instalado como patch numerado na pasta do jogo, e neste jogo ele pode não carregar. "
            "Desinstale e instale o mod de novo: ele vai para a pasta pak_mods, que o REFramework carrega.",
            lista=", ".join(antigos[:3]) + (" ..." if len(antigos) > 3 else ""),
        ),
    )


def _checar_paks(ctx: _Contexto) -> Verificacao | None:
    """Uma atualização do jogo pode pôr um .pak oficial novo DEPOIS do .pak de um mod: o jogo
    carrega o oficial por cima e o mod deixa de funcionar em parte, sem erro nenhum."""
    if ctx.jogo.definicao.pak_mods:
        return None  # lá o aviso é outro: o .pak numerado nem devia estar na raiz (_checar_pak_mods)
    atras = paks.atras_de_oficial(ctx.jogo, ctx.estado)
    if not atras:
        return None
    return Verificacao(
        t("Mod em .pak carregando antes de um .pak mais novo"),
        Gravidade.AVISO,
        t(
            "{lista} ficou antes de um .pak que não é do Mod Manager (provavelmente uma atualização do jogo). "
            "O jogo carrega o mais novo por cima, então o mod pode funcionar só em parte. Reinstale o mod: "
            "ele volta com o próximo número livre.",
            lista=", ".join(atras[:3]) + (" ..." if len(atras) > 3 else ""),
        ),
    )


CHECAGENS: tuple[Callable[[_Contexto], Verificacao | None], ...] = (
    _checar_pendencia,
    _checar_escrita,
    _checar_reframework,
    _checar_frameworks,
    _checar_loose,
    _checar_atualizacao,
    _checar_integridade,
    _checar_mods_de_fora,
    _checar_paks,
    _checar_pak_mods,
)


class Verificador:
    def __init__(self, armazenamento: Armazenamento):
        self._arm = armazenamento

    def verificar(self, jogo: JogoInstalado) -> list[Verificacao]:
        estado = self._arm.carregar_estado(jogo)
        self._registrar_versao_inicial(jogo, estado)
        self._sincronizar_assinatura(jogo, estado)
        ctx = _Contexto(jogo, estado, self._arm.arquivo_diario(jogo).exists())
        return [v for v in (c(ctx) for c in CHECAGENS) if v is not None]

    def corrigir(self, jogo: JogoInstalado, codigo: str) -> str:
        if codigo == "loose":
            return self._liberar_loose(jogo)
        if codigo == "descartar_diario":
            return Instalador(self._arm).descartar_diario(jogo)
        if codigo == "atualizacao_vista":
            estado = self._arm.carregar_estado(jogo)
            self._registrar_versao(jogo, estado)
            return t("Versão nova registrada.")
        raise ModManagerErro(t("Correção desconhecida: {codigo}", codigo=codigo))

    # ---- versão do executável -----------------------------------------------
    def _sincronizar_assinatura(self, jogo: JogoInstalado, estado: EstadoJogo) -> None:
        """Exe com data nova mas mesmo conteúdo: guarda a data nova para não recalcular sempre."""
        exe = jogo.executavel
        mudou_data = exe.exists() and estado.hash_executavel and _assinatura(exe) != estado.assinatura_executavel
        if mudou_data and estado.hash_executavel != SEM_LEITURA and _hash_exe(exe) == estado.hash_executavel:
            estado.assinatura_executavel = _assinatura(exe)
            self._arm.salvar_estado(jogo, estado)

    def _registrar_versao_inicial(self, jogo: JogoInstalado, estado: EstadoJogo) -> None:
        if not estado.hash_executavel:
            self._registrar_versao(jogo, estado)

    def _registrar_versao(self, jogo: JogoInstalado, estado: EstadoJogo) -> None:
        exe = jogo.executavel
        if exe.exists():
            estado.hash_executavel = _hash_exe(exe) or SEM_LEITURA
            estado.assinatura_executavel = _assinatura(exe)
            self._arm.salvar_estado(jogo, estado)

    @staticmethod
    def _liberar_loose(jogo: JogoInstalado) -> str:
        """Edita em bytes (sem depender da codificação do arquivo) e grava de forma atômica."""
        alterados = []
        for cfg in configs_reframework(jogo.pasta):
            original = cfg.read_bytes()
            novo = _LOOSE_FALSE.sub(rb"\g<1>true\g<2>", original)
            if novo != original:
                fs.gravar_bytes_atomico(cfg.with_name(cfg.name + ".bak"), original)
                fs.gravar_bytes_atomico(cfg, novo)
                alterados.append(cfg.name)
        return t("Liberado em: {lista}", lista=", ".join(alterados)) if alterados else t("Nada para mudar.")
