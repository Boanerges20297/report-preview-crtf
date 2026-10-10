# R6.4 — BOCPD de contagens e avaliação de início/atraso de ruptura

**10/10/2026 — STI01, pesquisa isolada, retrospectiva.**
**Decisão: ABSTENÇÃO CIENTÍFICA. Não existe detector de mudança
de regime validado para uso policial a partir destes resultados.**

## Problema e teoria consultada

R6.1 e R6.3 otimizaram RANKING de incrementos/proxy de crescimento,
NÃO o início de episódios de regime. R6.2 identificou nove flags
retrospectivos, equivalentes a sete episódios históricos, sem ground
truth independente e sem atraso mensurado.

Para medir início e falso alarme independentemente, implementamos
Bayesian Online Change Point Detection (Adams & MacKay, 2007):
- https://arxiv.org/abs/0710.3742
- https://lips.cs.princeton.edu/bibliography/adams2007changepoint/
- Poisson conjugada a Gamma: teoria da preditiva Negativa Binomial.
  https://estcarisimo.github.io/bayesian_changepoint_detection/api/online_likelihoods/
- Em testes SEQUENCIAIS, taxa de falso alarme e atraso precisam ser
  analisados conjuntamente; o p de um corte fixo não garante controle
  de alarmes ao olhar repetidamente.
  https://www.tandfonline.com/doi/full/10.1080/07474946.2023.2276170

## Dois modelos BOCPD realmente implementados

1. **BOCPD Gamma–Poisson com exposição municipal:** em janelas
   históricas completas de 14 dias, contagem local y_t é modelada
   por Poisson(lambda_segmento × CVLI_cidade_t), lambda ~ Gamma
   (shape=0,5, rate=17,5). Predição é Negativa Binomial. Modelo
   é aproximação, porque o total da cidade CONTÉM y_t.
2. **BOCPD Beta–Binomial condicional:** y_t | n_cidade ~ Binomial
   (n_cidade,p_segmento), p~Beta(0,5,17,5), preditiva Beta–Binomial.
   Esta modelagem respeita a amostragem proporcional; evita
   inconsistência do offset Poisson, mas não resolve, por si só,
   a escassez e autocorrelação dos CVLIs.

Ambos usam hazard constante 1/26 por quinzena (prior de duração,
NÃO duração congelada da geometria), posterior de run length,
atualização estritamente ONLINE ao receber cada quinzena.
Probabilidade posterior de ruptura recente nas últimas 0–2 janelas
é um indicador estatístico, NÃO probabilidade calibrada de CVLI.

Filtro de alarmes adicional antes de contar episódio:
- 8 quinzenas iniciais para histórico;
- suporte ≥4 CVLIs prévios, ≥3 recentes;
- participação territorial recente (últimos 28d) maior que 1,5×
  ou menor que 1/1,5 da participação das seis quinzenas
  anteriores;
- cooldown 3 quinzenas para não contar repetidos por território
  e direção como episódios independentes;
- cada família recebeu threshold PRÓPRIO da simulação
  estacionária baseada SOMENTE nas taxas territoriais 2023.

O limite de 104 run lengths não foi alcançado nas 60 quinzenas
reais; truncamento e impacto de hazard requerem sensibilidade
em experimentos futuros.

## Geografia, fonte e construção

Geografia KMeans35 FIXA, treinada exclusivamente em 737 eventos
CVLI individuais verificados SSPDS de 2023. Dados de 2024/25/26
não entram no ajuste nem na calibração dos thresholds. Não
usamos facções, AIS históricas, data de 2027 nem GA adaptativo.

Simulação sintética se baseia nas participações 2023,
com totais municipais Poisson de média 28 CVLIs a cada 14d.
Contagens por região geradas por multinomial condicionada à
soma municipal (é deliberadamente independente do modelo
Gamma-Poisson para testar especificação). No bin 24 de 48
quinzenas, injetamos:
- NULO: nenhuma alteração;
- aumento de 3× na participação não normalizada de região
  definida ANTES pelo terceiro maior CVLI de 2023;
- queda para 30% daquela participação;
- SURTO MUNICIPAL de 1,8× sem mudança de composição
  entre regiões.

Lembrar que após renormalização da composição a participação
efetiva cresce por fator ligeiramente MENOR que 3×.
Estes são DADOS ARTIFICIAIS, apenas para validar mecanismos
e falsos alarmes; nunca alegar modelo de movimento real de
facções ou conteúdo operacional.

Threshold de alarmes por família calibrado pela quantil
superior de máxima probabilidade candidata entre 35 regiões
e 48 quinzenas, **64 trajetórias nulas independentes**,
meta nominal FWER simulada 5%. Isso NÃO assegura 5%
de falso alarme em dados reais com sobredispersão e
mudanças na qualidade do registro.

