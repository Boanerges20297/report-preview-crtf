# R6.20 — Estabilidade e calibração do modelo base (CVLI 2025 → 2026)

**10/10/2026 | STI01 | Diagnóstico, SEM nova busca de arquitetura ou tunagem.**

## Pergunta e procedimento

Dado o R6.19, o RF com somente CVLI histórico **B0**
teve PR-AUC 0,345747 e Brier 0,118318 em 2026,
superando o desafiador com CVP observado B1.
É, entretanto, legítimo interpretar sua saída como
probabilidade de ocorrência por bairro?

R6.20 executa novamente apenas os modelos FIXADOS de R6.19:
B0 = 8 covariáveis CVLI/calendário e B1 = o mesmo
modelo com 4 covariáveis adicionais de CVP observado.
RandomForestClassifier, 250 árvores, max_depth=6,
min_samples_leaf=30, max_features=.75, seed=616.
Nenhum hiperparâmetro foi escolhido pela avaliação,
e nenhuma função de calibração foi treinada com 2026.

**Treino = 1.089 observações bairro×mês com alvo
de abril a dezembro de 2025 (somente 2025).**
Avaliação cronológica = 1.089 observações bairro×mês
em janeiro–setembro de 2026, já inspecionado anteriormente,
logo RETROSPECTIVO EXPLORATÓRIO, sem validação cega.
Todos os 121 bairros fixos. Origem somente Status
API sourcesId=202 CVLI e 204 CVP; sem MySQL,
planilhas SSPDS ou redistribuição espacial.
Zeros CVP representam zero *observado no Status*,
não zero real de roubos.

## Achado central: SHIFT DE PREVALÊNCIA e superestimação

| Variável | Valor |
|---|---:|
| Taxa de bairros-meses positivos no TREINO (2025) | **29,6602%** (323/1089) |
| Taxa de bairros-meses positivos na AVALIAÇÃO (2026) | **14,3251%** (156/1089) |
| B0 previsão média durante 2026 | **23,1805%** |
| B1 previsão média durante 2026 | **23,3727%** |
| B0 número ESPERADO de bairros-meses positivos (soma das probabilidades) | **252,44** |
| B1 número ESPERADO de bairros-meses positivos | **254,53** |
| Bairros-meses positivos OBSERVADOS no Status | **156** |
| B0 observado/esperado (O/E) | **0,6180** |

**O erro é de CALIBRAÇÃO:** o B0 superestima
o risco absoluto em 8,86 pontos percentuais,
na média dos 1.089 bairros-meses. A soma das
probabilidades NÃO é total de vítimas nem
número de crimes, e sim contagem esperada de
UNIDADES TERRITORIAIS × MÊS positivas.
Um bairro com duas vítimas conta como uma
única etiqueta positiva.

A mudança abrupta entre anos é plausível
porque o CVLI efetivamente caiu em Fortaleza;
não há base para atribuir toda a diferença a
falha da API. Cálculo do próprio Status CVLI
em 2026Q1: jan42 + fev18 + mar27 = **87**,
igual aos **87 CVLIs Fortaleza no 1º trimestre
de 2026** citados oficialmente pela SSPDS.
Em julho houve 53 CVLI Status em 2025 e
20 em 2026, queda de 62,3%, também divulgada
pela SSPDS. Estes são controles NUMÉRICOS
externos de integridade, e NÃO foram usados
para treinar ou preencher linhas do modelo.

Fontes oficiais de controle:
- https://www.ce.gov.br/sspds/2026/04/07/ceara-encerra-marco-com-reducao-de-449-no-indice-de-mortes-violentas-roubos-tambem-cairam-462/
- https://www.ce.gov.br/sspds/2026/10/05/ceara-apresenta-reducao-de-519-nos-crimes-contra-a-vida-em-julho-de-2026/

**ATENÇÃO:** a igualdade 2026 Q1/julho NÃO
certifica individualmente todos os demais meses
de 2026. A fonte CVP ainda é incompleta.

## Controle ingênuo REAL (sem usar a taxa de 2026)

A probabilidade constante naive foi fixada
antes da avaliação no valor observado no
treino de 2025: 323/1.089 = **29,6602%**.
Usar 14,3% de 2026 como naive seria VAZAMENTO,
pois exige conhecer previamente os resultados.

| Métrica (↓ menor melhor) | Constante 2025 | B0 CVLI | B1 + CVP observado |
|---|---:|---:|---:|
| Brier | 0,146247 | **0,118318** | 0,121802 |
| Logloss | 0,475534 | **0,399270** | 0,410046 |
| PR-AUC (↑) | 0,143251 | **0,345747** | 0,310369 |

