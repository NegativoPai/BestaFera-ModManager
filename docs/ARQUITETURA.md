# Arquitetura do BestaFera Mod Manager

## Camadas

```
ui/            PySide6: janela, abas, prévia, tema. Só conversa com a fachada.
aplicacao.py   Fachada (Mod Manager): o único ponto que a interface conhece. Registra a Atividade.
nucleo/        Regras do programa: instalar, prévia, análise, REFramework, perfis, diagnóstico...
infra/         Disco, rede e serialização: arquivos seguros, internet com allowlist, onde guardar.
dominio/       Dados puros, erros e política de segurança. Não importa nada das outras camadas.
i18n.py        Tradução (pt_BR é o idioma-fonte; en_US e es_419 em idiomas/).
```

Regra de dependência: `ui → aplicacao → nucleo → infra → dominio`. Nada importa `ui`.
`i18n` pode ser usado por todas (só traduz texto).

## Pastas

| Caminho | Responsabilidade |
|---|---|
| `dominio/modelos.py` | Jogo, Motor, Pacote, Addon, Registro, Perfil, Verificação, Configuração, Atividade |
| `dominio/seguranca.py` | o que nunca entra no jogo (programas e scripts do Windows), o que é código (DLL, Lua), limites contra zip bomba, arquivos permitidos na raiz do jogo |
| `dominio/catalogo.py` | jogos suportados (**jogo novo = uma linha aqui**, com o motor dele) |
| `dominio/erros.py` | erros esperados; a mensagem já nasce traduzida e vai direto ao usuário |
| `infra/arquivos.py` | hash, cópia atômica, JSON atômico, caminho seguro (bloqueia `../`, `C:`, `CON`, `a:b`, ponto final) |
| `infra/rede.py` | **única** porta para a internet: só HTTPS, só hosts da lista, redirecionamento conferido, teto de tamanho, histórico de conexões |
| `infra/armazenamento.py` | onde cada dado fica (config, atividade, estado, backups, biblioteca) |
| `infra/instancia.py` | uma instância só (mutex `BestaFeraModManager`, o mesmo do `AppMutex` do instalador) |
| `nucleo/leitor_pacote.py` | lê pacote com modinfo.ini ou solto; extrai zip com limites; recusa pasta com link |
| `nucleo/analise.py` | o que um addon grava: categoria, tamanho, SHA-256 de código, sinais em Lua (inclusive os de mods com vírus) |
| `nucleo/categorias.py` | categoria de um mod (Scripts, Modelos, Texturas, Sons, Textos, Outros) pelos arquivos dele |
| `nucleo/mods_de_fora.py` | mods no jogo que não são do Mod Manager (outro gerenciador ou cópia à mão) |
| `nucleo/plano.py` | prévia transparente (arquivo por arquivo) e aplicação em lote (remove antes, instala depois) |
| `nucleo/instalador.py` | instalar e desinstalar com diário, backup conferido por hash e recuperação |
| `nucleo/reframework.py` | releases oficiais, SHA-256 publicado conferido, zip próprio comparado com as oficiais |
| `nucleo/frameworks.py` | frameworks de outros motores (Cyberpunk: CET, RED4ext, redscript, ArchiveXL, TweakXL, Codeware; PAYDAY 2: SuperBLT e BeardLib): release oficial com SHA-256 obrigatório e lista exata de arquivos de código. O que não tem release (basemod do SuperBLT, BeardLib) é baixado do zip de um commit fixo no GitHub e cada arquivo é conferido por uma lista em `recursos/*.sha256` (`ferramentas/lista_sha256_commit.py`) |
| `nucleo/atualizacoes.py` | versão nova do Mod Manager: consulta (desligada por padrão), download do instalador conferido pela assinatura do mantenedor e por SHA-256 (GitHub e SHA256SUMS.txt assinado) e abertura em modo silencioso |
| `nucleo/assinatura.py`, `infra/ed25519.py` | raiz de confiança do atualizador: assinatura SSHSIG (Ed25519) do SHA256SUMS.txt, com a chave do mantenedor fixa no código ([ASSINATURA.md](ASSINATURA.md)) |
| `nucleo/app_instalado.py` | o próprio app instalado: acha o desinstalador do Windows e abre instalador ou desinstalador fora do app |
| `nucleo/perfis.py` | salvar perfis e calcular a diferença para a prévia |
| `nucleo/pontos.py` | pontos de restauração antes de cada Aplicar, para "Desfazer última aplicação" (só dados, nunca arquivos do jogo) |
| `nucleo/biblioteca.py` | estante de pacotes importados; reconhece versão nova do mesmo mod (`leitor_pacote.identidade`) e compara as versões por SHA-256 |
| `nucleo/conferencia.py` | "Conferir arquivos dos mods": compara cada arquivo de mod no jogo e cada original no backup com o SHA-256 da instalação (só lê) |
| `nucleo/detector.py` | acha jogos na Steam, no Game Pass, na Epic (manifestos do launcher, `.egstore`) e no GOG (registro, `goggame-<id>.info`) |
| `nucleo/lancador.py`, `verificador.py`, `leitor_log.py` | abrir o jogo pelo launcher certo, diagnóstico, log do REFramework |
| `ui/tema.py` | sistema visual inteiro (cores, tamanhos, QSS) |
| `ui/widgets.py` | selo, cartão, estado vazio, links e dicas seguros |
| `ui/previa.py` | diálogo da prévia |
| `ui/desinstalacao.py` | tela do `--desinstalar`: restaurar os jogos ou manter os mods |
| `ui/traducao_qt.py` | traduções do próprio Qt (menu de clique direito, botões padrão) |
| `ui/paginas/*.py` | uma aba por arquivo, todas herdam de `paginas/base.py` |

