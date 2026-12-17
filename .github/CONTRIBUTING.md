# Contributing / Como contribuir

**[English](#english)** · **[Português](#português)**

---

## English

Thanks for helping. Issues and pull requests can be written in English or Portuguese. By taking part you agree to the [code of conduct](CODE_OF_CONDUCT.md).

### Setting up

Requires Windows and Python 3.12 or newer. Always use a local virtual environment, never your global Python:

```
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
python -m bestafera_modmanager
```

### Before opening a pull request

All three must pass (GitHub Actions runs them too):

```
python -m ruff check src tests ferramentas
python -m ruff format --check src tests ferramentas
python -m pytest -q
```

A bug fix should come with a test that fails without the fix.

### Code conventions

- Layers only depend downwards: `ui` → `aplicacao` → `nucleo` → `infra` → `dominio`. The UI never touches files or the network directly. See [docs/ARQUITETURA.md](../docs/ARQUITETURA.md).
- Business concepts are named in Portuguese (`jogo`, `pacote`, `perfil`), technical and framework terms stay in English (`widget`, `hash`, `zip`). [docs/CODE-MAP.md](../docs/CODE-MAP.md) has the folder map and a Portuguese-English glossary.
- Comments and docstrings are in Portuguese. Comment the *why*, not the obvious *what*.
- Every text the user sees goes through `t("texto em português")` and needs its English entry in `src/bestafera_modmanager/idiomas/en_us.py` (a test checks this).

### Security rules (not negotiable)

Found a vulnerability? Don't open a public issue: see [SECURITY.md](SECURITY.md).

- All network access goes through `infra/rede.py`. HTTPS only, GitHub hosts only. Adding a host needs a discussion in an issue first.
- The app never runs anything that comes from a mod package. Blocked file types and DLL rules live in `dominio/seguranca.py`.
- Every write inside a game folder goes through the installer, so it gets a backup, a journal and can be undone.
- Text that comes from mods or from the internet is always shown as plain text, never as HTML.

### Privacy (LGPD)

This rule has no exceptions: **no telemetry, no analytics, no sending user data anywhere.** The app only goes online when the user asks, and the Activity tab must show it. Data stays in `%LOCALAPPDATA%\BestaFera Mod Manager` on the user's own PC. Do not log personal information beyond what is needed to diagnose a problem locally.

### Using AI

By sending a contribution you agree that it is licensed under the project's license, GPL-3.0-or-later ([LICENSE](../LICENSE)).

You may use AI tools. Say so in the pull request, and make sure you understand, reviewed and tested every line you submit. This project already discloses its own AI assistance in the README.

---

## Português

Obrigado por ajudar. Issues e pull requests podem ser escritos em português ou inglês. Ao participar, você concorda com o [código de conduta](CODE_OF_CONDUCT.md).

### Montando o ambiente

Precisa de Windows e Python 3.12 ou mais novo. Use sempre uma venv local, nunca o Python global:

```
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
python -m bestafera_modmanager
```

### Antes de abrir um pull request

Os três precisam passar (o GitHub Actions também roda):

```
python -m ruff check src tests ferramentas
python -m ruff format --check src tests ferramentas
python -m pytest -q
```

Correção de bug vem acompanhada de um teste que falha sem a correção.

### Convenções do código

- As camadas só dependem para baixo: `ui` → `aplicacao` → `nucleo` → `infra` → `dominio`. A interface nunca mexe direto em arquivo nem na rede. Veja [docs/ARQUITETURA.md](../docs/ARQUITETURA.md).
- Conceitos do negócio com nome em português (`jogo`, `pacote`, `perfil`), termos técnicos e de framework em inglês (`widget`, `hash`, `zip`).
- Comentários e docstrings em português. Comente o *porquê*, não o *o quê* óbvio.
- Todo texto que o usuário vê passa por `t("texto em português")` e precisa da entrada em inglês em `src/bestafera_modmanager/idiomas/en_us.py` (um teste confere).

### Regras de segurança (não se negociam)

Achou uma falha de segurança? Não abra issue pública: veja o [SECURITY.md](SECURITY.md).

- Todo acesso à rede passa por `infra/rede.py`. Só HTTPS, só hosts do GitHub. Adicionar um host exige discussão numa issue antes.
- O app nunca executa nada que venha de um pacote de mod. Os tipos de arquivo bloqueados e as regras de DLL ficam em `dominio/seguranca.py`.
- Toda gravação dentro da pasta de um jogo passa pelo instalador, para ter backup, diário e poder ser desfeita.
- Texto vindo de mod ou da internet é sempre mostrado como texto puro, nunca como HTML.

### Privacidade (LGPD)

Esta regra não tem exceção: **nada de telemetria, nada de analytics, nada de enviar dados do usuário para lugar nenhum.** O app só usa a internet quando o usuário pede, e a aba Atividade precisa mostrar. Os dados ficam em `%LOCALAPPDATA%\BestaFera Mod Manager`, no PC do próprio usuário. Não registre no log informação pessoal além do necessário para diagnosticar um problema localmente.

### Uso de IA

Ao enviar uma contribuição, você concorda que ela fica sob a licença do projeto, GPL-3.0-or-later ([LICENSE](../LICENSE)).

Pode usar ferramentas de IA. Avise no pull request e garanta que entende, revisou e testou cada linha enviada. O próprio projeto já declara no README a ajuda de IA que recebeu.
