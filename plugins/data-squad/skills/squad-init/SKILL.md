---
name: squad-init
description: "Inicializa a memória da squad de um projeto — por padrão FORA do repo, numa pasta do repo de memória do usuário ligada por link local `.claude/squad/project` (sem rastro no git do projeto); escolhe pasta existente ou cria nova — TASK_BOARD, DECISIONS_LOG, ARCHITECTURE, agent-memory, LESSONS_LEARNED e SQUAD_VERSION. Use uma única vez ao adotar a squad num projeto novo ou existente (substitui o antigo clone do template)."
---

# Skill — Squad Init (Inicialização de Projeto)

Cria a estrutura de **memória viva** do projeto. O conteúdo estático (specs de agentes, docs, stack-conventions, templates) permanece no plugin — só o ESTADO do projeto vive no repositório.

## Quando usar

- Adoção da squad num projeto novo ou existente (uma única vez)
- Migração de projeto que usava o template clonado (ver "Migração" abaixo)

## Quando NÃO usar

- Projeto já tem `.claude/squad/project/` populado → nada a fazer (rodar `/squad-resume`)

---

## Sua tarefa como Antigravity (atuando como Tech Lead)

### 1. Verificar estado

- `.claude/squad/project/` já existe e populado → abortar e sugerir `/squad-resume`
- Existe `.claude/squad/template/` local (layout legado de clone) → seguir para "Migração"

### 1b. Ligar o projeto à memória externa (padrão)

A memória da squad **não é versionada no repo do projeto**. Ela vive no repositório de memória do usuário (ex.: `squad-memory`, privado), uma pasta por projeto em `projetos/<nome>/`. No projeto fica só o link local `.claude/squad/project` (junction no Windows, symlink no resto), listado em `.git/info/exclude`: nada da squad aparece no `git status`, no `.gitignore` ou no histórico do projeto. O resto do plugin lê `.claude/squad/project/` como sempre, através do link.

Tudo pelo script (não fazer à mão):

```bash
SM="${PLUGIN_ROOT}/scripts/squad-memory.py"
python3 "$SM" root            # exit 2 = memory-root ainda não configurado
```

1. **Sem memory-root configurado** → perguntar ao usuário onde fica o repo de memória (sugerir `~/projetos/squad-memory`) e rodar `python3 "$SM" init-root --path <pasta>`. Ele cria a pasta, faz `git init` e grava `~/.claude/squad/config.json`. Remote no GitHub (repo **privado**) só com confirmação do usuário.
2. `python3 "$SM" list` → apresentar as pastas existentes e perguntar: **usar uma existente** (projeto já tinha memória: outra máquina, clone novo) **ou criar nova**?
3. Ligar:
   - existente: `python3 "$SM" link --name <pasta>` → **pular o passo 2** (a memória já existe) e ir para o 3 (conferir `SQUAD_VERSION`)
   - nova: `python3 "$SM" link --name <nome> --create` (nome em minúsculas, ex.: nome do repo) → seguir para o passo 2
4. Conferir com `python3 "$SM" status`: link `[OK]` e `git status` do projeto limpo.

**Projeto com memória JÁ versionada no repo** (`.claude/squad/project/` é pasta real): `python3 "$SM" migrate --name <nome>` (dry-run) e, aprovado pelo usuário, `--apply`. Ele copia para o repo de memória, confere a cópia, deixa a remoção **staged** no projeto e troca a pasta pelo link. Avisar: o histórico do projeto continua com a memória antiga; limpar exige reescrever histórico (force push), decisão separada do usuário, nunca automática.

**Opt-out (memória dentro do repo, layout antigo):** só se o usuário pedir explicitamente. Criar `.claude/squad/project/` como pasta real e seguir os passos 2-6 com os commits no projeto.

### 2. Criar estrutura de memória