## Segurança

**Pacotes de mod** (`dominio/seguranca.py` + `leitor_pacote.py`):
1. Zip conferido antes de extrair: até 50 mil arquivos, até 16 GB, taxa de compressão anormal recusada, e a extração para se o arquivo passar do tamanho declarado.
2. Caminhos: nada sai da pasta (`juntar_seguro`), e nomes que só quebram no Windows são recusados.
3. Pasta importada com link simbólico ou junção é recusada (poderia puxar arquivos de qualquer lugar do PC).
4. Programas e scripts do Windows (`.exe`, `.bat`, `.ps1`, `.vbs`, `.lnk`...) recusam o pacote inteiro.
5. Na raiz do jogo só entram os arquivos do REFramework; documentação solta é ignorada; o resto recusa o pacote.
6. DLLs são mostradas na prévia com SHA-256 e exigem confirmação reforçada.

**Instalação** (`instalador.py`):
1. O **estado** é a fonte da verdade: só é desinstalado o que está registrado.
2. O **diário** guarda o plano e o hash de cada original antes de tocar no disco; queda no meio é desfeita na próxima operação, e um backup só volta se o hash conferir.
3. Cópias atômicas: arquivo pela metade nunca fica no lugar. O SHA-256 do que foi gravado sai da própria cópia; se o pacote mudar no meio da instalação, tudo é desfeito.
4. Conflito com outro addon: nada é instalado. Arquivo mudado por fora é preservado.
5. Versão nova de um mod só substitui a anterior na biblioteca quando a identidade é forte (mesmo nome e autor no modinfo.ini, ou mesmo id de mod do Nexus); nunca por número solto no fim do nome. Levar a versão nova para o jogo passa pela prévia.
6. Backups só saem depois do estado gravado. Pastas criadas pelo app são apagadas quando ficam vazias, mesmo que outro addon segurasse.

**REFramework conferido**: o registro do REFramework guarda como ele foi conferido (`oficial`, `zip_oficial`
ou `nao_conferido`) e o SHA-256 do dinput8.dll. A tela só diz "conferido" se o arquivo de agora for o mesmo.
O id de pacote `reframework` é reservado (`dominio/seguranca.IDS_RESERVADOS`), e todo id que começa com `fw-`
também (`seguranca.id_reservado`), porque é dos frameworks.

**Frameworks** (`nucleo/frameworks.py`, aba Frameworks): rodam código dentro do jogo, então nunca entram como
mod (o leitor recusa qualquer arquivo das `DefinicaoJogo.pastas_de_framework` e manda para a aba). Só a release
mais recente do repositório oficial, só com SHA-256 publicado (sem ele, nada é instalado), cada DLL/ASI/EXE do zip
na lista exata do framework e o resto nas pastas dele; arquivo que cairia numa pasta de mod do jogo recusa o zip.
O único EXE aceito é o `engine/tools/scc.exe` do redscript, que o jogo roda; o app nunca executa nada. A cópia
conferida fica em `<biblioteca>/.frameworks/fw-<id>` (fora da lista de mods) e o registro guarda um SHA-256 de
todos os arquivos de código: a tela só diz "conferido" enquanto eles forem os mesmos. Um framework em
`frameworks.SUSPENSOS` aparece na aba com o motivo, não instala, e mod que cairia na pasta dele (`usado_por`)
é recusado na importação. Reativar = apagar a linha (hoje: CET, acusado pelo Defender na 1.39.2).

**Internet** (`infra/rede.py`): só `api.github.com`, `github.com` e os dois domínios de download do GitHub, por HTTPS. O REFramework só é instalado se o SHA-256 bater com o publicado pelo GitHub.

**Interface**: texto de terceiros nunca vira HTML (rótulos, selos e caixas em texto puro; dicas escapadas). Links só abrem `github.com` e `www.virustotal.com`.

## Vários jogos e motores

