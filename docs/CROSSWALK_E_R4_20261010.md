# CRTF — Crosswalk espacial, ARTE-SA e R4 exploratório (10/10/2026)

## Conceito central verificado

A migração de eventos entre territórios pode resultar APENAS da mudança
do limite da região, sem que qualquer CVLI novo ocorra. É necessário
preservar G_t/G_t+1, hashes, interseções espaciais, áreas por versão
e os eventos observados ANTES da decisão.

Módulo: src/crtf/arte/crosswalk.py
Schema de saída: crtf-spatial-crosswalk-v1
Critérios: mesmos limites, 35 polígonos oficiais da representação,
sem vazios/sobreposição territorial, validando toda matriz de interseção.

Calcula área H_ij em km² usando sobreposição geométrica em WGS84 e
projeção de cada interseção SIRGAS 2000 / UTM zona 24S, EPSG:31984.
Mede fração de área do território anterior transferida para cada
território novo, fração de área que manteve o MESMO ID e quantidade
de eventos georreferenciados conhecidos até o cutoff que mudaram de ID.
Não interpreta essa diferença como migração de facções ou do crime.
A01 pode mudar de forma e semântica em cada G_t.

Os seis testes sintéticos validam identidade, transferência, limites
comuns, deslocamento real, troca de rótulos e coordenadas inválidas.

## Ensaio sequencial GA2025-26

Script: scripts/auditar_crosswalk_ga.py
Fonte: data/raw/sspds_cvli_cvp_verificados.csv
SHA256: f6e59b022e92eceaaacc48c73a313b0d4875280a019fb4ce1e6b003db9b08ce4
Quatro quadrimestres 2025B1, B2, B3, 2026B1,
seed 7/19/42, mesmos cutoffs e política congelada anteriormente.

Resultados médios de mudança por passo:

| Seed | Atualizações | Abstenções | Área modificada média | Maior modificação | Eventos históricos reatribuídos médios |
|---|---:|---:|---:|---:|---:|
| 7 | 2 | 2 | 0,4388% | 0,9358% | 0,3270% |
| 19 | 4 | 0 | 2,0334% | 2,4903% | 0,9443% |
| 42 | 3 | 1 | 1,6714% | 3,5584% | 0,8673% |

A política GA reduz o churn, mas anteriormente NÃO demonstrou
melhor Capture@20% futuro do que a geometria fixa.

## ARTE Simulated Annealing: cinco sementes, 500 iterações

Scripts:
- scripts/comparar_arte_sa.py (1 seed, com crosswalk)
- scripts/r4_inercia_multiseed.py (5 seeds)
- scripts/comparar_sa_alvo_comum.py (5 seeds, mesmo alvo futuro)

IMPORTANTE: o comparador e o ARTE passaram a usar a MESMA filtragem
geoespacial do motor operacional, eliminando um registro de 2023 cuja
cidade era Fortaleza mas não caía no polígono oficial. Comparações
anteriores, de carregadores desiguais, foram REFEITAS. Usar SOMENTE
as métricas abaixo no checkpoint atual.

Fonte histórica atual: treino 2023-2024, avaliação 2025.
Base canônica da tese exigia 2022-2024, mas 2022 ainda NÃO está
disponível com proveniência oficial na cópia local. 2025 também
já foi explorado em estudos anteriores (não é holdout cego).

Métricas médias de criticidade de território na própria geografia:

| Métrica | KMeans35 | ARTE-SA35 |
|---|---:|---:|
| AUC D60 vs condição final 2025 | 0,892426 | 0,922763 |
| Inércia territorial 2025 | 0,175354 | 0,529423 |
| Estabilidade D60 vs final 2025 | 0,859048 | 0,880000 |
| Inércia treinamento 2024 | 0,139702 | 0,740247 |

AUC do ARTE superior em 3/5 seeds; inércia em 5/5;
estabilidade em 3/5. Troca de área KMeans->SA média de 42,7259%
(não comparar magnitude diretamente ao GA, que altera a geometria
incrementalmente ao longo de várias janelas).

A correlação Spearman entre inércia 2024 e 2025 entre as CINCO
sementes SA foi 0,1: não demonstra preditividade de memória.
Sementes não são amostras independentes, usam as mesmas ocorrências.

ESTE NÃO É O R4 canônico planejado pela dissertação! Faltam
controles geométricos nulos e placebo temporal com protocolo
congelado, e os dados de 2022.

## Alvo comum futuro nos 121 bairros oficiais

Para evitar AUC sobre rótulos que mudam junto com a malha:
mesmos 121 bairros, mesmos CVLI ocorridos APÓS D14/D30/D60,
nos quatro quadrimestres completos 2025B1/B2/B3 e 2026B1.
Score por bairro = rank do território onde cai o ponto
representativo do bairro. Empates pelo volume passado de 90d.
Top-25 de 121 bairros (~20,7%), sem dados futuros no predictor.

Médias sobre as cinco seeds e doze checkpoints por seed:

| Método | Capture@20% de eventos futuros |
|---|---:|
| Volume de CVLI nos 90 dias anteriores | 51,038% |
| KMeans35 fixo | 43,020% |
| ARTE-SA35 | 37,391% |

AUC binária futura (bairro com 1+ ocorrência), em média:
KMeans 0,59897; ARTE-SA 0,59228. A comparação com múltiplos
checkpoints não fornece n=60 independentes; só há 4 quadrimestres.

Interpretação: o SA melhorou observabilidade relativa e inércia
de regimes territoriais próprios, mas NÃO demonstrou vantagem
na concentração de CVLI futuro em bairros externos comuns.
Isso NÃO refuta a hipótese científica de representação territorial,
mas impede chamar ARTE de modelo prognóstico absoluto validado.

LIMITAÇÃO CRÍTICA: atribuir o score de uma região a um bairro
pelo ponto representativo é uma heurística, não transferência
probabilística espacial. Ainda é preciso validar um modelo com
matriz de sobreposição território-bairro, antes de encerrar
inferência sobre previsões.

## Próximas pesquisas sem retunar pós-resultado

1. Recuperar CVLI 2022 e reconciliar CVLI 2026 / CVP, congelar
   extração com fingerprint e unidade de evento.
2. Executar R4 canônico: treinamento da memória/inércia até
   2024, controles nulos geométricos e temporais; verificação
   da transferência da inércia aos anos seguintes, sem usar
   o próprio teste para otimizar parâmetros.
3. Substituir heurística ponto representativo por sobreposição
   espacial com os 121 bairros para comparar regimes, incluindo
   identidade dos territórios G_t -> G_t+1.
4. Só construir previsão antecipatória D14/D30/D60 com calibração,
   baselines simples, abstenção e teste externo. Não utilizar
   ST-GAT risk_score para preencher CRTF.
5. Não publicar nem no Telegram nem no screenshot até contrato
   preditivo científicamente validado e revisão humana.

Arquivos de resultados ignorados pelo Git:
- data/runtime/research/ga_crosswalk_2025_2026.json
- data/runtime/research/r4_inercia_multiseed_2023_2025.json
- data/runtime/research/sa_vs_fixed_common_target_2025_2026.json

**Nenhum MySQL, registro de geometria ativa, GitHub remoto,
screenshot ou Telegram foi alterado por esta pesquisa.**
