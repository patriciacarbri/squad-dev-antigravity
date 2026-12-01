# ADR-007: Ciclo de Vida de Modelos de ML (default do template)

**Status:** Aceita
**Data:** 2026-09-30
**Autor:** Architect

---

## Contexto

Projetos com modelo treinado repetem os mesmos erros quando cada um decide o ciclo de vida do zero: modelo sem baseline, métrica boa no notebook e ruim em produção por leakage, versão em produção que ninguém sabe reproduzir, promoção feita por sobrescrita, drift percebido só quando o negócio reclama. Sem um default, o QA não sabe o que executar, o DevOps não sabe o que monitorar e o Code Reviewer não sabe o que caçar.

Este ADR define o ciclo de vida padrão. O Architect valida cada modelo contra ele e registra desvios em ADR do projeto. Arquitetura de features com LLM continua no ADR-006.

---

## Decisão

### 1. Nenhum modelo sem pré-condições

O trabalho de modelagem só começa com a seção 5B do PRD preenchida: métrica de negócio mapeada para métrica de modelo, critério mínimo, baseline, custo de erro por tipo e dados validados. Faltou algum item: volta ao PO (negócio) ou ao Data Engineer (dados).

### 2. Baseline primeiro, e ele é o fallback

O baseline (regra atual, heurística ou modelo trivial) é medido antes de qualquer modelo. O modelo só entra se vencê-lo pela margem do PRD. O mesmo baseline é o fallback determinístico em produção.

### 3. Holdout congelado e eval como gate

O holdout é definido uma vez, versionado e nunca usado para ajuste. Todo candidato passa pelo eval (`stack-conventions/ml/evals.md`): supera baseline e modelo em produção, sem piorar segmento crítico nem grupo sensível. O QA executa o eval por conta própria.

### 4. Reprodutibilidade obrigatória

Todo run registra seed, versão dos dados, versão do código e dependências. Retreinar com as mesmas entradas reproduz a métrica dentro da tolerância declarada, e isso é testado.

### 5. Registry com aliases, promoção com evidência

Modelos vão para o registry (MLflow; Unity Catalog quando o projeto usa Databricks) com assinatura. Estados por alias: `challenger` (passou no eval) e `champion` (servido). Promoção move o alias, nunca sobrescreve versão, e registra quem aprovou e com qual evidência. A versão anterior continua registrada para rollback.

### 6. Modelo é adapter outbound atrás de um port

A regra de negócio consome a predição por um port (ADR-002). Modelo, versão e forma de serving (batch ou online) mudam só o adapter. Pré-processamento viaja junto com o modelo.

### 7. Rollout por flag de versão de modelo

A versão servida é escolhida por feature flag (ADR-003): shadow, rollout gradual ou A/B entre champion e challenger, rollback sem redeploy. Modelo que decide sobre pessoas é feature crítica: flag, Security Engineer nas 2 fases, explicabilidade e métricas de viés.

### 8. Monitoramento e retreino declarados antes do deploy

Antes do primeiro deploy existem: métricas de drift de dados e de predição com limiares, cálculo do desempenho real quando o label chega e gatilhos de retreino. Retreino gera candidato, que passa pelo mesmo gate. Em Production Mode não há promoção automática sem gate.

---

## Aplicação por agente

### ML Engineer
- Dono do ciclo: formulação, baseline, features do modelo, treino, eval, registry, contrato de inferência, plano de monitoramento e retreino

### Data Engineer
- Dados validados, feature store como infraestrutura, features calculadas conforme especificação do ML Engineer, point-in-time correto

### QA Engineer
- Executa o eval no holdout congelado contra o critério do PRD; cobre fallback e flag on/off

### Code Reviewer
- Caça leakage, split inadequado, seed ausente e métrica divergente do PRD (Passada 2)

### DevOps Engineer
- Infra de serving por alias, métricas operacionais por versão, coleta de drift e alertas

### Security Engineer
- Revisa modelos que decidem sobre pessoas: PII em features, explicabilidade, viés

---

## Alternativas Consideradas

### Cada projeto define o próprio ciclo
- **Prós:** liberdade total; nenhum custo inicial
- **Contras:** os mesmos erros se repetem; gates sem critério objetivo
- **Motivo da rejeição:** é o cenário que motivou este ADR

### Promoção automática do melhor run (AutoML/CI promove sozinho)
- **Prós:** ciclo rápido; menos intervenção humana
- **Contras:** leakage e viés passam sem olhar humano; promoção sem responsável
- **Motivo da rejeição:** aceitável só em MVP com modelo que não decide sobre pessoas; em Production Mode a aprovação registrada é obrigatória

### Versionamento por stages do registry (Staging/Production)
- **Prós:** conhecido de versões antigas do MLflow
- **Contras:** stages foram substituídos por aliases no MLflow atual e não existem no Unity Catalog
- **Motivo da rejeição:** aliases cobrem o mesmo caso com mais flexibilidade

---

## Trade-offs Assumidos

- Mais trabalho antes do primeiro modelo (baseline, holdout, PRD 5B) em troca de não descobrir problema em produção
- Eval executado duas vezes (ML Engineer e QA) em troca de evidência independente
- Dependência de MLflow como registry padrão; outra ferramenta exige ADR do projeto

---

## Consequências

### Positivas
- Modelos comparáveis entre si e ao longo do tempo
- Rollback em minutos (alias ou flag)
- Gates de QA, CR e DevOps com critério objetivo

### Negativas / Riscos
- Holdout pequeno pode dar estimativa instável (mitigação: intervalo de confiança no relatório)
- Label com atraso longo atrasa a medição do desempenho real (mitigação: drift de predição como sinal antecipado)

### Neutras
- Projetos sem modelo treinado não são afetados

---

## Critérios de Revisão

- Mudança estrutural no MLflow ou no registry do Databricks
- 2 ou mais modelos do mesmo projeto precisarem desviar do mesmo default (sinal de que o default está errado)

---

## Atualização (data-squad 0.3.0, 2026-10-01): formulação e avaliação independente

Acrescenta, sem revogar as decisões acima:

- **Pré-condições (decisão 1)**: a formulação APROVADA em `.claude/squad/project/ml/FORMULACAO-<feature>.md` (skill `/squad-formulacao-ml`) é o contrato detalhado dos itens da seção 5B do PRD; em divergência, vale a formulação
- **Holdout e eval (decisão 3)**: o holdout é congelado pelo subagent `ia-ml-evaluator` no modo PREPARAR, antes da construção, e o veredito independente (APROVADO, REPROVADO, BLOQUEADO) é dele no modo AVALIAR. O QA continua executando o gate no fluxo de entrega, com o conjunto definido pelo avaliador
- **Decisão sobre pessoas**: exige `/squad-ia-responsavel` com Status CONCLUIDA antes de qualquer APROVADO do avaliador
- **Consequência**: o eval passa a ser executado três vezes (ML Engineer no desenvolvimento, QA no gate, avaliador no veredito); o custo de uma chamada a mais por candidato compra a separação entre quem constrói e quem aprova
