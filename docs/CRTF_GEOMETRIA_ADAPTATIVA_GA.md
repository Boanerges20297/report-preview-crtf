# CRTF — geometria adaptativa com Algoritmo Genético (estudo inicial)

## Decisão científica

A geometria NÃO precisa ficar congelada permanentemente.

A geometria G_t é congelada somente para uma janela de avaliação
prospectiva: uma vez tomada a decisão em t, seu resultado não pode
ser recalculado com dados posteriores. Para o período t+1, podemos
propor uma nova geometria G_t+1 após avaliar necessidade, ganho e
consequências de reatribuição dos territórios.

O produto científico segue usando ARTE / simulated annealing como
linha da dissertação. Este novo GA é um **prototipo experimental
diferente do GA-35 histórico** (que teve resultados negativos).
Não representa validação automática nem substituição de ARTE.

## Proposta implementada

Arquivo: src/crtf/arte/adaptive_ga.py

- Otimiza centroids ARTE candidatos por população, elitismo,
  cruzamento e mutação, com seed e política reproduzíveis.
- Evolui a partir da geometria G_t preservando IDs A01..A35.
- Não permite movimentação superior a 0,8 km por centroide na versão.
- Só aceita candidatos dentro do polígono municipal IBGE.
- Limita a 15% a reatribuição espacial de eventos conhecidos.
- Usa como fitness a função temporal de estados do ARTE já existente,
  descontando a movimentação e a troca de território.
- Exige pelo menos 0,005 de melhoria relativa à função ajustada.
- Aceitar o gate de treinamento gera APENAS uma proposta; não publica
  nem grava a geometria ativa. O modelo pode recusar atualização.
- A otimização só lê eventos anteriores ou iguais ao cutoff escolhido,
  com teste automatizado de adição de eventos futuros.
- A correspondência espacial exata entre polígonos de versões distintas
  ainda precisa de uma crosswalk de sobreposição; centros com índice
  estável não bastam para relatórios longitudinais.

## Primeiro ensaio retrospectivo

Script: scripts/estudar_adaptacao_ga.py
Fonte: data/raw/sspds_cvli_cvp_verificados.csv (CVLI Fortaleza),
sem dados individuais no relatório.
Desenvolvimento do controle fixo: 2023 e 2024, pois 2022 não está
reconstruído na fonte oficial comprovada.
Momento de decisão: 2025-08-31T23:59:59.
Diagnóstico posterior: quadrimestre set–dez/2025, D60 -> D120.
Controle: KMeans-35 2023–24, não ARTE congelado da dissertação.

GA 8 indivíduos, 4 gerações, semente 42, deslocamento máximo
0,8 km, penalizações por alteração espacial. Valores do primeiro
ensaio no arquivo ignorado data/runtime/research/adaptive_ga_pilot_2025q3.json.

| Indicador | Fixo | GA adaptativo |
|---|---:|---:|
| Fitness histórico ARTE | 0,698778 | 0,707571 |
| AUC D60 para criticidade final D120 | 0,97436 | 0,97009 |
| Capture@20% | 0,77778 | 0,77778 |

Melhoria ajustada de treino +0,007362. Movimento médio 0,0464 km
e 0,00907 da atribuição espacial histórica alterada.

**Conclusão**: a busca evolutiva é tecnicamente factível e melhorou
a função de treino, mas NÃO demonstrou superioridade temporal posterior.
AUC ligeiramente menor e Capture empatado, no único quadrimestre.
Sem promoção. O GA ainda não é um modelo de previsão validado.

O alvo "crítico" é definido a partir dos ranks de cada geografia;
por isso a AUC de duas regionalizações não significa exatamente
o mesmo conjunto de rótulos. Esta é uma limitação central.
2025 já foi inspecionado anteriormente; não é um holdout cego.

## Próximos experimentos obrigatórios

1. Conciliar dados de 2022 e 2026 com os registros SSPDS.
2. Replicar GA e ARTE com períodos pré-registrados e parâmetros
   escolhidos SEM olhar o resultado da janela futura.
3. Separar reconhecimento de transições, previsão futura e
   intensidade absoluta, com comparação por alvo comum externo.
4. Medir vários cutoffs D14/D30/D60 e janelas verdadeiramente futuras,
   por GA, ARTE fixo, ARTE adaptativo e 121 bairros.
5. Penalizar mudanças que parecem ganho apenas porque redesenham
   a malha. Criar crosswalk de interseção dos polígonos para acompanhar
   territórios entre versões.
6. Definir estabilidade mínima e controles negativos para garantir
   que GA não só explore ruído num processo raro como CVLI.
7. Somente após validação, discutir cadência de retreinamento e
   transição G_t -> G_t+1 em produção, com rollback e transparência.

**Nenhuma geometria operacional foi trocada e nenhuma publicação remota,
mensagem Telegram ou escrita no MySQL foi realizada.**
