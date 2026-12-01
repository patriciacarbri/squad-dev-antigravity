# PRD — [Nome do Produto / Feature]

> **Status:** Rascunho / Em revisão / Aprovado pelo usuário  
> **Autor:** Product Owner  
> **Data:** YYYY-MM-DD  
> **Aprovado por:** [usuário] em [data]

---

## 1. Objetivo

[O que este produto / feature faz e por que existe. Uma frase clara.]

**Problema que resolve:** [Qual dor ou necessidade endereça]

---

## 2. Usuário Alvo

| Perfil | Contexto | Necessidade principal |
|--------|---------|----------------------|
| [Perfil 1] | [Como usa o sistema] | [O que precisa fazer] |
| [Perfil 2] | | |

---

## 3. Escopo

### IN — O que será construído
- [item 1]
- [item 2]

### OUT — O que NÃO está no escopo
- [item 1]
- [item 2]

---

## 4. Requisitos Funcionais

### Fluxo Principal (Happy Path)
1. [Passo 1]
2. [Passo 2]
3. [Resultado esperado]

### Fluxos Alternativos
- **Quando [condição]:** [comportamento esperado]
- **Quando [condição]:** [comportamento esperado]

### Regras de Negócio
- RN01: [Regra explícita e verificável]
- RN02: [Regra explícita e verificável]

### Estados e Transições
```
[Estado A] → [ação] → [Estado B]
[Estado B] → [ação] → [Estado C]
[Estado B] → [ação de erro] → [Estado A]
```

---

## 5. Produto de IA

> **Obrigatória quando IA é núcleo do produto** (definido no kickoff — `/squad-new-project` pergunta "qual o papel da IA neste produto?"). Se IA é apenas acessória, preencher só a linha "Papel da IA" e marcar N/A no resto. Se não há IA, remover a seção.

> **Formulação:** métrica de negócio, critério de qualidade, baseline e custo de erro de cada caso de uso de IA são detalhados em `.claude/squad/project/ml/FORMULACAO-<feature>.md` (skill `/squad-formulacao-ml`). Em divergência, vale a formulação APROVADA.

### Papel da IA
- [ ] **Núcleo** — o valor do produto É a capacidade de IA (ex: agente conversacional, copiloto, geração)
- [ ] **Acessória** — IA melhora uma feature (ex: sugestão, classificação, busca semântica)
- [ ] **Ausente**

### Casos de uso de IA
| # | Caso de uso | Input | Output esperado | Criticidade |
|---|------------|-------|-----------------|-------------|
| IA-01 | [ex: responder cliente no WhatsApp] | [mensagem + histórico + base] | [resposta no tom da marca] | Alta |

### Modelo e provider
- Provider/modelo por caso de uso: [ex: IA-01 → Anthropic claude-sonnet-5; classificação → haiku]
- Justificativa (capability × custo × latência): [Architect valida via ADR-006-arquitetura-ia]
- Fallback determinístico quando o provider falha: [ex: fila + resposta padrão; nunca silêncio]

### Custo (RNF)
- Custo-alvo por interação: [ex: ≤ US$ 0,01/mensagem]
- Orçamento mensal de inferência: [ex: ≤ US$ N/tenant] + alerta em [%]
- Estratégias: prompt caching, modelo menor onde couber, limite de contexto

### Latência de inferência (RNF)
- P50: [ex: ≤ 2s] / P95: [ex: ≤ 6s] — com streaming: primeiro token ≤ [ex: 1s]

### Dados e privacidade
- Dados que ENTRAM no contexto do modelo: [classificar — PII permitida? anonimizar?]
- Retenção de prompts/outputs em log: [política — sem PII crua em log]
- Dados de cliente NUNCA usados para treino de terceiros: [confirmar termos do provider]

