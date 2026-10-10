# CRTF R6.10 — CVP oficial diário e antecedência de CVLI (14/30/60 dias)

**10/10/2026 | STI01 | Pesquisa exploratória retrospectiva — SEM USO OPERACIONAL.**

**RESULTADO: Não se encontrou um padrão de CVP local/vizinho que
antecipe aumento/ruptura de CVLI com vantagem reproduzível entre
2024 e 2025. Um pequeno ganho de previsão de VOLUME em 2025
para CVP local não se converteu em detecção melhor de aumento.**

## Hipótese específica

Com dados que existiam na data de previsão, quantidades de
CVP (roubos) registradas na AIS do território ou nas AIS
adjacentes, durante os últimos 14/30/60 dias, melhoram a
previsão de contagem futura de CVLI (mortes) para os
próximos 14/30/60 dias, **além** de indicadores históricos
de CVLI e de CVP municipal?

Este piloto não infere que roubo causa morte, que facções
provocaram a associação ou que existe influência direta
entre territórios; apenas mede informação preditiva
incremental. O alvo não é regime verdadeiro, pois não
há rótulo independente do início de regimes reais.

## Nova fonte CVP, sem preenchimento artificial

SSPDS publica XLSX de ocorrências individuais registradas
com campos AIS, Município e Data (mas sem bairros
individualizados ou coordenadas nos campos disponíveis).
Fonte histórica 2009–2025, armazenada previamente em
data/raw/sspds_publicacoes/CVP_2009_a_2025.xlsx.
Extração por XML streaming (stdlib) preserva somente
contagens anônimas **dia × AIS** para 2023–2025.

scripts/sspds/r610_cvp_daily_ais.py processou o XLSX,
produzindo **11.739 combinações dia×AIS com ocorrências**.
Cada combinação mensal foi reconciliada EXATAMENTE
contra todos os pares mês×AIS do R6.9 e totais oficiais:
2023=29.121, 2024=25.085, 2025=19.033 CVPs.
A ausência de AIS em respectivamente 1.218, 1.003 e
943 ocorrências (cerca de 4 a 5%) foi preservada
na auditoria, mas NÃO inventamos sua localização.

CVLI verificado por JSON de proveniência e bairro:
2023=738, 2024=834, 2025=743.
Data e bairro estão disponíveis para o CVLI.
O crosswalk dos 121 bairros IPLANFOR em 10 AIS
permite observar CVLI na mesma escala do CVP.
Vizinhança: **18 pares de AIS compartilhando borda
mínima de 50m**, sem facções. Essas áreas seguem
composição histórica reconciliada pelos PDFs SSPDS
2024/25, não pelo mesmo código numérico AIS entre
edições administrativas. A harmonização retrospectiva
de 2023 ainda precisa de confirmação arquivística
para ser confirmatória. **2026 e 2027 NÃO utilizados.**

## Proteção contra vazamento temporal e definição do experimento

Fonte em dias 2023-01-01 a 2025-12-31, 1.096 dias.
Para cada horizonte H=14,30,60, a sequência de
cutoffs ocorre a cada H dias DENTRO do próprio ano
civil. Cada rótulo é uma contagem de CVLI no
intervalo [cutoff, cutoff+H) e nunca usa esse
intervalo como feature. Treino 2023 vai de
01/07 até o último cutoff cujo período alvo
encerra em 2023. Para 2024, reestimamos com
somente 2023; para 2025, reestimamos com
somente 2023+2024. Crossover do ano excluído.

As quatro famílias, com PoissonRegressor L2 alpha=0,3,
mesmo pré-processamento, mesmo treino/teste e
parâmetros fixos em TODAS as 9 combinações:

- **M0 — CVLI:** 14/30/60 dias de volume local
  anterior, volume municipal CVLI passado, sazonalidade
  e interceptos das 10 AIS, tendência cronológica.
- **M1 — +CVP municipal:** contagens SOMENTE das AIS
  oficialmente localizadas nos últimos L dias e
  aumento contra L dias imediatamente anteriores;
  a categoria AIS desconhecida fica fora para não
  contaminar os braços espaciais.
- **M2 — +CVP local:** volume e aceleração nas
  últimas L e penúltimas L datas na MESMA AIS.
- **M3 — +CVP dos vizinhos reais:** mesmo tipo de
  volume e aceleração CVP, média das áreas que
  compartilham fronteira. Nenhuma área vizinha
  escolhida usando resultados CVLI posteriores.

