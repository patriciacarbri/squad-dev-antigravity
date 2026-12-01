# data-squad — AI Software Squad (plugin Antigravity)

Plugin nativo do **Google Antigravity** para construir e evoluir produtos de software com uma squad de **18 agentes de IA especializados**, sob governança rigorosa, qualidade e segurança inegociáveis.

Este repositório é a versão Antigravity do `data-squad` (v0.5.0), construída de forma independente do plugin Claude Code — **compartilhando o mesmo repositório de memória externa (`squad-memory` via `.claude/squad/project/`)** para permitir alternar entre Claude Code e Antigravity no mesmo projeto sem perda de contexto.

---

## Visão Geral

- **5 papéis da sessão principal** (`plugins/data-squad/template/agents/`): Product Owner, Tech Lead, Architect, Security Engineer, Product Designer.
- **13 subagents nativos** (`plugins/data-squad/agents/`): Code Reviewer, Security Reviewer, IA/ML Evaluator, Advisor (`model: pro`); Backend, Frontend, Mobile, AI, ML, Data, QA, DevOps e Support Engineers (`model: inherit`).
- **16 skills `/squad-*`** (`plugins/data-squad/skills/`): `init`, `resume`, `handoff`, `status`, `new-project`, `prd-template`, `stack-decision`, `threat-model`, `design`, `scope-change`, `flag-audit`, `audit`, `deploy-preflight`, `incident`, `formulacao-ml`, `ia-responsavel`.
- **2 lifecycle hooks em Python cross-platform** (`plugins/data-squad/hooks.json`):
  - `SessionStart` (`hooks/load_memory.py`): carrega memória viva + persona Tech Lead + checagem de frescor da memória externa.
  - `PreToolUse` em `run_command` (`hooks/pre_command.py`): reminder de memória em `git commit` + gate determinístico e detecção de branch morta (UP-01/UP-02) em `git push`.
- **Regras sempre ativas** (`plugins/data-squad/rules/AGENTS.md`): ativação condicional quando `.claude/squad/project/` existe + lembrete pós-edição de `ARCHITECTURE.md`.

---

## Estrutura do Repositório

```text
squad-dev-antigravity/
├── .agents/
│   └── plugins.json               # Descoberta automática do plugin neste workspace
├── README.md                      # Este arquivo
├── AGENTS.md                      # Índice dos 18 agentes
├── docs/
│   └── SECURITY-MAP.md            # Mapa de segurança e permissões
├── scripts/ci/                    # Validação local/CI (frontmatter, paths, hooks smoke)
└── plugins/
    └── data-squad/                # FONTE CANÔNICA do plugin Antigravity
        ├── plugin.json            # Manifesto (v0.5.0)
        ├── hooks.json             # Hooks nativos (SessionStart + PreToolUse/run_command)
        ├── README.md              # Documentação e changelog do plugin
        ├── rules/AGENTS.md        # Regras base do plugin
        ├── hooks/                 # load_memory.py, pre_command.py
        ├── agents/                # 13 subagents nativos
        ├── skills/                # 16 skills /squad-*
        ├── scripts/               # squad-memory.py, squad-doctor.py, squad-migrate.py, squad-metrics.py
        └── template/              # 5 papéis main-thread, docs, ADRs, stack-conventions, CI, contratos
```

---

## Instalação e Uso

### 1. Instalar globalmente (para usar em todos os seus projetos)

```bash
# Validar o plugin
agy plugin validate --strict ./plugins/data-squad

# Instalar na máquina
agy plugin install ./plugins/data-squad

# Conferir instalação
agy plugin list
```

Reinicie a sessão do Antigravity após instalar ou atualizar o plugin.

### 2. Usar dentro deste repositório (dogfooding / testes locais)

O arquivo `.agents/plugins.json` aponta diretamente para `plugins/`, então ao abrir este workspace no Antigravity o plugin já é descoberto automaticamente sem reinstalar.

### 3. Usar em um projeto (novo ou existente)

- **Projeto já inicializado no Claude Code:** a memória em `.claude/squad/project/` já existe e é compartilhada — basta abrir o projeto no Antigravity e rodar **`/squad-resume`**.
- **Projeto novo:** rode **`/squad-init`** para ligar o projeto ao seu `squad-memory` (mesmo `~/.claude/squad/config.json`), depois **`/squad-new-project`** ou **`/squad-prd-template`**.
- **Encerrar sessão:** rode **`/squad-handoff`** para atualizar a memória e sincronizar (`squad-memory.py sync --push`).

---

## Validação Local (CI do Plugin)

```bash
python3 scripts/ci/check-frontmatter.py
python3 scripts/ci/check-plugin-paths.py
python3 scripts/ci/hooks-smoke.py
agy plugin validate --strict ./plugins/data-squad
```

---

## Origem e Atribuição

Derivado do plugin `data-squad` 0.5.0 (Claude Code), mantido por **Patricia Carbri** (fork do `dev-squad` 2.2.0 de **Pablo Giordano**). Adaptado para o sistema nativo de customizações do Google Antigravity.
