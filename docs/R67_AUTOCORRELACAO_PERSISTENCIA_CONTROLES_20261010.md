# CRTF R6.7 — Autocorrelação temporal, deriva e estabilidade do candidato global

**10/10/2026 | STI01 | Pesquisa isolada e retrospectiva.**
**DECISÃO: não promover o candidato R6.6; ele não resistiu à
calibração sob dependência temporal espacial forte.**

## Questão

R6.6 encontrou um único candidato global ligeiramente acima
de um limite estimado em nulos IID/Dirichlet phi75 e surto
municipal, após comparar K10/K15/K35 e três janelas.
Hipótese R6.7: compartilhar variação entre quinzenas pode
simular uma mudança persistente mesmo sem novo episódio
estrutural; dados mal classificados podem alterar a composição
observada sem qualquer mudança nas ocorrências verdadeiras.

Referências científicas relevantes:
- Zheng & Chen (2017), Dirichlet ARMA para dados composicionais:
  https://www.sciencedirect.com/science/article/pii/S0047259X17301781
- Katz (2026), Dirichlet ARMA com deslocamento direcional e
  mudança gradual/intervenção:
  https://www.sciencedirect.com/science/article/pii/S0169207026000592
- Kirch (2007), block permutation para mudança com dados dependentes:
  https://www.sciencedirect.com/science/article/pii/S0378375806002825
- Modelos multinomiais logistic-normais dinâmicos:
  https://pmc.ncbi.nlm.nih.gov/articles/PMC12774479/

**O piloto NÃO implementa esses métodos matemáticos integralmente.**
Ele simula autocorrelação de participações e calibra o R6.6 com
as mesmas estatísticas G²/(K-1). É um teste de estresse,
não uma implementação nem validação de DARMA, MCMC ou bootstrap
por blocos aplicado às observações reais.

## Desenho e proibições

Dados SSPDS CVLI verificados 2023=737, 2024=834,
2025=743, 2026=168. Geometria K35 exclusivamente 2023,
projetada em K10/K15 aninhados; participação 2023 usada
como média do gerador de cenários. φ75 veio da grade
exploratória em 2023 no R6.5, NÃO é parâmetro universal.

O escore do R6.6 permanece G²/(K−1), com máximo
sobre 35/15/10 regiões, históricos 168d e janelas
28/56/84d, cutoffs de 14d, horizonte de calibração
64 quinzenas.

Nulos moderados com 120 séries por tipo:
- Dirichlet multinomial phi75 em participações constantes;
- surto municipal de 1,8x com mesma participação média;
- estado latente log-normal autoregressivo AR(1) com
  rho=.75 e desvio padrão estacionário .35,
  seguido de Dirichlet phi75 e multinomial.
Maior dos percentis 95 por tipo usado como limiar,
sem usar 2025/26 para ajuste.

Desafios em 60 séries sintéticas independentes por tipo:
autocorrelação moderada, deriva gradual da macroárea
até 1,5x ao longo de 40 quinzenas, mudança de registro
reclassificando 18% dos eventos em uma categoria a
partir de uma data artificial, e choques abruptos
macrorregionais ascendentes/descendentes.

**A deriva real de composição e o erro de registro não são
'nulos estacionários'.** Nenhum algoritmo que observa apenas
uma matriz de contagens consegue distinguir sem metadados
uma mudança legítima na composição observada de alteração
por qualidade de registro. Um alarme desses cenários não
provaria nova dinâmica criminal.

## Primeira rodada: AR1 moderado

| Limite R6.6 original | R6.7 AR1 moderado |
|---:|---:|
| 5,28603 | 5,442958 |

No cenário AR1 moderado sem mudança estrutural, ambos
sinalizaram 6/60 trajetórias; a autocorrelação mediana
da participação macrorregional observada foi apenas
**0,0286** apesar de rho latente=.75. Isso é evidência
de que o primeiro cenário não estressou bastante a
persistência VISTA nas contagens raras.

Outras observações da rodada moderada:
- Ruptura abrupta positiva macro sob AR1 moderado:
  R6.6 15/60 detecções e R6.7 13/60,
  atraso mediano condicional de 84 dias.
- Queda abrupta sob AR1 moderado:
  R6.6 13/60 e R6.7 12/60 tiveram alarmes posteriores
  (estes são alarmes GLOBAIS, não direção classificada).