- Poisson: threshold = **0,677339**.
- Beta-Binomial: threshold = **0,741761**.

Teste externo ao processo de calibração:
**24 trajetórias independentes por cenário**, mesma semente
e mesmo conjunto de trajetórias entre famílias.
R6.2 foi aplicado a 7 quinzenas de 14 dias, **a cada 28 dias**
(bootstrap 200, BH-FDR 10%). BOCPD inspecionou **a cada
14 dias**. Cadências desiguais: só comparação exploratória,
jamais superioridade causal em atraso entre algoritmos.

## Resultados sintéticos, critério de episódios

| Cenário × 24 trajetórias | BOCPD Poisson | BOCPD Beta-Binomial | R6.2 (28d) |
|---|---:|---:|---:|
| Nulo: trajetórias com alarme espúrio | 1 | 1 | 0 |
| Aumento 3×: alarme correto | **2/24** | **2/24** | **0/24** |
| Queda a 30%: alarme correto | 0/24 | 0/24 | 0/24 |
| Surto municipal puro: trajetórias com alarme espúrio | 5/24 | 3/24 | 0/24 |
| Surto municipal puro: EPISÓDIOS espúrios totais | 6 | 4 | 0 |

Nos **dois aumentos** que cada BOCPD detectou, atraso
mediano entre o começo da quinzena alterada e a conclusão
da quinzena que disparou alerta = **35 dias**, mas apenas
dois casos. Não generalizar esta mediana nem a comparação
com R6.2 de outra frequência.

**Resultado negativo principal:** sensibilidade apenas
2/24 para um choque grande de composição territorial e
0/24 para queda. Ambos os modelos são INADEQUADOS
como alerta de regime com esta calibração e suporte
estatístico. O modelo condicional diminuiu modestamente
a sensibilidade ao surto municipal (5→3 trajetórias
com alarme), mas 24 repetições são insuficientes para
estabelecer diferença significativa. Falsos alertas em
surto urbano mostram que normalizar pela cidade não
torna o procedimento infalível.

## Dados reais — leitura observacional exclusivamente

De 01/01/2024 até as **60 quinzenas COMPLETAS**, último
limite exclusivo 20/04/2026, incluem-se **1.675 CVLIs**
oficiais verificados nesse recorte (não o total de
2024–26; existem dias posteriores ao último bin).
Em cada uma das famílias, saiu **um único episódio
candidato ascendente** e zero descente, sem saber
se é uma mudança territorial verdadeira.

NÃO COMPARAR "um episódio BOCPD" contra "sete episódios
R6.2" como métricas de acurácia: escalas, cutoffs,
testes múltiplos e capacidade de detecção são distintos.
Os alvos de 2025/26 foram vistos em pesquisas anteriores;
não se trata de holdout cego. 2027B1 permanece fechado.

## Lições metodológicas e próxima rodada

1. A matemática está IMPLEMENTADA e testada, mas a
   contagem de CVLIs por região é pouca para distinguir
   sinal duradouro de ruído a cada quinzena.
2. A PROBABILIDADE POSTERIOR de ponto de mudança não
   é uma probabilidade de homicídio e não deve alimentar
   decisão operacional ou visual de risco.
3. Próxima hipótese **R6.5**: modelos hierárquicos
   Poisson/NegBin com sobredispersão e taxa municipal
   normalizada, detecção multiescala 14/30/60/90 dias,
   suavização parcial entre regiões e controle sequencial
   calibrado; separar CVLI de outros tipos criminais
   e executar placebo com variação da coleta.
4. Explicar onset/duração com **episódios independentes**
   do detector, preferencialmente em uma coorte futura,
   antes de medir lead-time real.
5. Evitar selecionar parâmetros por 2025/2026 ou
   abrir holdout 2027. Não reaproveitar mais scores
   altos de ranking como supostos regimes.

## Local, tests, dependências

- src/crtf/bocpd.py (Gamma–Poisson + Beta–Binomial; scipy,
  numpy, sem runtime extra)
- scripts/r64_bocpd_poisson_backtest.py (R6.2 e séries nulas)
- scripts/r64_beta_binomial_comparison.py (ablação condicional)
- tests/test_crtf_bocpd.py e tests/test_r64_bocpd_backtest.py
- agregados privados e ignorados pelo Git:
  data/runtime/research/r64_bocpd_poisson_audit.json e
  data/runtime/research/r64_bocpd_beta_binomial_comparison.json

**Sem push, conector GitHub, produção, MySQL, Screenshot, Telegram,
registro de geometrias ou leitura antecipada de dados 2027.**
