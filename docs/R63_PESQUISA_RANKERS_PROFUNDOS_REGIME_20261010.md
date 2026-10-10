# CRTF R6.3 — Novos rankers, rede de vizinhança e limites de aprendizado profundo

**10/10/2026 — STI01, pesquisa local, somente retrospectiva.**
**AVISO: nenhum resultado deste estudo comprova detecção/antecipação de
regime criminal ou influência causal de facções. Não usar operacionalmente.**

## Motivo

O usuário corrigiu a direção da pesquisa: detectar tendências, mudanças
de regime e posteriormente ANTICIPAR essas mudanças, não simplesmente
otimizar polígonos nem contabilizar aumento 1→2. ORCRIMS poderá guardar
um grafo temporal de associações territoriais no futuro, mas por ora
NENHUM dado de facções é requisito dos modelos testados.

O R6.2 detectou 9 flags retrospectivos de ruptura = 7 episódios
históricos, somente um sustentado por três avaliações, **sem verdade
externa que valide o início da transição**. Esse rótulo não é suficiente
para treinar uma rede neural supervisionada de regimes. R6.3 testa uma
substituição **provisória**, explicitamente não-confirmatória.

## Pesquisas e viabilidade — tecnologia verificada

**Ranking tabular, aplicável imediatamente:**
- LightGBM rank_xendcg (XE-NDCG-MART): alternativa oficial ao
  LambdaRank, adequada a ranking por consulta de 35 territórios.
  https://lightgbm.readthedocs.io/en/latest/Parameters.html
- XGBoost LambdaMART rank:ndcg, com amostragem de pares em grupos.
  https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html
- CatBoost YetiRank/YetiRankPairwise e outras losses groupwise.
  https://catboost.ai/docs/en/concepts/loss-functions-ranking

**Detecção de regimes, PRÓXIMA investigação estrutural:**
- BOCPD com emissão Poisson para contagens municipais/territoriais
  e detector autoregressivo bayesiano temporal.
  https://www.sciencedirect.com/science/article/pii/S1007570424006853
- Online Bayesian change point para processos Poisson com estrutura
  comunitária (2025) é conceitualmente relevante, porém seu modelo
  exige eventos de INTERAÇÃO entre nós; o CSV de CVLIs NÃO contém
  arestas observadas entre grupos. NÃO atribuir tal estrutura.
  https://link.springer.com/article/10.1007/s11222-025-10606-w

**Deep learning, reservado para validação adequada:**
- STID: rede espacial/temporal compacta; serve de baseline profundo
  ANTES de Transformers/GNNs complexas.
  https://github.com/GestaltCogTeam/STID
- STAEformer (2023) pode aprender relações espaço-temporais sem
  codificar facções, mas seus ganhos publicados envolvem séries
  de tráfego, com densidade de observação MUITO maior do que CVLI.
  https://github.com/XDZhelheim/STAEformer
- ACSAformer (2025) aborda previsão criminal com atenção esparsa
  e grafo adaptativo, mas métricas externas NÃO garantem adequação
  ao pequeno corpus Fortaleza CVLI nem validação de regime.
  https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2025.1596987/full
- Chronos-2 (2025+) e TimesFM (Google Research) podem ser controles
  ZERO-SHOT para séries agregadas mensais/quinzenais. Ainda NÃO
  foram instalados nem testados. Gerar previsão de CONTAGEM não
  demonstra detecção de transição, a métrica deve permanecer separada.
  https://github.com/amazon-science/chronos-forecasting
  https://github.com/google-research/timesfm

## Alvo de trabalho R6.3 — NÃO É verdade-terreno de regime

Para um cutoff t, usar apenas:
- histórico de 120 dias anteriores para participação territorial
  nos CVLIs totais da cidade;
- **duas** janelas FUTURAS, sucessivas de 30 dias,
  ambas com pelo menos 2 CVLIs no território;
- em AMBAS, fração relativa territorial ≥1,35 vezes
  a fração observada no histórico, com suavização Beta 0,5.

Se a condição se verifica, um "rótulo positivo" indica
CANDIDATO a crescimento sustentado de participação.
Este rótulo tem dois limites críticos:
(1) foi DEFINIDO POR REGRA, não validado como regime estrutural;
(2) janelas de 60d em decisões mensais se sobrepõem, portanto
rótulos e métricas mensais NÃO são ensaios independentes.
Não há labels de mudança causal ou de facção.

Na malha FIXA KMeans35 treinada **somente em 2023**,
fonte SSPDS CVLI verificada 2023–2026B1, o volume de
rótulos disponíveis é pequeno:

| Período | Cutoffs mensais | 35×cutoffs | Rótulos positivos sustentados |
|---|---:|---:|---:|
| Treino 2024 (maio–nov) | 7 | 245 | 22 |
| Avaliação retrospectiva 2025 (jan–nov) | 11 | 385 | 42 |
| Sensibilidade 2026B1 (jan–mar) | 3 | 105 | 6 |

2024: alvos do último cutoff são coletados apenas até
30/12/2024, nunca durante avaliação 2025.
2025 e 2026 foram inspecionados anteriormente; não blind.

**GATE DE DEEP LEARNING:** 22 rótulos positivos em apenas
sete épocas de consulta não justificam uma grande ST-GCN,
GAT ou Transformer treinada do zero. Um MLP com camada
12-neurônios foi incluído apenas como teste exploratório de
rede minúscula; NÃO equivale a implementar STID/STAEformer.
O modelo sequer mostrou estabilidade no ano seguinte.

## Experimento espacial independente de facção

