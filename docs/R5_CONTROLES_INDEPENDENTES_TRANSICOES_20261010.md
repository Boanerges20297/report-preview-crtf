# CRTF — R5: controles espaciais independentes e transições

**10/10/2026 · EXPLORATÓRIO, NÃO CONFIRMATÓRIO. NÃO PUBLICAR.**

## Pergunta científica

O ARTE-SA35 otimizado para persistência territorial (treino 2022–24)
antecipa **mudanças futuras de criticidade relativa** nos bairros reais,
melhor que o histórico simples e que geometrias independentes sem
otimização temporal?

## Método e fronteiras

- 2022: 847 CVLI candidatos dentro da capital, **sem JSON individual**.
  2023: 737; 2024: 834; 2025: 743; 2026B1: 104 (verificados 2023+).
  2022 é somente sensibilidade em memória e jamais fonte canônica.
- ARTE-SA: K=35, cinco seeds (7,19,42,73,101), 500 iterações;
  treino congelado 2022–24, sem AIS.
- Alvo fixo em 120 bairros IPLANFOR de cobertura >=98% (mesmo bairro
  excluído para todos). Interseção espacial real de cada malha×bairro,
  não ponto representativo; alvo é P75 das contagens CVLI diretas
  de cada bairro naquele ano e quadrimestre.
- Baseline: logística regularizada com contagens e ranks dos bairros
  dos dois quadrimestres homólogos anuais anteriores, mais variação.
  ARTE acrescenta três sinais de ranks de regiões projetados por área:
  ano -2, ano -1 e delta.
- Controles: 30 geometrias KMeans de coordenadas 2022–24, n_init=1,
  seis inicializações independentes por seed ARTE; não conhecem
  centroides SA, score temporal ou eventos futuros. MESMAS features
  extras, mesma família de classificador, mesmo alvo.
- Treino logístico: inputs 2022/23 -> rótulo 2024. Teste 2025:
  inputs 2023/24 -> rótulo 2025. Sensibilidade 2026B1:
  inputs 2024B1/25B1 -> rótulo 2026B1, **sem refit**.
- Classes de transição observadas: stable_low (0->0),
  heating (0->1), consolidated (1->1), cooling (1->0).
  AP heating: restrito aos anteriormente não críticos;
  AP cooling: restrito aos anteriormente críticos.
- São probabilidades exploratórias de **rótulo relativo P75**;
  NÃO probabilidades calibradas de crime, nem "risco 0–100".

## Resultado real 2025

| Métrica | Histórico bairro | ARTE-SA | Controles independentes |
|---|---:|---:|---:|
| Brier, menor melhor | 0,127766 | 0,128112 | **0,126362** |
| AUC criticidade futura | 0,830334 | 0,829167 | **0,831302** |
| AP criticidade futura | 0,655630 | 0,657613 | **0,666844** |
| AP heating | 0,361698 | 0,352148 | **0,383496** |
| AP cooling | 0,762676 | **0,772163** | 0,770798 |

ARTE obteve Brier inferior a apenas **2/30** controles, distribuídos
por seed 0/6, 0/6, 0/6, 1/6, 1/6. Em **0/5** seeds ARTE bateu
a média de seus controles. Estados observados em 2025:
**234 stable_low, 39 heating, 47 consolidated, 40 cooling**
(360 bairro×quadrimestre CORRELACIONADOS).

## Sensibilidade 2026B1, 120 bairros

| Métrica | Histórico bairro | ARTE-SA | Controles independentes |
|---|---:|---:|---:|
| Brier | 0,135686 | 0,134992 | **0,134403** |
| AUC criticidade futura | 0,795789 | **0,804211** | 0,801263 |
| AP criticidade futura | 0,550740 | **0,565140** | 0,562152 |
| AP heating | 0,311693 | **0,315002** | 0,311422 |
| AP cooling | 0,773818 | **0,787226** | 0,761675 |

ARTE teve Brier inferior ao de **16/30** controles em 2026B1.
Não venceu sua média. Comparar 2026B1 com 2025 anual exige cautela:
são três quadrimestres contra apenas um e apenas 104 CVLI em 2026B1.

## Limitações que bloqueiam qualquer conclusão confirmatória

1. Os controles NÃO são pareados por área e suporte histórico.
   Distância L1 mediana entre distribuições ORDENADAS: área
   **0,100428**; participação de eventos históricos **0,255169**.
   Essas diferenças são relevantes e não equivalem ao TV dos
   mesmos IDs territoriais usado nos controles locais do R4.
2. As seeds usam os mesmos dados e quadrimestres; **30 controles
   NÃO são 30 amostras independentes**, nem dão direito a p-valores.
3. SA viu 2024 ao treinar geometria. O classificador aprende
   rótulos até 2024. Teste 2025 cronologicamente separado,
   mas **já examinado** em estudos anteriores; não é holdout cego.
4. A proveniência individual de 2022 segue sem comprovação.
5. Transição P75 é criticidade relativa, não estimativa de volume
   absoluto, migração criminosa ou capacidade operacional calibrada.

**Interpretação R5:** otimizar memória descritiva territorial não
garantiu ganho de antecipação. ARTE pode ter utilidade para
representar regimes sem ser o melhor preditor deles.

## R5.1 — próximo falseamento, sem retuning pelo futuro

- Construir controles de geometria **independentes dos centroides SA**,
  mas pareados por distribuições de área e suporte de 2022–24,
  sem consultar qualquer resultado 2025/26; reportar taxa de
  elegibilidade e rejeitar comparação sem suporte comum.
- Fazer ablação temporal controlada: mesmas geometrias e
  classificadores COM e SEM os deltas históricos de ranks.
  Comparar ganhos marginais com baseline territorial direto.
- Garantir avaliação futura não inspecionada, após auditar
  proveniência de 2022, e medir volume de CVLI futuro,
  além dos estados relativos. Calibrar/abster antes de publicar.

## Artefatos e execução

- Código: scripts/r5_independent_transitions.py
- Sumário agregado: scripts/r5_resumir.py
- Testes: tests/test_r5_independent_transitions.py
- Resultado agregado privado ignorado pelo Git:
  data/runtime/research/r5_independent_transition.json
- Reprodução local: execute scripts/r5_independent_transitions.py
  com --seeds 7 19 42 73 101 --nulls-per-seed 6 --iterations 500
  --save-research; execute scripts/r5_resumir.py; e pytest -q tests.
- **92 testes aprovados.** Sem MySQL, Screenshot, Telegram, alteração
  da malha ativa, deploy, push ou dados sensíveis versionados.
