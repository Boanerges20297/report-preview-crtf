# CRTF — R6: Geometria para concentração espaço-temporal + Learning to Rank

**10/10/2026 — CORREÇÃO DE RUMO DO PRODUTO E DA PESQUISA.**

## O CRTF é um observatório operacional, não só um conjunto de testes da dissertação

A pesquisa sobre SA, GA, nulls e pareamento é uma FUNÇÃO DE VALIDACAO,
não a interface final do projeto. O produto deve permitir examinar
situação atual, mudança de regime, ritmo, confiabilidade da fonte e
prioridades de acompanhamento sem precisar esperar o modelo perfeito.

**Três serviços distintos, que não podem ser fundidos em um único número:**
1. **Observatório factual:** mapa de regiões com contagens CVLI
   verificadas, cobertura da fonte, comparações homólogas, evolução,
   aquecimento/consolidação/resfriamento observados e histórico.
2. **Geometria G_t adaptativa:** GA aprende regiões em que a
   concentração ESPAÇO-TEMPORAL distingue padrões territoriais,
   com limite real municipal, mínimo de suporte, penalização
   de geometrias ínfimas e de mudança excessiva de centros.
   A representação G_t ganha versão a cada cutoff, sem mudar
   retrospectivamente a localização de um evento.
3. **Ranker prospectivo:** LightGBM LambdaMART/LambdaRank ordena
   regiões por **tensão de mudar de regime** no horizonte definido.
   Variáveis só de eventos conhecidos até cutoff: intensidade
   absoluta, participação relativa, densidade de área,
   mudança entre janelas, aceleração, persistência de aquecimento,
   vizinhos e contexto validado. **Rank não é probabilidade**.

## Armadilha matemática evitada

Maximizar a SOMA de CVLI das 35 regiões não seleciona geometria:
se elas cobrem integralmente a cidade e atribuem cada evento uma
vez, a soma é sempre igual à contagem municipal.

A propriedade que interessa é se uma geometria melhor discrimina
distribuições espaciais que **mudam no tempo**, de maneira estável
e reproduzível. O GA não recebe rótulos de 2025/2026 nem de 2027.

## R6.0 — primeiro teste de fitness integrado ao GA, sem ranking externo ainda

Implementado:
- src/crtf/arte/tension_objective.py, **sem alterar**
  o fitness padrão do ARTE nem o registro ativo.
- Coorte oficial individual verificável 2023–24 apenas,
  **1.571 CVLI**, 2022 candidato sem JSON NÃO carregado.
- 10 janelas de 60 dias anteriores a 31/12/2024;
  por serem 600 dias, 1.328 eventos efetivamente contados
  nessas janelas, todos PRE-CUTOFF.
- Para cada geometria GA:
  * calcular volume e participação por região em cada janela;
  * avaliar **ranking interno retrospectivo de aumento relativo
    na janela seguinte**, sempre ANTES do cutoff de 2024;
  * componente secundário de concentração espacial histórica
    HHI normalizado; este não é ganho de previsão;
  * penalizar suportes insuficientes e áreas inferiores a 0,2%
    do município, além das travas preexistentes do GA
    de movimento de centroides e reatribuição de eventos.
- Função ajustada:
  **0,8 × NDCG interno + 0,2 × HHI − 1,5 × proporção slivers
  − 0,4 × proporção regiões sem suporte**.
  Coeficientes iniciais de hipótese EXPLORATÓRIA,
  não tuning realizado em 2025/26 nem ótimo demonstrado.
- Algoritmo GA preexistente: população 8, gerações 3,
  elitismo 2, seed 42, movimento <=0,8 km/centro,
  mudança de atribuição <=15% e penalidades de alteração
  espacial. Exige mínimo ganho líquido 0,005; aceita ou
  abstém sem alterar o registro operacional.

### Resultado REAL R6.0 — treinamento interno apenas

