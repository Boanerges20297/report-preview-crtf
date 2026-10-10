# R6.15 — Transferência metodológica do estudo de Belém para o CRTF

10/10/2026 | STI01 | Revisão do artigo e auditoria de viabilidade real.
Nenhum modelo treinado nesta rodada; nenhum dado de 2027 acessado.

## Decisão de pesquisa

SUSPENDER a disputa GA Voronoi versus colmeia, novas topologias e
os detectores de ruptura como alvo central. A pergunta que será
testada é simples e verificável:

**Crimes não letais anteriores acrescentam informação para
prever ocorrência de CVLI no próximo mês em bairros de Fortaleza,
além do histórico de CVLI no próprio bairro?**

Não é previsão de indivíduos nem hipótese de causalidade.

## Literatura primária: Pred2Town, Belém

Ribeiro, Meneses, Costa, Miranda & Alves,
Prediction of Homicides in Urban Centers: A Machine Learning Approach,
IntelliSys 2021, arXiv 2008.06979v4.
https://arxiv.org/pdf/2008.06979
https://github.com/josesousaribeiro/Pred2Town

De 507.065 boletins brutos, 453.932 após limpeza, autores
agregaram 2.004 linhas bairro×mês, 34 contagens de naturezas
criminais (incluindo homicídios anteriores), mês e um alvo
binário de homicídio no mês seguinte. A classe total foi
1.034 positiva e 970 negativa. Random Forest 76% ACC,
LGBM/XGB 75%; 11 algoritmos comparados.

**LIMITAÇÃO DECISIVA:** o split publicado foi 70/30
ALEATÓRIO E ESTRATIFICADO, preservando dados de todos
os anos nos dois conjuntos. Portanto 76% NÃO demonstra
generalização para um ano futuro ainda não visto.
O texto refere em páginas diferentes período 2016–2018
e 2016–2019, inconsistente. O desempenho foi obtido
com classes quase balanceadas, não 76% de homicídios
individuais localizados. Fonte: PDF, pp. 5–10.

## Reprodução de dados públicos feita no STI01

CSV público do Pred2Town baixado por HTTPS comum,
SEM CONECTOR GITHUB:
data/runtime/research/r615_public_belem.csv
2.004 linhas, 36 colunas, separador ponto-e-vírgula.
34 contagens de crimes + número do mês (1..12) + Class.
Contagem Class1=1.034, Class0=970.
**Ausentes colunas ano e bairro.** Logo, esse CSV
público isolado NÃO permite backtest cronológico
validado por ano; não inferir ano por ordem de linhas.
script: scripts/r615_belem_public_catalog.py.

## Auditoria do espelho de Fortaleza

Fonte espelho:
data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv
(129.319 linhas globais, Fortaleza 2023–25=60.339).
Na cidade: 2023=17.172, 2024=11.654, 2025=31.513
linhas, 55 rótulos distintos de tipo_evento.
Grupos totais: CVP=38.747, CRIME=17.056, CVLI=4.536.
Isso NÃO é uma base oficial completa de 55 tipos de crime.
A variação enorme de linhas/ano é compatível com
mudança de cobertura de fonte; NÃO inferir crime real.

O alvo CVLI SSPDS individual provenienciado separado
possui 2023=738, 2024=834, 2025=743, total **2.315**.
A diferença em relação aos 4.536 CVLIs do espelho
impede usar este último como truth label.
O CVP publicado e auditado SSPDS totaliza 2023=29.121,
2024=25.085, 2025=19.033 para Fortaleza, mas é
espacialmente agregado por AIS: NÃO imputar bairro.

Arquivo de auditoria ANÔNIMA:
data/runtime/research/r615_belem_feature_feasibility.json
Script: scripts/r615_belem_data_feasibility.py

## Protocolo único a executar DEPOIS de conciliar cobertura

**Unidade fixa:** bairro oficial × mês. Nada de GA
mutável ou AIS 2026 no alvo desta primeira etapa.

**Alvo futuro:** 1 se pelo menos um CVLI SSPDS
verificado ocorreu em bairro b no mês t+1, caso
contrário 0 SOMENTE se cobertura do resultado
naquele mês e bairro estiver comprovada.
Nunca converter falta de dado em classe zero.

**B0 obrigatório:** passado CVLI (mês anterior,
acumulado anterior de 3 meses) e calendário.
**B1 adicional:** exatamente mesmo modelo e
mesmo passado, acrescentando categorias
de crimes NÃO LETAIS comprovadamente
disponíveis em bairro×mês no período. Se CVP
estiver somente agregado por AIS ou município,
NÃO inventar sua distribuição por bairro.

**Modelo:** UM RandomForestClassifier regularizado
e parâmetros congelados após desenvolvimento.
Comparar B1 vs B0, sem torneio entre 11 redes.
Se desejado, comparar também taxa ingênua de
persistência como referência mínima.

**Validação:** rolling origin cronológico com
train < cutoff, features em t e y em t+1.
2023 desenvolvimento, 2024/25 somente
retrospectivo exploratório pois já inspecionados;
2026 parcial também inspecionado. 2027B1
holdout cego LACRADO até protocolo imutável
e autorização.

**Métricas primárias:** PR-AUC relativa à
prevalência real, Brier, log-loss e calibração;
secundárias: recall e falsos alarmes por
cota fixa de áreas×meses. Acurácia Belém
é descritiva e não comparável diretamente.
Critério de relevância proposto no R6.13:
ganho relativo pelo menos 10% de PR-AUC
sem piorar Brier/log-loss, confirmando
em coorte temporal inédita.

**GATE DE DADOS:** o B1 NÃO poderá ser
treinado/avaliado enquanto cobertura de
outros crimes por bairro e mês não for
auditada contra fonte oficial e houver
semântica estável de categorias ao longo
dos anos. É melhor uma hipótese não
testável com os dados disponíveis do que
um 90% inventado por zeros falsos.

## Próxima única entrega

Auditar continuidade mês×bairro de cada
categoria criminológica com proveniência
independente, eliminar duplicações,
alinhamento de datas e reconciliar
números com totais SSPDS por tipo.
Selecionar SOMENTE variáveis com cobertura
demonstrada e então executar B0 vs B1.

R6.9–R6.14 permanecem como estudos
auxiliares, NÃO são fonte de truth label.
Não publicar mapa de risco ou decisão
de patrulhamento. Sem push, deploy,
Screenshot, mexer no legado ou abrir 2027B1.
