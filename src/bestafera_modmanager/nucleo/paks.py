"""Mods em .pak no RE Engine: numeração dos "patch paks" na raiz do jogo.

Como o jogo carrega: o arquivo base (`re_chunk_000.pak`, ou `re_chunk_000.pak.sub_000.pak` nos
jogos mais novos, como o RE9 e o MH Wilds) e depois os patches em ordem crescente:
`<base>.patch_001.pak`, `.patch_002.pak`... O último a carregar vence. Um mod em .pak é só mais
um patch, com o próximo número livre; um buraco na numeração faz o jogo parar de procurar ali
(o Fluffy Mod Manager tapa buracos com .pak vazios de 16 bytes por isso).

Regras daqui, para nunca estragar o jogo:
- O Mod Manager só GRAVA números novos (o próximo depois do maior que existe). Um .pak que já
  está no jogo (oficial, de outro gerenciador ou do usuário) nunca é sobrescrito nem renomeado.
- Ao desinstalar, só tira o .pak se o SHA-256 for o que ele mesmo gravou (uma atualização do
  jogo pode ter posto um patch oficial com o mesmo número; aí o arquivo fica).
- Para não deixar buraco, os .pak de mod acima do que saiu descem um número, um de cada vez,
  só se forem do Mod Manager e o hash conferir. Cada troca de nome passa por um diário
  pequeno (renomear_pak.json): se o programa cair no meio, a próxima operação acerta o registro.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ..dominio.erros import PacoteInvalidoErro
from ..dominio.modelos import ArquivoInstalado, EstadoJogo, JogoInstalado
from ..i18n import t
from ..infra import arquivos as fs

log = logging.getLogger(__name__)

BASES = ("re_chunk_000.pak.sub_000.pak", "re_chunk_000.pak")  # o primeiro que existir no jogo
_PATCH = re.compile(r"^(?P<base>re_chunk_000\.pak(?:\.sub_000\.pak)?)\.patch_(?P<n>\d{3})\.pak$", re.IGNORECASE)
MAXIMO = 999


def e_pak_de_mod(rel: str) -> bool:
    """Arquivo .pak na raiz do addon: vira um patch numerado na hora de instalar."""
    caminho = PurePosixPath(rel.lower())
    return len(caminho.parts) == 1 and caminho.suffix == ".pak"


def numero(nome: str, base: str) -> int | None:
    m = _PATCH.match(nome)
    if not m or m["base"].lower() != base.lower():
        return None
    return int(m["n"])


def nome_patch(base: str, n: int) -> str:
    return "%s.patch_%03d.pak" % (base, n)


def base_do_jogo(pasta: Path) -> str | None:
    for base in BASES:
        if (pasta / base).is_file():
            return base
    return None


def patches(pasta: Path, base: str) -> dict[int, str]:
    """Número -> nome de cada patch .pak da raiz do jogo (de qualquer dono)."""
    achados: dict[int, str] = {}
    for item in pasta.iterdir() if pasta.is_dir() else []:
        n = numero(item.name, base)
        if n is not None and item.is_file():
            achados[n] = item.name
    return achados


@dataclass
class Numerador:
    """Dá os próximos nomes livres. Um por prévia ou por instalação: dois addons do mesmo lote
    recebem números seguidos. Só olha o disco na primeira vez que precisa."""

    pasta: Path
    _base: str | None = None
    _proximo: int = 0
    _lido: bool = False

    def proximo(self) -> str:
        if not self._lido:
            self._base = base_do_jogo(self.pasta)
            if not self._base:
                raise PacoteInvalidoErro(
                    t(
                        "Não achei o re_chunk_000.pak na pasta do jogo, então não dá para instalar mod em .pak. "
                        "Confira a pasta do jogo nas Configurações."
                    )
                )
            self._proximo = max(patches(self.pasta, self._base), default=0) + 1
            self._lido = True
        if self._proximo > MAXIMO:
            raise PacoteInvalidoErro(t("O jogo já tem .pak de patch demais (até {n}).", n=MAXIMO))
        nome = nome_patch(self._base or BASES[-1], self._proximo)
        self._proximo += 1
        return nome


# ---- compactar (tirar buracos) ----------------------------------------------
def _diario(arquivo_diario: Path) -> Path:
    return arquivo_diario.with_name("renomear_pak.json")


def _achar(estado: EstadoJogo, caminho: str) -> ArquivoInstalado | None:
    for reg in estado.registros.values():
        for arq in reg.arquivos:
            if arq.caminho.casefold() == caminho.casefold():
                return arq
    return None


def recuperar(jogo: JogoInstalado, estado: EstadoJogo, arquivo_diario: Path) -> bool:
    """Termina (ou esquece) uma troca de nome interrompida. True se mudou o estado."""
    diario = _diario(arquivo_diario)
    dados = fs.ler_json(diario, None)
    if not dados:
        return False
    mudou = False
    de, para = dados.get("de", ""), dados.get("para", "")
    arq = _achar(estado, de)
    if arq and de and para:
        origem, destino = fs.juntar_seguro(jogo.pasta, de), fs.juntar_seguro(jogo.pasta, para)
        if not origem.exists() and destino.is_file() and fs.hash_arquivo(destino) == arq.hash:
            arq.caminho = para  # o arquivo já tinha trocado de nome; faltava o registro
            mudou = True
            log.warning("troca de nome de .pak interrompida concluida: %s -> %s", de, para)
    diario.unlink(missing_ok=True)
    return mudou


def compactar(
    jogo: JogoInstalado, estado: EstadoJogo, arquivo_diario: Path, salvar: Callable[[EstadoJogo], None]
) -> list[str]:
    """Desce os .pak do Mod Manager para tapar buracos na numeração. `salvar(estado)` grava o
    estado depois de cada troca. Devolve avisos (buraco que não deu para tapar)."""
    base = base_do_jogo(jogo.pasta)
    if not base:
        return []
    existentes = patches(jogo.pasta, base)
    if not existentes:
        return []
    avisos: list[str] = []
    anterior = 0
    for n in sorted(existentes):
        if n == anterior + 1:
            anterior = n
            continue
        nome = existentes[n]
        arq = _achar(estado, nome)
        caminho = jogo.pasta / nome
        if arq is None or fs.hash_arquivo(caminho) != arq.hash:
            # Não é do Mod Manager (ou mudou): nunca renomeia. Fica o buraco, com aviso.
            avisos.append(
                t(
                    "Ficou um buraco na numeração dos .pak antes de {arquivo}, que não é do Mod Manager. "
                    "O jogo pode ignorar os .pak depois do buraco. Use 'Verificar arquivos' da loja do jogo "
                    "e reinstale os mods em .pak.",
                    arquivo=nome,
                )
            )
            break
        novo = nome_patch(base, anterior + 1)
        diario = _diario(arquivo_diario)
        fs.gravar_json_atomico(diario, {"de": nome, "para": novo})
        caminho.rename(jogo.pasta / novo)  # o destino é um buraco: rename nunca sobrescreve aqui
        arq.caminho = novo
        salvar(estado)
        diario.unlink(missing_ok=True)
        log.info("pak de mod renumerado: %s -> %s", nome, novo)
        anterior += 1
    return avisos


def atras_de_oficial(jogo: JogoInstalado, estado: EstadoJogo) -> list[str]:
    """.pak de mod com um .pak de outro dono (normalmente um patch oficial novo) depois dele:
    o jogo carrega o de depois por cima, e o mod pode parar de funcionar em parte."""
    base = base_do_jogo(jogo.pasta)
    if not base:
        return []
    existentes = patches(jogo.pasta, base)
    meus = {arq.caminho.casefold() for r in estado.registros.values() for arq in r.arquivos}
    de_fora = [n for n, nome in existentes.items() if nome.casefold() not in meus]
    if not de_fora:
        return []
    ultimo_de_fora = max(de_fora)
    return sorted(nome for n, nome in existentes.items() if nome.casefold() in meus and n < ultimo_de_fora)
