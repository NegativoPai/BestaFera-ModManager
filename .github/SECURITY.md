# Security / Segurança

**[English](#english)** · **[Português](#português)**

---

## English

BestaFera Mod Manager changes files inside your games, so security problems matter. Thank you for reporting them responsibly.

### How to report

**Please do not open a public issue.** Use GitHub's private reporting instead:

1. Open the **Security** tab of this repository.
2. Click **Report a vulnerability**.
3. Describe the problem, the version, and how to reproduce it. A small example package (zip) that triggers it helps a lot.

Only the maintainer sees the report. Reports can be written in English or Portuguese.

### What counts

Anything that breaks the app's safety promises, for example:

- a mod package that writes outside the game folder, overwrites files without a backup, or slips a blocked file type (`.exe`, `.bat`, `.ps1`, `.lnk`...) past the checks;
- a way to install a DLL without the extra confirmation, or to make the preview show something different from what gets installed;
- a downloaded game tool (such as REFramework) installed without the SHA-256 matching the published one, or shown as "verified" when it isn't;
- the in-app updater opening an installer that doesn't match the SHA-256 published in the release, that isn't listed in a `SHA256SUMS.txt` signed by the maintainer's key (see [docs/ASSINATURA.md](../docs/ASSINATURA.md)), or installing an older version;
- the app reaching any address outside the allowed list (only GitHub, over HTTPS);
- mod or internet text being interpreted as HTML or a link to a site outside the allowed list;
- the uninstaller deleting something outside the program and its own data folder;
- any leak of personal data. The app has no telemetry and must never send anything about the user.

A mod that is malicious **by itself** (for example a DLL the user knowingly confirmed) is not a vulnerability in the app, but a way to hide that from the user is.

### What to expect

This is an open source project maintained by one person in their free time. Reports are read as soon as possible, fixes for confirmed issues get priority over everything else, and you will be credited in the release notes if you want.

Only the latest release receives security fixes.

---

## Português

O BestaFera Mod Manager mexe nos arquivos dos seus jogos, então problema de segurança é coisa séria. Obrigado por relatar com responsabilidade.

### Como relatar

**Por favor, não abra uma issue pública.** Use o relato privado do GitHub:

1. Abra a aba **Security** deste repositório.
2. Clique em **Report a vulnerability**.
3. Descreva o problema, a versão e como reproduzir. Um pacote (zip) de exemplo que mostre o problema ajuda muito.

Só o mantenedor vê o relato. Pode escrever em português ou em inglês.

### O que conta

Qualquer coisa que quebre as promessas de segurança do app, por exemplo:

- um pacote de mod que grava fora da pasta do jogo, sobrescreve arquivo sem backup ou passa um tipo bloqueado (`.exe`, `.bat`, `.ps1`, `.lnk`...) pelas verificações;
- um jeito de instalar DLL sem a confirmação extra, ou de fazer a prévia mostrar algo diferente do que é instalado;
- uma ferramenta de jogo baixada (como o REFramework) instalada sem o SHA-256 bater com o publicado, ou marcada como "conferida" sem estar;
- o atualizador do app abrir um instalador que não bate com o SHA-256 publicado na release, que não está num `SHA256SUMS.txt` assinado pela chave do mantenedor (veja [docs/ASSINATURA.md](../docs/ASSINATURA.md)), ou instalar uma versão mais antiga;
- o app acessar qualquer endereço fora da lista permitida (só GitHub, por HTTPS);
- texto vindo de mod ou da internet sendo interpretado como HTML, ou como link para um site fora da lista permitida;
- o desinstalador apagar algo fora do programa e da própria pasta de dados;
- qualquer vazamento de dado pessoal. O app não tem telemetria e nunca pode enviar nada sobre o usuário.

Um mod malicioso **por si só** (por exemplo, uma DLL que o usuário confirmou sabendo) não é falha do app, mas um jeito de esconder isso do usuário é.

### O que esperar

É um projeto de código aberto mantido por uma pessoa, no tempo livre. Os relatos são lidos assim que possível, a correção de um problema confirmado tem prioridade sobre todo o resto, e você recebe o crédito nas notas da versão, se quiser.

Só a versão mais recente recebe correções de segurança.
