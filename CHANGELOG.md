# Changelog do BestaFera Mod Manager

## 0.4.0
**Licença**
- A partir desta versão o código sai sob a **GNU GPL v3 ou posterior** (GPL-3.0-or-later). Continua livre para usar, estudar, alterar e compartilhar; quem distribuir o programa, alterado ou não, tem de oferecer o código-fonte sob a mesma licença. As versões até a 0.3.0 foram publicadas sob a MIT e continuam valendo assim. O nome e a logo seguem a política do `docs/TRADEMARK.md`.

**Uso**
- Primeiro jogo fora da RE Engine: **Cyberpunk 2077** (Steam, GOG e Epic), com mods `.archive` em `archive\pc\mod`. Detectado sozinho como os outros, com prévia, backup e hash iguais. Mod que vem só com o arquivo (`roupa.archive` solto no zip) vai sozinho para `archive\pc\mod`. Ainda não foi testado no jogo de verdade.
- Cyberpunk 2077 com mods de script: aba **Frameworks** nova, que instala Cyber Engine Tweaks, RED4ext, redscript, ArchiveXL, TweakXL e Codeware direto da release oficial de cada um no GitHub, mostrando versão e SHA-256 antes. E a aba Mods passa a aceitar mods Lua do CET (`bin\x64\plugins\cyber_engine_tweaks\mods`), redscript (`r6\scripts`), TweakXL (`r6\tweaks`), Input Loader (`r6\input`) e plugins do RED4ext (`red4ext\plugins`, DLL com confirmação reforçada). O Diagnóstico avisa quando um mod instalado precisa de um framework que não está no jogo. REDmod continua de fora.
- **Cyber Engine Tweaks suspenso por enquanto.** O Windows Defender e alguns antivírus acusam a versão 1.39.2 do CET ([issue no repositório do CET](https://github.com/maximegmd/CyberEngineTweaks/issues/1102)), e os mantenedores ainda não responderam. Até lá, a aba Frameworks mostra o CET com esse aviso e não instala, e mods Lua do CET são recusados na importação com o mesmo motivo. Os outros frameworks seguem normais. O CET volta quando houver resposta (#45).
- **PAYDAY 2**, nas duas versões, cada uma com o seu nome na lista: **PAYDAY 2** (a atual, 64-bit, `PAYDAY2.exe`) e **PAYDAY 2 (legacy)** (a antiga, 32-bit, `payday2_win32_release.exe`). O app reconhece pelo executável; se os dois estiverem na pasta, vale o 64-bit. Mods de arquivos (texturas, modelos, sons) vão para `assets\mod_overrides`, mods Lua para `mods` e mapas do BeardLib para `maps`. Mod que vem só como a pasta dele (`WolfHUD\mod.txt`, `Minha Skin\units\...`) vai sozinho para a pasta certa. Plugin em DLL de mod é recusado. Testado no jogo de verdade, com SuperBLT e BeardLib.
- PAYDAY 2 64-bit: o **SuperBLT** (carregador dos mods Lua) entra pela aba Frameworks, da release oficial no GitHub com o SHA-256 conferido. O basemod (`mods\base`) não tem release no GitHub e o SuperBLT o baixaria de outro site sem conferir; por isso o Mod Manager baixa do GitHub o commit da versão oficial (v1.5.3) e confere o SHA-256 de cada arquivo antes de instalar. No PAYDAY 2 (legacy) o SuperBLT antigo não sai pelo GitHub, então o app não instala: a aba Frameworks mostra o botão para o site oficial (superblt.znix.xyz). Os mods de `mod_overrides` funcionam sem ele.
- PAYDAY 2: o **BeardLib** (biblioteca de muitos mods e dos mapas customizados) entra pela aba Frameworks. Ele não tem release no GitHub, então vem do commit da tag oficial e cada arquivo é conferido pelo SHA-256 antes de instalar: a 5.1.3 no PAYDAY 2 e a 5.0.6 no legacy (a 5.1 em diante só roda no 64-bit). Um zip do BeardLib importado como mod é recusado e aponta para a aba.
- PAYDAY 2: botão **Baixar mods** na aba Mods, que abre o ModWorkshop (modworkshop.net/g/payday-2), o site onde ficam os mods do jogo. O app só abre a página no navegador; o download continua sendo pelo zip, com a prévia de sempre.
- A prévia de mods Lua avisa também quando o script acessa a internet (`dohttpreq` do SuperBLT) ou carrega DLL (`blt.load_native`).
- Aba Mods em todos os jogos: as categorias (Scripts, Modelos, Texturas, Sons, Textos) reconhecem também os arquivos do PAYDAY 2 e do Cyberpunk. Mods do PAYDAY 2 mostram autor, versão, descrição e imagem do `mod.txt`; em qualquer jogo, um mod sem `modinfo.ini` usa como capa uma imagem chamada `screenshot`, `preview`, `cover` ou `thumbnail`.
- Diagnóstico no Game Pass: o RE2 (e outros jogos com o executável protegido) não dá mais "Permission denied" ao verificar. A versão do jogo passa a ser comparada pelo tamanho e pela data, e o diagnóstico diz isso.
- Quando o antivírus do Windows bloqueia um download (comum com o CET), a mensagem diz isso, com a origem e o SHA-256 publicado, em vez de "[Errno 22] Invalid argument".
- Jogos fora da RE Engine não mostram mais nada do REFramework: o log dele some do Diagnóstico, e os avisos de "jogo atualizado", "Desinstalar todos" e Perfis falam dos frameworks. Um teste passa por todas as telas de cada jogo de outro motor e barra qualquer texto da RE Engine.

**Interface**
- Mods em .pak nos jogos da RE Engine (como muitos do Resident Evil 9). O .pak entra na raiz do jogo com o próximo número de patch livre (`re_chunk_000.pak.sub_000.pak.patch_003.pak`, por exemplo), nunca com o nome que veio no zip, então nenhum .pak do jogo é sobrescrito. Ao desinstalar, os .pak de mod acima descem um número para não deixar buraco; .pak do jogo ou de outro gerenciador nunca é renomeado. Se uma atualização do jogo usar o mesmo número, o arquivo novo do jogo fica, e o Diagnóstico avisa quando um .pak oficial novo passa a carregar por cima de um mod. Ainda não testado no jogo de verdade.
- No Resident Evil 9, no MH Wilds e no MH Stories 3 o .pak de mod vai para a pasta `pak_mods`, que o REFramework desses jogos carrega sozinho, com o nome que veio no zip (cada mod numa subpasta). No RE9 o .pak numerado na raiz não carregava: a skin instalava, mas não aparecia no jogo. Quem já instalou um .pak nesses jogos vê um aviso no Diagnóstico; é só desinstalar e instalar o mod de novo. O Diagnóstico também avisa se a opção "PAK Directory Loading" estiver desligada no REFramework.
- Importar vários mods de uma vez: "Importar mod > Arquivos .zip..." aceita vários arquivos, e arrastar vários .zip para a janela importa todos (antes só o primeiro entrava). Cada mod entra ou é recusado sozinho: um pacote recusado no meio (por exemplo, com um script do Windows) aparece num resumo com o motivo e os outros entram normalmente.
- Barra de progresso no rodapé, à esquerda, com o nome do mod que está sendo importado e quantos faltam. Também aparece ao conferir arquivos e ao baixar.
- A barra também aparece ao importar um .zip ou uma pasta só, e anda conforme os arquivos são extraídos. Do lado dela, "Cancelar" para a importação: o mod que estava entrando não fica pela metade na biblioteca (se era versão nova, a antiga continua), e os que já tinham entrado ficam.
- Mod de outro jogo é recusado antes de extrair, com o motivo: "Este mod parece ser de Cyberpunk 2077, não de Resident Evil 9". Reconhece Cyberpunk, Unreal Engine e RE Engine pelos nomes das pastas.
- "Não reconheci o pacote" agora mostra o que tem no zip, e leia-me ou imagem soltos ao lado da pasta do mod não atrapalham mais.
- Pasta ou zip que só tem .zip dentro (a pasta de downloads, um zip com vários mods zipados) vira um lote: cada .zip de dentro é importado sozinho, com as conferências de sempre. Só um nível: zip dentro de zip dentro de zip não é aberto. Pasta acima de 8 GB é recusada antes de copiar (o mesmo limite do zip).
- Zip de zips com variantes do mesmo nome (`Opção A/mod.zip` e `Opção B/mod.zip`): cada uma vira um pacote (`Opção A - mod`, `Opção B - mod`). Antes a segunda substituía a primeira na biblioteca e a tela dizia "atualização". Dois arquivos com o mesmo nome escolhidos no mesmo lote também não se sobrescrevem mais: o segundo é recusado com o motivo.
- Importar vários mods ficou bem mais rápido com a biblioteca cheia: cada zip relia todos os pacotes para achar a versão anterior (20 zips numa biblioteca de 200 mods: de 18,6 s para 0,7 s).
- Um arquivo de dados de pacote corrompido na biblioteca não esvazia mais a aba Mods.
- A pasta de dados não acumula mais lixo: o zip do REFramework e dos frameworks saía da internet para `downloads\` e ficava lá para sempre (um por versão, e também a cópia de cada zip escolhido à mão). Agora sai depois de instalar ou de ser recusado. Sobra de importação interrompida (pasta oculta `.importando_*` na biblioteca) é apagada na próxima importação.
- Lista de jogos na lateral: o nome da loja aparece menor, embaixo do nome do jogo, e com 5 jogos ou mais a lista se agrupa por série (Resident Evil, Monster Hunter, Onimusha, outros).
- Aba Mods: os detalhes do mod ficam alinhados ao topo (antes flutuavam no meio de um espaço vazio quando o mod não tinha imagem) e "será removido" aparece em vermelho, diferente de "será instalado".
- Textos com plural de verdade nos três idiomas: "Aplicar 1 mudança", "Aplicar 5 mudanças", em vez de "mudança(s)".
- Prévia: tamanhos alinhados à direita, SHA-256 em fonte de largura fixa e colunas que não ficam espremidas.
- Diagnóstico: o que passou fica junto num cartão compacto; cada problema continua no próprio cartão, em cima.
- Boas-vindas: os quatro pontos viraram cartões com título.
- Texto apagado com mais contraste (WCAG AA).

**Por dentro (repositório)**
- Raiz do repositório enxuta: os `.bat` de gerar e rodar estão em `ferramentas\` (`ferramentas\GERAR EXE.bat`, `ferramentas\GERAR INSTALADOR.bat`, `ferramentas\RODAR SEM EXE.bat`), `CONTRIBUTING`, `SECURITY` e `CODE_OF_CONDUCT` em `.github\` e `TRADEMARK` em `docs\`.

**Por dentro (base para jogos de outros motores, #31)**
- Cada jogo do catálogo pode ter o executável numa subpasta (como `bin\x64` no Cyberpunk) e uma lista fechada de pastas de mod. O app guarda a raiz do jogo e aceita tanto a raiz quanto a pasta do exe ao adicionar um jogo à mão.
- Regras de segurança por motor: fora do RE Engine nada vai solto na raiz, DLL só onde o jogo carrega plugins e qualquer arquivo fora das pastas de mod recusa o pacote inteiro. Nos jogos do RE Engine nada muda.

**Segurança (frameworks, #41)**
- Um framework nunca entra pela aba Mods: o pacote é recusado com o nome dele e manda para a aba Frameworks.
- Na aba Frameworks, sem SHA-256 publicado na release não há instalação (não existe "instalar mesmo assim"). Cada DLL, ASI ou EXE do zip tem de estar na lista do framework e o resto nas pastas dele; qualquer coisa fora disso, inclusive um mod escondido no zip, recusa tudo. O único EXE que entra no jogo é o compilador do redscript (`engine\tools\scc.exe`), que o próprio jogo roda.
- A resposta do GitHub fora do formato esperado vira uma mensagem de erro, e o nome do zip da release é conferido inteiro.
- Se um arquivo de código de um framework mudar depois da instalação, a aba e o Diagnóstico deixam de dizer "conferido".

## 0.3.0
**Uso**
- 14 jogos novos da RE Engine, todos os que o REFramework suporta oficialmente: Resident Evil Requiem, Devil May Cry 5, Street Fighter 6, Monster Hunter Rise, Wilds e Stories 3, Dragon's Dogma 2, Dead Rising Deluxe Remaster, Ghosts 'n Goblins Resurrection, Apollo Justice: Ace Attorney Trilogy, Kunitsu-Gami, Onimusha 2, Onimusha: Way of the Sword e Mega Man Star Force Legacy Collection. Detectados sozinhos como os Resident Evil, com REFramework, backup e prévia iguais. Ainda não foram testados em jogo de verdade; avisos de problema são bem-vindos nas issues.
- Atualizar mods de verdade: a versão nova de um mod agora é reconhecida mesmo com outro nome de arquivo (como os do Nexus Mods, `Mod-123-1-1-1800000000.zip`), pelo nome e autor do `modinfo.ini` ou pelo id do mod no Nexus. Antes ela virava outro mod e a prévia barrava por conflito com a versão antiga. Ao importar, a caixa "Novidades do mod" mostra o que mudou arquivo por arquivo (novos, alterados, removidos) e avisa DLL ou Lua novos.
- "Atualizar todos (N)..." na aba Mods: leva todas as versões novas para o jogo numa prévia só, em vez de um mod por vez.
- "Conferir arquivos dos mods" no Diagnóstico: lê cada arquivo de mod no jogo e cada original no backup e compara com o SHA-256 da instalação. Mostra o que sumiu, o que foi trocado por fora (por exemplo, por uma atualização do jogo) e backup danificado, e oferece reinstalar os mods afetados pela prévia. Não muda nada sozinho.
- "Desfazer última aplicação..." na aba Mods: antes de cada Aplicar o app anota o que estava instalado (os 10 últimos por jogo) e volta para lá com prévia. Uma versão antiga que já foi substituída na biblioteca não volta, e o app avisa.

**Desempenho**
- A prévia e o Aplicar não releem mais a biblioteca inteira a cada mod. Com 40 pacotes, revisar 20 mods caiu de 7,8 s para 0,2 s e aplicar de 9,6 s para 1,5 s; o Diagnóstico caiu de 0,8 s para 0,2 s.
- Instalar lê cada arquivo uma vez a menos: o SHA-256 sai da própria cópia.

**Segurança**
- O atualizador passa a exigir a assinatura do mantenedor: o `SHA256SUMS.txt` de cada release vem com `SHA256SUMS.txt.sig`, assinado com uma chave Ed25519 que fica fora do GitHub, e o app só abre o instalador se essa assinatura conferir com a chave fixa no código. Assim, nem quem tomar a conta ou um token do GitHub consegue empurrar um instalador falso pela atualização. Release sem assinatura válida não atualiza pelo app: o aviso manda para a página da release. Como funciona e como conferir: [docs/ASSINATURA.md](docs/ASSINATURA.md).
- Se um arquivo do pacote mudar no meio da instalação, a instalação inteira é desfeita.
- Pastas da biblioteca que são link (atalho de pasta) são ignoradas.
- Teste novo garante que cada jogo do catálogo tem id seguro como nome de pasta, executável que é só um nome de arquivo e não se repete entre jogos, appid da Steam único e prefixo do REFramework que não faz o zip antigo de um jogo servir para outro.

## 0.2.1
**Uso**
- Atualizar pelo próprio app: quando sai uma versão nova, o aviso mostra as novidades e o botão "Atualizar agora" baixa o instalador, confere, fecha o Mod Manager, atualiza e abre de novo. Mods, backups e configurações continuam como estão. Quem está na 0.2.0 baixa esta versão pelo GitHub uma última vez; daqui para frente a atualização é por dentro do app.
- "Desinstalar o Mod Manager..." nas Configurações: fecha o app e abre o desinstalador do Windows, que pergunta se você quer devolver os jogos ao original ou manter os mods.
- As caixas de escolha (idioma, cor, tamanho da interface...) ganharam uma seta, para não parecerem botões.

**Segurança**
- O atualizador só baixa da release mais recente do repositório oficial, por HTTPS, e só abre o instalador se o SHA-256 bater com o que o GitHub publica e com o SHA256SUMS.txt da release. O hash é conferido de novo logo antes de abrir, e o app nunca volta para uma versão mais antiga.
- A atualização apaga os arquivos do programa da versão anterior antes de copiar os novos, para nada velho ficar misturado.

## 0.2.0
**Uso**
- Desinstalar na hora: botão "Desinstalar" no painel do mod e no clique direito, com confirmação que diz quantos arquivos saem e que os originais voltam do backup. "Desinstalar todos..." tira todos os mods de uma vez (o REFramework fica).
- "Instalar..." no painel do mod abre a prévia só daquele mod, sem mexer nas outras marcações.
- Duplo clique num mod marca ou desmarca, igual à caixa.
- Categorias: Scripts, Modelos, Texturas, Sons, Textos e Outros, deduzidas dos arquivos de cada mod, com contagem na lista da esquerda. Dá para trocar a categoria de um mod pelo clique direito.
- Configurações novas: cor de destaque (azul-gelo, roxo, rosa, turquesa ou cinza), tamanho da interface (90% a 150%), o que fazer com o Mod Manager ao jogar (deixar aberto, minimizar ou fechar) e espaço em disco, com limpeza dos pacotes que não estão instalados em nenhum jogo.

**Segurança**
- Mods de outros gerenciadores ou copiados à mão agora são reconhecidos: o Diagnóstico avisa, e a prévia mostra em amarelo quando um mod daqui substitui um arquivo deles. Esse arquivo vai para o backup e volta ao desinstalar.
- Dois sinais novos nos scripts Lua, vindos de casos reais de mods com vírus: citar programas do Windows usados por vírus (PowerShell, cmd, mshta, certutil...) e código escondido (ofuscado).
- Dependências conferidas contra vulnerabilidades conhecidas (nenhuma encontrada); actions do GitHub atualizadas para as versões com Node 24.

## 0.1.0 (primeira versão pública)
**Segurança**
- REFramework: aceita o zip universal atual do nightly; confere o SHA-256 publicado pelo GitHub antes de instalar; só HTTPS e só endereços do GitHub, inclusive nos redirecionamentos; teto de tamanho; zip escolhido à mão é comparado com as releases oficiais.
- Pacotes: limites contra zip bomba; programas e scripts do Windows recusados; arquivos soltos na raiz do jogo só os do REFramework; nomes perigosos no Windows recusados; pasta com link recusada.
- Prévia mostra DLLs (com SHA-256 e consulta no VirusTotal) e scripts Lua com sinais de atenção; DLL exige confirmação reforçada.
- Texto de mods nunca vira HTML na interface; links só para GitHub e VirusTotal; abrir jogo do Game Pass confere o identificador do manifesto.

**Uso**
- Marcar e aplicar: as caixas só agendam; "Revisar e aplicar" mostra a prévia arquivo por arquivo.
- Busca, filtros, menu de clique direito, atualização de addon pelo menu, dica de arrastar.
- Abas novas: Atividade (histórico do que o app fez) e Configurações (idioma, atualizações, privacidade, sobre).
- Idiomas: Português (Brasil), English (US) e Español (Latinoamérica), no app, no instalador e na página. Os textos do próprio Qt (menu de clique direito, botões padrão) também saem traduzidos. O idioma escolhido no instalador é o que o app usa ao abrir pela primeira vez.
- Desinstalação sem resto: se algum jogo ainda tiver mods, o app pergunta se devolve os jogos ao original ou mantém os mods; depois o desinstalador apaga programa, atalhos e pasta de dados. A pasta só fica se um jogo não puder ser restaurado naquela hora, e o usuário é avisado.
- Diagnóstico por jogo: trocar de jogo mostra o diagnóstico dele e voltar mostra o do anterior; resultados que chegam depois da troca (diagnóstico, versões do REFramework, conferência de zip) nunca aparecem nem agem no jogo errado.
- Uma instância só: abrir o app de novo avisa que ele já está aberto, e o instalador pede para fechá-lo antes de atualizar ou desinstalar.
- Restaurar jogo original, tirar jogo da lista, ícone do jogo, primeira execução guiada, janela e último jogo lembrados.
- Versão no canto inferior direito: verde atualizado, vermelho desatualizado (consulta opcional, desligada por padrão).
- Visual novo: uma cor de destaque (azul-gelo), estados em verde/amarelo/vermelho, sem gradientes.
- Identidade visual própria: um B feito de código entre chaves, { B }, em cor neutra (independente da cor de destaque). Ícone com placa grafite no Windows, no instalador e na aba do navegador; símbolo solto na barra lateral e no cabeçalho da página.
- Página do projeto (GitHub Pages) em `docs/index.html`, em português, inglês e espanhol, sem nenhum recurso de fora.

**Revisão independente de segurança (todos os achados corrigidos e com teste)**
- O id "reframework" é reservado: um mod comum não consegue se passar pelo REFramework. O selo "conferido" só aparece se o dinput8.dll de agora for exatamente o que foi conferido.
- Zip escolhido para o REFramework é copiado para a pasta do Mod Manager e só essa cópia é conferida e instalada.
- Bloqueados também `.url`, `.scf`, `.library-ms` e outros arquivos que o Explorer processa só de abrir a pasta; DLL só na raiz permitida e em `reframework/plugins`; nada perigoso fica nem na biblioteca.
- Nomes que o NTFS trata diferente (`nul .txt`, `LONGFI~1.TEX`) recusados; conflitos comparados com `casefold`.
- Backup conferido por hash logo após a cópia e antes de voltar; recuperação só apaga o que é o arquivo do mod; atualização do jogo que recria um arquivo não é desfeita.
- Release no GitHub: build só com leitura, lint (ruff) e testes em todo push, dependências travadas com hash, actions fixadas por SHA, Inno Setup em versão fixa.
- Python 3.12 ou mais novo; PySide6-Essentials (exe menor).

**Lojas**
- Jogos achados sozinhos na Steam, no Game Pass (app Xbox), na Epic e no GOG; pasta indicada à mão também ganha a loja certa pelas marcas da pasta. O botão Jogar abre pela Steam, pela Epic ou pelo app Xbox; GOG e pasta manual abrem o executável.

**Base**
- Motor do jogo no catálogo: preparado para jogos que não são Resident Evil.
- Instalador (Inno Setup) sem administrador e com a tela "antes de instalar"; GitHub Actions gera a release com SHA256SUMS e atestado de origem.
- Pastas vazias criadas pelo app não sobram mais quando vários addons dividem a mesma pasta.

**Antes da versão pública** (testes internos, com o nome provisório "ModMenu")
- Detecção de jogos RE no Game Pass e na Steam, importação de pacotes com modinfo.ini, instalação com backup, conflito e desfazer automático, perfis, instalação do REFramework, diagnóstico com correções, leitor de erros do log e botão Jogar.
- Diário de transação com hash do original, cópia atômica, jogo movido de pasta, saídas de emergência que nunca mexem no jogo.
