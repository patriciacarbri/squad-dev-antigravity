---
name: squad-ia-responsavel
description: "Checklist de IA responsável quando a formulação marca que a feature decide sobre pessoas: viés por grupo, explicabilidade, LGPD (base legal, minimização, art. 20), ADR e Security Engineer. Gera IA-RESPONSAVEL-<feature>.md, exigido pelo ia-ml-evaluator."
---

# Skill: IA responsável

Conduz a checklist de IA responsável para feature que decide ou pontua pessoas. Saída única: `.claude/squad/project/ml/IA-RESPONSAVEL-<feature>.md`, no formato de `${PLUGIN_ROOT}/template/docs/IA-RESPONSAVEL-template.md` (ler antes de conduzir; regras do contrato no fim dele). Métricas de equidade, métodos de explicabilidade e artigos da LGPD: `${PLUGIN_ROOT}/skills/squad-ia-responsavel/referencia.md` (ler a seção do passo em curso).

## Quando usar

- Formulação com `Decide sobre pessoas: SIM` (skill `/squad-formulacao-ml`, seção 6)
- Mudança de critério de equidade, de features com dado pessoal ou do processo de revisão numa feature existente

## Quando NÃO usar

- Formulação com `Decide sobre pessoas: NAO` justificado
- LGPD geral do produto (consentimento, esquecimento, portabilidade, breach): seção "Compliance" de `${PLUGIN_ROOT}/template/agents/security-engineer.md`

---

## Sua tarefa como Antigravity (atuando como TL, com PO, Architect e SE)

A feature é crítica (tech-lead.md, "Critério feature crítica", eixo "Decisão automatizada sobre pessoas"): flag obrigatória e Security Engineer nas 2 fases. Esta skill não substitui o threat model; roda junto com ele.

### Parte A: antes da construção

Rodar logo após a formulação aprovada, antes de delegar ao ml-engineer ou ao ai-engineer. O resultado entra na delegação como requisito.

1. **Viés e equidade (PO decide, TL conduz).** Confirmar os grupos sensíveis da formulação. Decidir de onde vem o atributo de grupo para MEDIR o viés (não para usar como feature). Escolher a métrica de equidade pelo erro mais caro para a pessoa e fixar o critério numérico. Listar proxies de atributo sensível entre as features candidatas e decidir cada uma
2. **Explicabilidade.** Definir o método global, o método por predição e o formato que o revisor e o titular recebem. A explicação precisa ser entendida por quem revisa, não só por quem treinou
3. **LGPD (Architect classifica, SE valida, DPO confirma a base legal).** Base legal do tratamento pelo modelo; regime de dado sensível quando houver; finalidade compatível; minimização feature a feature; retenção; necessidade de RIPD
4. **Revisão de decisão automatizada (art. 20).** Canal, prazo, quem revisa com poder de alterar a decisão e o registro mínimo de cada decisão
5. **Gate do usuário.** Apresentar a Parte A ao usuário: decisão sobre pessoas é gate imediato (tech-lead.md, "Matriz de Autonomia"). Aprovada: gravar com Status PARTE A

### Parte B: antes do veredito do avaliador

6. Coletar a evidência de cada item da Parte B do template (paths, PRs, testes). Item sem evidência fica desmarcado; não marcar por relato
7. **ADR do projeto** a partir de `${PLUGIN_ROOT}/template/memory/ADR/ADR-template.md`: escopo da decisão automatizada, métrica de equidade e motivo, critério, explicabilidade, processo de revisão, base legal e riscos residuais aceitos. O usuário aceita o ADR
8. **Security Engineer:** Fase 1 (`/squad-threat-model`) feita antes da construção; Fase 2 (subagent `security-reviewer`) antes do deploy
9. Tudo marcado: Status CONCLUIDA; registrar em `.claude/squad/project/DECISIONS_LOG.md` e informar ao TL que o `ia-ml-evaluator` pode rodar o modo AVALIAR

---

## Anti-patterns (rejeitar)

- "Removemos o atributo sensível, então não há viés": proxies carregam o atributo; o viés se mede, não se presume
- Métrica de equidade escolhida depois de ver o resultado do candidato
- Explicação que só o cientista de dados entende, ou cadeia de raciocínio do LLM apresentada como explicação
- Base legal escolhida pela squad sem confirmação do DPO ou do jurídico
- Revisão "humana" feita por quem não tem poder de mudar a decisão

---

- **Owner:** Tech Lead (com PO, Architect e Security Engineer) · **Par:** `/squad-formulacao-ml`, `/squad-threat-model`
- **Fonte:** `${PLUGIN_ROOT}/template/docs/IA-RESPONSAVEL-template.md` (campos e regras) · `referencia.md` (detalhe)
