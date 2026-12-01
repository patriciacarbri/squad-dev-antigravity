---
name: squad-formulacao-ml
description: "Conduz PO e Tech Lead na formulação de problema de ML ou LLM antes de delegar ao ml-engineer ou ai-engineer: regra, ML ou LLM; métrica de negócio ligada à do modelo; baseline; custo de erro; grupos sensíveis; dados e label. Gera FORMULACAO-<feature>.md, o contrato que o ia-ml-evaluator consome."
---

# Skill: Formulação de ML ou LLM

Conduz a formulação do problema ANTES de qualquer modelo ou prompt. Saída única: `.claude/squad/project/ml/FORMULACAO-<feature>.md`, no formato de `${PLUGIN_ROOT}/template/docs/FORMULACAO-template.md` (ler o template antes de conduzir; as regras do contrato estão no fim dele). Esta skill conduz o preenchimento, não redefine os campos.

## Quando usar

- PRD pede predição aprendida de dados (classificação, regressão, ranking, previsão) ou comportamento de LLM (geração, extração, classificação de texto, agente)
- Antes de o TL delegar ao `ml-engineer` ou ao `ai-engineer`: a formulação APROVADA satisfaz as pré-condições de métrica e baseline dos dois
- Mudança de métrica, critério, baseline ou custo de erro numa feature existente (nova versão da formulação)

## Quando NÃO usar

- Uso de LLM como ferramenta de desenvolvimento, sem efeito no produto
- Ajuste de prompt ou retreino que não muda métrica, critério nem dados: a formulação vigente continua valendo
- Pipeline de dados sem modelo (Data Engineer)

---

## Sua tarefa como Antigravity (atuando como PO e TL)

Papéis: o PO responde pelos campos de negócio (métrica de negócio, custo de erro, pessoas afetadas). O TL responde pela classificação do problema e pelos dados. Dúvida que só o usuário resolve: perguntar, nunca preencher por suposição.

### 1. Coletar insumos

PRD (§5 para LLM, §5B para ML) · `.claude/squad/project/ARCHITECTURE.md` · formulação anterior da mesma feature, se houver · documentação dos dados (Data Engineer). Campo já respondido no PRD: copiar para a formulação e confirmar com o PO, sem perguntar de novo.

### 2. Regra, ML ou LLM

Decidir primeiro, porque muda todo o resto:

| Sinal | Aponta para |
|---|---|
| Um especialista escreve a lógica em poucas condições estáveis, e ela alcança o critério | REGRA |
| Há histórico com label, entrada tabular ou numérica, padrão que regra não captura, alto volume de decisões | ML |
| Entrada ou saída em linguagem natural, pouco ou nenhum label, tarefa aberta de geração ou extração | LLM |

- Medir a regra candidata antes de descartá-la: regra que alcança o critério vence, porque é mais barata, explicável e determinística.
- Caso que cabe nos dois (ex.: classificação de texto): levar as duas opções ao TL com custo, latência e qualidade estimados; o Architect decide (ai-engineer.md, "Fronteira com o ML Engineer").
- REGRA: registrar a decisão e encerrar a skill conforme as regras do template.

### 3. Unidade de predição e momento de consumo

Qual é a unidade (um pedido, um cliente-mês, uma mensagem), o que sai do modelo, quem consome e QUANDO. O momento de consumo define que dados existem no instante da predição e é a base da checagem de leakage do avaliador.

### 4. Métrica de negócio para métrica de modelo

Montar a cadeia: saída do modelo, ação do negócio, resultado medido. Exigir:

- métrica primária calculável no holdout ou no golden set, com valor mínimo numérico
- margem sobre o baseline e métricas de guarda (latência, custo, taxa de recusa)
- para LLM, o critério conversa com PRD §5 "Qualidade de IA" e com `${PLUGIN_ROOT}/template/docs/stack-conventions/ai/evals.md`

Rejeitar acurácia em classe desbalanceada, métrica sem número e critério "o melhor possível".

### 5. Baseline e como medir

Nomear o baseline (regra atual, heurística, processo humano, modelo trivial) e COMO medi-lo, nos mesmos dados que a avaliação vai usar. Desempenho desconhecido: `A MEDIR` com responsável e prazo, e o ml-engineer ou ai-engineer mede antes do modelo. O baseline costuma ser também o fallback determinístico.

### 6. Custo de erro por tipo

Com o PO: um exemplo concreto e um custo estimado para falso positivo e falso negativo; para LLM, por modo de falha. Ordem de grandeza basta; o que importa é qual erro é mais caro, porque isso escolhe o limiar.

### 7. Pessoas e grupos sensíveis

A feature decide ou pontua uma pessoa (crédito, contratação, preço individual, elegibilidade, risco)? Critério: tech-lead.md, "Critério feature crítica", eixo "Decisão automatizada sobre pessoas".

- SIM: escrever a frase de dano, listar grupos sensíveis e o critério de equidade com o PO, marcar a feature como crítica e acionar `/squad-ia-responsavel` antes da avaliação
- NAO: justificar em uma linha

### 8. Dados e momento do label

Fontes, período, volume, definição exata do label e QUANDO ele fica conhecido (o atraso do label define quando o desempenho real pode ser medido em produção). Dados desconhecidos ou não atestados: pedir ao TL que acione o Data Engineer; a formulação fica em RASCUNHO até o atestado.

### 9. Insumos para a avaliação

Segmentos obrigatórios, segmento crítico com limite de piora, modelo em produção a comparar e restrições de split ou de golden set. O avaliador monta o holdout ou o golden set a partir daqui; a formulação diz o que medir, não como montar o conjunto.

### 10. Validar, aprovar e registrar

1. Conferir campo a campo contra as regras do template; listar o que falta na seção 9
2. Apresentar ao usuário e pedir aprovação explícita do PO e do TL
3. Gravar com Status APROVADA e data; registrar em `.claude/squad/project/DECISIONS_LOG.md`
4. Informar ao TL que as pré-condições de métrica e baseline estão satisfeitas e que o caminho é construção (ml-engineer ou ai-engineer) e depois avaliação (`ia-ml-evaluator`)

---

## Anti-patterns (rejeitar)

- Formular depois de treinar, ou ajustar o critério para o candidato passar
- Pular a pergunta "uma regra resolve?"
- Métrica global sem segmento quando há segmento crítico declarado
- "Decide sobre pessoas: NAO" sem justificativa em feature que pontua indivíduos
- Formulação APROVADA com placeholder ou ponto em aberto

---

- **Owner:** Product Owner e Tech Lead · **Par:** `/squad-ia-responsavel` (quando decide sobre pessoas), `/squad-prd-template`
- **Fonte:** `${PLUGIN_ROOT}/template/docs/FORMULACAO-template.md` (campos e regras do contrato)
