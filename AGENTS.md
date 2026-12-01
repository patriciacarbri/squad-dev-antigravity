# AGENTS.md

> Índice dos 18 agentes do plugin `data-squad` (Antigravity).
> Regras detalhadas: `plugins/data-squad/template/agents/` (papéis da sessão principal) e `plugins/data-squad/agents/` (subagents nativos).

---

## Agentes (18)

### Papéis da sessão principal (5)

Atuam na própria conversa com o usuário, com o modelo da sessão. Por padrão (quando `.claude/squad/project/` existe), o Antigravity atua como **Tech Lead** e assume os outros papéis quando o fluxo pede.

| Agente | Arquivo | Papel |
|--------|---------|-------|
| Product Owner | [`plugins/data-squad/template/agents/product-owner.md`](plugins/data-squad/template/agents/product-owner.md) | Define o quê construir, regras de negócio, critérios de aceite |
| Tech Lead | [`plugins/data-squad/template/agents/tech-lead.md`](plugins/data-squad/template/agents/tech-lead.md) | Orquestração, governança técnica, plano de execução |
| Architect | [`plugins/data-squad/template/agents/architect.md`](plugins/data-squad/template/agents/architect.md) | Arquitetura, domínio (DDD), contratos, decisão de stack |
| Security Engineer | [`plugins/data-squad/template/agents/security-engineer.md`](plugins/data-squad/template/agents/security-engineer.md) | Threat modeling (Fase 1), compliance, auth/authz |
| Product Designer | [`plugins/data-squad/template/agents/product-designer.md`](plugins/data-squad/template/agents/product-designer.md) | Design System, UX, UI, acessibilidade visual (consultor com canal direto ao usuário) |

### Subagents nativos (13)

O Tech Lead delega via `invoke_subagent`. Cada um roda em contexto próprio, com modelo definido no frontmatter (`model:`).

| Agente | Arquivo | Modelo (Antigravity) | Equivalente Claude | Papel |
|--------|---------|----------------------|--------------------|-------|
| Code Reviewer | [`plugins/data-squad/agents/code-reviewer.md`](plugins/data-squad/agents/code-reviewer.md) | `pro` | Opus | Caça defeitos no código entregue, 3 passadas com evidência (read-only) |
| Security Reviewer | [`plugins/data-squad/agents/security-reviewer.md`](plugins/data-squad/agents/security-reviewer.md) | `pro` | Opus | Fase 2 de segurança: revisão pós-implementação, antes do deploy (read-only) |
| IA/ML Evaluator | [`plugins/data-squad/agents/ia-ml-evaluator.md`](plugins/data-squad/agents/ia-ml-evaluator.md) | `pro` | Opus | Avaliação independente de modelo e LLM: holdout ou golden set congelado |
| Advisor | [`plugins/data-squad/agents/advisor.md`](plugins/data-squad/agents/advisor.md) | `pro` | Fable | Segunda opinião independente em decisões difíceis (read-only estrito) |
| Backend Engineer | [`plugins/data-squad/agents/backend-engineer.md`](plugins/data-squad/agents/backend-engineer.md) | `inherit` | Sonnet | APIs, lógica de negócio, persistência |
| Frontend Engineer | [`plugins/data-squad/agents/frontend-engineer.md`](plugins/data-squad/agents/frontend-engineer.md) | `inherit` | Sonnet | Interface web, Atomic Design, integração com backend (MCP habilitado) |
| Mobile Engineer | [`plugins/data-squad/agents/mobile-engineer.md`](plugins/data-squad/agents/mobile-engineer.md) | `inherit` | Sonnet | Apps iOS/Android, Clean Architecture mobile (MCP habilitado) |
| AI Engineer | [`plugins/data-squad/agents/ai-engineer.md`](plugins/data-squad/agents/ai-engineer.md) | `inherit` | Sonnet | Features com LLM: prompts, RAG, tool-calling, evals, guardrails |
| ML Engineer | [`plugins/data-squad/agents/ml-engineer.md`](plugins/data-squad/agents/ml-engineer.md) | `inherit` | Sonnet | Modelos de ML clássico: treino, validação, registry, serving, drift |
| Data Engineer | [`plugins/data-squad/agents/data-engineer.md`](plugins/data-squad/agents/data-engineer.md) | `inherit` | Sonnet | Pipelines, modelagem analítica, DW, preparação de dados para ML |
| QA Engineer | [`plugins/data-squad/agents/qa-engineer.md`](plugins/data-squad/agents/qa-engineer.md) | `inherit` | Sonnet | Cenários de teste antes da implementação (TDD) e validação depois |
| DevOps Engineer | [`plugins/data-squad/agents/devops-engineer.md`](plugins/data-squad/agents/devops-engineer.md) | `inherit` | Sonnet | CI/CD, infra, observabilidade, SRE |
| Support Engineer | [`plugins/data-squad/agents/support-engineer.md`](plugins/data-squad/agents/support-engineer.md) | `inherit` | Sonnet | Triagem de bugs: reproduz, isola causa, classifica severidade |

---

## Fontes de verdade

- **`plugins/data-squad/rules/AGENTS.md`** → regras base carregadas quando o plugin está ativo
- **`plugins/data-squad/template/agents/{name}.md`** → identidade e regras dos papéis da sessão principal
- **`plugins/data-squad/agents/{name}.md`** → spec e modelo de cada subagent
- **`plugins/data-squad/template/docs/squad-core.md`** + **`tech-lead.md`** → fluxos, gates, modos MVP/Production
- **`.claude/squad/project/`** → estado vivo do projeto (compartilhado 1:1 com o Claude Code via `plugins/data-squad/scripts/squad-memory.py`)
- **`plugins/data-squad/skills/`** → 16 skills `/squad-*`
- **`plugins/data-squad/hooks.json`** → hooks nativos (`hooks/load_memory.py` e `hooks/pre_command.py`)
