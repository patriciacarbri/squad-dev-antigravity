# Mapa de segurança do plugin data-squad (Antigravity)

> Para quem usa o plugin sem ler linha a linha: o que roda sozinho, o que roda quando chamado, permissões por agente e o que revisar a cada update.

## Premissa: `.md` não é inofensivo

Agentes, regras e skills são `.md`, mas são **instruções para o Antigravity**, que pode executar comandos e editar arquivos. O risco de um `.md` depende das ferramentas concedidas ao agente e das ações que ele solicita.

## Camadas, da mais à menos sensível

| Camada | Arquivos | Roda quando | Comportamento |
|---|---|---|---|
| **Hooks** | `plugins/data-squad/hooks.json` + 2 `.py` | **Automaticamente**, sem pedido | Sem ação destrutiva e sem envio de dados a terceiros. `load_memory.py` lê a memória local (`.claude/squad/project/`) e injeta contexto + persona Tech Lead via `injectSteps`; com memória externa, checa atraso/sujeira git local e dispara `git fetch -q` em background (sem prompt de credencial; `SQUAD_NO_BG_FETCH=1` desliga). `pre_command.py` inspeciona `run_command`: emite reminder em `git commit` e aviso (ou bloqueio se `SQUAD_GATE_ENFORCE=1` / `gate-enforce`) em `git push`, com refresh assíncrono de `gh pr view` (somente leitura). |
| **Rules** | `plugins/data-squad/rules/AGENTS.md` | **Sempre ativas** quando plugin habilitado | Inerte em projetos sem `.claude/squad/project/`. Define ativação do papel Tech Lead, regra de memória compartilhada e lembrete pós-edição de `ARCHITECTURE.md`. |
| **Scripts** | `plugins/data-squad/scripts/*` | Só quando alguém chama | `squad-memory.py migrate` apaga pasta original após copiar e conferir (dry-run por padrão). `squad-migrate.py` remove diretórios legados com `--apply`. `squad-memory.py sync --push` faz push no repo de memória. |
| **Agentes** | `plugins/data-squad/agents/*.md` | Tech Lead delega via `invoke_subagent` | Frontmatter explícito com `model`, `enable_write_tools` e `enable_mcp_tools` (ver tabela abaixo). |
| **Skills** | `plugins/data-squad/skills/*/SKILL.md` | `/squad-*` ou decisão do modelo | Procedimentos sob demanda. Algumas sugerem comandos de limpeza (ex.: `squad-deploy-preflight`). |
| **Templates** | `plugins/data-squad/template/**` | Copiados sob demanda por `/squad-init` | Texto e exemplos de CI (`template/ci/` merece revisão antes de adotar). |
| **MCP Servers** | — | — | O plugin **não** instala nem inicia nenhum MCP server. |

## Permissões por subagent

| Agente | `model` | `enable_write_tools` | `enable_mcp_tools` | Observação |
|---|---|---|---|---|
| `advisor` | `pro` | `false` | `false` | Read-only estrito (sem terminal nem escrita) |
| `code-reviewer`, `security-reviewer` | `pro` | `true` | `false` | Guardrail estrito no prompt: proibido chamar `edit_file`/`write_file`; `run_command` usado apenas para inspeção read-only (`git diff`, `git log`, verificação) |
| `ia-ml-evaluator` | `pro` | `true` | `false` | Escrita restrita por instrução a `evals/` e `ml/AVALIACAO-*` |
| `frontend-engineer`, `mobile-engineer` | `inherit` | `true` | `true` | MCP habilitado para screenshots e validação visual ("rodou e olhou") |
| `backend`, `devops`, `ai`, `ml`, `data`, `qa`, `support` | `inherit` | `true` | `false` | Sem acesso a MCPs externos; `qa-engineer` proibido por instrução de editar código existente |

## Checklist a cada atualização do plugin

1. Revisar `git diff` em `plugins/data-squad/hooks.json`, `plugins/data-squad/hooks/` e `plugins/data-squad/scripts/` (único código executável).
2. Rodar os checks locais:
   - `python3 scripts/ci/check-frontmatter.py`
   - `python3 scripts/ci/check-plugin-paths.py`
   - `python3 scripts/ci/hooks-smoke.py`
   - `agy plugin validate --strict ./plugins/data-squad`
3. Verificar se nenhum `mcp_config.json` inesperado foi adicionado.
