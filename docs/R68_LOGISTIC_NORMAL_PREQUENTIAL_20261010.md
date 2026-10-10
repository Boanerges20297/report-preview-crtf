# CRTF R6.8 — Modelagem dinâmica da composição territorial

**10/10/2026 — STI01 — Experimentos locais e retrospectivos.**

**DECISÃO:** implementou-se um modelo temporal probabilístico
verdadeiro, com filtragem sequencial, mas o ganho sobre uma média
adaptativa simples NÃO ficou demonstrado. O filtro NÃO identificou
os episódios sintéticos de ruptura com o limite de alarmes conservador.
Não utilizar como previsão operacional, risco territorial ou
inferência de causalidade criminal.

## Referências verificadas

- Saxena, Chen & Silverman (AISTATS 2025): Scalable Inference for
  Bayesian Multinomial Logistic-Normal Dynamic Linear Models,
  PMLR 258:442–450.
  https://proceedings.mlr.press/v258/saxena25a.html
- Silverman et al. (JMLR 2022): Bayesian Multinomial Logistic
  Normal Models through Marginally Latent Matrix-T Processes.
  https://www.jmlr.org/papers/v23/19-882.html
- Katz, Brusch & Weiss (2024): A Bayesian Dirichlet
  auto-regressive moving average model for forecasting lead times.
  https://www.sciencedirect.com/science/article/pii/S0169207024000049

**Nota fundamental:** o modelo implementado aqui NÃO é Fenrir
(Saxena et al.), B-DARMA ou MLN-DLM integral de Stan. É um
**filtro bootstrap de partículas logistic-normal AR1** com
emissão **Dirichlet-multinomial** de concentração fixa. Fenrir
usa outra estratégia inferencial e o MLN-DLM do artigo tem
emissão multinomial; o nosso acrescenta dispersão condicional.
Não atribuir a esses autores desempenhos do CRTF.

## Pergunta específica do experimento

É possível prever, uma quinzena antes, a composição
proporcional dos CVLIs de Fortaleza melhor que uma regra
simples? Isso NÃO é previsão do volume municipal N_t:
comparamos p(y_t | N_t, história até t−1), usando o
total municipal REALIZADO na quinzena t apenas como
condicionante comum dos três modelos. Nenhum algoritmo
prevê nesta etapa o total de CVLIs futuros.

## Fontes e geografia

CVLI individual SSPDS oficial verificado:
2023=737, 2024=834, 2025=743, 2026=168.
2022 candidato rejeitado, 2027B1 holdout não consultado,
facções e geometria GA dinâmica não incluídas.

KMeans35 treinado SOMENTE 2023; K10 é agrupamento
aninhado já desenvolvido e visto no R6.6.
Usar K10 aqui é uma DECISÃO EXPLORATÓRIA a partir de
pesquisa anterior, NÃO seleção prospectiva cega.
Cada quinzena completa de 14 dias agrega ocorrências
com conservação de totais antes de normalizar.

Proporções iniciais das 10 macrorregiões vêm apenas
das 737 ocorrências de 2023, com 0,5 pseudo-evento.
A concentração Dirichlet φ75 veio de grade no R6.5
com 2023H2; não é parâmetro comprovadamente estacionário.

## Os três modelos comparados — sem treino em 2025/26

1. **Estático:** Dirichlet-multinomial condicional N_t,
   médias sempre iguais às proporções territoriais 2023,
   concentração φ75.
2. **Adaptativo simples:** média de proporções obtida
   de contagens históricas com decaimento 0,80 por
   quinzena e 35 pseudo-eventos de ancoragem 2023;
   previsão DM φ75.
3. **Dinâmico logistic-normal:** estado latente K10 com
   logits z_t=.90 z_(t−1)+ε_t (desvio estacionário
   0,50), transformado em softmax do log das proporções
   2023 mais z_t; emissão condicional DM φ75.
   Filtro bootstrap com 256 partículas, ESS limiar 50%,
   reamostragem sistemática e semente fixa para
   reprodução. São parâmetros fixados para o piloto,
   NÃO estimativas estatísticas obtidas em 2025/26.

Para cada quinzena a predição é calculada ANTES de
incorporar os eventos daquela própria quinzena.
Os erros de previsão foram acumulados de modo
prequential (teste sequencial online retrospectivo).
Primeiras 12 quinzenas só aquecem o filtro; 48
quinzenas posteriores são pontuadas.

**Score comparado:** média do log da massa de probabilidade
do vetor de contagens quinzenal, dividida pela soma de
CVLIs nas mesmas quinzenas. Quanto maior (menos negativo),
melhor. Como o mesmo N_t é condicionado em todos os
modelos, as diferenças são pares comparáveis, MAS
não são probabilidade de CVLI individual nem AUC/recall.

## Resultado real 2024–2026B1

60 quinzenas completas de 01/01/2024 até
20/04/2026 exclusivo = 1.675 CVLI. Após excluir
as 12 quinzenas iniciais, restam **48 quinzenas**
e **1.266 CVLIs** efetivamente avaliados.

| Método | Log-score médio por CVLI |
|---|---:|
| Estático DM | -0,6016677 |
| Média temporal DM | **-0,5848525** |
| Filtro dinâmico logistic-normal DM | -0,5849337 |

