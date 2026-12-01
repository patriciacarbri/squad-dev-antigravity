# RUNBOOK — `data-squad` para Antigravity

> Guia operacional prático para instalar, usar no dia a dia, atualizar, fazer backport do `squad-dev` (Claude Code) e resolver problemas comuns.

---

## 1. Arquitetura mental (Claude Code × Antigravity)

| Item | Claude Code | Antigravity |
|---|---|---|
| Repositório do plugin | `C:\projetos\squad-dev` | `C:\projetos\squad-dev-antigravity` |
| Fonte canônica do plugin | `plugin/` | `plugins/data-squad/` |
| Memória dos projetos | `.claude/squad/project/` → `squad-memory` | **Mesma pasta** (`.claude/squad/project/` → `squad-memory`) |
| Config de `memory_root` | `~/.claude/squad/config.json` | **Mesmo arquivo** (`~/.claude/squad/config.json`) |
| Hooks | `plugin/hooks/*.sh` (bash) | `plugins/data-squad/hooks/*.py` (Python nativo) |
| Modelos de subagents | `opus` / `fable` / `sonnet` | `pro` / `inherit` |

- Os **dois plugins são independentes** (alterar um nunca quebra o outro).
- A **memória dos projetos é compartilhada 1:1**: você pode trabalhar no mesmo projeto usando Claude Code ou Antigravity alternadamente sem perder contexto.

---

## 2. Primeira instalação numa máquina nova

### Pré-requisitos
- Antigravity CLI (`agy`) instalado e autenticado
- `python3` (3.8+) e `git` no `PATH`
- `gh` CLI (opcional — usado por `squad-metrics.py` e checagem de PRs no `pre_command.py`)

### Passos

```powershell
cd C:\projetos\squad-dev-antigravity

# 1. Rodar checks locais do plugin
python3 scripts/ci/check-frontmatter.py
python3 scripts/ci/check-plugin-paths.py
python3 scripts/ci/hooks-smoke.py

# 2. Validar no CLI do Antigravity
agy plugin validate --strict ./plugins/data-squad

# 3. Instalar globalmente (vale para todos os projetos da máquina)
agy plugin install ./plugins/data-squad

# 4. Conferir instalação
agy plugin list
```

> **Importante:** plugins instalados ou atualizados só entram em vigor na **próxima sessão**. Feche o `agy` (`/exit`) e abra novamente.

### Configurar memória externa (se for máquina nova)
Se ainda não configurou o `squad-memory` nesta máquina (nem pelo Claude Code):

```powershell
git clone <url-privada-do-seu-squad-memory> C:\projetos\squad-memory
python3 .\plugins\data-squad\scripts\squad-memory.py init-root --path C:\projetos\squad-memory
```

---

## 3. Fluxo do dia a dia (em qualquer projeto)

### Abrir um projeto já existente (inclusive vindo do Claude Code)
```powershell
cd C:\projetos\meu-projeto
agy
```
Dentro da sessão:
1. O hook `SessionStart` (`hooks/load_memory.py`) carrega automaticamente `.claude/squad/project/` e a persona de **Tech Lead**.
2. Rode **`/squad-resume`** como primeiro passo (faz `pull` da memória externa, checa PRs/git e apresenta o próximo passo).
3. Ao encerrar, rode **`/squad-handoff`** (atualiza `TASK_BOARD`, `DECISIONS_LOG`, `agent-memory` e sincroniza `squad-memory` com `sync --push`).

### Adotar a squad num projeto novo
```powershell
cd C:\projetos\novo-projeto
agy
```
1. Rode **`/squad-init`** (liga o projeto a uma pasta nova ou existente no `squad-memory`, sem sujar o git do projeto).
2. Rode **`/squad-new-project`** (ou **`/squad-prd-template`** para começar pelo PRD).

### Projetos SEM squad
O plugin permanece **inerte** em qualquer diretório que não possua `.claude/squad/project/` (o `load_memory.py` retorna `{}` e o `pre_command.py` retorna `{"decision": "allow"}`).

---

## 4. Guia rápido do Antigravity CLI (`agy`) no terminal

### Modos de execução (`Shift + Tab` dentro da caixa de texto)
Ciclo: `default` → `accept-edits` → `auto` → `plan` → `default` (o modo ativo aparece no canto inferior).

- **`default`**: pede confirmação antes de editar arquivos ou rodar comandos.
- **`accept-edits`**: aprova edições de arquivo automaticamente; ainda pergunta em comandos.
- **`auto`**: aprova praticamente tudo sem perguntar.
- **`plan`**: só planeja antes de mexer em código (para sair dele, clique no campo de texto e aperte `Shift + Tab` até voltar a `default` ou `accept-edits`).

