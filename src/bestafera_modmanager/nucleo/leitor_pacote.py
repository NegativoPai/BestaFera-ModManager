"""Lê pacotes de mod com modinfo.ini (e pacotes soltos simples).

Pacote com modinfo.ini: cada pasta que tem um `modinfo.ini` é um addon. Os arquivos da pasta
(menos o modinfo e a capa) espelham a raiz do jogo: reframework/..., natives/...
Sem modinfo.ini, o pacote inteiro vira um addon, desde que a raiz (ou a única
subpasta) tenha cara de raiz de jogo.

As regras de pasta dependem do jogo (`seguranca.regras_do_jogo`): quem lê o pacote passa as
regras do jogo da biblioteca; sem elas valem as do RE Engine.

Segurança (regras em `dominio/seguranca.py`): extração com limites contra zip bomba,
pasta com link simbólico recusada, programa do Windows ou arquivo fora da lista na
raiz do jogo recusam o pacote inteiro, documentação solta na raiz é ignorada.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import zipfile
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath
from typing import IO

from ..dominio import seguranca
from ..dominio.erros import ModManagerErro, PacoteBloqueadoErro, PacoteInvalidoErro
from ..dominio.modelos import Addon, Pacote
from ..i18n import t, tn
from ..infra.arquivos import e_link, gravar_json_atomico, juntar_seguro, ler_json, normalizar_relativo
from .andamento import NULO, Andamento

MODINFO = "modinfo.ini"
METADADOS = ".bf_pacote.json"  # gravado pelo Mod Manager na importação (nome original)
IGNORAR = {"desktop.ini", "thumbs.db", ".ds_store", METADADOS}
_EXT_CAPA = (".jpg", ".jpeg", ".png")

log = logging.getLogger(__name__)


def slug(texto: str) -> str:
    """Id legível e estável. Se o texto perde informação (acentos, japonês, russo...),
    ganha um sufixo de hash para dois nomes diferentes nunca virarem o mesmo id."""
    s = re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")
    perdeu = re.sub(r"[^a-z0-9]", "", texto.lower()) != re.sub(r"[^a-z0-9]", "", s) or not texto.isascii()
    if not s or perdeu:
        sufixo = hashlib.sha1(texto.encode("utf-8")).hexdigest()[:6]
        s = (s + "-" + sufixo) if s else "pacote-" + sufixo
    return s


Validador = Callable[[Pacote], None]
Reconhecedor = Callable[[list[str]], None]  # recebe os nomes dos arquivos; levanta erro se o pacote não serve


def importar(
    origem: Path,
    biblioteca: Path,
    pacote_id: str | None = None,
    nome: str | None = None,
    validar: Validador | None = None,
    id_existente: Callable[[Pacote, str], str | None] | None = None,
    regras: seguranca.Regras = seguranca.REGRAS_RE_ENGINE,
    andamento: Andamento = NULO,
    reconhecer: Reconhecedor | None = None,
) -> Pacote:
    """Copia/extrai o pacote para a biblioteca e devolve o Pacote lido de lá.

    Antes de gravar qualquer byte, lê só a lista de arquivos (cabeçalho do zip ou nomes da
    pasta): limites, links, pasta cheia de .zip e `reconhecer` (mod de outro jogo) recusam ali,
    sem extrair gigas à toa. `andamento` recebe o progresso da cópia e pode cancelar até o
    ponto sem volta (a troca de pastas no fim); cancelado, nada fica na biblioteca.

    O id do pacote vem, nesta ordem: do argumento, de `id_existente` (um pacote da
    biblioteca que é versão anterior deste, veja `identidade`), do nome do mod base
    (modinfo sem AddonFor; assim a v9.7 substitui a v9.6 em vez de virar outro pacote)
    ou do nome do arquivo. `validar` roda ANTES de substituir a cópia antiga: se levantar
    erro, a biblioteca fica como estava."""
    if not origem.exists():
        raise PacoteInvalidoErro(t("Arquivo não encontrado: {caminho}", caminho=origem))
    exibir = nome or nome_legivel(origem.stem if origem.is_file() else origem.name)
    nome = nome or (origem.stem if origem.is_file() else origem.name)  # id e identidade: o nome inteiro
    temporario = biblioteca / (".importando_" + slug(nome))
    if temporario.exists():
        shutil.rmtree(temporario)
    try:
        if origem.is_dir():
            itens = _listar_pasta(origem)
            _recusar_programas_nos_nomes(rel for rel, _ in itens)
            if reconhecer:
                reconhecer([rel for rel, _ in itens])
            _recusar_pasta_de_zips(itens)
            _copiar_pasta(origem, temporario, itens, andamento)
        elif zipfile.is_zipfile(origem):
            _extrair_zip(origem, temporario, andamento, reconhecer)
        else:
            raise PacoteInvalidoErro(t("Formato não suportado: use .zip ou uma pasta ({nome}).", nome=origem.name))
        andamento.conferir()  # último ponto para cancelar: depois daqui a biblioteca muda
        _recusar_programas(temporario)
        _arrumar_soltos(temporario, regras)
        _arrumar_pastas(temporario, regras, nome)
        provisorio = ler(temporario, "tmp", nome=exibir, regras=regras)
        pacote_id = pacote_id or (id_existente and id_existente(provisorio, nome)) or _id_do_pacote(provisorio, nome)
        pacote = ler(temporario, pacote_id, nome=exibir, regras=regras)
        if validar:
            validar(pacote)
    except BaseException:
        shutil.rmtree(temporario, ignore_errors=True)
        raise
    destino = biblioteca / pacote_id
    gravar_json_atomico(
        temporario / METADADOS, {"nome": pacote.nome, "origem": origem.name, "identidade": identidade(pacote, nome)}
    )
    antigo = biblioteca / (".antigo_" + pacote_id)
    if antigo.exists():
        shutil.rmtree(antigo)
    if destino.exists():
        destino.rename(antigo)  # troca em dois passos: nunca fica sem nenhuma cópia
    temporario.rename(destino)
    shutil.rmtree(antigo, ignore_errors=True)
    return ler(destino, pacote_id, regras=regras)


# Nome de arquivo do Nexus Mods: "<nome>-<id do mod>-<versão em partes>-<data unix>",
# por exemplo "Meu Mod-123-1-2-1700000000". O id do mod não muda entre versões.
_NEXUS = re.compile(r"^(?P<nome>.+?)-(?P<mod>\d+)(?:-[0-9A-Za-z]+)*-(?P<data>\d{9,11})$")


def nome_legivel(nome_arquivo: str) -> str:
    """Nome para mostrar: "Lanterna-10-1-1-1800000000" (padrão do Nexus) vira "Lanterna".
    Só a exibição muda; o id do pacote continua vindo do nome inteiro do arquivo."""
    nexus = _NEXUS.match(nome_arquivo)
    return nexus.group("nome").strip() or nome_arquivo if nexus else nome_arquivo


def identidade(pacote: Pacote, nome_arquivo: str) -> str:
    """O que faz duas importações serem VERSÕES do mesmo mod (e não dois mods diferentes).

    Em ordem de confiança:
    - "modinfo:<nome>|<autor>": um único mod base com modinfo.ini (nome e autor juntos,
      para dois mods de autores diferentes com o mesmo nome não se misturarem);
    - "nexus:<id do mod>:<nome>": nome de arquivo no padrão do Nexus Mods;
    - "arquivo:<nome do arquivo>": o comportamento de antes (mesmo nome de arquivo).
    Nunca decide por número solto no fim do nome: "Pack 2" pode ser outro mod."""
    bases = [a for a in pacote.addons if not a.addon_de]
    if len(bases) == 1 and bases[0].pasta_origem.joinpath(MODINFO).is_file():
        return "modinfo:%s|%s" % (slug(bases[0].nome), slug(bases[0].autor) if bases[0].autor else "")
    nexus = _NEXUS.match(nome_arquivo)
    if nexus:
        return "nexus:%s:%s" % (nexus.group("mod"), slug(nexus.group("nome")))
    return "arquivo:" + slug(nome_arquivo)


def metadados(pasta_pacote: Path) -> dict:
    """Metadados da importação. Arquivo corrompido ou ilegível vale como ausente: antes, um
    .bf_pacote.json estragado derrubava a listagem da biblioteca inteira (ValueError)."""
    try:
        dados = ler_json(pasta_pacote / METADADOS, {})
    except (OSError, ValueError):
        log.warning("metadados ilegiveis, ignorados: %s", pasta_pacote / METADADOS)
        return {}
    return dados if isinstance(dados, dict) else {}


def identidade_gravada(pasta_pacote: Path) -> str | None:
    """Identidade gravada nos metadados na importação, sem ler o pacote (None se não há)."""
    gravada = metadados(pasta_pacote).get("identidade")
    return gravada if isinstance(gravada, str) else None


def identidade_salva(pasta_pacote: Path, pacote: Pacote) -> str:
    """Identidade de um pacote que já está na biblioteca (importações antigas não a gravavam)."""
    gravada = identidade_gravada(pasta_pacote)
    if gravada is not None:
        return gravada
    origem = metadados(pasta_pacote).get("origem")
    return identidade(pacote, Path(origem).stem if isinstance(origem, str) and origem else pasta_pacote.name)


def id_vem_do_mod_base(pacote: Pacote) -> bool:
    """Pacote com um mod base e addons: o id é o nome do mod, estável entre versões."""
    return len([a for a in pacote.addons if not a.addon_de]) == 1 and len(pacote.addons) > 1


def _id_do_pacote(pacote: Pacote, nome_arquivo: str) -> str:
    if id_vem_do_mod_base(pacote):
        return slug(next(a.nome for a in pacote.addons if not a.addon_de))
    return slug(nome_arquivo)


def ler(
    pasta: Path, pacote_id: str, nome: str | None = None, regras: seguranca.Regras = seguranca.REGRAS_RE_ENGINE
) -> Pacote:
    """Lê um pacote já extraido. O nome vem do argumento ou dos metadados da importação."""
    salvo = metadados(pasta).get("nome") if not nome else None
    nome = nome or (salvo if isinstance(salvo, str) else None)
    raizes = sorted(p.parent for p in pasta.rglob("*") if p.is_file() and p.name.lower() == MODINFO)
    if raizes:
        addons = tuple(_addon_com_modinfo(raiz, pasta, regras) for raiz in raizes)
    else:
        addons = (_addon_solto(pasta, nome or pacote_id, regras),)
    ids = [a.id for a in addons]
    if len(ids) != len(set(ids)):
        raise PacoteInvalidoErro(t("O pacote tem dois addons com o mesmo nome de pasta."))
    return Pacote(id=pacote_id, nome=nome or pacote_id, addons=addons)


# ---- extração segura ---------------------------------------------------------
def extrair_zip(zip_path: Path, destino: Path) -> None:
    """Extração com os mesmos limites dos mods (zip bomba, zip slip, nomes repetidos, disco cheio).
    Usada pelos frameworks (nucleo/frameworks.py), que trazem programa de propósito (o scc.exe do
    redscript): o nome não é recusado aqui porque `frameworks.conferir_conteudo` confere cada
    arquivo de código contra a lista exata do framework logo depois, e nada extraído é executado."""
    _extrair_zip(zip_path, destino, recusar_programas=False)


def _extrair_zip(
    zip_path: Path,
    destino: Path,
    andamento: Andamento = NULO,
    reconhecer: Reconhecedor | None = None,
    recusar_programas: bool = True,
) -> None:
    with zipfile.ZipFile(zip_path) as z:
        infos = [i for i in z.infolist() if not i.is_dir()]
        if recusar_programas:
            _recusar_programas_nos_nomes(i.filename for i in infos)
        if reconhecer:
            reconhecer([i.filename for i in infos])
        total = _conferir_limites(infos)
        _recusar_repetidos(infos)
        destino.mkdir(parents=True, exist_ok=True)
        _conferir_espaco(destino, total)
        andamento.comecar(total)
        for info in infos:
            alvo = juntar_seguro(destino, info.filename)  # bloqueia "../" (zip slip)
            alvo.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(alvo, "wb") as dst:
                _copiar_com_teto(src, dst, info.file_size, info.filename, andamento)


def zips_de_dentro(origem: Path) -> list[str]:
    """Nomes (relativos) dos .zip de um "pacote de pacotes": zip ou pasta que só tem .zip e
    documentação dentro, como uma pasta de downloads. Devolve [] se não for um. Só lê a lista de
    nomes; pasta com link ou grande demais levanta o mesmo erro da importação."""
    if origem.is_dir():
        nomes = [rel for rel, _ in _listar_pasta(origem)]
    elif origem.suffix.lower() == ".zip" and zipfile.is_zipfile(origem):
        with zipfile.ZipFile(origem) as z:
            nomes = [i.filename for i in z.infolist() if not i.is_dir()]
    else:
        return []
    uteis = [
        n
        for n in nomes
        if PurePosixPath(n.replace("\\", "/")).name.lower() not in IGNORAR and not seguranca.e_documentacao(n)
    ]
    zips = [n for n in uteis if n.lower().endswith(".zip")]
    return zips if zips and len(zips) == len(uteis) else []


def extrair_zips(origem: Path, destino: Path, andamento: Andamento = NULO) -> list[Path]:
    """Tira os .zip de dentro de um zip de zips para `destino` (um nível só: quem chama importa
    cada um como um pacote comum, com todas as conferências). Os mesmos limites de extração de
    sempre (quantidade, tamanho, taxa de compressão, espaço livre, zip slip, nomes repetidos)."""
    with zipfile.ZipFile(origem) as z:
        infos = [i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith(".zip")]
        total = _conferir_limites(infos)
        _recusar_repetidos(infos)
        destino.mkdir(parents=True, exist_ok=True)
        _conferir_espaco(destino, total)
        andamento.comecar(total)
        caminhos = []
        for info in infos:
            alvo = juntar_seguro(destino, info.filename)
            alvo.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(alvo, "wb") as dst:
                _copiar_com_teto(src, dst, info.file_size, info.filename, andamento)
            caminhos.append(alvo)
    return caminhos


def _conferir_espaco(destino: Path, total: int) -> None:
    livre = shutil.disk_usage(destino).free
    if total + 512 * 1024**2 > livre:  # sobra meio GB: encher o disco derruba o Windows
        raise PacoteInvalidoErro(t("Não há espaço livre para extrair este pacote ({mb} MB).", mb=total // 10**6))


def _conferir_limites(infos: list[zipfile.ZipInfo]) -> int:
    """O cabeçalho do zip diz o tamanho de cada arquivo; confere antes de extrair."""
    if len(infos) > seguranca.MAX_ARQUIVOS:
        raise PacoteBloqueadoErro(t("O zip tem arquivos demais ({n}). Isso não parece um mod.", n=len(infos)))
    total = sum(i.file_size for i in infos)
    if total > seguranca.MAX_TOTAL_BYTES:
        raise PacoteBloqueadoErro(
            t("O zip extraído passaria de {gb} GB. Isso não parece um mod.", gb=seguranca.MAX_TOTAL_BYTES // 1024**3)
        )
    for i in infos:
        if seguranca.taxa_suspeita(i.file_size, i.compress_size):
            raise PacoteBloqueadoErro(
                t(
                    "'{nome}' está comprimido de um jeito anormal (possível zip bomba). Nada foi extraído.",
                    nome=i.filename,
                )
            )
    if seguranca.taxa_suspeita(total, sum(i.compress_size for i in infos)):  # muitos arquivos médios somados
        raise PacoteBloqueadoErro(
            t("'{nome}' está comprimido de um jeito anormal (possível zip bomba). Nada foi extraído.", nome="zip")
        )
    return total


def _recusar_repetidos(infos: list[zipfile.ZipInfo]) -> None:
    """No Windows "A.tex" e "a.tex" são o mesmo arquivo: extrair os dois faria um sumir em silêncio."""
    vistos: dict[str, str] = {}
    repetidos = []
    for i in infos:
        chave = i.filename.replace("\\", "/").casefold()
        if chave in vistos:
            repetidos.append("%s / %s" % (vistos[chave], i.filename))
        vistos.setdefault(chave, i.filename)
    if repetidos:
        raise PacoteInvalidoErro(
            t(
                "O zip tem arquivos repetidos que só mudam maiúsculas e minúsculas: {lista}",
                lista=", ".join(repetidos[:3]),
            )
        )


def _copiar_com_teto(src: IO[bytes], dst: IO[bytes], declarado: int, nome: str, andamento: Andamento = NULO) -> None:
    """O tamanho do cabeçalho pode mentir: para de gravar se passar do declarado."""
    gravado = 0
    while bloco := src.read(1024 * 1024):
        gravado += len(bloco)
        if gravado > declarado:
            raise PacoteBloqueadoErro(t("'{nome}' é maior do que o zip declara. Nada foi instalado.", nome=nome))
        dst.write(bloco)
        andamento.avancar(len(bloco))  # cancelar para aqui, no meio de um arquivo grande


def _listar_pasta(origem: Path) -> list[tuple[str, int]]:
    """(caminho relativo, tamanho) de cada arquivo, sem copiar nada.

    Pasta com link simbólico ou junção pode puxar arquivos de qualquer lugar do PC.
    Confere item por item ANTES de descer (os.walk sem seguir links), para uma junção
    apontando para C:\\ não fazer o programa varrer o disco inteiro. Os mesmos limites do zip
    (quantidade e tamanho) valem aqui, antes da cópia."""
    if e_link(origem):
        _recusar_link(origem)
    itens: list[tuple[str, int]] = []
    total = 0
    for raiz, pastas, arquivos in os.walk(origem, followlinks=False):
        for nome in pastas + arquivos:
            if e_link(Path(raiz) / nome):
                _recusar_link(Path(raiz) / nome)
        for nome in arquivos:
            caminho = Path(raiz) / nome
            tamanho = caminho.stat().st_size
            total += tamanho
            itens.append((caminho.relative_to(origem).as_posix(), tamanho))
        if len(itens) > seguranca.MAX_ARQUIVOS:
            raise PacoteBloqueadoErro(t("A pasta tem arquivos demais ({n}). Isso não parece um mod.", n=len(itens)))
        if total > seguranca.MAX_TOTAL_BYTES:
            raise PacoteBloqueadoErro(
                t("A pasta passa de {gb} GB. Isso não parece um mod.", gb=seguranca.MAX_TOTAL_BYTES // 1024**3)
            )
    return itens


def _recusar_pasta_de_zips(itens: list[tuple[str, int]]) -> None:
    """Uma pasta de downloads com vários .zip não é um mod: copiar gigas para depois dizer
    "não reconheci" seria só perda de tempo e de disco."""
    uteis = [rel for rel, _ in itens if PurePosixPath(rel).name.lower() not in IGNORAR]
    zips = [rel for rel in uteis if rel.lower().endswith(".zip")]
    if zips and len(zips) == len(uteis):
        raise PacoteInvalidoErro(
            tn(
                "Esta pasta tem {n} arquivo .zip dentro, e não um mod. Importe o .zip direto pelo "
                "Importar mod > Arquivos .zip.",
                "Esta pasta tem {n} arquivos .zip dentro, e não um mod. Importe os .zip direto pelo "
                "Importar mod > Arquivos .zip (dá para escolher todos de uma vez).",
                len(zips),
                n=len(zips),
            )
        )


def _copiar_pasta(origem: Path, destino: Path, itens: list[tuple[str, int]], andamento: Andamento = NULO) -> None:
    """Copia só os arquivos listados (a lista já passou pelas conferências), em blocos, para
    o progresso andar e o cancelar funcionar no meio de um arquivo grande."""
    destino.mkdir(parents=True, exist_ok=True)
    _conferir_espaco(destino, sum(tamanho for _, tamanho in itens))
    andamento.comecar(sum(tamanho for _, tamanho in itens))
    for rel, tamanho in itens:
        alvo = juntar_seguro(destino, rel)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        fonte = origem / rel
        if e_link(fonte):  # trocado por link depois da listagem
            _recusar_link(fonte)
        with open(fonte, "rb") as src, open(alvo, "wb") as dst:
            _copiar_com_teto(src, dst, tamanho, rel, andamento)
        shutil.copystat(fonte, alvo)


def _recusar_link(item: Path) -> None:
    raise PacoteBloqueadoErro(
        t(
            "A pasta tem um atalho de sistema (link) em '{nome}'. Por segurança, importe um "
            ".zip ou copie os arquivos de verdade.",
            nome=item.name,
        )
    )


def _recusar_programas(pasta: Path) -> None:
    """Vale para o pacote inteiro, não só para os addons: nada perigoso fica nem na biblioteca
    (o usuário pode abrir a pasta do pacote no Explorer)."""
    _recusar_programas_nos_nomes(p.relative_to(pasta).as_posix() for p in pasta.rglob("*") if p.is_file())


def _recusar_programas_nos_nomes(nomes: Iterable[str]) -> None:
    """A mesma regra, só pela lista de nomes: recusa antes de extrair (e de novo depois, no disco)."""
    achados = [n for n in nomes if seguranca.extensao_bloqueada(PurePosixPath(n.replace("\\", "/")).name)]
    if achados:
        raise PacoteBloqueadoErro(
            t(
                "Pacote recusado por segurança: tem programas ou scripts do Windows, ou arquivos que iriam soltos na "
                "raiz do jogo: {lista}",
                lista=", ".join(achados[:5]) + (" ..." if len(achados) > 5 else ""),
            )
        )


def ler_modinfo(caminho: Path) -> dict[str, str]:
    """modinfo.ini: linhas 'chave = valor', sem seções. Chaves em minúsculas."""
    dados: dict[str, str] = {}
    texto = caminho.read_bytes().decode("utf-8-sig", errors="replace")
    for linha in texto.splitlines():
        if "=" in linha and not linha.lstrip().startswith((";", "#", "[")):
            chave, valor = linha.split("=", 1)
            dados[chave.strip().lower()] = valor.strip()
    return dados


def _arquivos_do_addon(raiz: Path, excluir: set[Path], regras: seguranca.Regras) -> tuple[str, ...]:
    arquivos, recusados, fora = [], [], []
    todos = sorted(raiz.rglob("*"))
    # Pastas de addons aninhados, tiradas da mesma varredura: antes, cada arquivo perguntava
    # ao disco se havia modinfo.ini em cada pasta acima dele (centenas de milhares de consultas).
    aninhados = {p.parent for p in todos if p.name.lower() == MODINFO and p.parent != raiz and p.is_file()}
    for p in todos:
        if not p.is_file() or p in excluir or p.name.lower() in IGNORAR:
            continue
        if _dentro_de(p, raiz, aninhados):
            continue  # pertence a um addon aninhado
        rel = normalizar_relativo(p.relative_to(raiz).as_posix())
        categoria = seguranca.classificar(rel, regras)
        if categoria in (seguranca.Categoria.BLOQUEADO, seguranca.Categoria.RAIZ_PROIBIDA):
            recusados.append(rel)
        elif categoria == seguranca.Categoria.FORA_DA_PASTA_DE_MOD:
            fora.append(rel)
        elif categoria != seguranca.Categoria.DOC:
            arquivos.append(rel)
    # Framework ou carregador conhecido primeiro: dizer o que o pacote é ajuda mais que a lista.
    frameworks = sorted({n for n in (seguranca.de_framework(r, regras) for r in arquivos + fora + recusados) if n})
    if frameworks:
        raise PacoteBloqueadoErro(
            t(
                "Este pacote traz arquivos do {nomes}. Frameworks não entram como mod: instale-os pela aba "
                "Frameworks, que confere a origem e o SHA-256. Nada foi importado.",
                nomes=", ".join(frameworks),
            )
        )
    nomes = sorted({n for n in (seguranca.sem_suporte(r, regras) for r in fora + recusados) if n})
    if nomes:
        raise PacoteBloqueadoErro(
            t(
                "Este pacote é de {nomes}, que o Mod Manager ainda não instala neste jogo. Nada foi importado.",
                nomes=", ".join(nomes),
            )
        )
    if recusados:
        raise PacoteBloqueadoErro(
            t(
                "Pacote recusado por segurança: tem programas ou scripts do Windows, ou arquivos que "
                "iriam soltos na raiz do jogo: {lista}",
                lista=", ".join(recusados[:5]) + (" ..." if len(recusados) > 5 else ""),
            )
        )
    if fora:
        raise PacoteBloqueadoErro(
            t(
                "Pacote recusado: tem arquivos fora das pastas de mod deste jogo ({pastas}): {lista}",
                pastas=", ".join(regras.pastas_de_mod),
                lista=", ".join(fora[:5]) + (" ..." if len(fora) > 5 else ""),
            )
        )
    if not arquivos:
        raise PacoteInvalidoErro(t("O addon em '{pasta}' não tem arquivos.", pasta=raiz.name))
    return tuple(arquivos)


def _dentro_de(arquivo: Path, raiz: Path, aninhados: set[Path]) -> bool:
    """True se o arquivo está dentro de uma subpasta (abaixo de raiz) que é outro addon."""
    pasta = arquivo.parent
    while pasta != raiz and pasta != pasta.parent:
        if pasta in aninhados:
            return True
        pasta = pasta.parent
    return False


def _capa(raiz: Path, info: dict[str, str]) -> Path | None:
    nome = info.get("screenshot")
    if nome and Path(nome).suffix.lower() in _EXT_CAPA:  # capa só png/jpg: outros formatos nem são lidos
        try:
            capa = juntar_seguro(raiz, nome)  # "../" no modinfo não sai da pasta do addon
            if capa.is_file() and capa.parent == raiz.resolve():
                return capa
        except ModManagerErro:
            pass
    for ext in _EXT_CAPA:
        if (raiz / ("screenshot" + ext)).is_file():
            return raiz / ("screenshot" + ext)
    return None


def _addon_com_modinfo(raiz: Path, pasta_pacote: Path, regras: seguranca.Regras) -> Addon:
    info = ler_modinfo(raiz / MODINFO)
    capa = _capa(raiz, info)
    excluir = {raiz / MODINFO} | ({capa} if capa else set())
    rel = raiz.relative_to(pasta_pacote).as_posix()
    return Addon(
        id=slug(rel if rel != "." else info.get("name", "addon")),
        nome=info.get("name") or raiz.name,
        pasta_origem=raiz,
        arquivos=_arquivos_do_addon(raiz, excluir, regras),
        autor=info.get("author", ""),
        versao=info.get("version", ""),
        descricao=info.get("description", ""),
        addon_de=info.get("addonfor", ""),
        capa=capa,
    )


def _addon_solto(pasta: Path, nome: str, regras: seguranca.Regras) -> Addon:
    raiz = _achar_raiz_jogo(pasta, regras)
    arquivos = _arquivos_do_addon(raiz, set(), regras)
    info = _info_do_mod_txt(raiz, arquivos)
    return Addon(
        id=slug(nome),
        nome=nome,
        pasta_origem=raiz,
        arquivos=arquivos,
        autor=info.get("author", ""),
        versao=info.get("version", ""),
        descricao=info.get("description", ""),
        capa=_capa_sem_modinfo(raiz, arquivos, info.get("image", "")),
    )


# ---- metadados e capa de mods sem modinfo.ini ------------------------------------------------
_MAX_MOD_TXT = 256 * 1024  # mod.txt é um JSON pequeno; maior que isso nem é lido
_MAX_TEXTO_INFO = 2000  # corta descrição gigante (só aparece na tela)
_NOMES_CAPA = ("screenshot", "preview", "cover", "thumbnail", "capa", "banner")


def _info_do_mod_txt(raiz: Path, arquivos: tuple[str, ...]) -> dict[str, str]:
    """Nome, autor, versão, descrição e imagem do mod.txt (SuperBLT, PAYDAY 2), quando o addon tem
    um só. Só texto para mostrar: nada daqui decide onde um arquivo vai. mod.txt inválido = vazio
    (muitos são JSON escrito à mão; o próprio SuperBLT é tolerante)."""
    mod_txts = [a for a in arquivos if PurePosixPath(a).name.lower() == "mod.txt"]
    if len(mod_txts) != 1:
        return {}
    caminho = raiz / mod_txts[0]
    try:
        if caminho.stat().st_size > _MAX_MOD_TXT:
            return {}
        dados = json.loads(caminho.read_bytes().decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError):
        return {}
    if not isinstance(dados, dict):
        return {}
    info = {
        k: v.strip()[:_MAX_TEXTO_INFO]
        for k in ("author", "version", "description", "image")
        if isinstance(v := dados.get(k), str)
    }
    if info.get("image"):
        info["image"] = PurePosixPath(mod_txts[0]).parent.joinpath(info["image"]).as_posix()
    return info


def _capa_sem_modinfo(raiz: Path, arquivos: tuple[str, ...], indicada: str) -> Path | None:
    """Capa de mod sem modinfo.ini: a imagem que o mod.txt indica ou, se não houver, a imagem mais
    rasa chamada screenshot/preview/cover/... Só .png/.jpg e só um arquivo do próprio addon (a
    lista já passou pelas regras; nada de "../" ou link)."""
    permitidos = {a.lower(): a for a in arquivos if PurePosixPath(a).suffix.lower() in _EXT_CAPA}
    escolhido = None
    if indicada:
        try:
            escolhido = permitidos.get(normalizar_relativo(indicada).lower())
        except ModManagerErro:  # "../", unidade, nome reservado: ignora e procura pelo nome
            pass
    if escolhido is None:
        candidatos = [a for a in permitidos.values() if PurePosixPath(a).stem.lower() in _NOMES_CAPA]
        escolhido = min(candidatos, key=lambda a: (a.count("/"), a.lower()), default=None)
    return raiz / escolhido if escolhido else None


def _arrumar_soltos(pasta: Path, regras: seguranca.Regras) -> None:
    """Mod "só o arquivo" (ex.: roupa.archive solto no zip, sem archive/pc/mod/): move os arquivos
    para a pasta de mod do jogo, dentro da cópia da biblioteca. Assim a prévia, o hash e a
    desinstalação veem o caminho final, como num pacote montado do jeito certo.

    Só mexe quando não há dúvida: sem modinfo.ini, sem nenhuma marca de raiz do jogo, e a pasta
    (ou a única subpasta, até 3 níveis) só tem arquivos com as extensões do jogo, mais
    documentação. Qualquer outra coisa fica como veio e segue as regras de sempre."""
    if not regras.pasta_para_soltos or any(p.name.lower() == MODINFO for p in pasta.rglob("*")):
        return
    atual = pasta
    for _ in range(4):
        itens = [p for p in atual.iterdir() if p.name.lower() not in IGNORAR]
        if any(p.name.lower() in regras.marcas_raiz for p in itens):
            return
        subpastas = [p for p in itens if p.is_dir()]
        arquivos = [p for p in itens if p.is_file()]
        if len(subpastas) == 1 and not arquivos:
            atual = subpastas[0]
            continue
        if subpastas or e_link(atual):
            return
        soltos = [p for p in arquivos if p.suffix.lower() in regras.extensoes_soltas]
        resto = [p for p in arquivos if p not in soltos]
        if not soltos or any(seguranca.classificar(p.name, regras) != seguranca.Categoria.DOC for p in resto):
            return
        destino = atual.joinpath(*regras.pasta_para_soltos.rstrip("/").split("/"))
        destino.mkdir(parents=True)
        for arquivo in soltos:
            arquivo.rename(destino / arquivo.name)
        return


# Caracteres que o Windows não aceita em nome de pasta (e os de controle).
_NOME_PROIBIDO = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def _nome_de_pasta(nome: str, reserva: str) -> str:
    """Nome com que a pasta do mod vai para o jogo: o dela mesma, se for seguro no Windows."""
    limpo = nome.strip()
    seguro = limpo and len(limpo) <= 100 and not _NOME_PROIBIDO.search(limpo) and limpo[-1] not in ". "
    if seguro and limpo.split(".")[0].upper() not in _NOMES_RESERVADOS_WINDOWS:
        return limpo  # "." e ".." já caem em "termina com ponto"
    return slug(reserva) or "mod"


_NOMES_RESERVADOS_WINDOWS = frozenset(
    {"CON", "PRN", "AUX", "NUL", *("COM%d" % i for i in range(1, 10)), *("LPT%d" % i for i in range(1, 10))}
)


def _destino_da_pasta(pasta: Path, regras: seguranca.Regras) -> str:
    """Pasta de mod do jogo para onde esta pasta do pacote vai inteira, ou ""."""
    nomes = {p.name.lower(): p for p in pasta.iterdir()}
    for arquivo, destino, marca in regras.pastas_por_arquivo:
        alvo = nomes.get(arquivo)
        if alvo is None or not alvo.is_file() or e_link(alvo):
            continue
        if not marca:
            return destino
        try:
            # Só o começo: o main.xml de um mapa declara a fase logo no topo.
            with alvo.open("rb") as f:
                if marca.encode().lower() in f.read(256 * 1024).lower():
                    return destino
        except OSError:
            continue
    if any(p.is_dir() and nome in regras.pastas_de_conteudo for nome, p in nomes.items()):
        return regras.pasta_para_pastas_soltas
    return ""


def _arrumar_pastas(pasta: Path, regras: seguranca.Regras, nome: str) -> None:
    """Mod que vem só como a pasta dele (PAYDAY 2: "Meu Mod/mod.txt", "Minha Skin/units/..."):
    põe cada pasta na pasta de mod certa (mods/Meu Mod/, assets/mod_overrides/Minha Skin/),
    dentro da cópia da biblioteca. Assim a prévia, o hash e a desinstalação veem o caminho final.

    Desce pelas pastas que só "embrulham" o conteúdo (até 3). Para sem mexer em nada se achar as
    pastas do jogo (o pacote já vem montado) ou se alguma pasta não tiver cara de mod: aí as
    regras de sempre recusam com a lista do que veio."""
    if not regras.pastas_por_arquivo and not regras.pasta_para_pastas_soltas:
        return
    if any(p.name.lower() == MODINFO for p in pasta.rglob("*")):
        return
    atual = pasta
    for _ in range(4):
        if e_link(atual):
            return
        destino = _destino_da_pasta(atual, regras)
        if destino:
            _mover_para(pasta, atual, destino, _nome_de_pasta(atual.name if atual != pasta else nome, nome))
            return
        itens = [p for p in atual.iterdir() if p.name.lower() not in IGNORAR]
        if any(p.name.lower() in regras.marcas_raiz for p in itens):
            return  # já vem com as pastas do jogo
        subpastas = [p for p in itens if p.is_dir()]
        outros = [p for p in itens if p.is_file() and not seguranca.e_documentacao(p.name)]
        if outros or not subpastas:
            return
        if len(subpastas) == 1:
            atual = subpastas[0]
            continue
        # Vários mods num zip só: todos têm de ter cara de mod, senão nada muda.
        planos = [(sub, _destino_da_pasta(sub, regras)) for sub in subpastas]
        if any(not d or e_link(sub) for sub, d in planos):
            return
        nomes = [(d, _nome_de_pasta(sub.name, nome).lower()) for sub, d in planos]
        if len(set(nomes)) != len(nomes):
            return
        for sub, d in planos:
            _mover_para(pasta, sub, d, _nome_de_pasta(sub.name, nome))
        return


def _mover_para(raiz: Path, origem: Path, pasta_de_mod: str, nome: str) -> None:
    """Move `origem` para raiz/<pasta_de_mod>/<nome>. Se `origem` é a própria raiz, passa por
    uma pasta temporária (não dá para mover uma pasta para dentro dela mesma)."""
    if origem == raiz:
        provisoria = raiz / ".bf_mod_solto"
        provisoria.mkdir()
        for item in list(raiz.iterdir()):
            if item != provisoria and item.name.lower() not in IGNORAR:
                item.rename(provisoria / item.name)
        origem = provisoria
    destino = raiz.joinpath(*pasta_de_mod.rstrip("/").split("/"))
    destino.mkdir(parents=True, exist_ok=True)
    origem.rename(destino / nome)


def _achar_raiz_jogo(pasta: Path, regras: seguranca.Regras) -> Path:
    atual = pasta
    for _ in range(4):  # a raiz e até 3 pastas "embrulhando" o conteúdo
        nomes = {p.name.lower() for p in atual.iterdir()}
        if any(m in nomes for m in regras.marcas_raiz):
            return atual
        if regras.aceita_pak and any(p.suffix.lower() == ".pak" and p.is_file() for p in atual.iterdir()):
            return atual  # mod em .pak: o .pak fica na raiz do addon (vira patch numerado)
        subpastas = [p for p in atual.iterdir() if p.is_dir()]
        # Leia-me e imagem soltos ao lado da pasta do mod não impedem de descer nela
        # (zip "Mod/natives/..." + "LEIA.txt" é comum). Eles ficam só na biblioteca.
        arquivos = [
            p
            for p in atual.iterdir()
            if p.is_file() and p.name.lower() not in IGNORAR and not seguranca.e_documentacao(p.name)
        ]
        if len(subpastas) != 1 or arquivos:
            break
        atual = subpastas[0]
    achado = _resumo_da_pasta(atual)
    if regras.pastas_de_mod:
        raise PacoteInvalidoErro(
            t(
                "Não reconheci o pacote: não achei as pastas de mod deste jogo ({pastas}). O que tem nele: {achado}",
                pastas=", ".join(regras.pastas_de_mod),
                achado=achado,
            )
        )
    raise PacoteInvalidoErro(
        t(
            "Não reconheci o pacote: falta o modinfo.ini e não achei as pastas reframework/ nem natives/. "
            "O que tem nele: {achado}",
            achado=achado,
        )
    )


def _resumo_da_pasta(pasta: Path, limite: int = 6) -> str:
    """Primeiro nível de onde a procura parou, para a pessoa ver o que o zip tem ("Mod A/, LEIA.txt")."""
    itens = sorted((p.name + "/" if p.is_dir() else p.name) for p in pasta.iterdir() if p.name.lower() not in IGNORAR)
    if not itens:
        return t("(vazio)")
    return ", ".join(itens[:limite]) + (" ..." if len(itens) > limite else "")