- Deriva espacial lenta 1,5x e deslocamento de classificação
  de 18% de uma categoria: 0/60 alarmes cada,
  o que NÃO prova resistência universal a deriva ou erro.
- No real, max escore 5,761785: um candidato persistia,
  em comparação com 5,442958.

## Segundo teste de estresse: persistência temporal COERENTE forte

A observação fraca do AR1 moderado motivou um teste ADICIONAL
depois de vistos os resultados acima. Portanto esta
comparação é **EXPLORATÓRIA/PÓS-HOC**, não pré-registrada.
Não foi ajustada com rótulos ou métricas de 2025/26;
parâmetros são hipótese externa forte escolhida para
testar sensibilidade, não para recuperar acurácia.

Um efeito comum de macroárea, em log-odds, AR1 com
rho=.90 e desvio estacionário .85, aplicado às células
da mesma super-região, mais Dirichlet phi75.
A correlação lag1 mediana VISÍVEL nas contagens ficou
**0,4331** na calibração de 128 trajetórias, e 0,4717
na avaliação de 80 trajetórias independentes.

O percentil 95 do MÁXIMO global nessas séries
foi **9,413075**, muito acima de 5,442958.
Novo corte apenas para esta análise de sensibilidade:
max(5,442958,9,413075)=9,413075.

| Resultado da simulação (80 séries) | R6.6 | R6.7 moderado | R6.7 persistência forte |
|---|---:|---:|---:|
| Falsos alarmes no nulo coerente forte | 38 | 34 | 4 |
| Choque positivo macro, AR1 moderado | 21 | 17 | 0 |
| Choque negativo macro, AR1 moderado | 15 tiveram algum alerta | 12 tiveram algum alerta | 0 |

No último cenário de queda, 14/80 sob R6.6 e
11/80 sob R6.7 moderado tiveram detecções
DEPOIS do onset; os valores acima são séries
com algum alarme, podendo ocorrer pré-onset.

**A robustez temporal custa toda a sensibilidade
neste experimento específico.** Importante: os
dois cenários com choque abrupto usam AR1 moderado,
enquanto o nulo forte tem efeito coerente comum;
a comparação foi desenhada como avaliação adversarial
de conservadorismo, não como estimação da potência
de um teste ótimo sob um processo verdadeiro conhecido.

## Revisão do candidato de 2024–2026

Somente blocos completos, 60 quinzenas,
01/01/2024 a 20/04/2026 exclusivo, 1.675
CVLI SSPDS legítimos. Escore global máximo
continua **5,761785**, que:
- SUPERA o antigo limiar R6.6 5,28603;
- SUPERA o primeiro R6.7 5,442958;
- NÃO SUPERA o stress R6.7 9,413075.

Assim, **zero candidatos sob persistência forte**.
Nenhum dos limiares valida de fato os regimes.
Também não temos verdade externa de início/fim
de mudança espacial para calcular acerto real.

A autocorrelação observada de participação
na macroárea histórica foi -0,1361, mas isso
não estima adequadamente a dependência de todas
as regiões ou dos vários intervalos históricos,
nem invalida o teste de estresse. Não calibrar
força da dependência em 2025/26 já inspecionados.

## Próxima etapa recomendada: R6.8

Reorientar para **estimar dependência real e incerteza
de medição em origem verificável sem contaminar
holdout futuro**, avaliando modelos de séries
composicionais dinâmicas (DARMA / logistic-normal
state space) e controles com block bootstrap.
Não começar por nova rodada que maximize
resultado em 2025/26. Selecione modelo e limiares
usando uma coorte de desenvolvimento separada,
registando hipóteses antes de olhar 2027B1.
Eventos de regime reais precisam de rótulos
independentes de fontes administrativas.

## Arquivos e limites

- src/crtf/temporal_nulls.py
- scripts/r67_temporal_null_audit.py
- scripts/r67_persistent_macro_stress.py
- tests/test_r67_temporal_nulls.py
- tests/test_r67_persistent_stress.py
- data/runtime/research/r67_*.json (agregados locais,
  ignorados no Git)
- sem alterações de dados fonte, API, mapas, app, MySQL,
  Screenshot, GitHub remoto, produção ou 2027B1.

**Conclusão do R6.7: um candidato global histórico
não é robusto a um nulo com forte persistência
espacial-temporal; a área global continua promissora
metodologicamente, mas sem evidência operacional.**