- NDCG interno inicial: **0,145537**.
- NDCG interno da geometria proposta: **0,165038**.
- Fitness inicial: **0,117506**.
- Fitness proposto: **0,133103**.
- Ganho do fitness já descontadas penalidades GA: **0,014664**.
- Movimento médio: **0,0350 km** (35 metros).
- CVLI históricos reatribuídos: **0,00191** (0,191%).
- Gate de treino: **ACEITO**, somente como PROPOSTA.
- Nem treinamento nem avaliação de LightGBM foram executados
  por este piloto. **Nenhuma vantagem futura foi comprovada**.
- Pilot logs, sem coordenadas individuais:
  data/runtime/research/r6_tension_ga_pilot.json (ignorado pelo Git).

**Atenção:** o GA usou históricos interiores até o cutoff para
selecionar uma malha com bom desempenho nesses próprios históricos;
o resultado pode ser overfit. A vantagem futura deve ser testada
em períodos cronologicamente posteriores sobre alvos fixos.

## R6.1 — experimento acoplado obrigatório (não executado neste checkpoint)

Executar 4 braços com mesmo alvo externo e os MESMOS cutoffs:

| Geografia | Regra de priorização | Finalidade |
|---|---|---|
| Bairros fixos IPLANFOR | CVLI último 30/90d | controle simples |
| Bairros fixos IPLANFOR | LightGBM LambdaRank | ganho exclusivamente do ranker |
| G_t GA concentração temporal | regra 30/90d projetada em bairros | ganho exclusivamente da geometria |
| G_t GA concentração temporal | LightGBM LambdaRank | GANHO INTEGRADO |

Atribuir rótulos de verdade por bairro original, NÃO
por regiões geradas. A projeção da previsão de G_t para
bairro deve usar crosswalk real de áreas; jamais comparar
A01 de uma versão com A01 de outra por coincidência de ID.

Congelar GA/ranker por cutoff. Pré-definir treinamento <=2024,
avaliação 2025 e 2026B1 já INSPECIONADOS e portanto
exploratórios, com veto a ajustar hiperparâmetros por essas
métricas. O primeiro holdout ainda não inspecionado
2027B1 está registrado separadamente e NÃO DEVE SER ABERTO.

Medidas mínimas por janela: NDCG@20%, AP de heating,
taxa de falsos alertas, Capture@20% de CVLI futuros
em bairros fixos, contra baseline, e abstenção por
insuficiência de eventos. Separar rank de priorização,
rótulo de criticidade relativa P75 e probabilidade real
calibrada de ocorrência; não converter score a 0..100
e chamá-lo risco criminal.

## Estado operacional encontrado em STI01

O produto já possui interface Leaflet /, APIs de estados
observados /api/crtf/arte/*, campo visual e comando
explicito de sincronização; **NÃO HÁ registro de geometria
ARTE operacional ativo** no STI01. O status-only
encontrou 5.701 eventos CVLI no CSV legado ativo
(2022-01-01 a 2026-09-27), fingerprint
39af8cdaeb4c7510a4fead497dba801d39cc6fb72451780952a070b7360863ac.
Esse CSV NÃO é a mesma coorte oficial individual verificada,
e não deve ser interpretado como 5.701 vítimas certificadas.

A aplicação HTTP sobe sem treinar, mas o mapa não pode
oferecer bundle operacional sem geometria registrada.
Antes de ativar produto, é preciso definir fonte observável
reconciliada, gerar malha operacional distinta do experimento
e validar UX real. Não reutilizar índice ST-GAT do Screenshot.

**LightGBM 4.6.0** foi instalado SOMENTE na .venv
local do STI01 como capacidade de pesquisa; o package
não é importado pelo runtime web e NÃO houve adição
às dependências de produção.

## Execução e arquivos

- scripts/r6_genetic_tension_pilot.py
- tests/test_crtf_tension_objective.py
- Verificação: .venv/Scripts/python.exe -m pytest -q tests

Sem MySQL, uso do conector GitHub, push, envio Telegram,
alteração no Screenshot, ativação de geometria, deploy
ou alegação de modelo prognóstico validado.