A geometria não é GA neste teste, de propósito, para
impedir mudança de fronteira de se mascarar como sinal.
Com os 35 polígonos KMeans de 2023, calculou-se:
- **80 adjacências territoriais reais**, com fronteira
  compartilhada ≥50m, nenhuma região isolada.
- Variáveis locais pré-cutoff: histórico de 14/30/60/120d,
  impulso/segunda diferença, fração municipal, taxa geral.
- Variáveis de vizinhos pré-cutoff: média normalizada de
  intensidade e variação relativa nos vizinhos imediatos,
  com grafo fixado antes de 2024.
- SEM conteúdo de facções, ORCRIMS, inferência de influência
  entre crimes ou mapa personalizado no modelo.

Sete rankers/sinais com o MESMO alvo, sem tuning por 2025/26:
volume recente, momentum, LightGBM rank_xendcg sem vizinhos,
LightGBM rank_xendcg com vizinhos, XGBoost rank:ndcg com
vizinhos, CatBoost YetiRank com vizinhos e um MLP pequeno
com vizinhos. Rankers: 90 árvores, profundidade 3,
learning rate 0,04 e configurações fixas de regularização;
MLP 12 unidades, alpha5. Todas as 7 queries de treino
supervisionado são de 2024, agrupadas por cutoff.

## Resultados reais — 2025 retrospectivo (11 cutoffs; 42 rótulos)

NDCG@20%, AP e Precision@20% das **sete regiões**
priorizadas em cada consulta (35×0,2=7).

| Método | AP | NDCG@20% | Precisão Top7 |
|---|---:|---:|---:|
| Volume recente | 0,145879 | 0,067592 | 0,051948 |
| Momentum relativo | 0,219481 | 0,227748 | 0,155844 |
| LightGBM XE-NDCG SEM vizinhos | **0,271522** | **0,235612** | 0,142857 |
| LightGBM XE-NDCG COM vizinhos | 0,210643 | 0,198676 | 0,155844 |
| XGBoost LambdaMART COM vizinhos | 0,221971 | 0,219267 | **0,181818** |
| CatBoost YetiRank COM vizinhos | 0,225611 | 0,187370 | 0,155844 |
| MLP pequeno COM vizinhos | 0,244891 | 0,226877 | 0,142857 |

**Resultado negativo essencial:** acrescentar vizinhos
ao LightGBM reduziu AP de 0,271522 para 0,210643 e
NDCG@20% de 0,235612 para 0,198676. No pareamento
por mês, sem vizinhos venceu 6/11 por AP e por NDCG;
não se deve assumir independência desses meses.
O XGBoost com vizinhos teve a maior precisão de topo,
MAS só 0,1818: ~82% dos sete escolhidos, em média,
não satisfizeram a regra de aumento sustentado.
O melhor AP ainda implica ~86% das escolhas Top7
sem label confirmado naquela métrica. NÃO PUBLICAR.

## 2026B1 (sensibilidade, 3 cutoffs, AP aproximada)

- Volume recente: 0,434303 (muito instável pela amostra pequena).
- Momentum relativo: 0,102026.
- LightGBM sem vizinhos: 0,100021.
- LightGBM com vizinhos: 0,237048.
- XGBoost com vizinhos: 0,091297.
- CatBoost com vizinhos: 0,120335.
- MLP com vizinhos: 0,070566.

O efeito geográfico se INVERTE frente ao ano de 2025:
LightGBM com vizinhos fica acima do sem vizinhos,
mas são apenas 6 rótulos positivos em 3 consultas;
a melhora NÃO prova um efeito de contágio espacial.
Não escolher modelos com base nesse período já observado.

## Achados técnicos e continuidade

1. Os modelos de ranking estão implementados e executam,
   mas ainda não detectam um regime REAL com verdade-terreno;
   rótulos são proxies heurísticos.
2. Mudanças de regime precisam ser construídas como episódios
   independentes com persistência e um momento de início,
   não como simples incremento, e precisam de placebos.
3. Faltam observações positivas suficientes para justificar
   deep learning supervisionado como linha principal.
4. Testar BOCPD-Poisson e detecção sequencial contra R6.2,
   com falso alarme, atraso e abstenção. Evitar p-values
   de múltiplos cutoffs como prova de regime.
5. Se rótulos/eventos forem ampliados com histórico
   confiável, voltar a STID/STAEformer; Chronos-2 e
   TimesFM cabem como benchmarks zero-shot auxiliares.
6. No produto, os dados observados podem alimentar
   visualizações honestas de distribuição e tendência,
   mantendo experimental qualquer prognóstico.

## Artefatos e execução

- scripts/r63_auditar_rotulos_regime.py — auditoria de
  positivos por período e desfechos fora do cutoff.
- scripts/r63_benchmark_rankers_regime.py — rankers,
  features causais e grafo de vizinhança.
- scripts/r63_resumir_benchmark.py — revisão pareada.
- tests/test_r63_regime_model_selection.py — invariantes
  de tempo, falta de suporte, futuro invisível.
- Dependências SOMENTE de pesquisa (requirements-research.txt):
  lightgbm==4.6.0, xgboost==3.0.5, catboost==1.2.8.
- Dados privados somente agregados em data/runtime/research:
  r63_regime_label_feasibility.json e
  r63_sustained_shift_rankers.json (ignorados no Git).
- Nenhuma alteração na source admission operacional, app,
  geometria ativa, MySQL, screenshot, GitHub remoto ou 2027B1.

**Conclusão R6.3: nenhum novo modelo alcançou evidência
suficiente para substituir a necessidade de rótulos reais
de mudança de regime e validação independente.**
