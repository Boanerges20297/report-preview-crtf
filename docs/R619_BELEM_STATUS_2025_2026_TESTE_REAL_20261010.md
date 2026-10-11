# R6.19 — Belém com o que temos: Status 2025/2026

**10/10/2026 | STI01 | Um ensaio real e pré-delimitado, sem tuning retrospectivo.**

## Escopo decidido pelo usuário

Trabalhar com o histórico CVLI e CVP de 2025–2026 já disponível,
sem continuar buscando arquivos da CGO. Uma comparação científica
B0 CVLI sozinho versus B1 CVLI + CVP OBSERVADO, no mesmo algoritmo,
mesma geometria e mesmo corte temporal.

**2025 fechado tem 12 meses; 2026 somente janeiro a setembro são meses
encerrados até 10/10/2026.** Não afirmar que todo 2026 está completo.

## Coleta direta e qualidade espacial

Foi executado scripts/r619_status_2026_refresh.py,
consultando diretamente a API com sourcesId=202(CVLI)
e sourcesId=204(CVP), cidade Fortaleza, 9 meses×2 fontes.
Minimização de dados e arquivos JSONL com SHA256 no diretório
data/raw/status_direto/fontes, sem pessoas e sem MySQL/SSPDS na entrada.

| Indicador | 2025 inteiro | jan–set/2026 |
|---|---:|---:|
| CVLI observado Status | 743 | 220 |
| CVP observado Status | 10.256 | 3.560 |

A fonte CVLI 2025 confere numericamente com SSPDS, mas
a fonte CVLI 2026 ainda não teve conciliação externa.
O CVP 2025 da API corresponde a 10.256 linhas versus
19.033 ocorrências oficiais; sua completude NÃO foi provada.
Não atribuir ausência de linha ao zero verdadeiro.

Auditoria geoespacial scripts/r619_status_geocoding_audit.py:
42 blocos mensais, cada um SHA256 verificado, 121 bairros
OFICIAIS e polígonos fixos, localização STRtree sem invenção.

| Grupo | 2025 geolocalizado bairro | jan–set/2026 geolocalizado bairro |
|---|---:|---:|
| CVLI | 743/743 (100%) | 220/220 (100%) |
| CVP | 10.183/10.256 (99,29%) | 3.526/3.560 (99,04%) |

CVP com coordenadas fora dos 121 polígonos: 73 (2025)
e 34 (jan-set/2026). Nenhuma ocorrência sem coordenada,
nenhuma repetição do hash de origem entre meses.
Tais valores representam a qualidade GEOGRÁFICA
dos eventos presentes, NÃO cobertura dos crimes
que a API deixa de mostrar.

## Protocolo único e teste executado

scripts/r619_belem_status_2025_2026_experiment.py

Bairro estável b, mês t: etiqueta positiva quando
houver ≥1 vítima de CVLI OBSERVADA no Status no mês t+1.
Não é inferência causal nem predição individual.

B0: indicadores CVLI no bairro e município nos
últimos 1 e 3 meses, meses positivos no passado,
sazonalidade e tempo.

B1: O MESMO B0, adicionando só quatro sinais
CVP OBSERVADO no bairro no mês anterior,
CVP no bairro nos três meses anteriores,
CVP municipal observado e fração local de
CVP observado. Zero é ZERO OBSERVADO na API,
não necessariamente ausência de roubo.

Mesmo RandomForestClassifier com 250 árvores,
max_depth=6, min_samples_leaf=30, max_features=.75,
semente 616, sem tuning, sem competição com GA.
Treino: outcomes abril–dezembro/2025, 9×121=1.089
bairros-meses; janeiro–março/2025 usados
somente para construir janelas retrospectivas.
Avaliação: outcomes janeiro–setembro/2026,
9×121=1.089, sendo 156 positivos (14,3251%).
Treino usa SOMENTE outcomes de 2025; variáveis de
previsão de setembro/2026 encerram em agosto/2026.

| Métrica (2026 JAN-SET) | B0 CVLI | B1 CVLI+CVP OBSERVADO |
|---|---:|---:|
| PR-AUC (↑) | **0,345747** | 0,310369 |
| ROC AUC (↑) | **0,691191** | 0,653176 |
| Brier (↓) | **0,118318** | 0,121802 |
| Logloss (↓) | **0,399270** | 0,410046 |
| Recall selecionando 24/121 bairros a cada mês | 0,42308 | **0,43590** |
| Positivos capturados em 216 seleções | 66/156 | 68/156 |
| Seleções negativas (alertas não confirmados) | 150 | 148 |

Diferença PR-AUC B1–B0 = -0,035378 (relativa ~-10,2%);
Brier B1–B0 = +0,003484 e logloss +0,010776,
ou seja, B1 PIOROU as três métricas principais.
Mesmo com dois positivos adicionais nas
216 seleções territoriais, o ganho de recall
não compensa as outras perdas.
Bootstrap descritivo pareado por meses de
avaliação para GANHO Brier B0-B1:
IC95% [-0,006516, -0,000670] (negativo);
não é prova de validade fora de 2026.

## Conclusão e travas

**NÃO há evidência de ganho com o CVP parcial
da API Status no ensaio 2025→2026.**
Preservar este resultado negativo; não abrir
nova caça de arquiteturas nem adaptar GA a
2026 para perseguir AUC. Também NÃO concluir
que CVP OFICIAL COMPLETO não acrescentaria
sinal, pois nosso CVP representa uma parcela
não comprovada dos crimes reais. CVLI de 2026
também não foi reconciliado com estatística
oficial independente.

Esse teste é RETROSPECTIVO/EXPLORATÓRIO
(2026 já havia sido visto em outras
pesquisas CRTF), NÃO blind e NÃO apropriado
para aplicação operacional em tempo real.
Os escores não são percentuais de crimes
previstos. Não exportar ranking por bairro.

O teste automatizado modificou CVLI e CVP do
MÊS-ALVO setembro/2026 em memória e confirmou
que as features da previsão de setembro não
mudaram, somente a etiqueta do alvo.
Verificado também que B1 contém prefixo
exatamente igual ao B0 e quatro features novas.

Arquivos:
scripts/r619_status_2025_2026_scope_audit.py
scripts/r619_status_2026_refresh.py
scripts/r619_status_geocoding_audit.py
scripts/r619_belem_status_2025_2026_experiment.py
tests/test_r619_belem_status_2025_2026.py
data/runtime/research/r619_status_geo_readiness_2025_2026.json
data/runtime/research/r619_belem_status_2025train_2026eval.json

Sem misturar fontes, MySQL, AIS variável, geometrias
adaptativas, conector GitHub, push, deploy ou
abrir a coorte selada 2027B1.