**Brier Skill B0 = 1 − (Brier B0 / Brier naive)
= +19,10%.**
**Brier Skill B1 = +16,71%.**
Assim, o B0 é superior a uma previsão
simplória oriunda do histórico fechado,
mas AINDA não produz probabilidades calibradas.

Bootstrap DESCRITIVO por 2.000 reamostragens
de blocos contíguos de três meses (dos nove
meses de 2026), mantendo as 121 áreas juntas:
- Skill B0 vs constante treino, IC95%
  descritivo **+16,63% a +21,38%**.
- Ganho no Brier B1−B0 (menor melhor):
  **+0,000879 a +0,006858**; B1 pior.
- PR-AUC B1−B0, intervalo descritivo
  **−0,056364 a −0,000941**; B1 pior.

**Não interpretar esses intervalos como prova
de generalização em 2027**, pois só existem
nove blocos mensais, há dependência espacial,
e 2026 já foi analisado anteriormente.

## Estabilidade trimestral / drift

| Trimestre 2026 | B0 previsão média | Positivos observados | B0 Brier | B0 PR-AUC |
|---|---:|---:|---:|---:|
| Q1 Jan-Mar | 24,2531% | 15,1515% | 0,125393 | 0,346866 |
| Q2 Abr-Jun | 21,4483% | 14,6006% | 0,119492 | 0,316498 |
| Q3 Jul-Set | 23,8400% | 13,2231% | 0,110068 | 0,413733 |

Há sobre-estimação nos três trimestres.
Notar que PR-AUC e Brier podem melhorar
enquanto o nível de probabilidade segue
descalibrado: ranking e calibração são
competências diferentes.

O B0 mostrou Brier Skill POSITIVO em
todos os 9 meses de 2026 quando comparado
à constante pré-2026. O modelo com CVP
teve pequenas vitórias de Brier em Q3,
mas sem melhorar a discriminação geral,
logo não selecionar Q3 como evidência
de vitória após observar o teste.

## Diagrama de confiabilidade descritivo do B0

BINS DE PROBABILIDADE FIXADOS antes da
contagem: [0,.1), [.1,.2), [.2,.3),
[.3,.4), [.4,.6), [.6,1].

| Intervalo da previsão | Bairro×mês | Risco médio prometido | Frequência observada |
|---|---:|---:|---:|
| 0%–10% | 0 | N/A | N/A |
| 10%–20% | 618 | **16,24%** | **7,77%** |
| 20%–30% | 295 | **23,30%** | **16,95%** |
| 30%–40% | 57 | **34,89%** | **15,79%** |
| 40%–60% | 89 | **46,00%** | **32,58%** |
| 60%–100% | 30 | **74,91%** | **66,67%** |

ECE por bins fixos = **0,088554** (≈8,86 pp),
diagnóstico somente, dependente da escolha
dos intervalos. Algumas faixas têm amostra
pequena; não usar barras como calibração
estatística comprovada.

## Travas científicas para o próximo passo

1. Não dizer "30% de risco" operacionalmente
   como se a probabilidade fosse calibrada.
   Não emitir rankings, lista de bairros,
   mapa de patrulhamento ou alertas reais.
2. Qualquer correção de CALIBRAÇÃO deve
   aprender parâmetros SOMENTE de períodos
   anteriores ao mês previsto (pré-2026 para
   primeiro passo; depois esquema temporal
   previamente especificado), e ser
   testada em meses FUTUROS, jamais
   ajustar e pontuar os mesmos meses de 2026.
3. Se planejar atualização online com rótulos
   tardios, declarar atraso mínimo de publicação
   da SSPDS; revisões retrospectivas podem
   introduzir "informação do futuro".
4. Não resolver descalibração trocando
   hexágonos, K, GA ou Random Forest;
   primeiro modelar a mudança real do
   nível agregado de CVLI e testar em
   um cenário cronologicamente íntegro.
5. **Não usar dados CVP parcialmente cobertos**
   como "ausência de roubo" e não declarar
   ausência de utilidade do CVP completo.
6. 2027B1 continua intocado.
   2026 não é confirmação cega.

## Código, testes e reprodutibilidade

- scripts/r620_calibration_stability.py
- tests/test_r620_calibration_stability.py
- Doc R6.19 antecedente:
  docs/R619_BELEM_STATUS_2025_2026_TESTE_REAL_20261010.md
- JSON agregado ignorado pelo Git:
  data/runtime/research/r620_calibration_stability_2025_2026.json

O script reexecuta os mesmos dois Random Forest
com corte 2025 e avalia 2026, adicionando
somente cálculos de calibração, prevalência,
benchmark naive de treino e incerteza
por meses. Não grava previsões por bairro,
não acessa MySQL, fontes individuais SSPDS,
conector GitHub ou 2027. Nenhum push, deploy,
CI ou alteração do Screenshot.
