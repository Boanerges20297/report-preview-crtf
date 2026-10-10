# CRTF R6.1 — GA espaço-temporal × LightGBM LambdaRank (quatro braços)

**Execução local STI01, 10/10/2026. ESTUDO RETROSPECTIVO EXPLORATÓRIO.**
**Não é previsão validada; não alterar registry ARTE, frontend operacional, Screenshot ou fontes.**

## Decisão do produto

CRTF é **observatório territorial**. Seu valor operacional consiste em
observar mudanças de regime com dados oficiais auditáveis e, quando a
validação justificar, ordenar prioridades de acompanhamento por
**aquecimento futuro**, distinto de concentração histórica absoluta.
A tese usa os experimentos; não condiciona toda a utilidade do produto.

## Pergunta experimental e desenho de dois fatores

A geometria adaptativa GA de concentração espaço-temporal acrescenta
informação útil a um LambdaRank que já observa o histórico dos mesmos
121 bairros oficiais de Fortaleza?

| Geografia usada nas features | Heurística observacional | Modelo de ranking |
|---|---|---|
| 121 bairros IPLANFOR fixos | Bairro + regra | Bairro + LightGBM |
| 35 regiões G_t GA, por matriz de interseção com os 121 bairros | GA + regra | GA + LightGBM |

**Mesmo desfecho externo fixo para todos:** crescimento ABSOLUTO
da contagem de CVLI no **mês civil seguinte** de cada bairro,
contra a contagem dos 30 dias imediatamente anteriores, ajustada
pela razão número_de_dias_do_mês/30. Relevância inteira de
0 a 3, resultante do aumento positivo arredondado e limitado.
É um **proxy frágil para heating** em eventos raros, NÃO
classificação clínica/social de "regime" consolidado e NÃO
probabilidade calibrada de homicídio.

### Fonte e cronologia

- SSPDS individual **verificado**, Fortaleza CVLI, sem 2022:
  2023 = 737, 2024 = 834, 2025 = 743, 2026 = 168
  no arquivo privado data/raw/sspds_cvli_cvp_verificados.csv.
  Sem leitura de MySQL, escrita em fonte ou nova ingestão.
- Ancoragem geográfica: KMeans K35 **apenas 2023**.
  G_t atualizado/recusado pelo GA no início de cada quadrimestre
  com eventos ESTRITAMENTE anteriores ao cutoff e fitness
  retrospectivo interno de 6 × 45 dias de tensão.
  Congelado dentro de cada quadrimestre, sem 2027.
- Features sempre calculadas pelo conjunto estritamente ANTERIOR
  à decisão mensal: contagens de 14/30/60/90 dias, período
  anterior, variação e aceleração, volume relativo, densidade
  por área, tamanho do bairro e sazonalidade.
- GA acresce, para o ranker integrado, pressão regional de
  30/60 dias, variação, densidade e cobertura da geometria.
  A transferência regional para bairros é **interseção real
  entre polígonos**, ponderação espacial; não diz onde
  ocorreu cada vítima dentro do polígono e não é probabilidade.
  Cobertura mínima 97% para conservar os 121 bairros oficiais.
- Modelo: LightGBM 4.6.0 LambdaMART/LambdaRank com grupos
  por data de decisão, 121 bairros por grupo, 70 árvores,
  learning rate .04, 7 leaves, depth 4, seed 42.
  Mesmos hiperparâmetros em ambas as configurações.
- Treino supervisionado: **nove decisões mensais de abril a
  dezembro de 2024** (1.089 pares bairro-mês).
  Os alvos de 2024 são visíveis ao fit; nenhum de 2025/26
  entra no fit dos rankers.
- Avaliação retrospectiva **12 meses civis sem sobreposição**
  de 2025 (soma futura 743 CVLIs, reconcilia exatamente
  com fonte); sensibilidade 4 meses de 2026B1 (104 CVLIs).
  A versão inicial de janelas de 30 dias com inícios
  mensais foi REJEITADA antes de fechar relatório,
  pois sobrepunha fevereiro e criava buracos em meses de 31d.
  Teste de regressão garante meses completos, incluindo
  fevereiro e 31 de março.

### Métricas

- NDCG@20% na ordenação por crescimento de CVLI,
  AP da classe incremento >0; quanto maior, melhor.
- Capture@20%: fração de CVLIs REAIS do mês nos 25 bairros
  escolhidos por ranking (121 × 20%, arredondamento para cima).
- False-alert-top: fração dos 25 bairros escolhidos que
  **não** tiveram aumento de contagem. Não mede acerto
  causal, deslocamento do crime ou perdas em policiamento.
- As médias abaixo são médias SIMPLES das métricas de
  cada mês civil; não equivalem a pooling ponderado de
  vítimas ou observações independentes.

## Resultados 2025 — retrospectivo, 12 meses, 743 CVLIs