### Comandos `/` essenciais
| Comando | Para que serve |
|---|---|
| `/permissions` | Gerenciar regras `Allow` / `Deny` / `Ask` (Global ou Projeto) |
| `/agents` | Ver subagents rodando em segundo plano |
| `/resume` | Reabrir uma conversa anterior |
| `/clear` ou `/new` | Começar conversa limpa |
| `/compact` | Resumir conversa longa para liberar contexto |
| `/config` | Configurações (modelo, preferências) |
| `/keybindings` | Consultar/editar atalhos de teclado |
| `/help` | Lista completa de comandos |
| `/exit` | Sair do CLI (ou `Ctrl + D` duas vezes) |

### Atalhos úteis
- `Shift + Tab` — alternar modo de execução
- `Ctrl + K` — aprovar rapidamente uma solicitação de ferramenta
- `Esc` — cancelar geração atual ou fechar menu/painel
- `Ctrl + D` (2x) — encerrar a sessão

---

## 5. Como atualizar o plugin (ou fazer backport do `squad-dev`)

Quando o `C:\projetos\squad-dev` (Claude Code) receber uma nova versão (ex.: `0.6.0`) e você quiser trazer as novidades para o Antigravity:

1. **Ver o que mudou no upstream:**
   ```powershell
   git -C C:\projetos\squad-dev diff v0.5.0..HEAD -- plugin/
   ```
2. **Aplicar em `plugins/data-squad/` respeitando as convenções do Antigravity:**
   - `${CLAUDE_PLUGIN_ROOT}` → `${PLUGIN_ROOT}`
   - Manter `.claude/squad/project/` intacto (memória compartilhada)
   - `CLAUDE.md` → `AGENTS.md` / `GEMINI.md` (no modo memória externa, proibir tocar nos três)
   - Ferramentas: `Task` → `invoke_subagent`, `Bash` → `run_command`, `Read`/`Edit`/`Write` → `read_file`/`edit_file`/`write_file`
   - Subagents (`agents/*.md`): `opus`/`fable` → `model: pro`, `sonnet` → `model: inherit`; `enable_write_tools` e `enable_mcp_tools` explícitos
   - Hooks: manter `hooks.json` na **raiz do plugin** e código em `hooks/*.py` (protocolo `camelCase` + `injectSteps` / `decision`)
   - Atualizar `version` em `plugins/data-squad/plugin.json` e o changelog em `plugins/data-squad/README.md`
3. **Revisar segurança:** conferir `docs/SECURITY-MAP.md` (especialmente qualquer diff em `hooks/` ou `scripts/`).
4. **Validar e reinstalar:**
   ```powershell
   python3 scripts/ci/check-frontmatter.py
   python3 scripts/ci/check-plugin-paths.py
   python3 scripts/ci/hooks-smoke.py
   agy plugin validate --strict ./plugins/data-squad
   agy plugin install ./plugins/data-squad
   ```
5. **Reiniciar a sessão** do Antigravity para carregar a versão nova.

> **Neste repositório (`squad-dev-antigravity`):** `.agents/plugins.json` aponta diretamente para `plugins/`, então edições locais já são descobertas ao abrir este repo (ainda exigindo reiniciar a sessão após alterar hooks/manifesto).

---

## 6. Troubleshooting

| Sintoma | Causa provável | Solução |
|---|---|---|
| Skills `/squad-*` não aparecem após instalar | Sessão aberta antes do `agy plugin install` | Sair (`/exit`) e abrir o `agy` novamente; conferir `agy plugin list` |
| Plugin instalado mas inativo | Plugin desabilitado na config | Rodar `agy plugin enable data-squad` |
| Hook falha no Windows dizendo que `python3` não foi encontrado | Alias da Microsoft Store ou Python instalado só como `python` | Desativar alias `python3.exe` em *Configurações → Aplicativos → Aliases de execução* ou ajustar `python3` para `python` em `plugins/data-squad/hooks.json` |
| Memória não carrega ao abrir projeto | Projeto ainda não inicializado ou clone novo sem link local | Rodar `/squad-init` (novo) ou `/squad-resume` / `squad-memory.py link --name <pasta>` (clone novo) |
| `git status` do projeto mostra `.claude/squad/` | `.git/info/exclude` não atualizado | Rodar `python3 plugins/data-squad/scripts/squad-memory.py status` e `link --name <pasta>` (idempotente) |
| Muitos pedidos de permissão ao editar arquivos | Modo `default` sem regras em `/permissions` | Alternar para `accept-edits` (`Shift + Tab`) ou cadastrar permissões em `/permissions` |
| Todas as mensagens estão saindo com `/plan` na frente | Sessão entrou em `plan` mode via `Shift + Tab` | Clicar no campo de texto e apertar `Shift + Tab` até voltar a `default` ou `accept-edits` |
| Gate de push (`pre_command.py`) bloqueando push em emergência | Modo `enforce` ativo (`SQUAD_GATE_ENFORCE=1` ou arquivo `gate-enforce`) | Escape consciente: prefixar comando com `SQUAD_SKIP_GATE=1` (PowerShell: `$env:SQUAD_SKIP_GATE=1; git push ...`) e registrar o motivo no PR |
| Desativar o plugin temporariamente | Teste ou depuração | `agy plugin disable data-squad` (global) ou remover temporariamente `.agents/plugins.json` neste workspace |
