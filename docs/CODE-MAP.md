# Code map and glossary (English)

The code, comments and commits are in Portuguese. The app itself is translated; the source is not. This page is enough to find your way around without translating everything.

## Where things are

```
src/bestafera_modmanager/
  __main__.py      entry point, logging
  aplicacao.py     facade: the only module the UI calls; writes the Activity log
  i18n.py          t()/tn() translation; Portuguese text is the key
  idiomas/         en_us.py, es_419.py (translations, checked by tests/test_i18n.py)
  dominio/         plain data, errors, game catalog, security policy (imports nothing else)
    catalogo.py      supported games (exe, store ids, mod folders, engine)
    modelos.py       dataclasses: game, package, addon, install state
    seguranca.py     what may be installed where, per engine
  infra/           disk and network
    arquivos.py      safe path join, atomic copy/JSON, SHA-256
    rede.py          the only network access: HTTPS + GitHub allowlist
    armazenamento.py where data lives (%LOCALAPPDATA%)
  nucleo/          the logic
    leitor_pacote.py read/extract a zip or folder into the library, with all limits
    biblioteca.py    the library: import, list, replace with a new version
    instalador.py    install/uninstall with journal, backup and rollback
    plano.py         preview and batch apply
    paks.py          .pak mods (numbered patches, pak_mods/)
    reframework.py   REFramework download and install
    frameworks.py    Cyberpunk frameworks (RED4ext, redscript...) and PAYDAY 2 SuperBLT + BeardLib
    reconhecer.py    "this mod is for another game"
    verificador.py   diagnostics and one-click fixes
    atualizacoes.py  app updates; assinatura.py checks the release signature
  ui/              PySide6; paginas/ has one module per tab
tests/             pytest; UI tests run with QT_QPA_PLATFORM=offscreen
ferramentas/       build the exe, sign a release, generate the website
docs/              ARQUITETURA.md (architecture, security rules), ASSINATURA.md (signing), website
instalador/        Inno Setup script and installer texts
```

## Glossary

| Portuguese | English |
|---|---|
| jogo / jogo instalado | game / installed game |
| definição (`DefinicaoJogo`) | catalog entry for a game |
| motor | engine |
| loja | store (Steam, Game Pass, Epic, GOG) |
| pacote | package (one imported zip or folder) |
| addon | one installable unit inside a package (one `modinfo.ini`) |
| chave | key `package/addon`, the id of an installed addon |
| biblioteca | library (extracted copies of imported packages) |
| importar / importar vários | import / batch import |
| prévia / plano | preview / plan |
| aplicar | apply |
| instalar / desinstalar | install / uninstall |
| diário | journal (written before an install, used for rollback) |
| desfazer | undo / roll back |
| backup / alterados | backup of originals / files changed outside the app, saved on uninstall |
| estado / registro | install state / install record of one addon |
| conferir / conferência | verify (by SHA-256) |
| recusar / bloqueado | refuse / blocked |
| pasta de mod | mod folder (where a game loads mods) |
| raiz | game root folder |
| perfil | profile |
| diagnóstico / verificador | diagnostics |
| atividade | activity log |
| andamento / cancelar | progress / cancel |
| núcleo, domínio, infra | core, domain, infrastructure layers |

Before a pull request, read the English part of [CONTRIBUTING.md](../.github/CONTRIBUTING.md).