### Qualidade de IA (evals — critérios de aceite)
- Golden set: [N casos representativos versionados, incl. adversariais]
- Métrica de aprovação: [ex: ≥ 95% no golden set; zero vazamento de PII; zero violação de escopo]
- Regressão: toda mudança de prompt/modelo/contexto roda evals antes de merge

### Guardrails
- O que o agente NUNCA pode fazer: [ex: prometer prazo, dar aconselhamento médico, executar ação irreversível sem confirmação]
- Kill-switch: [feature IA desligável via flag — ADR-003]

---

## 5B. Produto de ML (modelo treinado)

> **Obrigatória quando o produto usa modelo treinado** (classificação, regressão, ranking, previsão). LLM fica na seção 5. Se não há modelo treinado, remover a seção. Sem os itens "Métrica de negócio x métrica de modelo", "Baseline" e "Dados disponíveis" preenchidos, o ML Engineer não começa.

> **Formulação:** esta seção é o resumo para o produto. O contrato detalhado, que o `ia-ml-evaluator` consome, é `.claude/squad/project/ml/FORMULACAO-<feature>.md` (skill `/squad-formulacao-ml`); em divergência, vale a formulação APROVADA. Quando "Decide sobre pessoas" é Sim, a seção "Responsabilidade" abaixo é detalhada por `/squad-ia-responsavel`.

### Problema como ML
| # | Decisão apoiada | Unidade de predição | Tipo | Horizonte | Quem consome | Decide sobre pessoas? |
|---|----------------|---------------------|------|-----------|--------------|-----------------------|
| ML-01 | [ex: aprovar limite de crédito] | [cliente] | [classificação] | [90 dias] | [motor de crédito] | [Sim: feature crítica] |

### Métrica de negócio x métrica de modelo
- Métrica de negócio: [ex: reduzir a perda com inadimplência em X%]
- Métrica de modelo: [ex: recall na classe inadimplente com precisão mínima de Y]
- Critério mínimo de aprovação no holdout congelado: [ex: AUC ≥ 0,80 e recall ≥ 0,70 com precisão ≥ 0,50]
- Margem mínima sobre o baseline: [ex: +5 pontos de recall]

### Baseline
- Baseline: [regra atual, heurística ou modelo trivial]
- Desempenho do baseline: [valor medido, ou "a medir pelo ML Engineer antes do modelo"]
- Fallback determinístico quando o modelo falha: [ex: o próprio baseline]

### Custo de erro por tipo
| Erro | Consequência | Custo estimado |
|------|-------------|----------------|
| Falso positivo | [ex: crédito negado a bom pagador] | [ex: receita perdida por cliente] |
| Falso negativo | [ex: crédito aprovado a inadimplente] | [ex: perda média por contrato] |

### Dados disponíveis
- Fontes, período, volume e granularidade: [...]
- Alvo (label): [definição e quando fica conhecido, ex.: 90 dias após a concessão]
- Qualidade conhecida e lacunas: [...]
- PII e dados sensíveis nas features: [classificação do Architect; pseudonimização]

### Serving e retreino (RNF)
- Modo: [batch / online] · latência P95: [ex: ≤ 200 ms] · volume: [ex: N predições/dia]
- Retreino: [frequência esperada e gatilhos (drift, queda de desempenho)]

### Responsabilidade (obrigatória quando decide sobre pessoas)
- Grupos sensíveis a monitorar e critério de equidade: [ex: diferença de taxa de aprovação ≤ X p.p. entre grupos]
- Explicabilidade: [quem revisa uma decisão e com qual explicação (LGPD art. 20)]

---

## 6. Requisitos Não-Funcionais

> Obrigatório em **Production Mode**. Fortemente recomendado em MVP.
> O Architect pode elevar os valores abaixo — nunca reduzir sem aprovação do usuário.

### Performance
- Latência P50: [ex: ≤ 200ms]
- Latência P95: [ex: ≤ 500ms]
- Latência P99: [ex: ≤ 1s]
- Throughput esperado: [ex: 1.000 req/s em pico]

