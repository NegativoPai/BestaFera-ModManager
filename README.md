<p align="center"><img src="docs/assets/banner.png" alt="BestaFera Mod Manager: safety-first mod manager for Windows games" width="100%"></p>

# BestaFera Mod Manager

A transparent, safety-first mod manager for Windows games, by **NegativoPai**. It is built to support many games; the first ones are the RE Engine titles that REFramework supports: Resident Evil 2, 3, 4, 7, Village and Requiem, Devil May Cry 5, Street Fighter 6, Monster Hunter Rise, Wilds and Stories 3, Dragon's Dogma 2, Dead Rising Deluxe Remaster, Ghosts 'n Goblins Resurrection, Apollo Justice: Ace Attorney Trilogy, Kunitsu-Gami, Onimusha 2, Onimusha: Way of the Sword and Mega Man Star Force Legacy Collection. Outside RE Engine, Cyberpunk 2077 is supported with `.archive` mods and script mods, and the app installs RED4ext, redscript, ArchiveXL, TweakXL and Codeware from their official releases (REDmod not yet; Cyber Engine Tweaks is on hold while Windows Defender flags version 1.39.2 and the maintainers have not answered).

**[Website](https://negativopai.github.io/BestaFera-ModManager/)** · **[Português](#português)** · English below

- **Nothing changes until you review it.** Ticking a mod only schedules it. "Review and apply" shows every file that will be written, which originals get backed up, which files are code (DLL and Lua, with SHA-256), and only then applies.
- **Everything is reversible.** Every replaced original is backed up and verified by hash before it is restored. "Restore original game" undoes everything at once. An interrupted install is rolled back automatically.
- **Verified game tools.** When a game needs an extra tool to run mods (like REFramework on RE Engine), it is downloaded only from the official source, over HTTPS, and installed only if the SHA-256 matches the published one. A file you pick yourself is compared against the official releases first.
- **Mod packages are checked.** Windows programs and scripts are refused, zip bombs are stopped, nothing can be written outside the game folder, and DLLs require explicit confirmation.
- **No telemetry.** The app only goes online when you ask (downloading a game tool, checking for or downloading updates), and only to GitHub. The Activity tab records everything it did.
- **Updates from inside the app.** When a new version is out, it shows what's new and, if you click Update, downloads the installer, checks the maintainer's signature and the SHA-256 and reopens on the new version. Mods, backups and settings stay put.
- **No leftovers.** Uninstalling asks whether to restore your games or keep the mods, then removes the program, the shortcuts and the data folder.
- **Plays nice with other managers.** Mods installed by another manager or by hand are detected and never overwritten without a backup.
- Categories (scripts, models, textures, sounds, text), one-click install and uninstall per mod, packages with modinfo.ini (works with mods made for Fluffy Mod Manager), profiles, "Undo last apply", "Update all" (a new version is recognized even with a different file name, Nexus style included), "Verify mod files" by SHA-256, diagnostics with one-click fixes, accent color and interface size, Steam, Game Pass, Epic and GOG detection, English, Brazilian Portuguese and Latin American Spanish.

## Install

Download `BestaFera-ModManager-x.y.z-Setup.exe` from [Releases](../../releases). It installs for your user only and never asks for administrator rights. Each release is built by GitHub Actions from this source code and ships with `SHA256SUMS.txt`, signed by the maintainer (`SHA256SUMS.txt.sig`, see [docs/ASSINATURA.md](docs/ASSINATURA.md)), and a build provenance attestation:

```
gh attestation verify BestaFera-ModManager-x.y.z-Setup.exe --repo NegativoPai/BestaFera-ModManager
```

## Build from source

```
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
python -m pytest -q
python -m bestafera_modmanager
```

`GERAR EXE.bat` builds the `.exe`; `GERAR INSTALADOR.bat` also builds the installer. If Inno Setup is missing it asks to install it with winget and removes it again at the end. Architecture and security rules: [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

## Open source, and you are welcome to help

This project is open source under the MIT license. You are free to use it, study it, change it, fork it and share it. Bug reports, translations, new game definitions, code and reviews are all welcome, from anyone, with no permission needed to start. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request: it explains how to set up the project, run the checks and which security rules are not negotiable. Security problems are reported privately, as explained in [SECURITY.md](SECURITY.md). Everyone here follows the [code of conduct](CODE_OF_CONDUCT.md), and forks are welcome under MIT, but the name and logo are not part of the license: see [TRADEMARK.md](TRADEMARK.md).

## How this project is made (AI transparency)

You deserve to know how the code you are running or contributing to was written:

- **The code was written with heavy assistance from AI** (Claude, by Anthropic). NegativoPai directs the project, makes the design and security decisions, reviews the changes and tests every release on real games (Resident Evil 3 on Steam and Game Pass).
- **AI output is not trusted blindly.** Every change goes through the automated test suite (installation, rollback, zip bombs, path tricks, REFramework verification and more), the linter, and security reviews in which a separate reviewer tries to break the code with proof-of-concept attacks. Findings are fixed and turned into regression tests.
- **Mistakes are still possible.** If something looks wrong, unsafe or overly complex, please open an issue. Pointing it out is a contribution.
- Contributors may use AI tools too. Just say so in the pull request and make sure you understand and have tested what you submit.

## License

MIT. Uses third-party tools such as [REFramework](https://github.com/praydog/REFramework) by praydog (MIT), and Qt for Python (LGPL). Not affiliated with any game company.

---

## Português

Gerenciador de mods para jogos de Windows, transparente e com segurança em primeiro lugar. Foi feito para suportar vários jogos; os primeiros são os jogos da RE Engine que o REFramework suporta: Resident Evil 2, 3, 4, 7, Village e Requiem, Devil May Cry 5, Street Fighter 6, Monster Hunter Rise, Wilds e Stories 3, Dragon's Dogma 2, Dead Rising Deluxe Remaster, Ghosts 'n Goblins Resurrection, Apollo Justice: Ace Attorney Trilogy, Kunitsu-Gami, Onimusha 2, Onimusha: Way of the Sword e Mega Man Star Force Legacy Collection. Fora da RE Engine, o Cyberpunk 2077 é suportado com mods `.archive` e mods de script, e o app instala RED4ext, redscript, ArchiveXL, TweakXL e Codeware das releases oficiais (REDmod ainda não; o Cyber Engine Tweaks está suspenso enquanto o Windows Defender acusa a versão 1.39.2 e os mantenedores não respondem).

- **Nada muda sem você revisar.** Marcar um mod só agenda. "Revisar e aplicar" mostra cada arquivo que será gravado, quais originais vão para o backup e quais arquivos são código (DLL e Lua, com SHA-256). Só então aplica.
- **Tudo tem volta.** Todo original substituído ganha backup, conferido por hash antes de voltar. "Restaurar jogo original" desfaz tudo de uma vez. Instalação interrompida é desfeita sozinha.
- **Ferramentas de jogo conferidas.** Quando um jogo precisa de uma ferramenta extra para rodar mods (como o REFramework na RE Engine), ela é baixada só da fonte oficial, por HTTPS, e instalada só se o SHA-256 bater com o publicado. Um arquivo escolhido por você é comparado com as releases oficiais antes.
- **Pacotes de mod conferidos.** Programas e scripts do Windows são recusados, zip bomba é barrado, nada é gravado fora da pasta do jogo e DLL exige confirmação.
- **Sem telemetria.** Só usa a internet quando você pede (baixar uma ferramenta de jogo, procurar ou baixar atualizações), e só no GitHub. A aba Atividade registra tudo o que ele fez.
- **Atualiza por dentro do app.** Quando sai versão nova, ele mostra as novidades e, se você clicar em Atualizar, baixa o instalador, confere a assinatura do mantenedor e o SHA-256 e abre de novo na versão nova. Mods, backups e configurações continuam como estão.
- **Sem resto no PC.** Ao desinstalar, ele pergunta se devolve os jogos ao original ou mantém os mods, e depois apaga o programa, os atalhos e a pasta de dados.
- **Convive com outros gerenciadores.** Mods instalados por outro gerenciador ou à mão são reconhecidos e nunca substituídos sem backup.
- Categorias (scripts, modelos, texturas, sons, textos), instalar e desinstalar cada mod com um clique, pacotes com modinfo.ini (funciona com mods feitos para o Fluffy Mod Manager), perfis, "Desfazer última aplicação", "Atualizar todos" (a versão nova é reconhecida mesmo com outro nome de arquivo, inclusive no padrão do Nexus), "Conferir arquivos dos mods" pelo SHA-256, diagnóstico com correção em um clique, cor de destaque e tamanho da interface, detecção na Steam, no Game Pass, na Epic e no GOG, português, inglês e espanhol.

**Instalar:** baixe o `BestaFera-ModManager-x.y.z-Setup.exe` em [Releases](../../releases). Instala só para o seu usuário, sem pedir administrador. Cada release é gerada pelo GitHub Actions a partir deste código, com `SHA256SUMS.txt` assinado pelo mantenedor (`SHA256SUMS.txt.sig`, veja [docs/ASSINATURA.md](docs/ASSINATURA.md)) e atestado de origem (comando acima).

**Gerar do código:** `GERAR EXE.bat` gera o `.exe` numa venv local; `GERAR INSTALADOR.bat` gera também o instalador. Se o Inno Setup não estiver instalado, ele pergunta se pode instalar pelo winget e remove de novo no final. A arquitetura e as regras de segurança estão em [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

**Seus dados** ficam em `%LOCALAPPDATA%\BestaFera Mod Manager` (backups, biblioteca, atividade, logs). O desinstalador apaga essa pasta depois de cuidar dos jogos. Ela só fica se algum jogo não puder ser restaurado naquela hora, e aí ele avisa.

### Código aberto: quem quiser ajudar tem liberdade

O projeto é de código aberto, sob a licença MIT. Você pode usar, estudar, alterar, fazer fork e distribuir. Relatos de bug, traduções, definições de novos jogos, código e revisões são bem-vindos, de qualquer pessoa, sem precisar pedir permissão para começar. Antes de abrir um pull request, leia o [CONTRIBUTING.md](CONTRIBUTING.md): ele explica como montar o ambiente, rodar as verificações e quais regras de segurança não se negociam. Falhas de segurança são relatadas em particular, como explica o [SECURITY.md](SECURITY.md). Todo mundo aqui segue o [código de conduta](CODE_OF_CONDUCT.md), e forks são bem-vindos sob a MIT, mas o nome e a logo não fazem parte da licença: veja o [TRADEMARK.md](TRADEMARK.md).

### Como o projeto é feito (transparência sobre IA)

Você tem o direito de saber como foi escrito o código que está rodando ou ajudando a melhorar:

- **O código foi escrito com bastante ajuda de IA** (Claude, da Anthropic). O NegativoPai conduz o projeto, toma as decisões de design e de segurança, revisa as mudanças e testa cada versão em jogos de verdade (Resident Evil 3 na Steam e no Game Pass).
- **O que a IA gera não é aceito no escuro.** Toda mudança passa pela bateria de testes automáticos (instalação, desfazer, zip bomba, truques de caminho, conferência do REFramework e mais), pelo linter e por revisões de segurança em que um revisor separado tenta quebrar o código com ataques de prova de conceito. O que aparece é corrigido e vira teste de regressão.
- **Ainda pode haver erros.** Se algo parecer errado, inseguro ou complicado demais, abra uma issue. Apontar o problema já é contribuir.
- Quem contribui também pode usar IA. Só avise no pull request e garanta que entende e testou o que está enviando.