`DefinicaoJogo.motor` diz o que o jogo suporta. Hoje há `Motor.RE_ENGINE` (REFramework, pacotes com modinfo.ini,
`natives/STM` ↔ `natives/MSG`), `Motor.REDENGINE` (Cyberpunk 2077), `Motor.DIESEL` (PAYDAY 2 e PAYDAY 2 legacy), `Motor.UNREAL` (mods `.pak`) e `Motor.OUTRO`.
A aba REFramework e as checagens dele só aparecem para RE Engine (`Pagina.aplica_a`). Para um motor novo com
carregador próprio: um valor em `Motor`, um módulo em `nucleo/` como o `reframework.py`, e uma aba que responde `aplica_a`.

**Raiz e pastas de mod.** `JogoInstalado.pasta` é sempre a **raiz** do jogo, e todo caminho de mod é relativo
a ela. No RE Engine o executável fica na raiz. Nos outros motores ele pode ficar numa subpasta
(`DefinicaoJogo.subpasta_executavel`, ex.: `bin/x64`), e o detector aceita tanto a raiz quanto essa subpasta,
mas só se o caminho bater com o catálogo. Use `jogo.executavel` e `jogo.pasta_executavel`, nunca
`jogo.pasta / executaveis[0]`.

**Regras por motor** (`seguranca.regras_do_jogo`). O RE Engine usa as listas de sempre (arquivos conhecidos do
REFramework na raiz, DLL só em `reframework/plugins/`, `.pak` na raiz do addon vira o próximo patch numerado ou, nos jogos com `DefinicaoJogo.pak_mods`
(RE9, MH Wilds, MH Stories 3), vai para `pak_mods/<addon>/`, que o REFramework carrega; veja `nucleo/paks.py`). Fora dele a regra é
fechada: nada solto na raiz e todo arquivo dentro de uma das `DefinicaoJogo.pastas_de_mod`
(obrigatórias fora do RE Engine; o catálogo nem importa sem elas). Arquivo fora delas recusa o pacote inteiro,
até `.ini` e `.txt`. DLL de mod só nas `DefinicaoJogo.pastas_de_dll` (no Cyberpunk, `red4ext/plugins/`, sempre
com confirmação reforçada na prévia). Quem lê pacote (`leitor_pacote`, `biblioteca`, `analise`) recebe as regras
do jogo da biblioteca. Os frameworks do jogo ficam em `nucleo/frameworks.py` (acima); UE4SS e outros entram depois.

## Idiomas

Todo texto que o usuário lê passa por `t("texto em português", campo=valor)`. Constantes de módulo usam
`marcar("...")` e são traduzidas na hora de mostrar. O teste `tests/test_i18n.py` falha se algum texto
ficar sem tradução, se sobrar tradução ou se os campos `{x}` não baterem.

## Como estender

- **Jogo novo:** uma linha em `dominio/catalogo.py` (fora do RE Engine, com `pastas_de_mod` e, se for o caso, `subpasta_executavel`). Para o site acompanhar, ponha o id num grupo de `GRUPOS` em `ferramentas/gerar_site.py` e rode `python ferramentas/gerar_site.py`; o `tests/test_site.py` falha se faltar. O mesmo script atualiza a versão do instalador nos comandos de conferência e a Content-Security-Policy da página (hash de cada `<script>`): depois de editar um script do site, rode-o de novo.
- **Checagem nova:** `_checar_x(ctx)` em `nucleo/verificador.py`, em `CHECAGENS`; se corrigível, trate em `corrigir`.
- **Aba nova:** `ui/paginas/x.py` herdando de `Pagina`, com `titulo = marcar("...")`, e registrada em `ui/janela.py`.
- **Formato de pacote novo:** `nucleo/leitor_pacote.py`, que devolve sempre `Pacote` e `Addon`.

## Distribuição

- `ferramentas/gerar_exe.py`: PyInstaller em pasta (sem UPX), com informações de versão no .exe.
- `instalador/BestaFera-ModManager.iss`: Inno Setup por usuário, sem administrador, com a tela "antes de instalar".
- `.github/workflows/release.yml`: a cada tag `vX.Y.Z`, testa, gera .exe e instalador, `SHA256SUMS.txt`
  e atestado de origem, e cria a release em **rascunho**. O mantenedor confere o atestado, assina o
  `SHA256SUMS.txt` no PC dele (`ferramentas/assinar_release.py`, chave fora do GitHub) e só então publica. Só o instalador é publicado: uma versão
  portátil não teria desinstalador e deixaria dados para trás.

## Desinstalação sem resto

O desinstalador (`instalador/BestaFera-ModManager.iss`) roda `"BestaFera Mod Manager.exe" --desinstalar`
antes de apagar o programa. O app lista o que ainda está instalado nos jogos e, se houver algo,
pergunta se devolve os jogos ao original ou mantém os mods (`--silencioso`: restaura sem perguntar).
O código de saída (`SaidaDesinstalacao` em `aplicacao.py`) diz ao desinstalador o que fazer com a pasta
de dados: `0` apaga, `3` mantém (há backups que ainda servem, por exemplo jogo aberto ou HD desconectado)
e avisa, `4` mantém porque o app estava aberto. Jogo cuja pasta sumiu com a unidade presente conta como
desinstalado da loja e não segura os dados.