```
.claude/squad/project/
├── ARCHITECTURE.md      (stub: visão geral, stack — preencher no kickoff)
├── TASK_BOARD.md        (Current Focus + colunas Todo/Doing/Review/Blocked/Done)
├── DECISIONS_LOG.md     (tabela de decisões + Session Log)
├── LESSONS_LEARNED.md   (copiar de ${PLUGIN_ROOT}/template/LESSONS_LEARNED-template.md)
├── SQUAD_VERSION        (versão do plugin — ver passo 3)
├── ADR/                 (vazio — ADRs do projeto)
├── agent-memory/        (um {agente}.md por agente — ver abaixo)
└── docs/                (docs específicos do projeto)
```

**NÃO criar `contracts/` na memória da squad.** Os contratos vivem na fonte única do repositório — o pacote que os apps importam e o build compila (ex: `packages/contracts/src/`). Copiar contrato para a memória cria dois arquivos mantidos à mão, sem nada que force a sincronia: a cópia diverge em silêncio e passa a mentir. Convenção completa em `${PLUGIN_ROOT}/template/contracts/README.md`.

Cabeçalhos mínimos (fonte autoritativa — não há arquivo de exemplo):

- **TASK_BOARD.md**: seção `## Current Focus` (Última sessão / Em andamento / Próximo passo / Bloqueios / PR ativo / Branch ativo / Modo do projeto) + colunas `## Bloqueante`, `## Todo`, `## Doing`, `## Review`, `## Done` como tabelas `| ID | Tarefa | Agente | Observação |`
- **DECISIONS_LOG.md**: tabela `| Data | Quem | Decisão | Contexto | Link |` + seção `## Session Log` (1 entrada por sessão: `[data] [usuário] resumo | saude: métricas (N PRs)`)

Memória SEM emojis (marcadores ASCII: `[OK]`, `[!]`, `->`).

**agent-memory/ — um arquivo por agente, gerado (TS-01).** O template traz só o `README.md` com as regras e a "Estrutura padrão de cada arquivo"; não há um arquivo por agente para copiar. Gerar `agent-memory/{nome}.md` para **cada** agente de `${PLUGIN_ROOT}/agents/*.md` (subagents) e `${PLUGIN_ROOT}/template/agents/*.md` (main-thread), preenchendo a estrutura padrão do README com o nome do agente e a data do dia. Conferir a contagem ao final (`ls agent-memory | wc -l` = subagents + main-thread). Reconciliação de versão que adiciona agente novo gera o arquivo dele do mesmo jeito.

### 3. Registrar versão da squad

Gravar em `.claude/squad/project/SQUAD_VERSION` a versão do plugin em uso (campo `version` de `${PLUGIN_ROOT}/plugin.json`) + data. Atualizar a cada upgrade do plugin — permite saber quais regras governaram cada fase do projeto.

### 4. AGENTS.md / GEMINI.md do projeto

**Memória externa (padrão): NÃO criar nem editar `CLAUDE.md`, `GEMINI.md` ou `AGENTS.md` no projeto.** Eles são versionados e denunciariam a squad. O hook `SessionStart` do plugin (`hooks/load_memory.py`) já injeta a persona de Tech Lead e a memória; o modo do projeto (MVP / Production — perguntar ao usuário) vai no `Current Focus` do `TASK_BOARD.md`. Pular para o passo 5.

Só no opt-out (memória dentro do repo): se o projeto não tem `AGENTS.md` (ou `GEMINI.md`), criar um mínimo com:

- **Papel: "Antigravity atua como Tech Lead da squad"** — orquestra agentes, delega implementação, guarda quality gates (o hook `SessionStart` do plugin reforça isso, mas o `AGENTS.md` / `GEMINI.md` é a declaração canônica do projeto)
- Contexto do projeto (1 parágrafo) + modo de operação (MVP / Production — perguntar ao usuário)
- Ponteiro para as fontes de verdade (`.claude/squad/project/*`)
- Pré-sessão: `/squad-resume` obrigatório como 1º passo de retomada
- Regra: **não editar arquivos do plugin/template dentro do projeto** — gap no sistema da squad vai para `LESSONS_LEARNED.md` do projeto e é backportado ao plugin (upstream)

### 5. Instalar os gates de qualidade (com confirmação do usuário)

