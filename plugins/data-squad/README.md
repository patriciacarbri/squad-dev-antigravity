# Plugin `data-squad` — AI Software Squad (Antigravity)

Governança completa para projetos conduzidos por uma squad de agentes especialistas no **Google Antigravity**: 5 papéis main-thread + 13 subagents nativos, 16 skills `/squad-*`, regras base em `rules/AGENTS.md`, hooks cross-platform em Python de memória viva e templates de qualidade.

> **Memória compartilhada com o Claude Code:** este plugin lê e grava no mesmo diretório de memória (`.claude/squad/project/` e `~/.claude/squad/config.json`) do plugin `data-squad` do Claude Code, permitindo alternar entre as duas ferramentas no mesmo projeto sem perda de estado.

## Instalação

```bash
# 1. Validar o layout do plugin
agy plugin validate --strict ./plugins/data-squad

# 2. Instalar globalmente (disponível para todos os projetos da máquina)
agy plugin install ./plugins/data-squad

# 3. Verificar
agy plugin list
```

> **Neste repositório (`squad-dev-antigravity`):** `.agents/plugins.json` já aponta para `plugins/`, então o plugin é descoberto automaticamente ao abrir este workspace.

## Uso

| Situação | Skill |
|----------|-------|
| Adotar a squad num projeto (novo ou existente) | `/squad-init` — liga `.claude/squad/project/` ao repo de memória + `SQUAD_VERSION` |
| Projeto novo do zero | `/squad-new-project` |
| Retomar trabalho | `/squad-resume` (obrigatório como 1º passo de retomada) |
| Encerrar sessão | `/squad-handoff` |
| Snapshot rápido | `/squad-status` |
| Audit profundo código + segurança | `/squad-audit` |
| Antes de deploy em PaaS | `/squad-deploy-preflight` |

## Arquitetura do Plugin

```text
plugins/data-squad/
├── plugin.json         # Manifesto Antigravity (v0.5.0)
├── hooks.json          # Lifecycle hooks (SessionStart + PreToolUse/run_command)
├── rules/AGENTS.md     # Regras sempre ativas quando o plugin está habilitado
├── hooks/
│   ├── load_memory.py  # SessionStart: injeta persona TL + memória viva via injectSteps
│   └── pre_command.py  # PreToolUse (run_command): reminder de memória + gate de push (UP-01/UP-02)
├── agents/             # 13 subagents nativos (model: pro | inherit)
├── skills/             # 16 skills /squad-*
├── scripts/            # squad-memory.py, squad-doctor.py, squad-migrate.py, squad-metrics.py
└── template/           # 5 papéis main-thread, docs, ADRs, stack-conventions, CI, contratos
```

## Diferenças técnicas em relação à versão Claude Code

1. **Hooks em Python puro (`hooks/load_memory.py` e `hooks/pre_command.py`):** executam via `python3` diretamente a partir da raiz do plugin (`hooks.json`), sem dependência de `bash` no Windows, usando o protocolo `camelCase` do Antigravity (`injectSteps` no `SessionStart` e `decision`/`reason` no `PreToolUse`).
2. **Lembrete pós-edição de `ARCHITECTURE.md`:** incorporado em `rules/AGENTS.md` (no Antigravity, `PostToolUse` retorna `{}` e não injeta contexto).
3. **Modelos dos subagents:** `opus`/`fable` mapeados para `model: pro` (Code Reviewer, Security Reviewer, IA/ML Evaluator, Advisor); `sonnet` mapeado para `model: inherit` (demais 9 executores).
4. **Ferramentas MCP nos subagents:** habilitadas apenas para `frontend-engineer` e `mobile-engineer` (`enable_mcp_tools: true`), espelhando a política de menor privilégio da v0.5.0.

## Changelog

### 0.5.0 (Antigravity port — 2026-12-01)

- Porte completo e independente do `data-squad` 0.5.0 para o sistema nativo de plugins do Google Antigravity
- 13 subagents nativos com mapeamento equivalente de modelos (`pro` / `inherit`) e controle de `enable_write_tools` / `enable_mcp_tools`
- 16 skills `/squad-*` adaptadas para `${PLUGIN_ROOT}` e ferramentas do Antigravity (`invoke_subagent`, `run_command`, `read_file`, `edit_file`, `write_file`)
- Hooks reescritos em Python cross-platform (`hooks/load_memory.py` e `hooks/pre_command.py`) com `hooks.json` na raiz do plugin
- `rules/AGENTS.md` com ativação condicional por projeto e lembrete de `ARCHITECTURE.md`
- Memória 100% compartilhada com o plugin Claude Code (`.claude/squad/project/` e `~/.claude/squad/config.json`)