Dinâmico menos estático: **+0,016734** por CVLI.
Dinâmico menos adaptativo: **−0,00008117** por CVLI.

Estratificação RETROSPECTIVA por ano:
- 2024: 15 quinzenas avaliadas, 447 CVLI;
  ganho dinâmico sobre estático +0,000708,
  versus adaptativo **−0,009639**.
- 2025: 26 quinzenas avaliadas, 738 CVLI;
  ganho sobre estático +0,009769,
  versus adaptativo +0,002736.
- 2026B1: apenas 7 quinzenas avaliadas,
  81 CVLI; ganho sobre estático +0,16863,
  versus adaptativo +0,026999. É um subconjunto
  curto e previamente examinado: não usar para
  escolher modelo ou afirmar generalização.

**Intervalos exploratórios de incerteza:** reamostragem
pareada circular por blocos de 4 quinzenas, 2.000
repetições, aplicada às séries de log-score já
observadas (não re-treina nem reordena o filtro).
- Dinâmico − estático: +0,016734;
  intervalo 95% [−0,002632, +0,043039].
- Dinâmico − adaptativo: −0,000081;
  intervalo 95% [−0,006447, +0,007582].
- Adaptativo − estático: +0,016815;
  intervalo 95% [+0,000351, +0,036940].

São intervalos DESCRITIVOS: bootstrap circular
supõe dependência local aproximadamente estável e
não protege contra mudança estrutural, reuso de
2025/26 nem seleção prévia da malha K10.

## Ensaio sintético de ruptura versus persistência

Mesma metodologia de geração de cenários R6.7,
64 quinzenas, ruptura abrupta injetada no bin 32.
Três NULOS independentes de calibração:
- participação estacionária Dirichlet φ75;
- surto no volume TOTAL da cidade de 1,8× sem
  alteração composicional verdadeira;
- participação de macroárea variando persistentemente,
  AR1 forte rho=.90, sd latente=.85 + phi75.

Calibração: 40 trajetórias nulas por tipo.
Estatística de detecção = soma POSITIVA da diferença
logscore PF - estático nas últimas 4 quinzenas,
com máximo sobre os 64 olhares; limiar final é
maior dos percentis 95 dos três tipos: **43,444985**.
Essa calibração é sintética, finita e conservadora;
NÃO fornece p anytime-valid nem limite universal
de falsos alarmes reais.

36 simulações independentes para cada cenário:
- Nulos estacionário, surto municipal e AR1 forte:
  nenhum ultrapassou o limiar na avaliação.
- Mudança abrupta macro para cima, independente:
  **0/36** detectadas.
- Mudança abrupta macro para cima sob AR1 moderado:
  **0/36**.
- Mudança abrupta macro para baixo sob AR1 moderado:
  **0/36**.
- Deriva gradual e artefato de geocodificação:
  nenhum alarme, mas isso NÃO prova imunidade
  a erro de registro nem capacidade de reconhecer
  mudanças lentas.

Mesmo nos cenários abruptos, o ganho mediano de
logscore dinâmico versus estático pode ser positivo
enquanto o teste de ALARME não aciona: boas
predições relativas ≠ detecção de regime.

No histórico real, máximo da estatística = **10,743954**,
muito abaixo do limiar conservador de **43,444985**:
**zero alarmes**. Isso não prova ausência de
alterações territoriais.

## Auditoria numérica do filtro

Repetidos cinco seeds para cada 256 e 1.024
partículas, SEM escolher seed por score em 2025:
- 256 partículas: ganho dinâmico − adaptativo
  entre **−0,0043819 e −0,0000812**;
  média −0,0024724.
- 1.024 partículas: entre **−0,0021014
  e +0,0003197**; média **−0,0009309**.
- Filtro reamostrou ~52–56 vezes em 60 quinzenas,
  sugerindo peso observacional forte e exigindo
  monitorar ESS/depleção das partículas.

Mais partículas reduziram a variação por semente,
mas NÃO revelaram vantagem consistente sobre
o baseline adaptativo. Não devemos procurar o seed
que maximize o score já observado.

## Próximo checkpoint — R6.9

**Mudar de meta antes de acumular outros filtros.**
Delimitar o que seria evento REAL independente de
mudança de regime, como auditar registros de alterações
de composição sem confundir causalidade, e definir
um protocolo temporal futuro que permita inferir
precisão, atraso e falsos alarmes. Medir o baseline
adaptativo como controle obrigatório de novos modelos.
A exploração técnica em 2025/26 já não é evidência
confirmatória, independentemente do número de
modelos e simulações executados.

Não ativar alerta no Screenshot, nem mapa de risco,
módulo operacional, publicação de coordenadas
ou integração de API.

## Artefatos

- src/crtf/logistic_normal_filter.py
- scripts/r68_dynamic_composition_benchmark.py
- scripts/r68_score_uncertainty.py
- scripts/r68_particle_stability.py
- tests/test_r68_logistic_normal_filter.py
- Agregados locais ignorados em data/runtime/research/r68_*.json

Somente Remote Desktop Commander STI01, **sem GitHub
conector, push, deploy, banco MySQL, app, observatório
ou qualquer acesso ao holdout 2027B1**.