**Memória externa: gates são opt-in e o padrão é NÃO instalar.** `.githooks/` e `.github/workflows/squad-ci.yml` são versionados, ou seja, visíveis para quem tem acesso ao repo. Perguntar ao usuário deixando isso claro. Recusado → registrar no `SQUAD_VERSION` (`gates: nao instalados (memoria externa)`) e seguir; o `hooks/pre_command.py` não cobra o marcador nesse caso. Se o projeto já tem CI próprio, preferir sugerir as lacunas nele (TS-02 abaixo) em vez de criar arquivo com nome `squad`.

Regra vira máquina, não prosa. Perguntar ao usuário e, confirmado, executar:

1. **Gate local bloqueante** (pre-commit):

   ```bash
   mkdir -p .githooks
   cp ${PLUGIN_ROOT}/template/ci/pre-commit-quality.example .githooks/pre-commit-quality
   chmod +x .githooks/pre-commit-quality
   ```

   **Antes de mexer em `core.hooksPath`, DETECTE o gerenciador de hooks do projeto (AM-34).** Sobrescrever `core.hooksPath` num repo que usa husky/lefthook **desliga o gerenciador** — quem instala percebe e não aplica, e o gate fica órfão: arquivo presente, ninguém chamando. É o pior dos dois mundos, e passa despercebido porque o artefato existe.

   ```bash
   git config core.hooksPath   # husky => .husky/_ ; lefthook => .lefthook ; vazio => sem gerenciador
   ls .husky/pre-commit .lefthook.yml .pre-commit-config.yaml 2>/dev/null
   ```

   | Situação | Ação |
   |---|---|
   | **husky** (`core.hooksPath` = `.husky/_`) | NÃO tocar em `core.hooksPath`. Encadear: acrescentar `./.githooks/pre-commit-quality` ao final de `.husky/pre-commit` (depois do `lint-staged`) |
   | **lefthook** | Adicionar um `command` no hook `pre-commit` do `lefthook.yml` apontando pro script |
   | **pre-commit (Python)** | Adicionar um hook `local` de `entry: .githooks/pre-commit-quality` no `.pre-commit-config.yaml` |
   | **nenhum gerenciador** | Aí sim: `.githooks/pre-commit` chamando o script + `git config core.hooksPath .githooks` |

   Em seguida, **adaptar os comandos do hook à stack** do projeto (bloco de detecção no topo do script; comandos vêm da stack-convention → "Standard commands"). Ao passar, o hook grava o marcador `$GIT_DIR/squad-gate-ok` — é ele que o `hooks/pre_command.py` do plugin verifica.

   **Provar o efeito antes de declarar feito (AM-35).** Instalado não é ativo. Fazer **um commit real** e rodar o snippet canônico de squad-core §M (`${PLUGIN_ROOT}/template/docs/squad-core.md`): marcador acompanhou o HEAD = gate CONECTADO; defasado = gate ÓRFÃO — o hook não está na cadeia. Não marcar o passo como concluído nesse estado: ou encadeia, ou registra explicitamente como pendência aceita (no `SQUAD_VERSION` e no `LESSONS_LEARNED`), com a decisão do usuário.

   **[!] Em WORKTREE paralela, hook novo não vale até o repo PRINCIPAL trocar de branch (AM-42).** `core.hooksPath` é caminho ABSOLUTO do principal, e o dispatcher (husky `_/h`, lefthook) resolve o script irmão no **working tree DELE**. Com o principal parado em outra branch, o arquivo não existe lá e o hook sai `exit 0` **em silêncio, em TODAS as worktrees** — mesmo com o hook presente na worktree que empurra e já mergeado em `main`. Antes de declarar conectado: `git -C <principal> branch --show-current` + conferir o arquivo no working tree do principal. Caso real: gate "instalado", PR mergeado, memória atualizada, nada rodando (trokey-franchising, 2026-07-29).

   **Porte de script é código, não documentação (AM-46).** Ao copiar `pre-commit-quality.example` (ou qualquer executável do template) para o projeto, **execute uma vez no ambiente real antes de commitar**. Um porte não executado já entregou um pre-check que abortava todo push por comparar range de `engines.node` com igualdade — ver o comentário `[!] RESPEITAR O OPERADOR` no próprio example.

