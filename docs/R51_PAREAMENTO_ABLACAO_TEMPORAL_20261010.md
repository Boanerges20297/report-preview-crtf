# CRTF — R5.1: pareamento estrito dos nulos e ablação temporal

**10/10/2026 • Estado: EXPLORATÓRIO • Sem promoção de modelo • Sem publicação**

## 1. Hipóteses separadas

**H1 (memória informativa):** observar dois quadrimestres homólogos anuais
anteriores ajuda a prever a criticidade relativa no ano seguinte, além do
nível observado no último ano conhecido.

**H2 (geometria informativa):** a representação ARTE-SA otimizada por
persistência histórica acrescenta antecipação além do histórico direto dos
120 bairros oficiais, e além de controles geográficos espacialmente pareados.

R5.1 testa H1 por ablação e tenta testar H2 sob comparabilidade estrita.
Se controles não passarem critérios de área e suporte, H2 **não pode**
ser respondida pelo teste pareado, independentemente dos resultados
descritivos do ARTE.

## 2. Protocolo executado e barreira contra vazamento

- Coorte R5 congelada: 2022 (847 CVLI candidato sem JSON individual),
  2023 (737), 2024 (834), 2025 (743), 2026B1 (104).
- ARTE-SA35: 5 seeds 7,19,42,73,101, 500 iterações, treinamento 2022–24;
  os centroides não são alterados na avaliação. Controle espacial só usa
  2022–24 e **começa de KMeans independente, jamais do SA**.
- Ajuste do controle: deslocamentos geométricos aceitos pela função de
  proximidade das **distribuições ordenadas** da área municipal e da
  participação total de eventos históricos por território. Sem
  informação anual/trimestral ou resultados 2025/2026 nesse ajuste.
- Limiares fixados antes de examinar elegibilidade nesta rodada:
  L1(área ordenada) <= 0,08 e L1(suporte ordenado) <= 0,16.
  São marginais sem identidade territorial: **não equivalem a
  pareamento por posição, adjacência, nem mesma população**.
- Tentativas por seed: 6 inícios KMeans espaciais independentes,
  24 alterações geométricas propostas em cada início, além do
  candidato de partida: **150 por seed, 750 no total**.
- Exige ao menos 2 controles elegíveis por seed para calcular
  comparação pareada. **Não afrouxar limiares depois do resultado**.
- Malha de comparação: 120 bairros IPLANFOR oficiais, mesma máscara
  espacial e mesma regra P75 dos CVLI diretamente observados no bairro,
  independente de ARTE. Projetar por sobreposição de áreas reais.
- Modelo: logística fixa treinada nas observações 2022/23 para
  condição de 2024; saída sobre 2025 (avaliação já explorada em
  pesquisa anterior); 2026B1 somente sensibilidade.
- **Ablação não trivial:** variante um ano histórico usa somente
  contagem/rank do quadrimestre homólogo anterior; variante dois
  anos usa adicionalmente o anterior ao anterior e variação.
  Remover só o delta preservando os dois anos seria falso teste,
  pois delta = valor atual - valor anterior.

## 3. Auditoria do pareamento geométrico

**Nenhum dos 750 candidatos foi elegível. Pareamento H2 bloqueado.**

| Seed | Melhor L1 área observado | L1 suporte desse candidato |
|---|---:|---:|
| 7 | 0,051671 | 0,163772 |
| 19 | 0,098122 | 0,148056 |
| 42 | 0,056980 | 0,265509 |
| 73 | 0,063608 | 0,169562 |
| 101 | 0,093063 | 0,166253 |

Tabela: melhores pares conforme menor **soma não ponderada de gaps**
encontrados entre os candidatos examinados, não necessariamente mínimo
individual de cada uma das duas distâncias. Limiares: área 0,08,
suporte 0,16. A fronteira de viabilidade não foi demonstrada;
impossibilidade estrutural NÃO pode ser inferida desta busca limitada.

**Sem dados para afirmar que ARTE é melhor ou pior que nulos pareados.**
Resultados anteriores do R5 com 30 KMeans independentes mas NÃO
pareados seguem válidos apenas como diagnóstico exploratório distinto.

## 4. Ablação temporal sobre o mesmo alvo externo

### Ano 2025 — 360 bairro×quadrimestre CORRELACIONADOS

| Métrica | Bairro 1 ano | Bairro 2 anos | ARTE 1 ano | ARTE 2 anos |
|---|---:|---:|---:|---:|
| Brier criticidade (menor melhor) | 0,137583 | **0,127766** | 0,138463 | **0,128112** |
| AUC criticidade | 0,798973 | **0,830334** | 0,795451 | **0,829167** |
| AP heating | 0,283043 | **0,361698** | 0,292326 | **0,352148** |
| AP cooling | 0,658902 | **0,762676** | 0,670894 | **0,772163** |

Ganho temporal de informação descritiva é claro nas métricas do
teste exploratório. **NÃO confundir ganho histórico compartilhado
com ganho da geometria:** com dois anos, o baseline direto ainda
teve Brier e AUC ligeiramente melhores que ARTE.
Heating cresceu no baseline mais do que no ARTE.

### 2026B1 — somente um quadrimestre e 104 CVLI

| Métrica | Bairro 1 ano | Bairro 2 anos | ARTE 1 ano | ARTE 2 anos |
|---|---:|---:|---:|---:|
| Brier | 0,147229 | **0,135686** | 0,147013 | **0,134992** |
| AUC | 0,743789 | **0,795789** | 0,749810 | **0,804211** |
| AP heating | 0,193894 | **0,311693** | 0,253393 | **0,315002** |
| AP cooling | 0,559148 | **0,773818** | 0,614829 | **0,787226** |

2026B1 sugere pequenas diferenças favoráveis ao ARTE em alguns
indicadores. **Não representa holdout cego e não decide a hipótese.**

## 5. Interpretação científica e próximos falseamentos

- H1: informação adicional de dois anos homólogos foi útil em
  retrospectiva; ainda não demonstramos generalização prospectiva.
  O ganho pode representar sazonalidade/persistência nos próprios
  bairros sem valor da malha matemática.
- H2: controles independentes aproximadamente iguais em marginais
  não foram encontrados em 750 propostas. Declarar
  **ABSTENÇÃO METODOLÓGICA** (sem comparação pareada), não vitória.
- R5.2: analisar **suporte comum** do conjunto de geometrias usando
  solver de viabilidade espacial, com seleção somente no treino,
  busca determinística auditada, sem consultar score futuro.
  Separar distribuição de áreas, de eventos e sobreposição espacial.
  Alternativa: desenho em dois estágios comparando malhas
  construídas por objetivos temporais vs geométricos, mantendo
  mesmo protocolo de complexo geométrico e cutoffs, sem exigir
  condicionamento impossível.
- Validar proveniência individual de 2022 e testar janela futura
  ainda não inspecionada. Incluir volume futuro e Capture@20%
  nos bairros, não só transição P75. Geometria pode evoluir por GA
  **entre** cutoffs, mas fica congelada DENTRO de cada previsão,
  registrando crosswalk para evitar falsa migração.

## 6. Artefatos e segurança

- scripts/r51_pareamento_ablacao.py
- scripts/r51_resumir.py
- tests/test_r51_pareamento_ablacao.py
- resultado AGREGADO local ignorado pelo Git:
  data/runtime/research/r51_matched_ablation.json
- Sem alteração de geometria ativa, banco MySQL, publicação,
  Screenshot, Telegram, Git remoto, nem inclusão de eventos
  individuais em commit.
