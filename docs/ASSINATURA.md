# Assinatura das releases

O atualizador do app só abre um instalador listado num `SHA256SUMS.txt` **assinado pela chave do
mantenedor**. A chave pública está fixa no código (`CHAVES_DE_RELEASE` em
`src/bestafera_modmanager/nucleo/assinatura.py`); a privada fica só no PC do mantenedor, nunca no GitHub.

## Por que

Até a 0.2.1 o app conferia o SHA-256 que o GitHub publica do instalador contra o `SHA256SUMS.txt` da
release. As duas coisas saem do mesmo lugar: quem conseguir subir arquivos na release (conta ou token do
mantenedor vazado) troca o instalador e o `SHA256SUMS.txt` juntos, e o app instalaria o arquivo falso em
todo mundo que clicasse em "Atualizar agora". A assinatura acrescenta uma coisa que o atacante não tem.

Opções avaliadas (dezembro de 2026):

| Opção | Protege se a conta do GitHub for tomada? | Custo e dependências | Decisão |
|---|---|---|---|
| Assinatura offline Ed25519 (`ssh-keygen -Y sign`) | Sim: a chave não está no GitHub | Grátis; `ssh-keygen` já vem no Windows; verificação em Python puro, sem biblioteca nova | **Escolhida** |
| Atestado de origem (Sigstore) conferido pelo app | Não: quem toma a conta roda o próprio workflow e gera atestado válido | Exigiria `sigstore`/`cryptography` e acessar servidores fora do GitHub (TUF, Rekor), o que quebra a regra "só GitHub" | Continua no build; o mantenedor confere antes de assinar |
| Authenticode (SignPath Foundation, Azure Artifact Signing) | Depende do fluxo de aprovação do serviço | Aprovação externa (SignPath) ou validação de identidade restrita a alguns países (Azure) | Pode vir depois, por cima, para tirar o aviso do SmartScreen |

## Gerar a chave (uma vez)

No PowerShell do Windows. Se aparecer "ssh-keygen não é reconhecido", ative o Cliente OpenSSH uma vez
(PowerShell como administrador: `Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0`, ou
Configurações > Sistema > Recursos opcionais > "Cliente OpenSSH") e abra o terminal de novo.

```powershell
mkdir $HOME\bestafera-chave-release
ssh-keygen -t ed25519 -C "BestaFera-ModManager release" -f $HOME\bestafera-chave-release\release_ed25519
```

- Use uma senha forte e guarde-a num gerenciador de senhas. Sem ela, a chave não serve para nada.
- **A chave fica fora do PC.** Copie `release_ed25519` e `release_ed25519.pub` para dois pendrives (um
  de uso, outro guardado como reserva), apague a pasta do PC e esvazie a lixeira. Um vírus no PC pode
  copiar a chave e gravar a senha; no pendrive ela só fica exposta nos minutos em que você assina.
- Nunca em nuvem comum, e-mail, chat ou GitHub, nem em nenhum serviço automático (CI, bots, agentes de
  IA). Quem assina é sempre uma pessoa com o pendrive na mão.
- Perder a chave não quebra nada, mas obriga a trocar de chave (veja abaixo).
- Use essa chave só para isso. Não reaproveite a chave do SSH ou de assinar commits.
- A linha de `release_ed25519.pub` vai para `CHAVES_DE_RELEASE`. Com a tupla vazia o atualizador fica
  desligado (falha fechado) e manda o usuário para a página da release.

## A cada release

1. Revise o que entra na versão e crie a tag `vX.Y.Z` **no seu clone** (`git tag vX.Y.Z` e
   `git push origin vX.Y.Z`). O workflow `release.yml` gera o rascunho com o instalador e o `SHA256SUMS.txt`.