2. **CI do projeto** (workflow real, não example).

   **Antes de copiar, conferir o CI que já existe (TS-02).** `ls .github/workflows/` e ler os workflows. Se já houver CI cobrindo format/lint, testes com cobertura, segurança e build, **não copiar o template**: duplicaria jobs e minutos de runner. Listar as lacunas contra o `squad-ci.yml.template` (ex.: falta typecheck, install sem lockfile, cobertura sem limite), propor ao usuário acrescentá-las ao workflow existente e registrar a decisão no `SQUAD_VERSION` (`gates: ... squad-ci.yml nao instalado (ci.yml do projeto cobre)`). Só sem CI equivalente:

   ```bash
   mkdir -p .github/workflows
   cp ${PLUGIN_ROOT}/template/ci/squad-ci.yml.template .github/workflows/squad-ci.yml
   ```
   **Preencher os `TODO(stack)`** com os comandos da stack-convention (setup, install com lockfile, format/lint/typecheck, testes com cobertura, build). Workflow com TODO restante FALHA de propósito — não deixar placeholder em produção.

3. Informar: o **`hooks/pre_command.py`** do plugin (hook `PreToolUse` em `run_command`, registrado em `hooks.json`) AVISA em `git push` sem o gate rodado no HEAD atual — advisory por padrão desde a v1.8.0, não bloqueia. Bloqueio duro é opt-in do projeto (`SQUAD_GATE_ENFORCE=1` ou arquivo `.claude/squad/project/gate-enforce`); escape consciente `SQUAD_SKIP_GATE=1` inline no comando (registrar o porquê no PR).

Os demais hooks do plugin (declarados em `hooks.json`: `hooks/load_memory.py` no `SessionStart` carrega memória + persona; `architecture-reminder` pós-edição) já ficam ativos com o plugin instalado — nada a copiar. Opt-out: desabilitar o plugin no projeto (`agy plugin list` / desabilitar na configuração).

### 5b. Plugin complementar (projeto COM UI)

Recomendar instalar o plugin complementar de estética frontend (`frontend-design`, dependência declarada, não copiada):

```bash
agy plugin install <caminho-ou-repo-do-plugin-frontend-design>
agy plugin enable frontend-design
agy plugin list
```

Registrar no `SQUAD_VERSION` (`plugins-complementares: frontend-design`). O PD usa o framework dele no passo de direção estética; o Frontend Engineer o invoca ao implementar telas.

### 6. Commit inicial

**Memória externa:** o commit vai para o **repo de memória**, nunca para o projeto:

```bash
python3 "${PLUGIN_ROOT}/scripts/squad-memory.py" sync --message "init: <nome>" --push
```

(sem remote configurado o push é pulado com aviso). No projeto não há nada a commitar; se `git status` mostrar algo da squad, o link/exclude falhou: parar e corrigir.

Opt-out (memória no repo): `chore: squad init — estrutura de memória + SQUAD_VERSION`

Apresentar ao usuário o que foi criado + próximo passo (`/squad-new-project` para projeto novo sem PRD; `/squad-resume` para projeto em andamento).

---

## Máquina inteira no modelo antigo → plugin (AUTOMATIZADA)

Máquina que ainda usa o template clonado (pré-plugin) tem trabalho em **duas** camadas, e a de máquina é a que fica esquecida:

```bash
# 1) DIAGNÓSTICO da máquina + de TODOS os projetos, dry-run
${PLUGIN_ROOT}/scripts/squad-doctor.py --roots ~/srv

# 2) executa as ações seguras (instala/atualiza o plugin, move restos, propaga --apply)
${PLUGIN_ROOT}/scripts/squad-doctor.py --roots ~/srv --apply
```

Ele faz o que o `squad-migrate` não faz: instala/valida o plugin no Antigravity (`agy plugin install`, `agy plugin enable`, `agy plugin validate`, `agy plugin list`) e detecta restos user-scope em `~/.claude` ou `~/.gemini/config/` — em especial **agente ou skill com o mesmo nome de um do plugin, que sombreia o do plugin em silêncio**. E descobre os projetos sozinho, em vez de depender de você lembrar de todos. O critério de "o que é customização local" continua sendo o do `squad-migrate`, chamado por ele.