**Primário fixado antes de executar:** L=30 dias
antes do cutoff e H=30 dias depois. Oito outras
combinações são somente SENSIBILIDADES, não
pescaria de um melhor resultado. AP secundária
usa aumento CVLI definido por limiar HEURÍSTICO
fixo relativo à média CVLI observada nos 60
dias anteriores; não é ruptura confirmada.

## Resultado principal 30 dias anteriores → 30 dias futuros

Desvio médio de Poisson (MENOR é melhor), mesma
janela e 10 grupos em todos os braços.

| Modelo | Dev 2024 | Dev 2025 | AP crescimento 2024 | AP crescimento 2025 |
|---|---:|---:|---:|---:|
| M0 — CVLI | **2,775747** | 2,063945 | **0,619469** | **0,507315** |
| M1 — CVP AIS municipal | 4,279057 | 2,080429 | 0,548332 | 0,454362 |
| M2 — CVP local | 4,334144 | **1,954789** | 0,526295 | 0,439640 |
| M3 — CVP vizinho | 4,292265 | 1,956802 | 0,486839 | 0,398980 |

2024: treino em 60 área-janelas de 30 dias,
teste 120 área-janelas sem sobreposição de
rótulos, **818 CVLIs testados** nos 360 dias
cobertos; os outros dias incompletos do calendário
NÃO entram na métrica. Proxies positivos 15/120.
2025: treino em 180 área-janelas
(2023 desenvolvimento + 2024), teste 120
área-janelas, **736 CVLIs** nos 360 dias
inteiros avaliados, proxies positivos 15/120.
Os totais anuais completos continuam 834 e 743,
não confundir com a subjanela testada.

**Interpretação:** no alvo principal de contagem, M2
CVP local foi discretamente melhor em 2025
(redução de desvio 2,063945 → 1,954789, +0,109156),
mas PIOR em 2024 (2,775747 → 4,334144).
Adicionar vizinhos reais M3 não melhorou sobre
M2 em 2025 (desvio 1,954789 → 1,956802).
AP do aumento de CVLI PIOROU em 2024 e 2025
ao incluir CVP local e vizinho. Logo CVP pode
conter informação de contagem mas NÃO validou
sinal precursor de ruptura.

## Ganho incremental e incerteza — pré-fixado 30/30

Redução de desvio Poisson MÉDIO por área/cutoff
positiva indica melhora. Bootstrap retrospectivo
pareado circular por blocos de 3 cutoffs inteiros
(90 dias), 2.000 repetições sobre perdas obtidas;
as 10 áreas do mesmo cutoff ficam juntas.

| Comparação | 2024, ganho [IC95% descritivo] | 2025, ganho [IC95% descritivo] |
|---|---|---|
| M1 vs M0 CVP municipal | −1,503310 [−2,116619;−0,966762] | −0,016484 [−0,063707;+0,022374] |
| M2 vs M1 CVP local | −0,055086 [−0,129262;+0,015134] | +0,125639 [−0,005002;+0,221623] |
| M3 vs M2 CVP vizinho | +0,041879 [−0,977124;+1,165642] | **−0,002013 [−0,060734;+0,059865]** |
| M3 vs M0 total | −1,516518 [−3,154348;+0,136431] | +0,107142 [−0,031695;+0,239684] |

Todos intervalos do ganho adicional dos VIZINHOS
incluem zero. Os intervalos são meramente
EXPLORATÓRIOS: apenas 12 cutoffs/ano, reamostra
erros já previstos sem refit, e 2024/25 já
haviam sido vistos em outros estudos CRTF.

## Oito sensibilidades de janela

Ganho em desvio de M3 (com CVP vizinho)
sobre M0 (somente CVLI); POSITIVO=melhora.

| CVP passado → CVLI futuro | 2024 | 2025 |
|---|---:|---:|
| 14d → 14d | −0,106474 | +0,029441 |
| 30d → 14d | −0,781657 | +0,037683 |
| 60d → 14d | −0,114724 | +0,019098 |
| 14d → 30d | −1,560848 | +0,087440 |
| **30d → 30d (primário)** | **−1,516518** | **+0,107142** |
| 60d → 30d | +0,685552 | +0,005001 |
| 14d → 60d | −0,686905 | −0,085062 |
| 30d → 60d | −2,252687 | −0,128811 |
| 60d → 60d | −4,975203 | −0,019875 |

