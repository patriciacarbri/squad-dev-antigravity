# Formulação de problema de ML ou LLM: template

> Copiar para `.claude/squad/project/ml/FORMULACAO-<feature>.md`. Um arquivo por feature que usa modelo treinado ou LLM.
> Conduzido pela skill `/squad-formulacao-ml`. Campos de negócio: PO. Classificação do problema e dados: TL (Architect desempata, Data Engineer atesta os dados).
> **Este arquivo é o contrato que o `ia-ml-evaluator` consome.** Ele avalia o candidato contra o que está aqui, não contra o relatório de quem construiu.
> Fonte única dos campos de ML: o PRD §5 e §5B apontam para este arquivo; em divergência, vale a formulação APROVADA mais recente.

---

```markdown
# FORMULACAO: <feature>

**ID:** <ID do PRD, ex.: ML-01> · **Versão:** <1, 2, ...> · **Modo:** MVP | Production
**Status:** RASCUNHO | APROVADA · **Aprovada por:** <PO> e <TL> em <YYYY-MM-DD>
**PRD:** <path + seção (§5 ou §5B)>

## 1. Tipo de problema

- Tipo: REGRA | ML | LLM
- Justificativa: [por que este tipo, em 1 a 3 linhas]
- Alternativa descartada e motivo: [ex.: regra de 3 condições não alcança o recall exigido]

## 2. Unidade de predição e consumo

- Unidade de predição: [ex.: um pedido de crédito; uma mensagem de suporte]
- Decisão apoiada: [o que muda no negócio com a saída]
- Saída: [classe, score, valor, ranking, texto estruturado]
- Quem consome: [sistema ou pessoa]
- Momento de consumo: [batch diário às 6h; online no checkout, P95 <= X ms]
- Horizonte: [ex.: inadimplência em 90 dias; N/A para LLM sem horizonte]

## 3. Métrica de negócio para métrica de modelo

- Métrica de negócio: [ex.: reduzir a perda com inadimplência em X%]
- Métrica de modelo (primária): [ex.: recall da classe inadimplente com precisão >= Y]
- Ligação entre as duas: [por que mover a métrica do modelo move a de negócio]
- Critério mínimo de aprovação: [valor numérico na métrica primária]
- Margem mínima sobre o baseline: [ex.: +5 p.p. de recall]
- Métricas de guarda: [o que não pode piorar: latência, custo por predição ou interação, taxa de recusa]

## 4. Baseline

- Baseline: [regra atual, heurística, processo humano ou modelo trivial]
- Desempenho do baseline: [valor medido na métrica primária, ou "A MEDIR" + quem mede e quando]
- Como medir: [dados, período e comando ou procedimento; os mesmos dados da avaliação]
- Fallback determinístico: [o que roda quando o modelo falha; em geral o próprio baseline]

## 5. Custo de erro por tipo

| Erro | Exemplo concreto | Consequência | Custo estimado |
|------|------------------|--------------|----------------|
| Falso positivo | | | |
| Falso negativo | | | |

- Erro mais caro: [FP ou FN, e quantas vezes mais caro]
- Efeito no limiar de decisão: [ex.: limiar escolhido por custo, não o default 0,5]
- LLM: substituir as linhas por modos de falha (alucinação, recusa indevida, vazamento de dado, instrução injetada executada)

## 6. Pessoas e grupos sensíveis

- Decide sobre pessoas: SIM | NAO
- Justificativa: [se SIM, a frase "se isso falhar, <quem> perde <o quê>"]
- Grupos sensíveis a medir: [lista, ou N/A: <motivo>]
- Critério de equidade: [ex.: diferença de taxa de aprovação <= X p.p. entre grupos, ou N/A: <motivo>]
- Checklist de IA responsável: [path do resultado de /squad-ia-responsavel, ou N/A quando NAO]

## 7. Dados e label

- Fontes: [tabelas, sistemas, período, volume, granularidade]
- Label: [definição exata do alvo; LLM: o que conta como resposta correta]
- Momento em que o label fica conhecido: [ex.: 90 dias após a concessão]
- Disponibilidade no momento da predição: [quais features existem no instante do consumo]
- Qualidade e lacunas conhecidas: [...]
- PII e dados sensíveis: [classificação do Architect; pseudonimização]
- Atestado dos dados: [Data Engineer ou TL, data]

## 8. Insumos para a avaliação

- Segmentos obrigatórios: [segmentos de negócio em que a métrica é reportada separadamente]
- Segmento crítico: [qual segmento não pode piorar e o limite de piora]
- Modelo em produção a comparar: [nome e versão, ou N/A: primeiro modelo]
- Restrições conhecidas para o split ou o golden set: [ex.: dado temporal; mesmo cliente em vários registros]

## 9. Pontos em aberto

- [vazio para APROVADA]
```

---

## Regras do contrato

- **Todos os campos são obrigatórios.** Campo que não se aplica recebe `N/A: <motivo>`. Campo vazio, placeholder entre colchetes ou entre `<...>`, célula de tabela vazia, escolha não resolvida (ex.: `SIM | NAO`) ou `A MEDIR` sem responsável conta como ausente.
- **APROVADA exige:** seções 1 a 8 completas, seção 9 vazia, aprovação do PO e do TL com data.
- **O `ia-ml-evaluator` emite BLOQUEADO** quando a formulação não existe, não está APROVADA ou tem campo ausente. Ele não completa a lacuna por conta própria.
- **Tipo REGRA encerra o fluxo de ML:** registrar a decisão, marcar as seções 2 a 8 como `N/A: problema resolvido por regra` e devolver ao TL para delegação comum.
- **Decide sobre pessoas = SIM** torna a feature crítica (tech-lead.md, "Critério feature crítica") e exige `/squad-ia-responsavel` antes de qualquer APROVADO do avaliador.
- **Formulação muda, versão sobe.** Mudança em métrica, critério, baseline ou custo de erro depois da aprovação gera nova versão, aprovada de novo, e o avaliador reavalia contra ela. Ajustar o critério para o candidato passar é proibido.