Nada é apagado: resto user-scope é **movido** para `~/.claude/agents-disabled/`. `~/.claude/skills/`, `commands/` e o bloco `hooks` das configurações do usuário viram **decisão**, nunca ação automática — pode haver coisa sua ali.

**O plugin novo só vale na próxima sessão** (UP-01). No Antigravity, plugins instalados a partir de um repositório/caminho local são atualizados via `git pull` no repo do plugin + reinstalação (`agy plugin install` / `agy plugin enable`) + reinício da sessão. Reinicie antes de usar a governança nova; nenhum script contorna isso.

## Migração de projeto legado → plugin puro (AUTOMATIZADA)

Não fazer à mão: `${PLUGIN_ROOT}/scripts/squad-migrate.py` faz o inventário e separa o que é determinístico do que é decisão. Funciona em qualquer estado (template clonado, híbrido, plugin puro) e em qualquer máquina.

```bash
# 1) DIAGNÓSTICO — dry-run, não toca em nada
${PLUGIN_ROOT}/scripts/squad-migrate.py --project .

# 2) executa só o que ele classificou como SEGURO
${PLUGIN_ROOT}/scripts/squad-migrate.py --project . --apply
```

**Como ele decide** (a parte que importa entender): comparar "o arquivo local difere do plugin?" não serve — quase sempre difere, porque o plugin evoluiu. O critério é a **direção** da diferença, contra a **união de todas as versões no cache, em escopo de diretório**:

| Classificação | Significa | Ação |
|---|---|---|
| **defasado** | toda linha do arquivo local existe em alguma versão do plugin | remover é seguro — o plugin fornece igual ou mais novo |
| **linha exclusiva** | há conteúdo que nenhuma versão do plugin teve | ESCALAR com as linhas no relatório |
| **sem par** | arquivo não existe no plugin | artefato do projeto — preservar |

Escopo de diretório e versões antigas incluídas de propósito: conteúdo que apenas **mudou de arquivo** (trio de design fundido em `/squad-design`, blocos movidos para `squad-core`) ou que o plugin **removeu depois** (ADR-005 reescrita) não é customização local. Sem isso o relatório afoga o sinal real em dezenas de falsos positivos — medido no primeiro caso real: 46 arquivos "para decidir" caíram para 29, com o resto legível.

Ele também detecta, sem tocar: `settings.json` / `hooks.json` locais registrando hooks (rodariam em duplicado com os do plugin), contratos versionados na memória (AM-30), gate órfão (`.githooks` sem `core.hooksPath` — AM-34), `core.hooksPath` absoluto em repo com worktree (AM-38) e governança defasada.

**O que ele NUNCA toca:** `.claude/squad/project/` (memória do projeto), `.env`, código do produto.

Depois do `--apply`:

1. Revisar `git status`/`git diff` — a memória do projeto tem de estar intacta
2. Resolver as DECISÕES do relatório: linha exclusiva que é regra útil vira lesson/backport ANTES de o arquivo morrer
3. Remover o bloco `hooks` do `.claude/settings.json` (ou `hooks.json` local) se ele aponta para hooks locais duplicados
4. Reconciliar a governança (`/squad-resume` passo 0b) e só então gravar a versão nova no `SQUAD_VERSION`
5. Commit: `chore(squad): migra de template clonado para plugin data-squad@<versão>`

---

## Anti-patterns (rejeitar)

- Copiar specs de agentes/docs do plugin pro projeto "por garantia" → duplicação = drift (a razão de o plugin existir)
- Inicializar sem SQUAD_VERSION → impossível auditar qual governança valia em cada fase

---

- **Owner:** Tech Lead · **Par:** `/squad-new-project` (projeto novo) · `/squad-resume` (retomada)
- **Fonte:** `${PLUGIN_ROOT}/template/memory/` (estrutura) · `${PLUGIN_ROOT}/template/LESSONS_LEARNED-template.md`
