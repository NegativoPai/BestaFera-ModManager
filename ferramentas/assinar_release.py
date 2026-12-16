"""Assina o SHA256SUMS.txt de uma release em rascunho, no PC do mantenedor. Passo a passo em docs/ASSINATURA.md.

    python ferramentas/assinar_release.py v0.2.2 C:\\caminho\\da\\chave\\release_ed25519

O que faz, nesta ordem, parando no primeiro problema:
0. Mostra o commit da tag no SEU clone do repositório, confere que é o mesmo da tag no GitHub e pede
   confirmação: você só assina um commit que revisou. (Quem tomar a conta pode mover a tag ou
   empurrar código; o build e o atestado sairiam "válidos", mas de outro commit.)
1. Baixa o Setup.exe e o SHA256SUMS.txt do RASCUNHO da release (gh release download) numa pasta nova.
2. Confere o atestado de origem do instalador: feito pelo workflow release.yml deste repositório,
   na tag pedida, a partir do commit confirmado no passo 0, em runner do GitHub (gh attestation
   verify). Assim a chave só assina o build público do commit revisado, nunca um arquivo trocado.
3. Confere que cada arquivo baixado bate com o SHA256SUMS.txt e que o instalador é o da versão da tag.
4. Assina com `ssh-keygen -Y sign` (a senha da chave é pedida pelo próprio ssh-keygen).
5. Confere a assinatura com o MESMO código do app e a chave fixa em nucleo/assinatura.py.
6. Só então sobe o SHA256SUMS.txt.sig para o rascunho. Publicar continua sendo à mão.

A chave privada não é decifrada por este script: quem pede a senha e assina é o ssh-keygen. Ela é
copiada (cifrada, como está) para uma pasta temporária do usuário só durante a assinatura, porque
pendrive em FAT32/exFAT não tem permissões e o ssh-keygen do Windows recusa a chave lá. Na cópia, a
permissão é trocada inteira por uma entrada só, a do seu usuário (pelo SID), e conferida.
Comandos rodam sem shell, com a lista de argumentos, e a tag é conferida antes de virar argumento.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from bestafera_modmanager.nucleo import assinatura, atualizacoes  # noqa: E402

REPO = atualizacoes.REPOSITORIO
WORKFLOW = "%s/.github/workflows/release.yml" % REPO
_TAG = re.compile(r"^v\d+\.\d+\.\d+$")

Rodar = Callable[[Sequence[str]], None]
Capturar = Callable[[Sequence[str]], str]
Confirmar = Callable[[str], bool]
Restringir = Callable[[Path], None]
Executar = Callable[[Sequence[str]], bytes]
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_SID = re.compile(r"^S-1-\d+(-\d+)+$")


def ssh_keygen() -> str | None:
    """O ssh-keygen do PATH ou, se o terminal ainda não pegou o PATH novo, o do OpenSSH do Windows."""
    achado = shutil.which("ssh-keygen")
    if achado:
        return achado
    windows = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "OpenSSH" / "ssh-keygen.exe"
    return str(windows) if windows.is_file() else None


class Recusado(Exception):
    """Algo não confere: nada foi assinado nem enviado."""


def sistema32(programa: str) -> str:
    """Caminho completo de um programa do Windows: não depende do PATH nem da pasta atual."""
    raiz = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    return str(Path(raiz) / "System32" / programa)


def _executar(argumentos: Sequence[str]) -> bytes:
    return subprocess.run(list(argumentos), check=True, capture_output=True).stdout


def sid_do_usuario(executar: Executar = _executar) -> str:
    """SID da conta que está rodando o script (whoami /user), conferido antes de virar argumento."""
    saida = executar([sistema32("whoami.exe"), "/user", "/fo", "csv", "/nh"])
    # uma linha "dominio\usuario","S-1-5-21-...": o nome pode ter acento em qualquer página de código,
    # o SID é sempre ASCII e é o último campo
    linhas = saida.decode("ascii", errors="replace").strip().splitlines()
    sid = linhas[-1].rsplit(",", 1)[-1].strip().strip('"') if linhas else ""
    if not _SID.fullmatch(sid):
        raise Recusado("Não consegui ler o SID do seu usuário no Windows (whoami deu %r)." % sid)
    return sid


AplicarDacl = Callable[[Path, str], str]
_ACE = re.compile(r"\(([^;()]*);([^;()]*);([^;()]*);([^;()]*);([^;()]*);([^;()]*)\)")


def normalizar_dacl(sddl: str, sid_de: Callable[[str], str]) -> str:
    """DACL em SDDL com cada titular como SID completo e só a marca P (protegida) do cabeçalho.

    O Windows devolve apelidos ("LA" para o Administrador local, "BA"...) e marcas de herança
    automática ("AI"), que não mudam quem tem acesso; o resto fica como veio, para a comparação
    exata pegar qualquer entrada a mais.
    """
    if not sddl.startswith("D:"):
        return sddl
    corpo = sddl[2:]
    inicio = corpo.find("(")
    marcas, aces = (corpo, "") if inicio < 0 else (corpo[:inicio], corpo[inicio:])
    trocadas = _ACE.sub(lambda m: "(%s;%s;%s;%s;%s;%s)" % (*m.groups()[:5], sid_de(m.group(6))), aces)
    return "D:" + ("P" if "P" in marcas else "") + trocadas


def _aplicar_dacl_windows(arquivo: Path, sddl: str) -> str:
    """Troca a DACL inteira do arquivo pela do SDDL (protegida, sem herança) e devolve a que ficou.

    API do Windows direto (advapi32, via ctypes): o icacls só acrescenta ou tira entradas, e a
    pasta temporária pode deixar entradas explícitas (como "DIREITOS DO PROPRIETÁRIO") no arquivo.
    """
    import ctypes
    from ctypes import wintypes

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    para_sd = advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW
    para_sd.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
    para_sd.restype = wintypes.BOOL
    pegar_dacl = advapi32.GetSecurityDescriptorDacl
    pegar_dacl.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL), ctypes.POINTER(ctypes.c_void_p),
                           ctypes.POINTER(wintypes.BOOL)]  # fmt: skip
    pegar_dacl.restype = wintypes.BOOL
    gravar = advapi32.SetNamedSecurityInfoW
    gravar.argtypes = [wintypes.LPWSTR, ctypes.c_int, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
                       ctypes.c_void_p, ctypes.c_void_p]  # fmt: skip
    gravar.restype = wintypes.DWORD
    ler = advapi32.GetNamedSecurityInfoW
    ler.argtypes = [wintypes.LPCWSTR, ctypes.c_int, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
                    ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]  # fmt: skip
    ler.restype = wintypes.DWORD
    para_texto = advapi32.ConvertSecurityDescriptorToStringSecurityDescriptorW
    para_texto.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(wintypes.LPWSTR),
                           ctypes.c_void_p]  # fmt: skip
    para_texto.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    texto_para_sid = advapi32.ConvertStringSidToSidW
    texto_para_sid.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
    texto_para_sid.restype = wintypes.BOOL
    sid_para_texto = advapi32.ConvertSidToStringSidW
    sid_para_texto.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR)]
    sid_para_texto.restype = wintypes.BOOL

    def sid_de(titular: str) -> str:  # "LA" -> "S-1-5-21-...-500"; SID completo volta igual
        sid = ctypes.c_void_p()
        if not texto_para_sid(titular, ctypes.byref(sid)):
            return titular  # desconhecido: fica como veio e a comparação recusa
        try:
            saida = wintypes.LPWSTR()
            if not sid_para_texto(sid, ctypes.byref(saida)):
                return titular
            try:
                return saida.value or titular
            finally:
                kernel32.LocalFree(saida)
        finally:
            kernel32.LocalFree(sid)

    se_file_object, dacl_info, protegida = 1, 0x4, 0x80000000
    sd = ctypes.c_void_p()
    if not para_sd(sddl, 1, ctypes.byref(sd), None):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        presente, padrao, dacl = wintypes.BOOL(), wintypes.BOOL(), ctypes.c_void_p()
        if not pegar_dacl(sd, ctypes.byref(presente), ctypes.byref(dacl), ctypes.byref(padrao)) or not presente:
            raise ctypes.WinError(ctypes.get_last_error())
        erro = gravar(str(arquivo), se_file_object, dacl_info | protegida, None, None, dacl, None)
        if erro:
            raise ctypes.WinError(erro)
    finally:
        kernel32.LocalFree(sd)

    lido = ctypes.c_void_p()
    erro = ler(str(arquivo), se_file_object, dacl_info, None, None, None, None, ctypes.byref(lido))
    if erro:
        raise ctypes.WinError(erro)
    try:
        texto = wintypes.LPWSTR()
        if not para_texto(lido, 1, dacl_info, ctypes.byref(texto), None):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return normalizar_dacl(texto.value or "", sid_de)
        finally:
            kernel32.LocalFree(texto)
    finally:
        kernel32.LocalFree(lido)


def restringir_ao_usuario(
    arquivo: Path,
    executar: Executar = _executar,
    aplicar_dacl: AplicarDacl | None = None,
    sistema: str = os.name,
) -> None:
    """Deixa a cópia da chave acessível só pelo usuário, como o ssh-keygen do Windows exige.

    A pasta temporária pode passar entradas que o OpenSSH recusa (por exemplo "DIREITOS DO
    PROPRIETÁRIO", S-1-3-4). A DACL do arquivo é trocada inteira por uma só entrada, protegida
    (sem herança): o próprio usuário, pelo SID (não depende do nome nem do idioma do Windows).
    Depois ela é lida de volta e conferida; se não for exatamente essa, nada é assinado.
    """
    if sistema != "nt":
        arquivo.chmod(0o600)
        return
    sid = sid_do_usuario(executar)
    esperada = "D:P(A;;FA;;;%s)" % sid
    print("  > permissão da cópia da chave só para o seu usuário (%s)" % sid)
    ficou = (aplicar_dacl or _aplicar_dacl_windows)(arquivo, esperada)
    if ficou != esperada:
        raise Recusado("A permissão da cópia da chave não ficou só para o seu usuário (ficou %r)." % ficou)


def _rodar(argumentos: Sequence[str]) -> None:
    print("  >", " ".join(argumentos))
    subprocess.run(list(argumentos), check=True)  # sem shell; a saída vai direto para o terminal


def _sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def conferir_pasta(pasta: Path, tag: str) -> Path:
    """Os arquivos baixados batem com o SHA256SUMS.txt e o instalador é o da tag. Devolve o instalador."""
    somas = atualizacoes.ler_somas((pasta / atualizacoes.SOMAS).read_text(encoding="utf-8-sig"))
    instalador = pasta / atualizacoes.nome_instalador(tag)
    if instalador.name not in somas:
        raise Recusado("O SHA256SUMS.txt não lista %s." % instalador.name)
    for nome, esperado in somas.items():
        arquivo = pasta / nome
        if Path(nome).name != nome or not arquivo.is_file():
            raise Recusado("O SHA256SUMS.txt lista um arquivo que não veio da release: %r" % nome)
        if _sha256(arquivo) != esperado:
            raise Recusado("O SHA-256 de %s não bate com o SHA256SUMS.txt." % nome)
    return instalador


def chave_publica_de(chave_privada: Path) -> str:
    pub = chave_privada.with_name(chave_privada.name + ".pub")
    if not pub.is_file():
        raise Recusado("Não achei %s ao lado da chave privada." % pub.name)
    linha = pub.read_text(encoding="utf-8").strip()
    confiadas = {assinatura.chave_ed25519(c) for c in assinatura.CHAVES_DE_RELEASE}
    if assinatura.chave_ed25519(linha) not in confiadas:
        raise Recusado("Esta chave não está em CHAVES_DE_RELEASE (nucleo/assinatura.py). O app recusaria a assinatura.")
    return linha


def _capturar(argumentos: Sequence[str]) -> str:
    """Roda no clone local do repositório e devolve a saída (sem shell)."""
    return subprocess.run(list(argumentos), check=True, capture_output=True, text=True, cwd=RAIZ).stdout.strip()


def _confirmar(pergunta: str) -> bool:
    try:
        return input(pergunta).strip().lower() in ("s", "sim")
    except EOFError:
        return False


def commit_confirmado(tag: str, capturar: Capturar = _capturar, confirmar: Confirmar = _confirmar) -> str:
    """O commit da tag no clone local, igual ao do GitHub e confirmado pelo mantenedor."""
    local = capturar(["git", "rev-parse", "--verify", "refs/tags/%s^{commit}" % tag])
    remoto = capturar(["gh", "api", "repos/%s/commits/%s" % (REPO, tag), "--jq", ".sha"])
    if not _COMMIT.match(local) or not _COMMIT.match(remoto):
        raise Recusado("Não consegui ler o commit da tag %s (local %r, GitHub %r)." % (tag, local, remoto))
    if local != remoto:
        raise Recusado(
            "A tag %s aponta para %s no GitHub, mas para %s no seu clone. Alguém pode ter movido a tag: "
            "não assine e confira o histórico do repositório." % (tag, remoto, local)
        )
    resumo = capturar(["git", "log", "-1", "--format=%H%n%an, %ad%n%s", local])
    print(resumo)
    if not confirmar("Este é o commit que você revisou para a %s? [s/N] " % tag):
        raise Recusado("Assinatura cancelada: commit não confirmado.")
    return local


def assinar(
    tag: str,
    chave_privada: Path,
    pasta: Path,
    rodar: Rodar = _rodar,
    keygen: str = "ssh-keygen",
    capturar: Capturar = _capturar,
    confirmar: Confirmar = _confirmar,
    restringir: Restringir = restringir_ao_usuario,
) -> Path:
    if not _TAG.match(tag):
        raise Recusado("Tag inválida: %r (esperado vX.Y.Z)." % tag)
    chave_publica_de(chave_privada)  # antes de baixar: chave errada nem começa
    instalador_nome = atualizacoes.nome_instalador(tag)

    print("0/6 conferindo o commit da tag")
    commit = commit_confirmado(tag, capturar, confirmar)

    print("1/6 baixando o rascunho %s" % tag)
    rodar(["gh", "release", "download", tag, "--repo", REPO, "--dir", str(pasta),
           "--pattern", instalador_nome, "--pattern", atualizacoes.SOMAS])  # fmt: skip

    print("2/6 conferindo o atestado de origem")
    rodar(["gh", "attestation", "verify", str(pasta / instalador_nome), "--repo", REPO,
           "--signer-workflow", WORKFLOW, "--source-ref", "refs/tags/" + tag, "--source-digest", commit,
           "--deny-self-hosted-runners"])  # fmt: skip

    print("3/6 conferindo o SHA256SUMS.txt")
    conferir_pasta(pasta, tag)

    somas = pasta / atualizacoes.SOMAS
    sig = pasta / atualizacoes.ASSINATURA
    print("4/6 assinando (o ssh-keygen pede a senha da chave)")
    # Pendrive em FAT32/exFAT não guarda permissões, e o ssh-keygen recusa chave "aberta para todos".
    # Uma cópia vai para uma pasta temporária do usuário, com permissão só para ele, é usada
    # só para assinar e é apagada logo depois, dê certo ou não. A chave continua com senha.
    copia = pasta / "chave"
    copia.mkdir()
    try:
        temporaria = copia / chave_privada.name
        shutil.copyfile(chave_privada, temporaria)  # copia só o conteúdo; as permissões vêm da pasta
        restringir(temporaria)  # e a herança da pasta pode ter algo que o ssh-keygen recusa
        shutil.copyfile(chave_privada.with_name(chave_privada.name + ".pub"), copia / (chave_privada.name + ".pub"))
        rodar([keygen, "-Y", "sign", "-f", str(temporaria), "-n", assinatura.NAMESPACE, str(somas)])
    finally:
        shutil.rmtree(copia, ignore_errors=True)

    print("5/6 conferindo a assinatura com o código do app")
    if not sig.is_file() or not assinatura.conferir(somas.read_bytes(), sig.read_bytes()):
        raise Recusado("A assinatura gerada não confere com a chave do app. Nada foi enviado.")

    print("6/6 enviando %s para o rascunho" % sig.name)
    rodar(["gh", "release", "upload", tag, str(sig), "--repo", REPO])
    return sig


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    keygen = ssh_keygen()
    if shutil.which("gh") is None or keygen is None:
        print("Faltam o GitHub CLI (gh) ou o ssh-keygen (Cliente OpenSSH do Windows). Veja docs/ASSINATURA.md.")
        return 1
    tag, chave = argv[0], Path(argv[1]).expanduser()
    with tempfile.TemporaryDirectory(prefix="bestafera-release-") as pasta:
        try:
            assinar(tag, chave, Path(pasta), keygen=keygen)
        except (Recusado, ValueError, OSError, subprocess.CalledProcessError) as e:
            print("RECUSADO:", e)
            return 1
    print("Pronto. Confira o rascunho no GitHub e publique a release à mão.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