2. Com o [GitHub CLI](https://cli.github.com/) logado (`gh auth login`), rode da raiz do seu clone:

   ```powershell
   python ferramentas/assinar_release.py vX.Y.Z E:\release_ed25519
   ```

   O script mostra o commit da tag no seu clone e confere que é o mesmo da tag no GitHub (se alguém moveu
   a tag, ele para), pede a sua confirmação, baixa os arquivos do rascunho, confere o atestado de origem
   (workflow `release.yml`, tag `vX.Y.Z`, **aquele commit**, runner do GitHub), confere os hashes, assina com o `ssh-keygen` (ele pede a senha), confere a
   assinatura com o código do app e só então sobe o `SHA256SUMS.txt.sig` para o rascunho. Qualquer
   divergência para tudo antes de assinar ou de enviar.
   Troque `E:` pela letra do pendrive. O `.pub` tem de estar ao lado da chave. Pendrive em FAT32/exFAT
   não guarda permissões e o `ssh-keygen` recusa a chave lá ("UNPROTECTED PRIVATE KEY FILE"); por isso o
   script assina com uma cópia numa pasta temporária sua e apaga a cópia logo depois.
3. Tire o pendrive. Abra o rascunho no GitHub, confira que tem `SHA256SUMS.txt.sig` e publique à mão.

Sem o script, o mesmo à mão (no `cmd`, porque o PowerShell não tem `<`):

```bat
git rev-parse vX.Y.Z^^{commit}
gh api repos/NegativoPai/BestaFera-ModManager/commits/vX.Y.Z --jq .sha
rem os dois têm de ser iguais e ser o commit que você revisou; use-o como <commit> abaixo
gh release download vX.Y.Z --repo NegativoPai/BestaFera-ModManager --pattern "*Setup.exe" --pattern SHA256SUMS.txt
gh attestation verify BestaFera-ModManager-X.Y.Z-Setup.exe --repo NegativoPai/BestaFera-ModManager --signer-workflow NegativoPai/BestaFera-ModManager/.github/workflows/release.yml --source-ref refs/tags/vX.Y.Z --source-digest <commit> --deny-self-hosted-runners
certutil -hashfile BestaFera-ModManager-X.Y.Z-Setup.exe SHA256
type SHA256SUMS.txt
ssh-keygen -Y sign -f E:\release_ed25519 -n bestafera-modmanager-release SHA256SUMS.txt
gh release upload vX.Y.Z SHA256SUMS.txt.sig --repo NegativoPai/BestaFera-ModManager
```

## Conferir uma release (qualquer pessoa)

Crie um arquivo `allowed_signers` com uma linha (a chave é a de `CHAVES_DE_RELEASE`):

```
NegativoPai namespaces="bestafera-modmanager-release" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAILXlhv14QChIWqZcmpwgJdDxGrrMhUu31/UwkSYaiK6f
```

e rode no `cmd`, na pasta com os arquivos da release:

```bat
ssh-keygen -Y verify -f allowed_signers -I NegativoPai -n bestafera-modmanager-release -s SHA256SUMS.txt.sig < SHA256SUMS.txt
```

## Formato e regras do app

- Formato SSHSIG do OpenSSH, chave `ssh-ed25519`, hash `sha512`, namespace `bestafera-modmanager-release`.
  Uma assinatura da mesma chave feita para outra coisa (outro namespace) não vale.
- A chave que vem dentro da assinatura não é confiada: tem de ser igual, byte a byte, a uma de
  `CHAVES_DE_RELEASE`. Campo a mais, versão diferente, campo reservado preenchido: recusado.
- Ed25519 conferido em Python puro (`infra/ed25519.py`, RFC 8032) com as checagens estritas: S < L,
  pontos com codificação canônica, chave de ordem pequena recusada. Testado com os vetores da RFC, com
  assinaturas reais do `ssh-keygen` e, onde a `cryptography` estiver instalada, contra o OpenSSL.
- A assinatura é conferida nos bytes exatos baixados, antes de ler o `SHA256SUMS.txt`. Depois vêm as
  checagens que já existiam: hash do GitHub igual ao do arquivo assinado, hash e tamanho do download, e
  hash de novo antes de abrir.

## Trocar de chave

- **Troca planejada:** gere a chave nova, ponha as duas em `CHAVES_DE_RELEASE`, publique uma versão
  assinada com a antiga. Quando a maioria tiver atualizado, tire a antiga numa versão assinada pela nova.
- **Chave perdida (sem vazamento):** quem está numa versão que só conhece a chave perdida não consegue
  mais se atualizar pelo app. Publique a versão com a chave nova e avise nas notas para baixar pelo GitHub
  uma vez.
- **Chave vazada:** pare de publicar, gere chave nova, publique uma versão que confie **só** na nova e
  avise em destaque (README, notas, Security Advisory) para todos baixarem pelo GitHub e conferirem.
  Versões antigas do app continuariam aceitando assinaturas da chave vazada.

## O que isto não cobre

- Um PC do mantenedor comprometido no momento de assinar. Por isso a chave tem senha e fica no pendrive,
  e o script confere o atestado de origem antes de assinar: ele só assina o build público do commit
  que o mantenedor confirmou.
- Código malicioso que o próprio mantenedor deixou entrar sem perceber (por exemplo, um commit empurrado
  por quem tomou a conta e que ninguém revisou). A assinatura prova que o mantenedor aprovou aquele
  commit, não que ele está livre de problemas; por isso o script mostra o commit e pede confirmação.
- Alguém esconder uma versão nova (mostrar a antiga como "mais recente"). O app nunca volta de versão,
  então o pior caso é ficar sem aviso de atualização.
- Quem está na 0.2.1 ou antes: essas versões ainda conferem só o SHA-256. A exigência de assinatura vale
  a partir da primeira versão que traz este código.
