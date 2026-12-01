# IA responsável: referência

> Detalhe de apoio da skill `/squad-ia-responsavel`. Ler a seção do passo em curso, não o arquivo inteiro.
> Não é parecer jurídico. Artigos citados da Lei 13.709/2018 (LGPD) na redação vigente; dúvida de enquadramento vai ao DPO ou ao jurídico.

---

## 1. Escolher a métrica de equidade

Não existe métrica neutra: quando a taxa base difere entre grupos, calibração por grupo e taxas de erro iguais entre grupos não podem valer ao mesmo tempo (exceto em casos degenerados). Escolher uma, pelo dano à pessoa, e registrar no ADR.

| Situação | Erro que mais prejudica a pessoa | Métrica de equidade |
|---|---|---|
| Acesso a benefício (crédito, vaga, elegibilidade) | negar a quem merecia (falso negativo) | igualdade de oportunidade: diferença de TPR entre grupos |
| Sinalização punitiva (fraude, risco, bloqueio) | acusar inocente (falso positivo) | diferença de FPR entre grupos |
| Os dois erros pesam | ambos | equalized odds: diferenças de TPR e FPR |
| Score lido como probabilidade por um humano | score que significa coisas diferentes por grupo | calibração por grupo |
| Política exige taxas de seleção iguais | n/a | paridade demográfica: diferença de taxa de seleção |

- Reportar diferença absoluta (p.p.) e razão entre grupos; a razão de 0,8 ("regra dos 4/5") é referência de origem americana, não critério legal brasileiro
- Grupo pequeno: reportar n e intervalo de confiança; sem n suficiente, declarar que a medição não é conclusiva em vez de declarar equidade
- Interseções (ex.: gênero x faixa etária) quando o volume permitir

## 2. Atributo sensível para medir

Medir viés exige saber o grupo, e o grupo costuma ser dado sensível (art. 5º, II: origem racial ou étnica, convicção religiosa, opinião política, filiação a sindicato ou a organização de caráter religioso, filosófico ou político, dado referente à saúde ou à vida sexual, dado genético ou biométrico).

- Opções, da mais para a menos robusta: atributo coletado com base legal para essa finalidade; medição agregada em ambiente controlado e separado do serving; proxy (ex.: região), com a limitação declarada
- Usar o atributo para MEDIR não autoriza usá-lo como FEATURE
- Remover o atributo não remove o viés: CEP, nome, escola e histórico de consumo podem reproduzi-lo. Testar proxies por correlação ou por um modelo que tenta prever o grupo a partir das features

## 3. Explicabilidade

| Nível | Modelo tabular | LLM |
|---|---|---|
| Global | importância por permutação; SHAP agregado; dependência parcial | critérios do prompt e fontes usadas, documentados |
| Por predição | SHAP local convertido em 2 a 4 motivos em linguagem do revisor (reason codes); contrafactual ("se a renda fosse X, a decisão mudaria") | trechos de fonte e regra aplicada que sustentam a saída |

- A explicação acompanha a decisão no registro (versão do modelo + explicação gerada na hora), não é recalculada depois com outro modelo
- Raciocínio intermediário do LLM não é explicação auditável: pode não refletir o que levou à saída
- Testar estabilidade: entradas quase iguais não devem gerar motivos contraditórios

## 4. LGPD aplicada a decisão automatizada

- **Base legal (art. 7º)**: dez hipóteses, entre elas consentimento, execução de contrato, legítimo interesse e proteção do crédito. **Dado sensível (art. 11)** tem rol mais restrito: legítimo interesse e proteção do crédito não estão nele
- **Princípios (art. 6º)** mais exigidos aqui: finalidade, adequação, **necessidade** (minimização), transparência e **não discriminação** (inciso IX: vedado tratamento para fins discriminatórios ilícitos ou abusivos)
- **Finalidade compatível**: dado coletado para outro fim e reaproveitado no modelo pede análise de compatibilidade registrada
- **RIPD (art. 38)**: a ANPD pode exigir relatório de impacto; para decisão automatizada de alto impacto, a squad recomenda fazê-lo antes da construção
- **Direitos do titular (art. 18)**: acesso e correção alcançam os dados usados como entrada do modelo

## 5. Art. 20: revisão de decisão automatizada

- O titular tem direito de solicitar a revisão de decisões tomadas unicamente com base em tratamento automatizado que afetem seus interesses, incluídas as que definem perfil pessoal, profissional, de consumo e de crédito ou aspectos da personalidade
- **§1º**: o controlador fornece, quando solicitado, informações claras e adequadas sobre os critérios e procedimentos usados, observados os segredos comercial e industrial
- **§2º**: sem essa informação por segredo comercial, a ANPD pode fazer auditoria para verificar aspectos discriminatórios
- A redação vigente não exige que a revisão seja feita por pessoa natural (o dispositivo que exigia foi vetado na Lei 13.853/2019). **Padrão da squad: revisão por pessoa com poder de alterar a decisão**, porque revisão automática da decisão automática não corrige viés
- Registro mínimo por decisão: identificador do titular (pseudonimizado), versão do modelo, entrada, score, explicação, decisão, data, e o desfecho da revisão quando houver