| Braço | NDCG@20% aumento | AP aumento | Capture@20% volume | Sem aumento dentro dos Top25 |
|---|---:|---:|---:|---:|
| Bairro + regra | 0,153771 | 0,206798 | **0,487658** | 0,830000 |
| GA + regra | 0,171154 | 0,214843 | 0,334801 | 0,803333 |
| Bairro + LambdaRank | 0,395381 | 0,372618 | 0,349246 | 0,623333 |
| GA + LambdaRank | **0,400943** | **0,380595** | 0,344871 | 0,620000 |

**A grande mudança foi o preditor**, não o GA: o LambdaRank
organizou melhor bairros em crescimento, ao custo de identificar
MENOS vítimas futuras totais que o ranking por histórico de
volume. O GA acresceu ao LambdaRank somente NDCG +0,005563
e AP +0,007977 em média. Houve 7/12 meses com NDCG favorável
e 9/12 meses com AP favorável à integração, mas não existe
holdout cego nem replicações independentes suficientes.
Em Capture@20% o GA+LambdaRank ficou **ligeiramente pior**
que o LambdaRank sem GA (-0,004376).
Em cerca de 62% dos bairros selecionados pelo ranker integrado
NÃO ocorreu incremento do volume no mês; inaceitável
rotular essa escolha como previsão operacional pronta.

## Sensibilidade 2026B1 — quatro meses, 104 CVLIs

| Braço | NDCG@20% aumento | AP aumento | Capture@20% volume | Sem aumento Top25 |
|---|---:|---:|---:|---:|
| Bairro + regra | 0,151246 | 0,132987 | **0,493814** | 0,880000 |
| GA + regra | 0,203512 | 0,143244 | 0,479926 | 0,860000 |
| Bairro + LambdaRank | 0,325601 | 0,251149 | 0,377762 | 0,780000 |
| GA + LambdaRank | **0,364946** | **0,264703** | 0,488173 | **0,750000** |

A combinação melhora numericamente frente ao ranker fixo em
NDCG +0,039344 (3/4 meses), AP +0,013554 (2/4 meses)
e Capture@20% +0,110411 (3 vitórias, 1 empate).
**2026B1 já havia sido inspecionado e só tem 104 CVLIs**,
portanto hipótese sensível, não validação generalizável.

## Evolução da geometria observada

Foram avaliados **sete cutoffs quadrimestrais**, de 01/01/2024
a 01/01/2026, com G_t congelada dentro do quadrimestre.
**6/7 propostas passaram no gate histórico do GA**;
em 01/01/2025 o GA NÃO conseguiu ganho líquido e manteve
a geometria anterior. A decisão não consultou desfechos
dos meses posteriores, e não houve qualquer ativação no
ARTERegistry operacional.

## Limites e segurança científica

- A função do GA otimiza **NDCG interno de redistribuição de
  fração de eventos entre regiões**; o LambdaRank é medido
  por crescimento absoluto de contagem nos bairros oficiais.
  São tarefas distintas. O alinhamento dos dois objetivos
  ainda é hipótese, e as duas técnicas podem sobreajustar.
- Apenas nove queries de treino de 2024; amostra limitada.
- Nenhum ajuste de hiperparâmetros foi feito com os resultados
  dos dados externos previamente inspecionados 2025/2026.
  O estudo não pode ser considerado cegamente prospectivo.
- Rank não equivale a chance de CVLI. Nem heating eventual
  garante regime persistente/causal. Sem p-valor, sem
  interpretação de migração de facções ou risco individual.
- A adequação do destino operacional e privacidade exige
  revisão; emitir relatórios OBSERVADOS pode continuar
  independente do ranker experimental.
- Holdout 2027B1 pré-registrado permanece INTACTO,
  indisponível antes de 01/05/2027.

## Reprodutibilidade

- scripts/r61_quatro_bracos_ranking.py — quatro braços;
  transições de G_t trimestrais, LightGBM e alvos externos.
- scripts/r61_resumir.py — comparação de métricas mensais.
- tests/test_r61_quatro_bracos_ranking.py — invariantes
  temporais, calendários e grupos de treino; nenhuma
  variação de dados futuros afeta features pré-cutoff.
- Resultado AGREGADO privado, ignorado pelo Git:
  data/runtime/research/r61_four_arm_lambdarank.json.
- LightGBM 4.6.0 só está instalado na .venv local de pesquisa,
  não é dependência nem endpoint do runtime Flask.
- Próximo produto: observar e mostrar separadamente
  **volume persistente vs incremento/tensão**,
  com origem e data de atualização claras; habilitar
  geometria operacional factual auditada sem promover
  ranker como score 0-100 de risco.

**Sem GitHub connector, push, deploy, MySQL, screenshot,
Telegram, mudanças no registry ou serviço público.**
