# CRTF R5.3 — Pareamento elegível, antecipação externa e abstenção

**Fortaleza, 10/10/2026 — RETROSPECTIVO EXPLORATÓRIO, NÃO CONFIRMATÓRIO.**
**2025 e 2026B1 já inspecionados em pesquisas anteriores. Não publicar.**

## Pergunta e delineamento congelado

O ARTE-SA35 supera controles espaciais com marginais históricas de
área/suporte semelhantes ao antecipar a criticidade P75 dos mesmos
120 bairros oficiais de Fortaleza?

- Coorte R5.2 inalterada: 2022 (847 CVLI candidatos sem JSON
  oficial individual), 2023 (737), 2024 (834), 2025 (743),
  2026B1 (104). K=35, SA 500 iterações, seeds 7,19,42,73,101.
  Nenhum uso de AIS como limite ou feature de treinamento.
- Geradores e critérios do R5.2, sem reotimizar com futuro:
  L1 áreas ordenadas <=0,08 E L1 suportes ordenados <=0,16.
  Seleção só vê 2022–2024.
- R5.3 lê o JSON R5.2, refaz o gerador em memória,
  compara fonte, parâmetros, contagens e cada resultado do
  pareamento (tolerância numérica <=1e-8).
  Se houver mudança material, ABORTA antes da avaliação.
- GATE PRÉ-DEFINIDO: exigir pelo menos 2 controles elegíveis
  por seed e por família. Se houver 0 ou 1, ABSTENÇÃO;
  não calcular comparação pareada para aquela seed.
- Só então usa o mesmo alvo externo (P75 de CVLI contados
  diretamente nos mesmos 120 bairros) e o mesmo classificador
  do R5.1: duas janelas históricas, treino do classificador
  até o rótulo de 2024, teste 2025, sensibilidade 2026B1
  sem refit. Resultados de um ano também armazenados,
  mas dois anos são a comparação principal.
- Família chamada "espacial pura": o GERADOR ignora
  coordenadas/fitness/marginais ARTE. Entretanto, SELECIONAR
  quais controles passam no gate exige compará-los às
  marginais de área/suporte do ARTE. Portanto, a AMOSTRA
  elegível é condicionada a esses resumos SA.
- Família "condicionada": parte de KMeans espacial, mas
  é ajustada às marginais SA, ainda sem usar futuro.
  Não afirmar independência integral dessa família.
- Parear histogramas não iguala posições ou topologia;
  2025 e 2026B1 NÃO são holdouts cegos. Sementes, bairros
  e quadrimestres não são amostras independentes.

## Elegibilidade efetivamente executada

| Seed | Espacial puro (mín. 2) | Ajustado às marginais (mín. 2) |
|---|---|---|
| 7 | 2: comparar | 4: comparar |
| 19 | 0: ABSTENÇÃO | 2: comparar |
| 42 | 0: ABSTENÇÃO | 3: comparar |
| 73 | 0: ABSTENÇÃO | 2: comparar |
| 101 | 0: ABSTENÇÃO | 1: ABSTENÇÃO |

Somente 1/5 seeds comparável na família espacial pura.
Na condicionada: 4/5. Foram avaliados 2 controles
da primeira família e 11 da segunda, jamais como
13 replicações estatísticas independentes.

Os dois controles puros da seed 7 compartilham a família
grade de 1,6 km e alpha densidade 1,5; diferem
pela inicialização. Generalidade é limitada.

## 2025: Brier da criticidade relativa P75 (menor melhor)

| Seed | ARTE-SA | Média controles CONDICIONADOS | Venceu a média? |
|---|---:|---:|---|
| 7 | 0,128030 | 0,128679 | Sim |
| 19 | 0,127825 | 0,129234 | Sim |
| 42 | 0,128826 | 0,128803 | Não |
| 73 | 0,127527 | 0,127211 | Não |
| 101 | 0,128351 | Sem pareamento | ABSTENÇÃO |

- Condicionados: ARTE superou média em **2/4 seeds**,
  e **5/11 controles** individualmente.
- Espaciais puros: apenas seed 7. ARTE **0,128030**,
  média dos 2 controles **0,129165**; vitórias 2/2.
  Uma seed isolada não comprova generalização.
- Baseline de histórico direto, sem geometria:
  Brier 2025 **0,127766**. Média ARTE das cinco
  seeds: **0,128112**. O baseline simples permanece
  melhor no panorama exploratório.

### Heating e cooling

Na seed 7 com controles espaciais puros:
- AP heating: ARTE **0,343955** vs controles **0,346110**
  (sem vantagem).
- AP cooling: ARTE **0,768353** vs controles **0,764060**
  (vantagem muito discreta).

Nos condicionados, o AP de heating ARTE supera a média
de 2/4 seeds (19 e 42); perde nas 7 e 73.
Não há sinal replicado robusto de heating em 2025.

## Sensibilidade 2026B1, apenas 104 CVLI e um quadrimestre

- Histórico direto: Brier **0,135686**;
  ARTE: **0,134992**.
- Seed 7, família pura: ARTE **0,134476** vs média
  dos dois controles **0,137105**, vitória 2/2.
- Na família condicionada, ARTE vence a média em
  **4/4 seeds comparáveis** e **10/11 controles**
  no Brier. Sinal a investigar, NÃO conclusão
  prospectiva confirmatória.
- Em heating/cooling há heterogeneidade, e 2026B1
  já foi inspecionado. Não escolher hiperparâmetros
  olhando esse resultado.

## Decisão científica

**Não promover ARTE como preditor.** A inércia descritiva
do R4 não demonstrou ganho de antecipação geral em R5/R5.3.
O histórico de dois anos apresentou sinal útil (R5.1),
mas não exige geometria otimizada SA para funcionar.

R5.4, se continuar: planejar validação prospectiva com
período não inspecionado, resolver proveniência individual
de 2022 e auditoria de topologia/sobreposição territorial.
Não "fabricar" controles adicionando somente seeds
favoráveis no teste já visto. Medir Capture@20% de
volume futuro real, calibração e abstenção.
Fronteira GA G_t pode evoluir APÓS o cutoff,
não retrospectivamente durante a previsão.

## Reprodutibilidade e segurança

- Seleção: scripts/r52_support_comum.py. A função
  audit_seed aceita return_geometries=True somente
  para fornecer os objetos em MEMÓRIA. O JSON do
  R5.2 segue guardando somente métricas agregadas.
- Avaliação: scripts/r53_avaliar_controles_elegiveis.py
- Sumário: scripts/r53_resumir.py
- Testes: tests/test_r53_avaliar_controles_elegiveis.py
- Resultado local ignorado pelo Git:
  data/runtime/research/r53_controlled_comparisons.json

Nenhum CVLI individual ou coordenada de evento exportado.
Sem MySQL, geometria ativa, Screenshot, Telegram,
Git remoto, deploy ou publicação operacional.
