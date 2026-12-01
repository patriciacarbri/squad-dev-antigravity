# IA responsável: template

> Copiar para `.claude/squad/project/ml/IA-RESPONSAVEL-<feature>.md`. Obrigatório quando a formulação marca `Decide sobre pessoas: SIM`.
> Conduzido pela skill `/squad-ia-responsavel`. Critério de equidade e revisão: PO. Classificação de dados e ADR: Architect. Privacidade e aprovação: Security Engineer. Orquestração: TL.
> **O `ia-ml-evaluator` exige este arquivo com Status CONCLUIDA antes de qualquer APROVADO.** Ele mede o viés; este arquivo diz contra o que medir.
> Não é parecer jurídico: dúvida de base legal vai ao encarregado (DPO) ou ao jurídico do cliente, e a resposta é registrada aqui.

---

```markdown
# IA-RESPONSAVEL: <feature>

**Formulação:** <path + versão> · **Status:** PARTE A | CONCLUIDA
**Frase de dano:** se isso falhar, <quem> perde <o quê>

## Parte A: requisitos (antes da construção)

### A1. Viés e equidade
- Grupos sensíveis: [lista, igual à seção 6 da formulação]
- Origem do atributo de grupo para medir: [coletado com base legal X | ambiente controlado | proxy, com limitação declarada]
- Métrica de equidade: [ex.: diferença de TPR entre grupos] · Motivo da escolha: [ligado ao erro mais caro para a pessoa]
- Critério: [ex.: diferença <= 5 p.p. em todo par de grupos] · Ação se violado: [bloqueia promoção]
- Proxies de atributo sensível entre as features: [lista e decisão: removida | mantida com justificativa]

### A2. Explicabilidade
- Global: [método, ex.: importância por permutação ou SHAP agregado] · Quem consome: [...]
- Por predição: [método e formato, ex.: 3 principais motivos em linguagem do revisor]
- Informação ao titular sobre critérios e procedimentos (art. 20, §1º): [o que é informado e onde]

### A3. LGPD
- Base legal do tratamento pelo modelo: [art. 7º, inciso X; art. 11 se houver dado sensível] · Validada por: [DPO ou jurídico, data]
- Finalidade compatível com a coleta original: [sim | não, e como foi tratado]
- Minimização: [cada feature com dado pessoal tem justificativa de necessidade; lista das removidas]
- Retenção de dados e de logs de decisão: [prazo e motivo]
- RIPD (art. 38): [feito em <path> | não exigido: motivo]

### A4. Revisão de decisão automatizada (art. 20)
- Canal para o titular pedir revisão: [onde] · Prazo de resposta: [...]
- Quem revisa e com que poder: [papel que pode alterar a decisão]
- Registro de cada decisão: [versão do modelo, entrada, score, explicação, decisão, data]

## Parte B: evidências (antes do veredito do avaliador)

- [ ] Explicação global e por predição implementadas: [path ou PR]
- [ ] Canal de revisão e registro de decisão implementados e testados: [path, PR ou teste]
- [ ] Minimização aplicada no código de features: [path]
- [ ] ADR do projeto registrado e aceito pelo usuário: [path do ADR]
- [ ] Security Engineer: Fase 1 (threat model) [data] e Fase 2 (security-reviewer) [data, resultado]
```

---

## Regras do contrato

- **CONCLUIDA exige** Parte A completa (campo que não se aplica: `N/A: <motivo>`) e todos os itens da Parte B marcados com evidência.
- **O avaliador emite BLOQUEADO** no modo AVALIAR quando a formulação diz SIM e este arquivo não existe ou não está CONCLUIDA.
- **Critério de equidade não se afrouxa para o candidato passar.** Mudança de critério gera nova versão do ADR, aprovada pelo usuário.
- Detalhe de métricas, explicabilidade e artigos: `${PLUGIN_ROOT}/skills/squad-ia-responsavel/referencia.md`.
