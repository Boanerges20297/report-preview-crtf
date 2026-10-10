# CRTF R6.14 — GAP histórico do GA e a colmeia hexagonal original

10/10/2026 | STI01 | Pesquisa exploratória real, sem ativação operacional

## A descoberta: são duas geometrias diferentes

A colmeia ORIGINAL proposta pelo usuário não é Voronoi:
ela usa HEXÁGONOS REGULARES e cromossomo g=(dx,dy,theta,R).
O mecanismo original está no projeto local crime-predict_mosaico,
arquivos src/grid_generator.py e src/genetic_algorithm.py.
Controla deslocamentos, ângulo de rotação e raio dos hexágonos.
O CRTF posterior src/crtf/arte/geometry.py forma polígonos
VORONOI IRREGULARES e src/crtf/arte/adaptive_ga.py modifica
centroides. Não podem ser confundidos sob o nome GA35.

No projeto original, best_hex_grid.json do ensaio existente
possui 181 células, 173 ativas, meta 180 — NÃO uma colmeia
K35. O R6.14 criou uma NOVA versão de pesquisa visando
35±5 hexágonos recortados, para compatibilidade com a
escala explorada no CRTF.

## Bug legado identificado e evitado

No crime-predict_mosaico/src/predictor.py, evaluate_model
usa valor padrão train_split_date=2025-12-31.
O GA histórico chama evaluate_model sem fornecer outro
cutoff. Portanto, tentar usar somente períodos
pré-2025 para avaliar novas janelas históricas gera
treino SEM validação, MSE NaN e fitness artificialmente
mínimo. Preservamos a função de geração de hexágonos
do projeto original mas refizemos o fitness e os
operadores de GA em script de pesquisa, com divisão
temporal explícita e invariantes contra vazamento.

## Primeiro ensaio: quantos dados existem em cada GAP?

CVLI SSPDS verificado em Fortaleza, fonte local
data/raw/sspds_cvli_cvp_verificados.csv.
Fim histórico exclusivo 2025-01-01.

| GAP | CVLIs verificados | Semanas |
|---|---:|---:|
| 90 dias | 198 | 14 |
| 180 dias | 386 | 27 |
| 365 dias | 831 | 53 |
| 730 dias | 1.567 | 105 |

Aplicando R da área da cidade dividido pela área
teórica do hexágono, a colmeia de alvo 35 resultou
em **52–54 hexágonos recortados**, apesar do alvo
de 35. As bordas importam: alvo K não é K real.

## Segundo ensaio: GA real em diferentes históricos

Quatro GAPs históricos fixados: **90, 180, 365, 540 dias**.
Cada histórico termina em 01/12/2024, exclusivamente.
Os últimos 28 dias de cada janela são reservados
para fitness genético interno, iguais para os
quatro braços; todos os FITs terminam em 03/11/2024.
O teste externo comum é dezembro de 2024,
**78 CVLIs**, não vistos pelo GA na seleção.
Usou apenas eventos filtrados ANTES de 2025.
O CSV staging contém datas 2025/26, mas estas
não participam de treino ou score.
**Holdout 2027B1 não foi lido.**

O mesmo polígono IBGE de Fortaleza e o mesmo
gerador hexagonal regular original foram usados
para todas as janelas. Parâmetros GA: dx/dy
de 0–1, theta 0–pi/3, raio R entre 0,019 e
0,030 graus; 35±5 hexágonos reais;
6 indivíduos, 5 gerações e sementes 7, 19.
Controle fixo: dx=0,dy=0,theta=0,R=0,023,
32 hexágonos, dentro da tolerância.
Geometrias que não cobrem pelo menos 99,5%
da área municipal são recusadas.

O fitness genético busca a MELHOR DENSIDADE
ESPACIAL PREVISIVA nos 28 dias internos,
comparada a uma distribuição uniforme,
com suavização de 35 pseudo-eventos
proporcional à área geométrica. A
densidade é normalizada pela ÁREA do
hexágono recortado em km², EPSG:31984.
Essa é uma métrica espacial de PONTOS,
não predição probabilística do número
de homicídios nem AUC.
Permite comparação entre células recortadas,
sem confundir simplesmente número de células
com probabilidade total de crime.

## Resultados, avaliação espacial comum em dezembro/2024

Maior log-densidade média versus uniforme = melhor.
Não representa 80% de acurácia ou probabilidade
operacional. Um único mês já explorado, portanto
não é avaliação cega.

| Histórico | CVLI FIT* | Hex fixo | GA seed7 | GA seed19 |
|---|---:|---:|---:|---:|
| 90d | 134 | 0,168837 | 0,181304 | 0,168824 |
| 180d | 321 | 0,187792 | 0,189198 | 0,225220 |
| 365d | 766 | **0,233555** | 0,213814 | **0,266732** |
| 540d | 1.143 | 0,199673 | 0,188795 | 0,263856 |

*CVLI FIT exclui os 28 dias de validação
interna (52 eventos), e o mês de avaliação
de dezembro (78 eventos). Daí as contagens
serem menores que na tabela do preflight.

Os candidatos GA tiveram **34 a 36 células**
e cobertura de 100% da área IBGE examinada.
90 dias dão somente 134 ocorrências para
aproximadamente 35 hexágonos, um suporte
bastante esparso.
365 dias foram melhores numa semente,
mas PIORARAM versus hexágonos fixos na outra.
540 dias também divergiu muito por semente.
**Não existe GAP vencedor defendável com
apenas duas sementes e um mês de avaliação.**

O teste automatizado substituiu as coordenadas
dos CVLIs de dezembro/2024 ANTES de uma segunda
execução e confirmou que a colmeia selecionada
pelo GA ficou IDÊNTICA. Mudou somente o score
de dezembro. Isso demonstra que dados externos
ao corte não selecionaram genes neste ensaio.

## Decisão metodológica

- Manter linha de HEXÁGONOS regulares distinta
  da linha VORONOI/ARTE, sem substituir uma
  pela outra em produção.
- Historico GAP L e prazo embargo/purga
  entre treino e teste são parâmetros
  diferentes; não os misturar.
- Não decidir 365d usando dezembro 2024:
  o histórico já foi explorado, e o
  próprio efeito de seed não é estável.
- GA deve propor desenho geométrico usando
  somente histórico disponível, com número
  de células e área coberta auditados.
- Usar a mesma geometria de referência e os
  mesmos cutoffs ao avaliar CVLI futuro
  no experimento central R6.13, sem
  redefinir o alvo quando a colmeia muda.
- Evitar outra rodada infinita de modelos.
  Depois de congelar a geometria candidata,
  apenas o challenger já autorizado
  (Hawkes/ETAS regularizado) versus
  CVLI-only na coorte nova prevista.

Não há aqui evidência de superioridade
estatística de HEX sobre Voronoi, nem
CVP local/vizinho, nem validação 2027.
Isto é teste de sensibilidade geométrica,
e não o resultado final da dissertação.

## Artefatos STI01

- scripts/r614_hex_historical_gap_preflight.py
- scripts/r614_regular_hex_ga_gap_experiment.py
- tests/test_r614_honeycomb_history_gap.py
- data/runtime/research/r614_hex_colmeia_gap_preflight.json
- data/runtime/research/r614_hex_colmeia_gap_ga_comparison.json
  (arquivos JSON locais e ignorados)

Nada alterado em crime-predict_mosaico,
sem conector GitHub, push, deploy, banco,
AIS, Screenshot ou holdout 2027B1.