Não houve um par de janelas claramente positivo
nos DOIS anos. Escolher L60→H30 pelo ganho
em 2024 seria cherry-picking, pois só
+0,005 em 2025. Horizons 60d possuem apenas
três cutoffs treino 2023 (~30 observações
área×intervalo): alta incerteza, não generalizar.

## Controles negativos: data e vizinhança

**Controle temporal:** todas features CVP
deslocadas 60 dias PARA O PASSADO;
a previsão permanece para o MESMO cutoff,
M0 CVLI permanece idêntico e nunca usa
CVP posterior. No 30/30:

- 2024: CVP recente M3 desvio **4,292265**;
  CVP 60 dias mais antigo M3 **2,726471**;
  CVLI apenas **2,775747**. É o passado
  mais distante que ficou melhor neste ano,
  contradizendo antecipação exclusivamente
  próxima ao evento.
- 2025: recente M3 **1,956802**, CVP
  60 dias mais antigo **2,242066**, M0
  **2,063945**. Sinal de temporalidade
  depende do ano. Diferença recente-vs-antigo
  em desvio +0,285263; intervalo bootstrap
  descritivo [+0,045880;+0,524101] neste
  ano, SEM validação em 2024.

**Controle espacial:** 48 permutações dos rótulos
do grafo real de AIS mantendo o mesmo
CVLI/CVP e split temporal:
- 2024: grafo verdadeiro M3 desvio 4,292265,
  mediana falso grafo 4,532335;
  **20/48 falsos melhor**.
- 2025: grafo verdadeiro 1,956802,
  mediana falso grafo 1,981029;
  **12/48 falsos melhor**.

Há algum conteúdo geográfico comparativo
em 2025 frente a muitos grafos falsos, MAS
a adjacência real NÃO traz ganho incremental
sobre M2 local. A permutação troca graus e
características de áreas e NÃO é teste
confirmatório de significância espacial.
Também contrasta com R6.9 mensal, no qual
28/48 grafos falsos venceram o verdadeiro
em 2025. A conclusão varia com cortes
temporais: ainda não é robusta.

## Por que R6.9 e R6.10 diferem em 2024?

R6.9 previa o mês CALENDÁRIO usando agregados
mensais e lags de 1/3/6 meses, Poisson
alpha=0,1. Em 2024 M3 aparentemente melhorou
muito, enquanto no novo R6.10 com datas diárias,
targets NÃO SOBREPOSTOS de 30d, histórico
CVLI 14/30/60d e alpha=0,3 piorou.
Mudança da definição de janela, conjunto
de features e grau de regularização juntos
impede atribuir uma causa específica da
diferença. Serve como prova de sensibilidade
metodológica, não como escolha do resultado
mais favorável.

## Limites e próximo R6.11

O estudo é quantitativo e reproduzível,
mas responde SOMENTE previsão retrospectiva
de VOLUME de CVLI e um proxy de crescimento.
Não testa mudança de regime verdadeira
sem labels independentes de onset/duração.
Não se pode concluir que roubos causam
CVLIs futuros, nem que CVP na vizinhança
é informação operacional confiável.

Próximo plano: **congelar a avaliação da família
CVP→CVLI** por agora. Conciliar o histórico de
composição geográfica AIS 2023 e as versões
AIS 2026, obter eventos de regime com definição
independente e escrever protocolo prospectivo
que não reutilize 2024/2025 como holdout.
O holdout 2027 permanece lacrado.

Pode-se fazer auditoria de qualidade e catalogar
as datas oficiais sem tocar em outras áreas
criminais ou produtos, mas não testar mais
arquiteturas até haver novos rótulos/dados
temporalmente independentes.

## Artefatos locais

- scripts/sspds/r610_cvp_daily_ais.py
- scripts/r610_cvp_lagged_future_cvli.py
- scripts/r610_primary_uncertainty_placebo.py
- tests/test_r610_cvp_daily_lags.py
- data/runtime/research/r610_official_cvp_day_ais.json
- data/runtime/research/r610_cvp_day_lagged_cvli_audit.json
- data/runtime/research/r610_primary_uncertainty_placebos.json
- Fonte original do CVP/CVLI não foi modificada;
  saídas são locais e ignoradas pelo Git.

**Sem Github conector, push, deploy, BD, integração
no Screenshot, alerta/ranking territorial,
publicação de coordenadas, perfis individuais,
ou abertura do holdout cego 2027.**
