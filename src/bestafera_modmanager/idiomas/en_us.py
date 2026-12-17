"""English (US). Chave: o texto em português exatamente como aparece no código.

Gerado a partir do código e revisado à mão. O teste tests/test_i18n.py acusa texto novo sem
tradução, tradução sobrando e campos {x} diferentes do português.
"""

TEXTOS: dict[str, str] = {
    '.pak de mod (o nome no jogo aparece ao lado)':
        'mod .pak (its name in the game is shown next to it)',
    'Há mods em .pak na pasta pak_mods, e quem carrega essa pasta é o REFramework.':
        'There are .pak mods in the pak_mods folder, and REFramework is what loads that folder.',
    'Mod em .pak no lugar antigo':
        '.pak mod in the old location',
    'Os mods em .pak estão em pak_mods, mas a opção que carrega essa pasta está desligada. No jogo, abra o menu do REFramework (Insert), PAK Directory Loading, marque Enable e reinicie o jogo.':
        'The .pak mods are in pak_mods, but the option that loads that folder is off. In the game, open the REFramework menu (Insert), PAK Directory Loading, check Enable and restart the game.',
    'REFramework com a pasta pak_mods desligada':
        'REFramework with the pak_mods folder turned off',
    '{lista} foi instalado como patch numerado na pasta do jogo, e neste jogo ele pode não carregar. Desinstale e instale o mod de novo: ele vai para a pasta pak_mods, que o REFramework carrega.':
        '{lista} was installed as a numbered patch in the game folder, and in this game it may not load. Uninstall and install the mod again: it will go to the pak_mods folder, which REFramework loads.',
    ' (pasta do jogo não existe mais)':
        ' (the game folder no longer exists)',
    '%d/%m/%Y %H:%M':
        '%m/%d/%Y %I:%M %p',
    "'{nome}' está comprimido de um jeito anormal (possível zip bomba). Nada foi extraído.":
        "'{nome}' is compressed in an abnormal way (possible zip bomb). Nothing was extracted.",
    "'{nome}' é maior do que o zip declara. Nada foi instalado.":
        "'{nome}' is larger than the zip declares. Nothing was installed.",
    '(recomendado)':
        '(recommended)',
    '(vazio)':
        '(empty)',
    '... e mais {n}.':
        '... and {n} more.',
    '1. Só baixa dos repositórios oficiais do praydog no GitHub, por HTTPS.\n2. Confere o SHA-256 do arquivo com o que o GitHub publicou para aquela release.\n3. Confere que o zip só tem arquivos do REFramework.\n4. Instala com backup: desinstalar devolve o que havia antes.':
        "1. It only downloads from praydog's official repositories on GitHub, over HTTPS.\n2. It checks the file's SHA-256 against what GitHub published for that release.\n3. It checks that the zip only contains REFramework files.\n4. It installs with a backup: uninstalling restores what was there before.",
    'A assinatura do SHA256SUMS.txt não confere com a chave do mantenedor: esta release pode ter sido adulterada. Atualização cancelada. Não instale esta versão por fora e avise o mantenedor na aba Security do GitHub.':
        "The signature of SHA256SUMS.txt doesn't match the maintainer's key: this release may have been tampered with. Update canceled. Don't install this version manually, and report it to the maintainer in the Security tab on GitHub.",
    'A logo não muda: ela é neutra de propósito, para combinar com qualquer cor.':
        "The logo doesn't change: it's neutral on purpose, so it fits any color.",
    'A pasta do jogo aceita escrita':
        'The game folder is writable',
    'A pasta do jogo está bloqueada para escrita':
        'The game folder is blocked for writing',
    'A pasta passa de {gb} GB. Isso não parece um mod.':
        "The folder is over {gb} GB. This doesn't look like a mod.",
    'A pasta tem arquivos demais ({n}). Isso não parece um mod.':
        "The folder has too many files ({n}). This doesn't look like a mod.",
    "A pasta tem um atalho de sistema (link) em '{nome}'. Por segurança, importe um .zip ou copie os arquivos de verdade.":
        "The folder has a system shortcut (link) at '{nome}'. For safety, import a .zip or copy the actual files.",
    'A release {versao} de github.com/{repo} não publicou o SHA-256 do zip. Sem ele o Mod Manager não instala o framework.':
        "Release {versao} on github.com/{repo} did not publish the zip's SHA-256. Without it, the Mod Manager does not install the framework.",
    'Outro arquivo com o mesmo nome ({nome}) já entrou neste lote. Renomeie um deles e importe de novo.':
        'Another file with the same name ({nome}) is already in this batch. Rename one of them and import again.',
    'O GitHub respondeu num formato inesperado. Tente de novo mais tarde.':
        'GitHub answered in an unexpected format. Try again later.',
    'A release {versao} de github.com/{repo} não tem o zip esperado. Arquivos da release: {lista}':
        'Release {versao} on github.com/{repo} does not have the expected zip. Files in the release: {lista}',
    'A versão antiga não saiu por completo; nada foi instalado. {avisos}':
        'The old version was not fully removed; nothing was installed. {avisos}',
    'ATENÇÃO: {motivo}\n\nO dinput8.dll roda dentro do jogo com as mesmas permissões dele. Só instale se você sabe de onde veio este arquivo.':
        'WARNING: {motivo}\n\ndinput8.dll runs inside the game with the same permissions as the game. Only install it if you know where this file came from.',
    'Abre o desinstalador do Windows. Antes de apagar o programa, ele pergunta se você quer devolver os jogos ao original ou manter os mods instalados.':
        'Opens the Windows uninstaller. Before removing the program, it asks whether you want to restore your games to the original or keep the mods installed.',
    'Abrindo {jogo}...':
        'Launching {jogo}...',
    'Abrir logs':
        'Open logs',
    'Abrir o jogo só funciona no Windows.':
        'Launching the game only works on Windows.',
    'Abrir pasta de dados':
        'Open data folder',
    'Abrir pasta do jogo':
        'Open game folder',
    'Abrir pasta do pacote':
        'Open package folder',
    'Acha seus jogos':
        'Finds your games',
    'Addon de {base}':
        'Addon for {base}',
    'Addon não encontrado na biblioteca: {chave}. Importe o pacote de novo.':
        'Addon not found in the library: {chave}. Import the package again.',
    'Adicionando jogo...':
        'Adding game...',
    'Adicionar pasta...':
        'Add folder...',
    'Agora não':
        'Not now',
    'Ainda não há nada para desfazer neste jogo.':
        'There is nothing to undo in this game yet.',
    'Alguns mods não foram importados':
        'Some mods were not imported',
    'Ao abrir, consultar o GitHub se saiu uma versão nova (só avisa, nunca baixa sozinho)':
        'On startup, check GitHub for a new version (it only notifies, it never downloads by itself)',
    'Ao jogar':
        'When playing',
    'Apagando...':
        'Deleting...',
    'Apagar':
        'Delete',
    "Apagar o perfil '{nome}'? Os mods instalados não mudam.":
        "Delete the profile '{nome}'? Installed mods don't change.",
    'Apagar pacotes sem uso...':
        'Delete unused packages...',
    'Apagar perfil':
        'Delete profile',
    'Apagar tudo mesmo assim':
        'Delete everything anyway',
    'Apagar {n} pacote sem uso e liberar {tamanho}? Nenhum jogo é alterado; para usá-lo de novo, importe o arquivo outra vez.':
        'Delete {n} unused package and free {tamanho}? No game is changed; to use it again, import the file again.',
    'Apagar {n} pacotes sem uso e liberar {tamanho}? Nenhum jogo é alterado; para usar um deles de novo, importe o arquivo outra vez.':
        'Delete {n} unused packages and free {tamanho}? No game is changed; to use one of them again, import the file again.',
    'Aparência':
        'Appearance',
    'Aplica os ajustes de r6/tweaks (.yaml e .tweak).':
        'Applies the tweaks in r6/tweaks (.yaml and .tweak).',
    'Aplicado: {lista}':
        'Applied: {lista}',
    'Aplicando mudanças...':
        'Applying changes...',
    'Aplicar':
        'Apply',
    'Aplicar perfil...':
        'Apply profile...',
    'Aplicar um perfil desinstala o que sobra e instala o que falta, sempre com prévia.':
        "Applying a profile uninstalls what's extra and installs what's missing, always with a preview.",
    'Aplicar {n} mudança':
        'Apply {n} change',
    'Aplicar {n} mudanças':
        'Apply {n} changes',
    'Arquivo':
        'File',
    'Arquivo não encontrado: {caminho}':
        'File not found: {caminho}',
    'Arquivos .zip...':
        '.zip files...',
    'Arquivos dos mods no lugar':
        'Mod files are in place',
    'Arquivos soltos (natives) liberados':
        'Loose files (natives) enabled',
    'Arquivos soltos desligados no REFramework':
        'Loose files are disabled in REFramework',
    'Atenção':
        'Warning',
    'Atividade':
        'Activity',
    'Atualizar':
        'Update',
    'Atualizar agora':
        'Update now',
    'Atualizar para {versao}':
        'Update to {versao}',
    'Atualizar todos ({n})...':
        'Update all ({n})...',
    'Atualizar todos...':
        'Update all...',
    'Atualizar...':
        'Update...',
    'Atualização do Mod Manager':
        'Mod Manager update',
    'Atualizações costumam quebrar o REFramework e mods de script. Se der erro, instale o REFramework mais novo. Marque como visto para parar este aviso.':
        'Updates often break REFramework and script mods. If you get errors, install the latest REFramework. Mark as seen to stop this warning.',
    'Atualizações costumam quebrar os frameworks e os mods de script. Se der erro, atualize os frameworks pela aba Frameworks. Marque como visto para parar este aviso.':
        'Updates often break frameworks and script mods. If something fails, update the frameworks in the Frameworks tab. Mark as seen to stop this warning.',
    'Atualizações do Mod Manager':
        'Mod Manager updates',
    'Atualizações podem quebrar mods. Se der erro, procure versões novas deles. Marque como visto.':
        'Updates can break mods. If something fails, look for new versions of them. Mark as seen.',
    'Automática (pelos arquivos)':
        'Automatic (from the files)',
    'Autor':
        'Author',
    'Avançado':
        'Advanced',
    'Avisos:':
        'Warnings:',
    'Azul-gelo':
        'Ice blue',
    'Backup de tudo':
        'Backup of everything',
    'Baixando a versão {v}...':
        'Downloading version {v}...',
    'Baixando {nome}...':
        'Downloading {nome}...',
    'Baixou e instalou o REFramework {versao} de github.com/{repo} (SHA-256 {sha}, {conferido})':
        'Downloaded and installed REFramework {versao} from github.com/{repo} (SHA-256 {sha}, {conferido})',
    'Baixou e instalou {nome} {versao} de github.com/{repo} (SHA-256 {sha}, conferido com o publicado)':
        'Downloaded and installed {nome} {versao} from github.com/{repo} (SHA-256 {sha}, checked against the published one)',
    'Bem-vindo':
        'Welcome',
    'Bem-vindo ao BestaFera Mod Manager':
        'Welcome to BestaFera Mod Manager',
    'BestaFera Mod Manager {versao}, por NegativoPai. Código aberto, licença GPLv3.':
        'BestaFera Mod Manager {versao}, by NegativoPai. Open source, GPLv3 license.',
    'Biblioteca que muitos mods de redscript pedem.':
        'Library that many redscript mods require.',
    'Buscar de novo':
        'Search again',
    'Buscar por nome ou autor':
        'Search by name or author',
    'Calculando...':
        'Calculating...',
    'Caminho inválido no pacote: {caminho}':
        'Invalid path in the package: {caminho}',
    'Caminho sai da pasta permitida: {caminho}':
        'Path leaves the allowed folder: {caminho}',
    'Cancelando...':
        'Canceling...',
    'Cancelar':
        'Cancel',
    'Carrega os plugins em DLL (red4ext/plugins). Base do ArchiveXL, TweakXL e Codeware.':
        'Loads DLL plugins (red4ext/plugins). Required by ArchiveXL, TweakXL and Codeware.',
    'Carregando mods...':
        'Loading mods...',
    'Categoria':
        'Category',
    'Cinza':
        'Gray',
    'Clique em Procurar jogos ou em Adicionar pasta.':
        'Click Find games or Add folder.',
    'Com atualização':
        'With updates',
    'Começar':
        'Get started',
    'Como o Mod Manager confere o download':
        'How the Mod Manager verifies the download',
    'Como o Mod Manager confere os frameworks':
        'How the Mod Manager checks frameworks',
    'Comparando com as releases oficiais...':
        'Comparing with the official releases...',
    'Compila os mods .reds de r6/scripts quando o jogo abre.':
        'Compiles the .reds mods in r6/scripts when the game starts.',
    'Conexões feitas nesta sessão ({n}):':
        'Connections made in this session ({n}):',
    'Conferindo arquivo {feito} de {total}...':
        'Verifying file {feito} of {total}...',
    'Conferindo arquivos dos mods...':
        'Verifying mod files...',
    'Conferindo arquivos...':
        'Checking files...',
    'Conferindo instalações interrompidas...':
        'Checking for interrupted installs...',
    'Conferir arquivos dos mods':
        'Verify mod files',
    'Conferiu os arquivos pelo SHA-256. Arquivos de mod: {n}; originais no backup: {b}; problemas: {p}':
        'Verified files by SHA-256. Mod files: {n}; backed-up originals: {b}; problems: {p}',
    'Conferiu {n} arquivo(s) de mod e {b} original(is) no backup: {p} problema(s)':
        'Verified {n} mod file(s) and {b} backed-up original(s): {p} problem(s)',
    'Configurações':
        'Settings',
    'Confirmar':
        'Confirm',
    'Conflito com addon já instalado: {donos}. Desinstale-o antes ({n} arquivo em comum).':
        'Conflict with an installed addon: {donos}. Uninstall it first ({n} file in common).',
    'Conflito com addon já instalado: {donos}. Desinstale-o antes ({n} arquivos em comum).':
        'Conflict with an installed addon: {donos}. Uninstall it first ({n} files in common).',
    'Conflito com outro addon: {lista}':
        'Conflict with another addon: {lista}',
    'Consulta a release mais recente no GitHub e mostra a versão e o SHA-256 antes de instalar.':
        'Checks the latest release on GitHub and shows the version and SHA-256 before installing.',
    'Consultando o GitHub...':
        'Checking GitHub...',
    'Consultar no VirusTotal':
        'Look up on VirusTotal',
    'Consultar o dinput8.dll no VirusTotal':
        'Look up dinput8.dll on VirusTotal',
    'Continuar':
        'Continue',
    'Copiar SHA-256':
        'Copy SHA-256',
    'Cor de destaque':
        'Accent color',
    'Correção desconhecida: {codigo}':
        'Unknown fix: {codigo}',
    'Correção do diagnóstico: {resultado}':
        'Diagnostics fix: {resultado}',
    'Corrigindo...':
        'Fixing...',
    'Corrigir':
        'Fix',
    'Código nativo: roda dentro do jogo com as mesmas permissões dele.':
        'Native code: runs inside the game with the same permissions as the game.',
    'Código novo ou alterado (DLL/Lua), confira na prévia antes de aplicar: {lista}':
        'New or changed code (DLL/Lua), check it in the preview before applying: {lista}',
    'Código-fonte no GitHub':
        'Source code on GitHub',
    'DLL (código nativo)':
        'DLL (native code)',
    'DLLs rodam dentro do jogo com as mesmas permissões dele: podem fazer qualquer coisa no seu PC. Só continue se você confia no autor. O SHA-256 de cada uma está na lista; clique com o botão direito para consultar no VirusTotal (só o hash é consultado, o arquivo não sai do seu PC).':
        "DLLs run inside the game with the same permissions as the game: they can do anything on your PC. Only continue if you trust the author. Each one's SHA-256 is in the list; right-click to look it up on VirusTotal (only the hash is checked, the file never leaves your PC).",
    'Dados do Mod Manager: {total} (biblioteca de mods {biblioteca}, backups {backups}).':
        'Mod Manager data: {total} (mod library {biblioteca}, backups {backups}).',
    'Deixa mods .archive adicionarem itens e roupas novos (arquivos .xl).':
        'Lets .archive mods add new items and clothing (.xl files).',
    'Deixar o Mod Manager aberto':
        'Keep the Mod Manager open',
    'Desatualizado: a versão {v} está disponível. Clique para ver as novidades e atualizar.':
        "Out of date: version {v} is available. Click to see what's new and update.",
    'Descartar':
        'Discard',
    "Descartar a instalação pendente? O jogo não é mexido; o diário e os backups vão para a pasta 'alterados' dos dados do Mod Manager.":
        "Discard the pending install? The game is not touched; the journal and backups go to the 'alterados' folder in the Mod Manager data.",
    'Descartar pendência...':
        'Discard pending install...',
    'Descartou uma instalação pendente (arquivos do jogo não mexidos)':
        'Discarded a pending install (game files untouched)',
    'Desfazer':
        'Undo',
    'Desfazer última aplicação...':
        'Undo last apply...',
    'Desfez a última aplicação (mudanças: {n})':
        'Undid the last apply (changes: {n})',
    'Desfez a última aplicação ({n} mudança(s))':
        'Undid the last apply ({n} change(s))',
    'Desfez uma instalação que tinha sido interrompida':
        'Undid an install that had been interrupted',
    'Desinstalando REFramework...':
        'Uninstalling REFramework...',
    'Desinstalando {nome}...':
        'Uninstalling {nome}...',
    'Desinstalando...':
        'Uninstalling...',
    'Desinstalar':
        'Uninstall',
    'Desinstalar agora...':
        'Uninstall now...',
    'Desinstalar o BestaFera Mod Manager':
        'Uninstall BestaFera Mod Manager',
    'Desinstalar o Mod Manager':
        'Uninstall the Mod Manager',
    'Desinstalar o Mod Manager...':
        'Uninstall the Mod Manager...',
    'Desinstalar o REFramework? Mods de script param de funcionar até instalar de novo.':
        'Uninstall REFramework? Script mods stop working until you install it again.',
    'Desinstalar o {nome}? Os mods que dependem dele param de funcionar.':
        'Uninstall {nome}? Mods that depend on it will stop working.',
    'Desinstalar todos...':
        'Uninstall all...',
    'Desinstalar {nome}?':
        'Uninstall {nome}?',
    'Desinstalar {n} mod?':
        'Uninstall {n} mod?',
    'Desinstalar {n} mods?':
        'Uninstall {n} mods?',
    'Desinstale antes os addons deste pacote: {lista}':
        "Uninstall this package's addons first: {lista}",
    'Desinstalou {nome} {versao}':
        'Uninstalled {nome} {versao}',
    'Diagnóstico':
        'Diagnostics',
    'Dica: arraste um ou vários .zip para esta janela':
        'Tip: drag one or more .zip files onto this window',
    'Disponível só no Windows.':
        'Available on Windows only.',
    'Dê um nome ao perfil.':
        'Give the profile a name.',
    'Ele precisa também de: {lista}.':
        'It also needs: {lista}.',
    'Ele roda código dentro do jogo, com as mesmas permissões do jogo.':
        'It runs code inside the game, with the same permissions as the game.',
    'Ele só usa a internet quando você pede (baixar uma ferramenta de jogo, como o REFramework, ou procurar e baixar atualizações), e só no GitHub.':
        'It only goes online when you ask (downloading a game tool such as REFramework, or checking for and downloading updates), and only to GitHub.',
    'Endereço fora da lista permitida, bloqueado: {host}':
        'Address outside the allowed list, blocked: {host}',
    'Entendo que DLLs rodam dentro do jogo e confio na origem deste mod':
        "I understand that DLLs run inside the game and I trust this mod's source",
    'Erro inesperado':
        'Unexpected error',
    'Erro inesperado: {erro}. Os detalhes estão no log (Configurações > Abrir logs).':
        'Unexpected error: {erro}. Details are in the log (Settings > Open logs).',
    'Erros recentes no log do REFramework':
        'Recent errors in the REFramework log',
    'Escolha a pasta do mod':
        'Choose the mod folder',
    'Escolha os mods':
        'Choose the mods',
    'Espaço em disco':
        'Disk space',
    'Espere a operação em andamento terminar para atualizar.':
        'Wait for the current operation to finish before updating.',
    'Espere a operação em andamento terminar para desinstalar.':
        'Wait for the current operation to finish before uninstalling.',
    'Espere a operação em andamento terminar para fechar.':
        'Wait for the current operation to finish before closing.',
    'Esquecendo registro...':
        'Forgetting record...',
    'Esquecer registro':
        'Forget record',
    'Esquecer registro (não mexe no jogo)...':
        "Forget record (doesn't touch the game)...",
    'Esqueceu o registro de {chave} (arquivos do jogo não mexidos)':
        'Forgot the record of {chave} (game files untouched)',
    'Essa versão já está instalada; instalar de novo repõe os arquivos.':
        'This version is already installed; installing again restores its files.',
    'Esse arquivo é o carregador do REFramework. Um mod que troca ele pode desligar o REFramework oficial. Prefira instalar o REFramework pela aba REFramework.':
        'This file is the REFramework loader. A mod that replaces it can disable the official REFramework. Prefer installing REFramework from the REFramework tab.',
    'Esse zip não parece ser o REFramework (não tem o dinput8.dll na raiz).':
        "This zip doesn't look like REFramework (there's no dinput8.dll at the root).",
    'Esse zip tem arquivos que não são do REFramework: {lista}':
        "This zip has files that aren't part of REFramework: {lista}",
    'Esses arquivos estão no jogo, mas não foram instalados pelo Mod Manager (outro gerenciador de mods ou cópia à mão). Eles vão para o backup e voltam ao desinstalar daqui, mas o outro gerenciador pode não saber disso. Se possível, desinstale o mod antigo por ele antes.':
        "These files are in the game but weren't installed by the Mod Manager (another mod manager, or copied by hand). They go to the backup and come back when you uninstall from here, but the other manager may not know that. If you can, uninstall the old mod through it first.",
    'Esta cópia não foi instalada pelo instalador (roda pelo código-fonte ou de uma pasta copiada), então não tem desinstalador. Para removê-la, apague a pasta.':
        "This copy wasn't installed by the installer (it runs from source code or from a copied folder), so it has no uninstaller. To remove it, delete the folder.",
    'Esta cópia não foi instalada pelo instalador, então não se atualiza sozinha. Baixe a versão nova pela página do GitHub.':
        "This copy wasn't installed by the installer, so it can't update itself. Download the new version from the GitHub page.",
    'Esta pasta tem {n} arquivo .zip dentro, e não um mod. Importe o .zip direto pelo Importar mod > Arquivos .zip.':
        'This folder has {n} .zip file inside, not a mod. Import the .zip directly with Import mod > .zip files.',
    'Esta pasta tem {n} arquivos .zip dentro, e não um mod. Importe os .zip direto pelo Importar mod > Arquivos .zip (dá para escolher todos de uma vez).':
        'This folder has {n} .zip files inside, not a mod. Import the .zip files directly with Import mod > .zip files (you can pick them all at once).',
    'Esta release não publicou o SHA-256, então o Mod Manager não consegue conferir o arquivo além da origem (github.com/{repo}). Instalar mesmo assim?':
        "This release didn't publish a SHA-256, so the Mod Manager can't verify the file beyond its source (github.com/{repo}). Install anyway?",
    'Esta versão do pacote não tem addons que estão instalados ({lista}). Desinstale-os antes de importar.':
        "This version of the package doesn't include addons that are installed ({lista}). Uninstall them before importing.",
    'Esta versão não traz um instalador assinado que o Mod Manager consiga conferir, então não dá para atualizar por aqui. Não instale um arquivo baixado por fora sem conferir a assinatura (docs/ASSINATURA.md no GitHub).':
        "This version doesn't come with a signed installer the Mod Manager can verify, so it can't update from here. Don't install a file downloaded elsewhere without checking its signature (docs/ASSINATURA.md on GitHub).",
    'Esta versão não trouxe notas.':
        'This version has no release notes.',
    'Estado':
        'Status',
    "Este jogo ainda tem mods instalados pelo Mod Manager. Use 'Restaurar jogo original' antes de tirá-lo da lista.":
        "This game still has mods installed by the Mod Manager. Use 'Restore original game' before removing it from the list.",
    'Este lote tem {n} DLL (código nativo)':
        'This batch has {n} DLL (native code)',
    'Este mod parece ser de {outro}, não de {jogo}. Nada foi importado.':
        "This mod looks like it's for {outro}, not {jogo}. Nothing was imported.",
    'Este mod precisa do {nome}, que está suspenso no Mod Manager. {motivo} Nada foi importado.':
        'This mod needs {nome}, which is suspended in the Mod Manager. {motivo} Nothing was imported.',
    'Este pacote parece ser o REFramework. Instale-o pela aba REFramework, que confere a origem e o SHA-256.':
        'This package looks like REFramework. Install it from the REFramework tab, which verifies its source and SHA-256.',
    'Este pacote traz arquivos do {nomes}. Frameworks não entram como mod: instale-os pela aba Frameworks, que confere a origem e o SHA-256. Nada foi importado.':
        'This package contains files from {nomes}. Frameworks are not installed as mods: install them from the Frameworks tab, which checks the source and the SHA-256. Nothing was imported.',
    'Este pacote é de {nomes}, que o Mod Manager ainda não instala neste jogo. Nada foi importado.':
        "This package is for {nomes}, which the Mod Manager can't install for this game yet. Nothing was imported.",
    'Este zip é idêntico ao {nome} da release {versao} (github.com/{repo}). Instalar?':
        'This zip is identical to {nome} from release {versao} (github.com/{repo}). Install?',
    'Estes mods não vão rodar sem o framework: {lista}. Instale pela aba Frameworks.':
        'These mods will not run without the framework: {lista}. Install it from the Frameworks tab.',
    'Falhou: {detalhe}':
        'Failed: {detalhe}',
    'Fechar o Mod Manager':
        'Close the Mod Manager',
    "Ficou um buraco na numeração dos .pak antes de {arquivo}, que não é do Mod Manager. O jogo pode ignorar os .pak depois do buraco. Use 'Verificar arquivos' da loja do jogo e reinstale os mods em .pak.":
        "There's now a gap in the .pak numbering before {arquivo}, which isn't from the Mod Manager. The game may ignore the .pak files after the gap. Use your store's 'Verify files' and reinstall the .pak mods.",
    'Foram trocados por fora (atualização do jogo ou outro programa)':
        'Replaced from outside (game update or another program)',
    'Formato não suportado: use .zip ou uma pasta ({nome}).':
        'Unsupported format: use a .zip or a folder ({nome}).',
    'Frameworks':
        'Frameworks',
    'Frameworks deste jogo (instale na ordem da lista)':
        'Frameworks for this game (install in list order)',
    'Frameworks rodam código dentro do jogo e carregam os mods de script. Por isso:\n1. Só baixa da release mais recente do projeto oficial de cada um no GitHub, por HTTPS.\n2. Só instala se a release publicou o SHA-256 e o download for igual a ele.\n3. Confere que cada DLL do zip é a esperada e que nada cai fora das pastas do framework.\n4. Instala com backup: desinstalar devolve o que havia antes.\nUm framework nunca entra pela aba Mods.':
        "Frameworks run code inside the game and load script mods. That is why:\n1. It only downloads the latest release from each one's official project on GitHub, over HTTPS.\n2. It only installs if the release published the SHA-256 and the download matches it.\n3. It checks that every DLL in the zip is the expected one and that nothing lands outside the framework's folders.\n4. It installs with a backup: uninstalling restores what was there before.\nA framework never goes in through the Mods tab.",
    'Frameworks sem origem conferida':
        'Frameworks without a checked source',
    'Funciona, mas o Mod Manager não conferiu de onde ele veio. Para ter a origem e o SHA-256 conferidos, reinstale pela aba REFramework.':
        "It works, but the Mod Manager didn't verify where it came from. To have its source and SHA-256 verified, reinstall it from the REFramework tab.",
    'Há mods de script instalados que não vão rodar sem ele.':
        "There are script mods installed that won't run without it.",
    'Há uma instalação interrompida em {pasta}, mas a pasta do jogo não existe mais. Nada foi mexido; reinstale o jogo na mesma pasta ou descarte a pendência no Diagnóstico.':
        "There's an interrupted install in {pasta}, but the game folder no longer exists. Nothing was touched; reinstall the game in the same folder or discard the pending install in Diagnostics.",
    'Idioma':
        'Language',
    'Importando {nome}...':
        'Importing {nome}...',
    'Importando {n} mod...':
        'Importing {n} mod...',
    'Importando {n} mods...':
        'Importing {n} mods...',
    'Importar .zip...':
        'Import .zip...',
    'Importar mod':
        'Import mod',
    'Importar um mod não mexe no jogo. Você marca os addons, revisa a prévia arquivo por arquivo e só então aplica.':
        "Importing a mod doesn't touch the game. You tick the addons, review the preview file by file, and only then apply.",
    'Importação cancelada.':
        'Import canceled.',
    'Importação cancelada. Nada deste pacote ficou na biblioteca.':
        'Import canceled. Nothing from this package was left in the library.',
    'Importação cancelada. Nada mudou na biblioteca.':
        'Import canceled. Nothing changed in the library.',
    'Importe um .zip (com modinfo.ini ou com as pastas reframework/ e natives/) ou arraste o arquivo para esta janela. Importar não mexe no jogo: só guarda o pacote na biblioteca do Mod Manager.':
        "Import a .zip (with modinfo.ini, or with reframework/ and natives/ folders) or drag the file onto this window. Importing doesn't touch the game: it only stores the package in the Mod Manager library.",
    'Importe um .zip com as pastas de mod deste jogo ({pastas}) ou arraste o arquivo para esta janela. Importar não mexe no jogo: só guarda o pacote na biblioteca do Mod Manager.':
        "Import a .zip with this game's mod folders ({pastas}) or drag the file onto this window. Importing doesn't touch the game: it only stores the package in the Mod Manager library.",
    'Importou o pacote {nome} ({n} addon(s)) de {origem} {sha}':
        'Imported the package {nome} ({n} addon(s)) from {origem} {sha}',
    'Importou o pacote {nome} de {origem} (addons: {n}) {sha}':
        'Imported the package {nome} from {origem} (addons: {n}) {sha}',
    'Instalado pelo Mod Manager':
        'Installed by the Mod Manager',
    'Instalado por fora do Mod Manager':
        'Installed outside the Mod Manager',
    'Instalado, mas o pacote não está mais na biblioteca. Pode desinstalar normalmente.':
        'Installed, but the package is no longer in the library. You can uninstall it normally.',
    'Instalados':
        'Installed',
    'Instalando REFramework...':
        'Installing REFramework...',
    'Instalar':
        'Install',
    'Instalar a versão selecionada':
        'Install the selected version',
    'Instalar agora...':
        'Install now...',
    'Instalar de um zip...':
        'Install from a zip...',
    'Instalar ou atualizar':
        'Install or update',
    'Instalar {nome} {versao} de github.com/{repo}?':
        'Install {nome} {versao} from github.com/{repo}?',
    'Instalar...':
        'Install...',
    'Instalação interrompida desfeita em {jogo}.':
        'Interrupted install undone in {jogo}.',
    'Instalação interrompida pendente':
        'Interrupted install pending',
    'Instalou o REFramework de um zip escolhido: {arquivo} (SHA-256 {sha})':
        'Installed REFramework from a chosen zip: {arquivo} (SHA-256 {sha})',
    'Instalou {nome} {versao}':
        'Installed {nome} {versao}',
    'Instalou {nome} {versao} (arquivos: {n}, DLL: {dll})':
        'Installed {nome} {versao} (files: {n}, DLL: {dll})',
    'Instalou {nome} {versao} ({n} arquivo(s), {dll} DLL)':
        'Installed {nome} {versao} ({n} file(s), {dll} DLL)',
    'JOGOS':
        'GAMES',
    'Jogar':
        'Play',
    'Jogo':
        'Game',
    'Já existe um backup antigo de {arquivo} em {pasta}. Ele não será sobrescrito; confira essa pasta antes de instalar.':
        "There's already an old backup of {arquivo} in {pasta}. It won't be overwritten; check that folder before installing.",
    "Já existe um pacote diferente com o mesmo id ('{id}', vindo de {origem}) e com addons instalados. Renomeie o arquivo antes de importar.":
        "A different package with the same id ('{id}', from {origem}) already has addons installed. Rename the file before importing.",
    'Leva para o jogo a versão nova de todos os mods que têm atualização, numa prévia só.':
        'Brings the new version of every mod with an update into the game, in a single preview.',
    'Liberado em: {lista}':
        'Enabled in: {lista}',
    'Liberar arquivos soltos':
        'Enable loose files',
    'Lê cada arquivo de mod no jogo e cada original no backup e compara com o SHA-256 da instalação. Não muda nada. Pode demorar em mods grandes.':
        'Reads every mod file in the game and every original in the backup and compares them with the SHA-256 from the installation. Changes nothing. May take a while with large mods.',
    'Mais':
        'More',
    'Manter os backups':
        'Keep the backups',
    'Manter os mods e desinstalar':
        'Keep the mods and uninstall',
    'Marcar como visto':
        'Mark as seen',
    'Marcar para instalar':
        'Mark to install',
    'Marcar para remover':
        'Mark to remove',
    'Marque os addons e clique em Revisar e aplicar.':
        'Tick the addons and click Review and apply.',
    'Minimizar o Mod Manager':
        'Minimize the Mod Manager',
    'Mod':
        'Mod',
    'Mod em .pak carregando antes de um .pak mais novo':
        'A .pak mod is loading before a newer .pak',
    'Mod em .pak precisa da pasta do jogo para ser planejado.':
        'A .pak mod needs the game folder to be planned.',
    'Modelos':
        'Models',
    'Mods':
        'Mods',
    'Mods de script precisam do REFramework. Clique para instalar.':
        'Script mods need REFramework. Click to install.',
    'Mods instalados precisam de frameworks que não estão no jogo':
        'Installed mods need frameworks that are not in the game',
    'Mudanças pendentes':
        'Pending changes',
    'Mudanças pendentes: {i} para instalar ou atualizar, {r} para remover. Nada mudou no jogo ainda.':
        'Pending changes: {i} to install or update, {r} to remove. Nothing has changed in the game yet.',
    'Nada foi alterado no jogo ainda. Tudo o que substitui um arquivo original ganha backup e volta ao desinstalar.':
        'Nothing has changed in the game yet. Everything that replaces an original file is backed up and comes back when you uninstall.',
    'Nada muda sem prévia':
        'Nothing changes without a preview',
    'Nada mudou no jogo. Para levar a versão nova para o jogo, use Atualizar (passa pela prévia).':
        'Nothing changed in the game. To bring the new version into the game, use Update (it goes through the preview).',
    'Nada para mudar.':
        'Nothing to change.',
    'Necessário para mods de script (Lua). Instale pela aba REFramework.':
        'Required for script mods (Lua). Install it from the REFramework tab.',
    'Nenhum erro no log (ou o jogo ainda não rodou com o REFramework).':
        "No errors in the log (or the game hasn't run with REFramework yet).",
    'Nenhum jogo encontrado':
        'No games found',
    "Nenhum jogo encontrado. Use 'Adicionar pasta...'.":
        "No games found. Use 'Add folder...'.",
    'Nenhum jogo selecionado':
        'No game selected',
    'Nenhum jogo suportado em {pasta} (procurei {lista}).':
        'No supported game in {pasta} (looked for {lista}).',
    'Nenhum mod de outro gerenciador no jogo':
        'No mods from other managers in the game',
    'Nenhum mod importado para este jogo':
        'No mods imported for this game',
    'Nenhum perfil salvo':
        'No saved profiles',
    'Nenhum problema: {n} verificação passou':
        'No problems: {n} check passed',
    'Nenhum problema: {n} verificações passaram':
        'No problems: {n} checks passed',
    'Nenhuma conexão feita nesta sessão.':
        'No connections made in this session.',
    'Nenhuma versão do REFramework para este jogo nas releases oficiais.':
        'No REFramework version for this game in the official releases.',
    'Nome do perfil:':
        'Profile name:',
    'Novidades do mod':
        "What's new in the mod",
    'Novo perfil':
        'New profile',
    'Não achei o re_chunk_000.pak na pasta do jogo, então não dá para instalar mod em .pak. Confira a pasta do jogo nas Configurações.':
        "re_chunk_000.pak wasn't found in the game folder, so .pak mods can't be installed. Check the game folder in Settings.",
    'Não aplicado:':
        'Not applied:',
    'Não deu certo':
        'Something went wrong',
    'Não deu para consultar o GitHub agora: {erro}':
        "Couldn't reach GitHub right now: {erro}",
    "Não deu para restaurar tudo:\n{falhas}\n\nSe o jogo estiver aberto, feche e tente de novo. Se mantiver os backups, a pasta de dados do Mod Manager fica no PC: instale o app de novo quando quiser e use 'Restaurar jogo original'.":
        "Couldn't restore everything:\n{falhas}\n\nIf the game is open, close it and try again. If you keep the backups, the Mod Manager data folder stays on your PC: install the app again whenever you want and use 'Restore original game'.",
    'Não foi possível abrir {nome}: {erro}':
        "Couldn't open {nome}: {erro}",
    'Não há espaço livre para extrair este pacote ({mb} MB).':
        "There isn't enough free space to extract this package ({mb} MB).",
    'Não há instalação pendente.':
        'No pending install.',
    'Não importados (os outros não foram afetados):':
        'Not imported (the others were not affected):',
    'Não instalado':
        'Not installed',
    'Não instalados':
        'Not installed',
    'Não reconheci o pacote: falta o modinfo.ini e não achei as pastas reframework/ nem natives/. O que tem nele: {achado}':
        'Package not recognized: the modinfo.ini is missing and there are no reframework/ or natives/ folders. What it contains: {achado}',
    'Não reconheci o pacote: não achei as pastas de mod deste jogo ({pastas}). O que tem nele: {achado}':
        "Package not recognized: this game's mod folders ({pastas}) weren't found. What it contains: {achado}",
    'O BestaFera Mod Manager já está aberto.':
        'BestaFera Mod Manager is already open.',
    'O Mod Manager procura seus jogos na Steam, no Game Pass, na Epic e no GOG. Se não achar, você indica a pasta.':
        "The Mod Manager looks for your games on Steam, Game Pass, Epic and GOG. If it can't find one, you point to the folder.",
    'O Mod Manager vai fechar e abrir o desinstalador do Windows. Lá você escolhe se devolve os jogos ao original ou mantém os mods instalados. Continuar?':
        'The Mod Manager will close and open the Windows uninstaller. There you choose whether to restore your games to the original or keep the mods installed. Continue?',
    'O SHA-256 deste zip não bate com nenhuma release oficial recente.':
        "This zip's SHA-256 doesn't match any recent official release.",
    'O SHA-256 do arquivo baixado não confere com o publicado no GitHub. Nada foi instalado.':
        "The downloaded file's SHA-256 doesn't match the one published on GitHub. Nothing was installed.",
    'O SHA-256 do instalador não bate com o SHA256SUMS.txt da release. Atualização cancelada.':
        "The installer's SHA-256 doesn't match the release's SHA256SUMS.txt. Update canceled.",
    'O Windows bloqueou a escrita em {pasta}. Feche o jogo e confira se a pasta permite escrita (veja a aba Diagnóstico).':
        'Windows blocked writing to {pasta}. Close the game and check that the folder allows writing (see the Diagnostics tab).',
    'O Windows bloqueou a remoção de {arquivo}. Feche o jogo e tente de novo.':
        'Windows blocked removing {arquivo}. Close the game and try again.',
    "O Windows não deixa gravar em {pasta}. No Game Pass, use a pasta 'Content' de um jogo instalado em XboxGames e confira as permissões da pasta.":
        "Windows doesn't allow writing to {pasta}. On Game Pass, use the 'Content' folder of a game installed in XboxGames and check the folder permissions.",
    'O Windows não deixa ler o executável (comum no Game Pass): comparado pelo tamanho e pela data.':
        'Windows does not allow reading the executable (common on Game Pass): compared by size and date.',
    "O addon '{nome}' tem arquivos repetidos para o mesmo destino: {lista}":
        "The addon '{nome}' has repeated files for the same destination: {lista}",
    "O addon em '{pasta}' não tem arquivos.":
        "The addon in '{pasta}' has no files.",
    'O addon não está instalado: {chave}':
        'The addon is not installed: {chave}',
    'O antivírus do Windows bloqueou o {arquivo} logo depois do download, então nada foi instalado.\n\nEle veio da release oficial em github.com/{repo}. SHA-256 publicado: {sha}\n\n{nome} coloca código dentro do jogo, e antivírus às vezes marcam isso como ameaça por engano. Se você confia no projeto, permita o arquivo em Segurança do Windows > Proteção contra vírus e ameaças > Histórico de proteção e tente de novo. Se não, deixe bloqueado.':
        'Windows antivirus blocked {arquivo} right after the download, so nothing was installed.\n\nIt came from the official release on github.com/{repo}. Published SHA-256: {sha}\n\n{nome} puts code inside the game, and antivirus programs sometimes flag that as a threat by mistake. If you trust the project, allow the file in Windows Security > Virus & threat protection > Protection history and try again. If not, leave it blocked.',
    'O appxmanifest.xml do jogo está incompleto.':
        "The game's appxmanifest.xml is incomplete.",
    'O appxmanifest.xml do jogo tem um identificador inesperado; o jogo não foi aberto.':
        "The game's appxmanifest.xml has an unexpected identifier; the game was not launched.",
    'O arquivo baixado não tem o tamanho publicado no GitHub. Nada foi instalado.':
        "The downloaded file doesn't have the size published on GitHub. Nothing was installed.",
    'O arquivo passou do tamanho esperado. Download cancelado.':
        'The file went over the expected size. Download canceled.',
    'O arquivo é maior que o esperado ({mb} MB). Download cancelado.':
        'The file is larger than expected ({mb} MB). Download canceled.',
    'O backup de {arquivo} não conferiu. Nada foi instalado.':
        "The backup of {arquivo} didn't check out. Nothing was installed.",
    'O dinput8.dll instalado não é igual a uma release oficial conferida (ou foi trocado depois). Para ter a origem e o SHA-256 conferidos, instale pela lista da aba REFramework.':
        "The installed dinput8.dll doesn't match a verified official release (or it was replaced afterwards). To have its source and SHA-256 verified, install it from the list in the REFramework tab.",
    'O instalador ({mb} MB) é baixado do GitHub e só abre se a assinatura do mantenedor e o SHA-256 conferirem. O Mod Manager fecha, atualiza e abre de novo sozinho. Mods, backups e configurações continuam como estão.':
        "The installer ({mb} MB) is downloaded from GitHub and only opens if the maintainer's signature and the SHA-256 check out. The Mod Manager closes, updates and opens again by itself. Mods, backups and settings stay as they are.",
    'O instalador baixado não confere com o SHA-256 publicado. Ele foi apagado e nada foi instalado.':
        "The downloaded installer doesn't match the published SHA-256. It was deleted and nothing was installed.",
    'O instalador mudou depois do download. Nada foi instalado; tente atualizar de novo.':
        'The installer changed after the download. Nothing was installed; try updating again.',
    'O jogo está na mesma versão da última checagem':
        'The game is on the same version as the last check',
    'O jogo foi atualizado':
        'The game was updated',
    'O jogo já tem .pak de patch demais (até {n}).':
        'The game already has too many patch .pak files (up to {n}).',
    "O nome deste arquivo ('{id}') é reservado para os frameworks. Renomeie antes de importar.":
        "This file name ('{id}') is reserved for frameworks. Rename it before importing.",
    'O pacote mudou depois da prévia. Abra a prévia de novo.':
        'The package changed after the preview. Open the preview again.',
    'O pacote mudou durante a instalação ({arquivo}). Nada foi instalado.':
        'The package changed during the installation ({arquivo}). Nothing was installed.',
    'O pacote tem dois addons com o mesmo nome de pasta.':
        'The package has two addons with the same folder name.',
    'O que acontece':
        'What happens',
    'O que o Mod Manager fez':
        'What the Mod Manager did',
    'O servidor respondeu com erro {codigo}. Tente de novo mais tarde.':
        'The server responded with error {codigo}. Try again later.',
    'O zip do {framework} não tem {lista}. Nada foi instalado.':
        'The {framework} zip does not have {lista}. Nothing was installed.',
    'O zip do {framework} tem arquivos fora do esperado: {lista}. Nada foi instalado.':
        'The {framework} zip has unexpected files: {lista}. Nothing was installed.',
    'O zip do {framework} tem um link. Nada foi instalado.':
        'The {framework} zip has a link. Nothing was installed.',
    'O zip extraído passaria de {gb} GB. Isso não parece um mod.':
        "The extracted zip would exceed {gb} GB. This doesn't look like a mod.",
    'O zip tem arquivos demais ({n}). Isso não parece um mod.':
        "The zip has too many files ({n}). This doesn't look like a mod.",
    'O zip tem arquivos repetidos que só mudam maiúsculas e minúsculas: {lista}':
        'The zip has repeated files that only differ in upper and lower case: {lista}',
    'Original danificado no backup':
        'Original damaged in the backup',
    'Original sumiu do backup':
        'Original missing from the backup',
    'Os arquivos de código destes frameworks mudaram depois que o Mod Manager os conferiu: {lista}. Reinstale pela aba Frameworks.':
        'The code files of these frameworks changed after the Mod Manager checked them: {lista}. Reinstall them from the Frameworks tab.',
    'Os arquivos instalados por fora vão para o backup e voltam se você desinstalar por aqui.':
        'The files installed outside the Mod Manager go to the backup and come back if you uninstall here.',
    'Outros':
        'Other',
    'Outros jogos':
        'Other games',
    'Pacote recusado por segurança: tem programas ou scripts do Windows, ou arquivos que iriam soltos na raiz do jogo: {lista}':
        'Package refused for safety: it contains Windows programs or scripts, or files that would land loose in the game root: {lista}',
    'Pacote recusado: tem arquivos fora das pastas de mod deste jogo ({pastas}): {lista}':
        "Package refused: it has files outside this game's mod folders ({pastas}): {lista}",
    'Pacote sem uso é um mod importado que não tem nada instalado em nenhum jogo. Os backups nunca são apagados por aqui: eles guardam os arquivos originais dos seus jogos.':
        "An unused package is an imported mod with nothing installed in any game. Backups are never deleted here: they hold your games' original files.",
    'Pacotes de mod (*.zip)':
        'Mod packages (*.zip)',
    'Pacotes sem uso: {n} ({tamanho}).':
        'Unused packages: {n} ({tamanho}).',
    'Para a importação sem deixar nada pela metade':
        'Stops the import without leaving anything half done',
    'Para jogos em outra pasta ou de outra loja.':
        'For games in another folder or from another store.',
    'Para quem já baixou. O Mod Manager compara o hash com as releases oficiais antes de instalar.':
        "For when you've already downloaded it. The Mod Manager compares the hash with the official releases before installing.",
    'Pasta do jogo (no Game Pass, a pasta do jogo ou a Content)':
        'Game folder (on Game Pass, the game folder or its Content folder)',
    'Pasta manual':
        'Manual folder',
    'Pasta...':
        'Folder...',
    'Pendência descartada sem mexer no jogo. Diário e backups guardados em {pasta}':
        'Pending install discarded without touching the game. Journal and backups kept in {pasta}',
    "Perfil '{nome}' salvo.":
        "Profile '{nome}' saved.",
    'Perfil não encontrado: {nome}':
        'Profile not found: {nome}',
    'Perfis':
        'Profiles',
    'Precisa também de: {lista}':
        'Also needs: {lista}',
    'Preparando a prévia...':
        'Preparing the preview...',
    'Preparando...':
        'Preparing...',
    'Privacidade e transparência':
        'Privacy and transparency',
    'Procura jogos suportados na Steam, no Game Pass, na Epic e no GOG.':
        'Looks for supported games on Steam, Game Pass, Epic and GOG.',
    'Procurando jogos...':
        'Looking for games...',
    'Procurar jogos':
        'Find games',
    'Progresso':
        'Progress',
    'Pronto':
        'Done',
    'Provavelmente uma atualização do jogo apagou. Reinstale os addons afetados: {lista}':
        'A game update probably deleted them. Reinstall the affected addons: {lista}',
    'Página de releases':
        'Releases page',
    'Quando':
        'When',
    'Quando o botão Jogar abrir o jogo:':
        'When the Play button opens the game:',
    'REFramework':
        'REFramework',
    'REFramework instalado e conferido':
        'REFramework installed and verified',
    'REFramework instalado e conferido. Abra o jogo e aperte Insert para ver o menu dele.':
        'REFramework installed and verified. Open the game and press Insert to see its menu.',
    'REFramework instalado por fora do Mod Manager':
        'REFramework installed outside the Mod Manager',
    'REFramework instalado. Clique para ver detalhes.':
        'REFramework installed. Click to see details.',
    'REFramework não instalado':
        'REFramework not installed',
    'REFramework sem origem conferida':
        'REFramework with unverified source',
    'Recuperação':
        'Recovery',
    'Registro esquecido. Os arquivos do jogo não foram mexidos.':
        'Record forgotten. The game files were not touched.',
    'Registro esquecido. Os arquivos do jogo não foram mexidos; os originais guardados estão em {pasta}':
        'Record forgotten. The game files were not touched; the saved originals are in {pasta}',
    'Registro local de tudo que o Mod Manager fez nos seus jogos, com hash dos arquivos de origem. Fica só no seu PC.':
        'Local record of everything the Mod Manager did to your games, with hashes of the source files. It stays on your PC only.',
    'Reinstalar {n} mod afetado? Você vê a prévia antes de qualquer arquivo mudar.':
        'Reinstall {n} affected mod? You see the preview before any file changes.',
    'Reinstalar {n} mods afetados? Você vê a prévia antes de qualquer arquivo mudar.':
        'Reinstall {n} affected mods? You see the preview before any file changes.',
    'Remove tudo que o Mod Manager instalou neste jogo e devolve os arquivos originais.':
        'Removes everything the Mod Manager installed in this game and restores the original files.',
    'Removendo pacote...':
        'Removing package...',
    'Remover':
        'Remove',
    'Removeu o pacote {pacote} da biblioteca':
        'Removed the package {pacote} from the library',
    'Resposta grande demais de {host}.':
        'Response too large from {host}.',
    'Restaurando os jogos. Não feche esta janela...':
        "Restoring the games. Don't close this window...",
    'Restaurar devolve os arquivos originais de cada jogo e tira tudo o que o Mod Manager instalou (mods e ferramentas como o REFramework). Depois disso, nada do Mod Manager fica no seu PC.\n\nSe mantiver os mods, eles continuam funcionando, mas os backups dos arquivos originais são apagados junto com o app. Para voltar um jogo ao original depois, só verificando os arquivos dele na loja (Steam, app Xbox, Epic ou GOG).':
        "Restoring puts back each game's original files and removes everything the Mod Manager installed (mods and tools such as REFramework). After that, nothing from the Mod Manager is left on your PC.\n\nIf you keep the mods, they keep working, but the backups of the original files are deleted along with the app. To bring a game back to its original state later, you would have to verify its files in the store (Steam, Xbox app, Epic or GOG).",
    'Restaurar jogo original...':
        'Restore original game...',
    'Restaurar os jogos e desinstalar':
        'Restore the games and uninstall',
    'Revisar e aplicar...':
        'Review and apply...',
    'Revisar mudanças':
        'Review changes',
    'Revise antes de aplicar':
        'Review before applying',
    'Revisão: {r}':
        'Revision: {r}',
    'Roda mods em Lua e abre um console dentro do jogo.':
        'Runs Lua mods and opens a console inside the game.',
    'Rosa':
        'Pink',
    'Roxo':
        'Purple',
    'SHA-256 publicado: {h}':
        'Published SHA-256: {h}',
    'Salvando perfil...':
        'Saving profile...',
    'Salvando...':
        'Saving...',
    'Salvar o que está instalado agora...':
        'Save what is installed now...',
    'Salvou o perfil {nome}':
        'Saved the profile {nome}',
    'Scripts':
        'Scripts',
    'Scripts que merecem atenção':
        'Scripts worth a look',
    'Selecione um mod':
        'Select a mod',
    'Sem conexão com {host}. Confira a internet.':
        'No connection to {host}. Check your internet.',
    'Sem internet: não deu para comparar o zip com as releases oficiais.':
        "No internet: couldn't compare the zip with the official releases.",
    'Sem telemetria':
        'No telemetry',
    'Seus jogos ainda têm coisas instaladas pelo Mod Manager':
        'Your games still have things installed by the Mod Manager',
    'Sobre':
        'About',
    'Sons':
        'Sounds',
    'Substitui o dinput8.dll':
        'Replaces dinput8.dll',
    'Substitui {n} arquivo de outro mod':
        'Replaces {n} file from another mod',
    'Substitui {n} arquivos de outro mod':
        'Replaces {n} files from another mod',
    'Sumiram do jogo':
        'Missing from the game',
    'Suspenso por enquanto: o Windows Defender e alguns antivírus acusam a versão 1.39.2 e os mantenedores ainda não responderam. Volta quando houver resposta.':
        'Suspended for now: Windows Defender and some antivirus programs flag version 1.39.2, and the maintainers have not responded yet. It comes back once they do.',
    'Tamanho':
        'Size',
    'Tamanho da interface':
        'Interface size',
    'Tentar de novo':
        'Try again',
    'Textos':
        'Text',
    'Texturas':
        'Textures',
    'Tipo':
        'Type',
    'Tira do jogo todos os mods instalados pelo Mod Manager. O REFramework fica (ele tem aba própria).':
        'Removes from the game every mod installed by the Mod Manager. REFramework stays (it has its own tab).',
    'Tira do jogo todos os mods instalados pelo Mod Manager. Os frameworks ficam (eles têm aba própria).':
        'Removes all mods installed by the Mod Manager from the game. Frameworks stay (they have their own tab).',
    'Tirar da lista':
        'Remove from list',
    'Tirar da lista...':
        'Remove from list...',
    "Tirar o pacote '{pacote}' da biblioteca? O jogo não é alterado; para usar de novo, importe o arquivo outra vez.":
        "Remove the package '{pacote}' from the library? The game isn't changed; to use it again, import the file again.",
    'Tirar o pacote da biblioteca...':
        'Remove the package from the library...',
    "Tirar {jogo} da lista? O jogo não é alterado; 'Procurar jogos' acha ele de novo.":
        "Remove {jogo} from the list? The game isn't changed; 'Find games' will find it again.",
    "Todo arquivo original substituído ganha backup. Desinstalar devolve o original, e 'Restaurar jogo original' desfaz tudo de uma vez.":
        "Every original file that gets replaced is backed up. Uninstalling restores the original, and 'Restore original game' undoes everything at once.",
    'Todos':
        'All',
    'Todos ({n})':
        'All ({n})',
    'Tudo certo, conferido pelo SHA-256. Arquivos de mod: {arquivos}. Originais no backup: {backups}.':
        'All good, verified by SHA-256. Mod files: {arquivos}. Backed-up originals: {backups}.',
    'Turquesa':
        'Turquoise',
    'Um arquivo do pacote sumiu da biblioteca: {arquivo}. Importe o pacote de novo.':
        'A package file disappeared from the library: {arquivo}. Import the package again.',
    "Um original perdido no backup não volta reinstalando o mod. Antes de desinstalar esse mod, use 'Verificar arquivos' na loja do jogo (Steam, Xbox, Epic ou GOG).":
        "An original lost from the backup does not come back by reinstalling the mod. Before uninstalling that mod, use 'Verify files' in the game's store (Steam, Xbox, Epic or GOG).",
    'Um perfil guarda quais addons estão instalados (por exemplo "zoeira" e "jogo limpo"). Aplicar um perfil mostra a prévia e então troca tudo de uma vez. O REFramework nunca entra em perfil.':
        'A profile stores which addons are installed (for example "chaos" and "clean game"). Applying a profile shows the preview and then switches everything at once. REFramework is never part of a profile.',
    'Um perfil guarda quais addons estão instalados (por exemplo "zoeira" e "jogo limpo"). Aplicar um perfil mostra a prévia e então troca tudo de uma vez. Os frameworks nunca entram em perfil.':
        'A profile stores which addons are installed (for example "chaos" and "clean game"). Applying a profile shows the preview and then switches everything at once. Frameworks are never part of a profile.',
    'Uma instalação anterior ficou pela metade e não deu para desfazer tudo ({detalhes}). Feche o jogo e tente de novo.':
        "A previous install was left halfway and it couldn't all be undone ({detalhes}). Close the game and try again.",
    "Uma instalação ficou pela metade e não pôde ser desfeita sozinha. Feche o jogo e tente instalar ou desinstalar algo (o Mod Manager tenta desfazer antes). Se continuar, 'Corrigir' descarta a pendência SEM mexer no jogo e guarda o diário e os backups.":
        "An install was left halfway and couldn't be undone automatically. Close the game and try installing or uninstalling something (the Mod Manager tries to undo it first). If it persists, 'Fix' discards the pending install WITHOUT touching the game and keeps the journal and backups.",
    'Usa ferramentas de terceiros, como o REFramework de praydog (licença MIT), e o Qt for Python (PySide6, licença LGPL). Não é afiliado a nenhuma empresa de jogos.':
        "Uses third-party tools, such as praydog's REFramework (MIT license), and Qt for Python (PySide6, LGPL license). Not affiliated with any game company.",
    "Use só se desinstalar não funciona.\n\nO Mod Manager vai parar de controlar '{nome}'. Os arquivos ficam no jogo como estão e os backups vão para a pasta 'alterados'.":
        "Only use this if uninstalling doesn't work.\n\nThe Mod Manager will stop managing '{nome}'. The files stay in the game as they are and the backups go to the 'alterados' folder.",
    'Vale ao abrir o Mod Manager de novo.':
        'Takes effect the next time you open the Mod Manager.',
    'Ver no GitHub':
        'View on GitHub',
    'Ver o projeto oficial no GitHub':
        'See the official project on GitHub',
    'Ver prévia':
        'See preview',
    'Verificando...':
        'Checking...',
    'Verificar agora':
        'Check now',
    'Verificar de novo':
        'Check again',
    'Versão':
        'Version',
    'Versão instalada. Clique para verificar se há uma nova.':
        'Installed version. Click to check for a new one.',
    "Versão nova de '{nome}' (substituiu {anterior} na biblioteca).":
        "New version of '{nome}' (replaced {anterior} in the library).",
    'Versão nova registrada.':
        'New version recorded.',
    'Versão nova: {nova}':
        'New version: {nova}',
    'Versões novas na biblioteca:':
        'New versions in the library:',
    'Versões oficiais disponíveis':
        'Official versions available',
    'Vieram de outro gerenciador de mods ou foram copiados à mão: {lista}. O Mod Manager não mexe neles. Se um mod daqui precisar substituir um deles, ele vai para o backup e volta ao desinstalar. Para evitar confusão, desinstale-os pelo gerenciador que os instalou.':
        "They came from another mod manager or were copied by hand: {lista}. The Mod Manager doesn't touch them. If a mod from here needs to replace one of them, it goes to the backup and comes back when you uninstall. To avoid confusion, uninstall them with the manager that installed them.",
    'Você está na versão mais recente.':
        "You're on the latest version.",
    'Você está na v{atual}. Novidades desta versão:':
        "You're on v{atual}. What's new in this version:",
    'Volta os mods para como estavam antes do último Aplicar, com prévia. Guarda os 10 últimos.':
        'Puts the mods back as they were before the last Apply, with a preview. Keeps the last 10.',
    'Voltar para como estava em {quando}: {i} para instalar e {r} para desinstalar.':
        'Go back to how it was on {quando}: {i} to install and {r} to uninstall.',
    'Zip do REFramework':
        'REFramework zip',
    'a unidade {unidade} não está conectada':
        'the drive {unidade} is not connected',
    'addon de {base}':
        'addon for {base}',
    'ainda há arquivos instalados':
        'files are still installed',
    'appxmanifest.xml não encontrado em {pasta}':
        'appxmanifest.xml not found in {pasta}',
    'arquivo novo':
        'new file',
    'arquivos novos':
        'new files',
    'atualização disponível':
        'update available',
    'cita programas do Windows usados por vírus (PowerShell, cmd...)':
        'mentions Windows programs used by malware (PowerShell, cmd...)',
    'conferido':
        'verified',
    'conferido com o publicado':
        'matches the published hash',
    'dados':
        'data',
    'específico deste jogo (release antiga)':
        'specific to this game (old release)',
    'estável':
        'stable',
    'instalado':
        'installed',
    'instalado e conferido':
        'installed and checked',
    'instalado por fora do Mod Manager (origem não conferida)':
        'installed outside the Mod Manager (source not checked)',
    'instalado, mas o código mudou depois da conferência':
        'installed, but the code changed after the check',
    'instalado, pacote removido':
        'installed, package removed',
    'necessário para mods de script':
        'required for script mods',
    'não instalado':
        'not installed',
    'não será aplicado':
        "won't be applied",
    'origem não conferida':
        'source not verified',
    'para instalar ou atualizar':
        'to install or update',
    'para remover':
        'to remove',
    'pode abrir programas do Windows':
        'can launch Windows programs',
    'pode apagar ou renomear arquivos':
        'can delete or rename files',
    'pode carregar DLL':
        'can load a DLL',
    'por {autor}':
        'by {autor}',
    'sai do jogo (o original volta, se havia)':
        'leaves the game (the original comes back, if there was one)',
    'script Lua':
        'Lua script',
    'script grande demais para conferir':
        'script too large to check',
    'sem REFramework':
        'no REFramework',
    'sem SHA-256 publicado nesta release':
        'no SHA-256 published in this release',
    'sem hash publicado':
        'no published hash',
    'será atualizado':
        'will be updated',
    'será instalado':
        'will be installed',
    'será removido':
        'will be removed',
    'substitui o original (vai para o backup)':
        'replaces the original (goes to the backup)',
    'substitui um arquivo de outro mod (vai para o backup e volta ao desinstalar)':
        'replaces a file from another mod (goes to the backup and comes back on uninstall)',
    'tem código escondido (ofuscado)':
        'has hidden (obfuscated) code',
    'um jogo da RE Engine (Resident Evil, Monster Hunter...)':
        'a RE Engine game (Resident Evil, Monster Hunter...)',
    'um jogo da Unreal Engine':
        'an Unreal Engine game',
    'universal, para todos os jogos':
        'universal, for all games',
    'vão para o backup':
        'go to the backup',
    '{arquivo} apareceu no jogo agora há pouco. Nada foi instalado.':
        '{arquivo} just showed up in the game folder. Nothing was installed.',
    '{arquivo} foi alterado depois da instalação (edição ou atualização do jogo) e foi mantido. O original antigo está em {pasta}':
        '{arquivo} was changed after the install (edit or game update) and was kept. The old original is in {pasta}',
    '{arquivo} foi alterado por fora (talvez por uma atualização do jogo) e foi mantido no jogo.':
        '{arquivo} was changed outside the Mod Manager (maybe by a game update) and was kept in the game.',
    '{arquivo} não estava mais no jogo e o original antigo não foi devolvido. Ele está em {pasta}':
        '{arquivo} was no longer in the game, so the old original was not put back. It is in {pasta}',
    '{arquivo} tinha sido alterado por fora; cópia guardada em {pasta}':
        '{arquivo} had been changed outside the Mod Manager; a copy was saved in {pasta}',
    "{arquivo}: o backup do original está corrompido; o arquivo foi mantido no jogo. Use 'Verificar arquivos' da loja do jogo para recuperar o original.":
        "{arquivo}: the original's backup is corrupted; the file was kept in the game. Use the store's 'Verify files' to recover the original.",
    '{arquivo}: o backup do original não foi encontrado; o arquivo foi mantido no jogo.':
        "{arquivo}: the original's backup was not found; the file was kept in the game.",
    '{arquivo}: o original não confere com o backup; nada foi sobrescrito':
        "{arquivo}: the original doesn't match the backup; nothing was overwritten",
    '{erro}\n\nOs detalhes estão no log (Configurações > Abrir logs).':
        '{erro}\n\nDetails are in the log (Settings > Open logs).',
    '{erro}. Não deu para desfazer tudo agora ({detalhes}); o Mod Manager tenta de novo na próxima operação.':
        "{erro}. It couldn't all be undone now ({detalhes}); the Mod Manager will try again on the next operation.",
    '{id} não é um framework de {jogo}.':
        '{id} is not a framework for {jogo}.',
    '{lista} ficou antes de um .pak que não é do Mod Manager (provavelmente uma atualização do jogo). O jogo carrega o mais novo por cima, então o mod pode funcionar só em parte. Reinstale o mod: ele volta com o próximo número livre.':
        "{lista} is now before a .pak that isn't from the Mod Manager (probably a game update). The game loads the newer one on top, so the mod may only partly work. Reinstall the mod: it comes back with the next free number.",
    '{lista}. Isso é só um sinal: há usos legítimos, e um script pode esconder o que faz. Na dúvida, pergunte ao autor.':
        '{lista}. This is only a hint: there are legitimate uses, and a script can hide what it does. When in doubt, ask the author.',
    '{nome}   ·   {n} addon':
        '{nome}   ·   {n} addon',
    '{nome}   ·   {n} addons':
        '{nome}   ·   {n} addons',
    '{nome} ({atual} de {total})':
        '{nome} ({atual} of {total})',
    '{nome} estava entrando e não ficou na biblioteca.':
        '{nome} was being imported and was not kept in the library.',
    '{nome} importado. Marque os addons e clique em Revisar e aplicar.':
        '{nome} imported. Tick the addons and click Review and apply.',
    '{nome} instalado e conferido.':
        '{nome} installed and checked.',
    '{nome} não foi instalado pelo Mod Manager.':
        '{nome} was not installed by the Mod Manager.',
    '{nome} não é o zip oficial do {framework}.':
        '{nome} is not the official {framework} zip.',
    '{nome} não é um REFramework oficial para {jogo}.':
        '{nome} is not an official REFramework for {jogo}.',
    '{nome}: versão nova na biblioteca.':
        '{nome}: new version in the library.',
    '{nome}: {motivo}':
        '{nome}: {motivo}',
    '{n} DLL':
        '{n} DLL',
    '{n} arquivo':
        '{n} file',
    '{n} arquivo de mod instalado por fora do Mod Manager':
        '{n} mod file installed outside the Mod Manager',
    '{n} arquivo de mod sumiu':
        '{n} mod file went missing',
    '{n} arquivo sai do jogo, e o original que ele substituiu volta do backup.':
        '{n} file leaves the game, and the original it replaced comes back from the backup.',
    '{n} arquivo, {tamanho}':
        '{n} file, {tamanho}',
    '{n} arquivos':
        '{n} files',
    '{n} arquivos de mod instalados por fora do Mod Manager':
        '{n} mod files installed outside the Mod Manager',
    '{n} arquivos de mod sumiram':
        '{n} mod files went missing',
    '{n} arquivos saem do jogo, e os originais que eles substituíram voltam do backup.':
        '{n} files leave the game, and the originals they replaced come back from the backup.',
    '{n} arquivos, {tamanho}':
        '{n} files, {tamanho}',
    '{n} item(ns) não podem ser aplicados':
        "{n} item(s) can't be applied",
    '{n} jogo encontrado.':
        '{n} game found.',
    '{n} jogos encontrados.':
        '{n} games found.',
    '{n} mod':
        '{n} mod',
    '{n} mod e o REFramework':
        '{n} mod and REFramework',
    '{n} mod nem começou.':
        "{n} mod didn't start.",
    '{n} mods':
        '{n} mods',
    '{n} mods e o REFramework':
        '{n} mods and REFramework',
    '{n} mods nem começaram.':
        "{n} mods didn't start.",
    '{n} mudança aplicada.':
        '{n} change applied.',
    '{n} mudanças aplicadas.':
        '{n} changes applied.',
    '{n} pacote apagado, {tamanho} liberados.':
        '{n} package deleted, {tamanho} freed.',
    '{n} pacotes apagados, {tamanho} liberados.':
        '{n} packages deleted, {tamanho} freed.',
    '{n} script Lua':
        '{n} Lua script',
    '{n} scripts Lua':
        '{n} Lua scripts',
    '{n} verificação passou':
        '{n} check passed',
    '{n} verificações passaram':
        '{n} checks passed',
    '{ok} de {total} mod importado.':
        '{ok} of {total} mod imported.',
    '{ok} de {total} mods importados.':
        '{ok} of {total} mods imported.',
    '{opcao} está false em {arquivo}: os mods em natives/ não carregam.':
        "{opcao} is false in {arquivo}: mods in natives/ won't load.",
    '{origem} substituiu {anterior} na biblioteca (versão nova do mesmo mod)':
        '{origem} replaced {anterior} in the library (new version of the same mod)',
    '{pacote} (fora da biblioteca)':
        '{pacote} (outside the library)',
    '• Sem telemetria, sem conta, sem anúncio. Nada sobre você é enviado.\n• O Mod Manager só acessa a internet quando você baixa uma ferramenta de jogo (como o REFramework) ou verifica e baixa atualizações, e só nos endereços do GitHub.\n• Tudo o que ele fez fica na aba Atividade. Backups, biblioteca e logs ficam na pasta de dados.':
        '• No telemetry, no account, no ads. Nothing about you is sent.\n• The Mod Manager only goes online when you download a game tool (such as REFramework) or check for and download updates, and only to GitHub addresses.\n• Everything it did is in the Activity tab. Backups, library and logs are in the data folder.',
    '• {arquivo}: {motivo}':
        '• {arquivo}: {motivo}',
    '• {mod}: a versão {antes} não está mais na biblioteca; fica a {agora}.':
        '• {mod}: version {antes} is no longer in the library; {agora} stays.',
    '• {mod}: o pacote saiu da biblioteca; importe de novo para reinstalar.':
        '• {mod}: the package left the library; import it again to reinstall.',
    '• {nome} (substituiu {anterior})':
        '• {nome} (replaced {anterior})',
    '• {nome} {versao}: nenhum arquivo mudou.':
        '• {nome} {versao}: no files changed.',
    '• {nome} {versao}: novos: {novos}, alterados: {alterados}, removidos: {removidos}.':
        '• {nome} {versao}: new: {novos}, changed: {alterados}, removed: {removidos}.',
    '• {nome}: addon novo ({n} arquivo).':
        '• {nome}: new addon ({n} file).',
    '• {nome}: addon novo ({n} arquivos).':
        '• {nome}: new addon ({n} files).',
    '• {nome}: não existe mais nesta versão.':
        '• {nome}: no longer in this version.',
    'Carrega os mods Lua (pastas mods/ e maps/). O basemod (mods/base) vem junto, conferido.':
        'Loads Lua mods (mods/ and maps/ folders). The basemod (mods/base) comes with it, verified.',
    'O zip do {framework} já traz {pasta}. Nada foi instalado.':
        'The {framework} zip already includes {pasta}. Nothing was installed.',
    'pode acessar a internet':
        'can access the internet',
    'A lista de SHA-256 do {framework} que vem com o Mod Manager está estragada. Reinstale o Mod Manager.':
        'The {framework} SHA-256 list that comes with Mod Manager is damaged. Reinstall Mod Manager.',
    'Falta baixar o {nome}.':
        '{nome} still needs to be downloaded.',
    'Os arquivos do {pasta} baixados de github.com/{repo} não conferem com o SHA-256 esperado. Nada foi instalado.':
        'The {pasta} files downloaded from github.com/{repo} do not match the expected SHA-256. Nothing was installed.',
    'Abrir o site oficial':
        'Open the official site',
    'Só para o PAYDAY 2 atual (64-bit). Esta é a versão antiga (32-bit): o SuperBLT dela não sai pelo GitHub, então o Mod Manager não instala. Baixe pelo botão Abrir o site oficial (seção Legacy Branch) e siga o passo a passo de lá. Os mods de mod_overrides funcionam sem ele.':
        'Only for the current PAYDAY 2 (64-bit). This is the old version (32-bit): its SuperBLT is not released on GitHub, so Mod Manager does not install it. Get it with the Open the official site button (Legacy Branch section) and follow the steps there. mod_overrides mods work without it.',
    'Baixou e instalou {nome} {versao} de github.com/{repo} (commit {commit}, cada arquivo conferido pelo SHA-256)':
        'Downloaded and installed {nome} {versao} from github.com/{repo} (commit {commit}, every file checked by SHA-256)',
    'Biblioteca Lua que muitos mods e os mapas customizados (pasta maps/) precisam.':
        'Lua library that many mods and custom maps (maps/ folder) need.',
    'Cada arquivo é conferido pelo SHA-256 da lista que vem com o Mod Manager.':
        'Every file is checked against the SHA-256 list that comes with Mod Manager.',
    'Commit fixo {commit}.':
        'Pinned commit {commit}.',
    'Esta é a versão do BeardLib para o PAYDAY 2 legacy (32-bit). Esta pasta tem a versão atual (64-bit).':
        'This is the BeardLib version for PAYDAY 2 legacy (32-bit). This folder has the current version (64-bit).',
    'O BeardLib 5.1 em diante só roda no PAYDAY 2 atual (64-bit). Esta pasta tem a versão antiga (32-bit).':
        'BeardLib 5.1 and later only runs on the current PAYDAY 2 (64-bit). This folder has the old version (32-bit).',
    'Baixar mods':
        'Download mods',
    'Abre no navegador o site onde a comunidade publica os mods deste jogo.':
        "Opens in your browser the site where the community publishes this game's mods.",
}