### Disponibilidade
- SLA alvo: [ex: 99.9% — máximo 8.7h downtime/ano]
- RTO (Recovery Time Objective): [ex: ≤ 30min]
- RPO (Recovery Point Objective): [ex: ≤ 1h]

### Volumetria
- Usuários simultâneos esperados: [ex: 5.000]
- Transações por dia: [ex: 500.000]
- Volume de dados estimado: [ex: 100GB/mês]
- Crescimento esperado: [ex: 10x em 12 meses]

### Segurança
- Classificação dos dados: [Público / Interno / Confidencial / Restrito]
- Requisitos de auditoria: [ex: todo acesso a dados sensíveis deve ser logado]
- Autenticação: [ex: JWT + MFA para dados confidenciais]
- Autorização: [ex: RBAC com roles: admin, user, readonly]

### Compliance / Regulação
- [ ] LGPD — dados pessoais de brasileiros
- [ ] GDPR — dados de cidadãos da UE
- [ ] PCI DSS — processamento de cartão
- [ ] HIPAA — dados de saúde
- [ ] SOC 2 — auditoria de segurança
- **Outros:** [especificar]

### Resiliência
- Comportamento em falha de cada dependência externa: [ex: API X fora → fila + retry com backoff; provider LLM fora → fallback determinístico]
- Degradação graciosa: [o que o usuário vê quando um subsistema falha — nunca tela branca/500 genérico]
- Kill-switch: [features críticas desligáveis via flag sem deploy]

### Usabilidade (facilidade de uso)
- Fluxo crítico completável por usuário leigo sem ajuda: [sim/não — qual fluxo]
- Critérios testáveis: [ex: onboarding completo em ≤ N passos / ≤ N minutos; mensagens de erro acionáveis]

### Expansibilidade
- Pontos de extensão DECLARADOS: [ex: novos provedores de pagamento; novos canais de mensagem]
- Fora disso, YAGNI: nada é construído "para o futuro" sem constar aqui

### Cobertura de Testes
- MVP Mode: ≥ 60% em regras críticas de negócio
- Production Mode: ≥ 80% geral / ≥ 95% em regras críticas
- **Este projeto:** [preencher — Architect pode definir valor maior]

### Internacionalização
- Idiomas suportados: [ex: pt-BR (padrão), en-US]
- Localização: [ex: moeda BRL, fuso horário America/São_Paulo]

---

## 7. Critérios de Aceite

> Devem ser objetivos, verificáveis e convertíveis em testes.

### US-01 — [Nome da história]
**Como** [perfil de usuário],  
**Quero** [ação / funcionalidade],  
**Para** [objetivo / valor].

**Critérios de aceite:**
- [ ] CA-01: [Dado X, quando Y, então Z]
- [ ] CA-02: [Dado X, quando Y com erro, então W]
- [ ] CA-03: [Edge case]

### US-02 — [Nome da história]
**Como** [perfil de usuário],  
**Quero** [ação / funcionalidade],  
**Para** [objetivo / valor].

**Critérios de aceite:**
- [ ] CA-01:
- [ ] CA-02:

---

## 8. Métricas de Sucesso

| Métrica | Baseline atual | Meta em 30 dias | Meta em 90 dias |
|---------|--------------|----------------|----------------|
| [Métrica 1] | | | |
| [Métrica 2] | | | |

---

## 9. Dependências

- [Serviço / API externo que esta feature depende]
- [Outra feature que deve estar pronta antes]

---

## 10. Riscos

| Risco | Probabilidade | Impacto | Mitigação |
|-------|-------------|--------|----------|
| [risco 1] | Alta/Média/Baixa | Alto/Médio/Baixo | [ação] |

---

## 11. Histórico de Revisões

| Data | Autor | Mudança |
|------|-------|---------|
| [data] | PO | Criação inicial |
| [data] | [quem] | [o que mudou e por quê] |
