"""Operações de arquivo seguras e reutilizáveis. Nenhuma regra de negócio aqui."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

from ..dominio.erros import CaminhoInseguroErro, PermissaoErro
from ..i18n import t

_BLOCO = 1024 * 1024
# Nomes que o Windows trata como dispositivo em qualquer pasta e com qualquer extensão
# ("nul.txt" também é o dispositivo NUL). Gravar neles trava ou some com o dado.
_RESERVADOS = re.compile(r"^(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)$", re.I)
_NOME_CURTO = re.compile(r"~\d")  # nome 8.3 ("LONGFI~1.TEX") aponta para outro arquivo no NTFS
_PROIBIDOS = set('<>:"|?*') | {chr(c) for c in range(32)}


# Códigos do Windows (winerror) para "o antivírus bloqueou/apagou este arquivo". O Python não tem
# errno para eles e mostra só "[Errno 22] Invalid argument", que não diz nada ao usuário.
_WINERROR_ANTIVIRUS = frozenset({225, 226})  # ERROR_VIRUS_INFECTED, ERROR_VIRUS_DELETED


def bloqueado_pelo_antivirus(erro: BaseException) -> bool:
    return isinstance(erro, OSError) and getattr(erro, "winerror", None) in _WINERROR_ANTIVIRUS


def hash_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(_BLOCO), b""):
            h.update(bloco)
    return h.hexdigest()


def normalizar_relativo(rel: str) -> str:
    """Caminho relativo padrão do Mod Manager: barras '/', sem '.' e sem subir pastas.

    Recusa também o que só quebra no Windows: unidade ("C:"), fluxo alternativo
    ("a.lua:oculto"), nome de dispositivo ("CON", "nul.txt") e nome terminado em ponto
    ou espaço (o Windows corta e o arquivo vai parar com outro nome)."""
    texto = rel.replace("\\", "/")
    partes = [p for p in PurePosixPath(texto).parts if p != "."]
    if not partes or texto.startswith("/") or any(not _parte_valida(p) for p in partes):
        raise CaminhoInseguroErro(t("Caminho inválido no pacote: {caminho}", caminho=repr(rel)))
    return "/".join(partes)


def _parte_valida(parte: str) -> bool:
    base = parte.partition(".")[0].rstrip(" ")  # o Windows ignora espaço antes da extensão ("nul .txt")
    return (
        parte not in ("", "..")
        and not (set(parte) & _PROIBIDOS)
        and not parte.endswith((".", " "))
        and not _RESERVADOS.match(base)
        and not _NOME_CURTO.search(parte)
    )


def juntar_seguro(base: Path, rel: str) -> Path:
    """base/rel, garantindo que o resultado continua dentro de base."""
    destino = (base / normalizar_relativo(rel)).resolve()
    raiz = base.resolve()
    if destino != raiz and raiz not in destino.parents:
        raise CaminhoInseguroErro(t("Caminho sai da pasta permitida: {caminho}", caminho=repr(rel)))
    return destino


def gravar_json_atomico(caminho: Path, dados: Any) -> None:
    """Grava em arquivo temporário e troca de uma vez: nunca deixa JSON pela metade."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=caminho.parent, prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())  # garante que o conteúdo está no disco antes da troca
        os.replace(tmp, caminho)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def ler_json(caminho: Path, padrao: Any) -> Any:
    if not caminho.exists():
        return padrao
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def gravar_bytes_atomico(caminho: Path, dados: bytes) -> None:
    fd, tmp = tempfile.mkstemp(dir=caminho.parent, prefix=".tmp_")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(dados)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, caminho)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def _liberar_somente_leitura(caminho: Path) -> None:
    if caminho.exists() and not os.access(caminho, os.W_OK):
        os.chmod(caminho, stat.S_IWRITE | stat.S_IREAD)


def copiar(origem: Path, destino: Path) -> str:
    """Cópia ATÔMICA: grava num temporário ao lado, força para o disco e só então troca.
    O destino nunca fica pela metade (disco cheio, queda): ou e o antigo, ou o novo inteiro.
    Copia só o conteúdo (não herda o atributo somente-leitura do original).

    Devolve o SHA-256 dos bytes gravados, calculado durante a cópia: quem precisa do hash
    do que foi copiado não precisa ler o arquivo de novo."""
    tmp = destino.with_name(".bf_tmp_" + destino.name)
    h = hashlib.sha256()
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(origem, "rb") as src, open(tmp, "wb") as dst:
            for bloco in iter(lambda: src.read(_BLOCO), b""):
                h.update(bloco)
                dst.write(bloco)
            dst.flush()
            os.fsync(dst.fileno())
        _liberar_somente_leitura(destino)
        os.replace(tmp, destino)
        return h.hexdigest()
    except PermissionError as e:
        tmp.unlink(missing_ok=True)
        raise PermissaoErro(
            t(
                "O Windows bloqueou a escrita em {pasta}. Feche o jogo e confira se a pasta "
                "permite escrita (veja a aba Diagnóstico).",
                pasta=destino.parent,
            )
        ) from e
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def remover_arquivo(caminho: Path) -> None:
    try:
        _liberar_somente_leitura(caminho)
        caminho.unlink(missing_ok=True)
    except PermissionError as e:
        raise PermissaoErro(
            t("O Windows bloqueou a remoção de {arquivo}. Feche o jogo e tente de novo.", arquivo=caminho)
        ) from e


def remover_pastas_vazias(base: Path, pastas_rel: list[str]) -> None:
    """Remove as pastas criadas pelo Mod Manager, da mais funda para a mais rasa, se vazias."""
    for rel in sorted(pastas_rel, key=lambda r: r.count("/"), reverse=True):
        pasta = juntar_seguro(base, rel)
        try:
            pasta.rmdir()
        except OSError:
            pass  # não vazia ou já removida: fica


def e_link(caminho: Path) -> bool:
    """Link simbólico ou junção do Windows: os dois podem apontar para fora da pasta."""
    try:
        return caminho.is_symlink() or (hasattr(caminho, "is_junction") and caminho.is_junction())
    except OSError:
        return True  # não deu para conferir: trata como perigoso


def pode_escrever(pasta: Path) -> bool:
    try:
        fd, tmp = tempfile.mkstemp(dir=pasta, prefix=".bf_teste_")
        os.close(fd)
        os.remove(tmp)
        return True
    except OSError:
        return False


def tamanho_pasta(pasta: Path) -> int:
    """Soma dos arquivos de uma pasta (0 se ela não existe). Não segue atalhos/links."""
    total = 0
    if not pasta.is_dir():
        return 0
    for raiz, pastas, arquivos in os.walk(pasta, followlinks=False):
        for nome in arquivos:
            try:
                info = os.lstat(os.path.join(raiz, nome))
            except OSError:
                continue  # sumiu no meio da contagem ou sem permissão: não conta
            if stat.S_ISREG(info.st_mode):
                total += info.st_size
        pastas[:] = [p for p in pastas if not os.path.islink(os.path.join(raiz, p))]
    return total
