# CRTF — genética adaptativa, avaliação multiquadrimestral (10/10/2026)

## Objetivo

Comparar a proposta evolutiva G_t -> G_t+1 com uma malha fixa,
SEM alterar os resultados científicos da SuperTese ou o produto operacional.
A decisão adaptativa acontece ao final do quadrimestre anterior e usa
SOMENTE eventos conhecidos até aquela data. A avaliação usa eventos FUTUROS.

Script reprodutível: scripts/avaliar_ga_walkforward.py
Saída ignorada pelo Git: data/runtime/research/ga_walkforward_2025_2026.json
Fonte: data/raw/sspds_cvli_cvp_verificados.csv
Fingerprint SHA-256: f6e59b022e92eceaaacc48c73a313b0d4875280a019fb4ce1e6b003db9b08ce4

## Contrato predefinido

- Apenas CVLI comprovado da SSPDS com coordenadas em Fortaleza.
- 2.482 CVLI com geolocalização válida carregados pelo motor, cobrindo
  2023–jul/2026 (a base comprovada tem 738 CVLI em 2023, mas o
  filtro geográfico do motor inclui 737; preservar a distinção).
- KMeans-35 fixo ajustado SOMENTE com 2023–2024 (controle, não ARTE
  científico da dissertação); 35 centróides sempre dentro do IBGE.
- GA com 8 indivíduos, 4 gerações, elitismo 2, mutação e crossover.
  Sementes 7, 19 e 42; ganho mínimo ajustado 0,005; deslocamento
  máximo 0,8 km por centroide em cada atualização; reatribuição
  histórica máxima 15%; penalidades 0,02 movimento e 0,03 churn.
- Simulação SEQUENCIAL: caso aceito, a proposta é G_{t+1};
  caso recusada, mantém G_t. NÃO usa a avaliação futura para aceitar.
- Quatro quadrimestres **completos**: 2025B1 (jan–abr), 2025B2
  (mai–ago), 2025B3 (set–dez), 2026B1 (jan–abr). B significa
  quadrimestre, não trimestre civil. Excluídos 2026B2 e B3:
  SSPDS espelhada com JSON está incompleta desde agosto/2026.
- Checkpoints D14, D30 e D60 em cada quadrimestre.
- Para cada checkpoint, alvo EXTERNO comum às duas geometrias:
  quantidade futura de CVLIs até o fim do quadrimestre em cada
  um dos mesmos 121 bairros oficiais de Fortaleza. Os eventos
  futuros nunca entram na otimização do GA nem no ranking previsto.
- Predictor: rank da contagem territorial desde começo do
  quadrimestre até checkpoint, projetado no centro representativo
  do bairro oficial; empates usam contagem observada dos 90 dias
  anteriores ao checkpoint. Comparador adicional: ranking simples
  das contagens anteriores dos 90 dias por bairro.
- Métrica principal descritiva: fração de CVLIs FUTUROS capturados
  pelos 25 bairros (20% arredondado acima) melhor priorizados.
  AUC binária secundária: bairro com >=1 CVLI futuro.
- Não tratar as 36 avaliações (3 seeds x 4 períodos x 3 marcos)
  como 36 amostras independentes: checkpoints e seeds compartilham
  eventos; apenas QUATRO períodos distintos.

## Resultados exploratórios

| Semente | Mudanças aceitas / 4 | Abstenções / 4 | Capture@20% fixo | GA evolutivo | Histórico 90d | AUC fixo | AUC GA |
|---|---:|---:|---:|---:|---:|---:|---:|
| 7 | 2 | 2 | 42,725% | 41,986% | 51,038% | 0,60597 | 0,60637 |
| 19 | 4 | 0 | 42,725% | 41,200% | 51,038% | 0,60597 | 0,61333 |
| 42 | 3 | 1 | 42,725% | 41,384% | 51,038% | 0,60597 | 0,60398 |

Média aritmética dos 12 (4 períodos x 3 checkpoints) diagnósticos
POR SEMENTE; não estimar p-valores tratando esses checkpoints como
experimentos independentes.

Os ganhos na função objetivo do treino NÃO se reproduziram como
ganhos no Capture@20% posterior, nem venceram o controle simples de
frequência dos últimos 90 dias. Não promover a produção.

## Sensibilidade da regra de atualização (não otimização post-hoc)

Sob **um gate conservador alternativo** de ganho mínimo 0,030,
com semente 42 e os mesmos períodos, o GA recusou as quatro
atualizações e manteve os 42,725% do controle fixo.
Isto confirma implementação da ABSTENÇÃO, mas não valida esse
limiar como ótimo: foi verificado após observar dados históricos.

## Limitações relevantes

- 2022 canônico ainda ausente e 2026 ago/set não conciliados no espelho.
- 2025/2026 já foram analisados anteriormente; não há holdout
  completamente cego. Os dados 2026 pós-julho permanecem ausentes.
- O alvo aqui é evento futuro por BAIRRO, não transição de estado
  CRTF nem probabilidade calibrada por região; as comparações de
  transições e inércia continuam pendentes.
- O controle de treino é KMeans-35 fixo, não a geometria ARTE
  canônica da tese; é necessário comparar ambos.
- Um bairro é associado a uma região ARTE pelo ponto representativo;
  em uma mudança de geometria isso precisa de uma matriz de
  sobreposição espacial versão G_t/G_t+1, não apenas mesmo rótulo A01.
- Poucos quadrimestres completos e eventos esparsos; efeitos
  por seed/checkpoint não suportam inferência generalizável.

## Conclusão e próxima hipótese

GA evolutivo ADAPTA a geometria com controle causal e pode abstê-la,
mas nesta avaliação NÃO melhora a concentração futura de CVLI.
Próximo passo **não é afrouxar o gate para melhorar o número**:
preservar esse controle negativo e testar a hipótese original da
SuperTese de que a vantagem do ARTE está na MEMÓRIA e na
OBSERVABILIDADE das transições territoriais, com crosswalk,
mesmos rótulos/territórios comparáveis e testes estatísticos.
Somente com evidência robusta testar um modelo probabilístico
separado para forecasting.

Nenhuma geometria foi ativada; MySQL, Telegram, screenshot e Git
remoto não foram modificados.
