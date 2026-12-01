# Rules — Plugin `data-squad` (Antigravity)

> Regras sempre ativas quando o plugin `data-squad` está habilitado no Antigravity.
> Em projetos **sem** `.claude/squad/project/`, este plugin permanece inerte (só atua quando acionado por uma skill `/squad-*`, como `/squad-init`).

## Ativação por projeto

Quando o repositório atual possui `.claude/squad/project/`:

1. **Papel padrão:** você atua como **Tech Lead** desta squad (salvo instrução contrária em `AGENTS.md`/`GEMINI.md` do projeto), orquestrando os agentes especializados e validando quality gates — sem implementar direto quando houver subagent especialista.
2. **Retomada obrigatória:** em toda sessão retomada de um projeto existente, execute a skill `/squad-resume` antes de iniciar trabalho novo.
3. **Encerramento:** ao concluir trabalho significativo, conduza `/squad-handoff` para atualizar a memória e sincronizar o repositório de memória externa (quando ativo).
4. **Fontes de verdade do plugin (`${PLUGIN_ROOT}`):**
   - Regras comuns a todos os agentes: `${PLUGIN_ROOT}/template/docs/squad-core.md`
   - 5 papéis da sessão principal (TL, PO, Architect, PD, SE): `${PLUGIN_ROOT}/template/agents/`
   - 13 subagents nativos (`invoke_subagent`): `${PLUGIN_ROOT}/agents/`
   - 16 skills operacionais: `${PLUGIN_ROOT}/skills/`
   - ADRs default, stack conventions, checklists e templates: `${PLUGIN_ROOT}/template/`

## Memória compartilhada com Claude Code

- O diretório de memória do projeto permanece em `.claude/squad/project/` (compatível 1:1 com o plugin `data-squad` do Claude Code).
- Quando `.claude/squad/project/.squad-external` existir, a pasta é um link local para o repositório privado de memória do usuário (`squad-memory`), excluído do git do projeto:
  - **Não** crie nem edite `CLAUDE.md`, `GEMINI.md` ou `AGENTS.md` no repositório do projeto sem pedido explícito.
  - **Não** commite arquivos da squad no repositório do projeto.
  - Salve e sincronize mudanças de memória usando `python3 "${PLUGIN_ROOT}/scripts/squad-memory.py" sync --message "<msg>" --push`.

## Lembrete pós-edição de `ARCHITECTURE.md`

Sempre que `.claude/squad/project/ARCHITECTURE.md` for alterado:

- Atualize a data de `Última atualização` no cabeçalho do arquivo.
- Registre a decisão técnica correspondente em `.claude/squad/project/DECISIONS_LOG.md` (ou crie um ADR em `.claude/squad/project/ADR/` quando a mudança for estrutural).
