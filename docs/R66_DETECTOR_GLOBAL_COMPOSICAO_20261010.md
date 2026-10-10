# R6.6 — Detector global da distribuição territorial, 10/10/2026

**STI01, estudo local retrospectivo. Resultado: sinal experimental limitado,
SEM detector de regime validado, SEM previsão operacional.**

## Por que inverter a investigação?

R6.2 detectou apenas candidatos observacionais a transições.
R6.3 rankeou proxies temporais pouco confiáveis. R6.4 BOCPD e
R6.5 screening local multiescala tiveram sensibilidade baixa.
R6.6 começa com UMA pergunta global: a composição da distribuição
municipal de CVLIs mudou? Apenas depois considera regiões que
contribuíram para a discrepância. Nunca confunde contagem crescente
na cidade inteira com redistribuição espacial comprovada.

Fundamentação relacionada:
- Jung et al., 'A spatial scan statistic for multinomial data':
  https://pmc.ncbi.nlm.nih.gov/articles/PMC4147837/
- Fan e Lu, 'An online Bayesian approach to change-point detection
  for categorical data', 2020:
  https://www.sciencedirect.com/science/article/pii/S0950705120301842
- Trabalho sobre mudança comum em séries categóricas com calibração
  de Monte Carlo: https://www.sciencedirect.com/science/article/pii/S0925231221001338

**Importante:** o código R6.6 usa GLR multinomial de duas amostras,
com normalização por graus de liberdade e calibração por simulação.
NÃO implementa o Bayes factor Dirichlet-multinomial integral do artigo
e NÃO possui garantia de teste sequencial distribuicional livre.

## Modelo e dados

Fonte original CVLI SSPDS verificada: 2023=737, 2024=834,
2025=743 e 2026=168. Excluídos 2022 candidato, facções,
registros pós-2026B1 e holdout 2027B1.

Construção geográfica: KMeans35 fixo com 2023 SOMENTE, mesma base
dos R6.2–R6.5; mais 10 e 15 **super-regiões aninhadas**, cada uma
união determinística de células da malha K35 de 2023, ajustadas
por KMeans ponderado pelas contagens DE 2023. NÃO equivale a novas
geometrias GA nem a reestimação livre de KMeans diretamente para
K10/K15. Crosswalk entre malhas conserva exatamente as contagens.

Séries de observação: blocos completos não sobrepostos de 14 dias.
Para cada cutoff, compara 168 dias anteriores a 28, 56 ou 84 dias
imediatamente anteriores à data; nunca usa fatos posteriores.
A razão de verossimilhança (GLR) multinomial mede discrepância da
participação de cada grupo no conjunto municipal, não contágio
criminal nem risco individual.

**Erro identificado e corrigido durante R6.6:**
o GLR bruto aumenta ou permanece igual quando subdividimos uma
malha aninhada (maior K ganha capacidade para ajustar flutuações).
Essa comparação privilegiava K35 automaticamente, sem valor
científico. Corrigimos usando G²/(K-1), uma estatística
normalizada pela quantidade de parâmetros livres, e
recalibramos a estatística MÁXIMA em todas as malhas,
escalas e inspeções sequenciais. Isso não prova igualdade
de poder entre malhas: a ablação individual é obrigatória.

**Segundo erro encontrado e corrigido:**
a calibração sob nulo estacionário sem mudança no total municipal
falhava no cenário de aumento geral da cidade. Versão final inclui
simulações nulas SEM mudança territorial sob três condições:
multinomial IID, multinomial com heterogeneidade territorial
Dirichlet φ=75 e surto municipal de 1,8× com mesma composição,
mais heterogeneidade φ75. Usa maior dos três quantis 95%
das trajetórias inteiras, não mistura quantis nem escolhe um K
com dados posteriores. TOTAL: 96 trajetórias por condição,
288 para os limiares principais. Também se recalibrou
separadamente o R6.5 de comparação sob a mesma matriz
temporal de 64 quinzenas e mesma família de nulos.

φ=75 é valor de trabalho calculado com 2023H2 nos experimentos
R6.5, e não parâmetro universal ou confirmado de variabilidade.
Toda interpretação de p/FWER é restrita a esse simulador com
horizonte FIXO de 64 quinzenas (896 dias); testes futuros
fora desse horizonte exigem nova calibração. Não foi
testada autocorrelação temporal e deriva estrutural lenta.

## Resultado do detector global multirresolução

Limiar global calibrado: **5,28603**, para G²/(K-1).
Limiar R6.5 local recalibrado no mesmo protocolo: 9,35082.

Avaliação por cenário: 40 trajetórias sintéticas INDEPENDENTES
das de calibração, início de mudança conhecido na quinzena 32.

| Cenário | Detecção após mudança GLOBAL | Detecção após mudança LOCAL | Falsos alarmes globais |
|---|---:|---:|---:|
| Estacionário IID | não se aplica | não se aplica | 0/40 séries |
| Estacionário φ75 | não se aplica | não se aplica | 0/40 séries |
| Surto municipal puro + φ75 | não se aplica | não se aplica | 4/40 séries |
| Nulo sob estresse φ35 | não se aplica | não se aplica | 4/40 séries |
| Uma região ↑3× | 0/40 | 1/40 | nenhum antes do início |
| Uma macroárea ↑2,5×, IID | 1/40 | 0/40 | nenhum antes do início |
| Uma macroárea ↓70%, IID | 0/40 | 0/40 | nenhum antes do início |
| Uma macroárea ↑2,5× sob φ75 | **8/40** | 0/40 | 1 episódio antes do início |

O global conseguiu ganhar do local no caso de mudança coerente
em área MAIOR sob φ75, mas **20% de sensibilidade é baixo**.
O atraso mediano condicional nesses oito casos foi **63 dias**.
Não podemos garantir que o limite de 5% FWER sintético
generalize, e 4/40 séries com alarme falso no surto urbano
ilustram o risco. Não declarar vitória metodológica.

## Ablação K10 vs K15 vs K35

As mesmas trajetórias, mesmos três cenários nulos para
calibração; cada K recebe seu próprio limiar para o máximo
sobre escalas e cutoffs (nenhum limiar é escolhido em 2025).

| Malha isolada | Limiar G²/(K-1) | Detectou macro ↑2,5× + φ75 |
|---|---:|---:|
| K10 | 5,28603 | 8/40 |
| K15 | 4,36615 | 4/40 |
| K35 | 3,15706 | 1/40 |

Esses braços isolados são **diagnóstico** e não autorizam
selecionar K10 depois de ver 2025/26. O detector combinado
já corrige a busca sobre todos os K. A melhora em K10
pode indicar agregação efetiva de eventos raros; também
reduz precisão territorial e pode mascarar diferenças
internas ou introduzir efeito MAUP.

## Releitura dos CVLIs autênticos

Foram usados 60 blocos completos de 14d, 01/01/2024 até
20/04/2026 exclusivo, total **1.675 CVLIs** nessa janela.
O detector R6.6 combinado produziu **UM único candidato
de redistribuição espacial**, vencedor K10. A estatística
máxima foi **5,7618**, apenas acima do limite 5,2860;
não é prova de mudança real, não tem confirmação externa,
data oficial de início ou p operacional validado.

Na ablação individual real: K10 teve 1 candidato,
K15=0 e K35=0. O R6.5 local recalibrado com mesmo horizonte
teve 0 candidatos. **Não reportar locais, geometrias ou
prioridades territoriais.**

## Verificações e próximos passos

- Testes da GLR: sem mudança de proporções G²=0 mesmo com
  dobro de CVLI da cidade; realocação de composição produz
  G² positivo; resultado invariável à ordenação de categorias.
- Coarsening K35→K15/K10 conserva CVLI por bloco e em total;
  testes de futuro invisível e emissão de contribuição
  APENAS após sinal global qualificado.
- Alerta global agrupa inspeções próximas para não chamar
  repetição do mesmo candidato de novos regimes.
- Nenhuma geolocalização/região crítica é exportada em JSON.

**R6.7 sugerido:** validação dos achados globais com
nulo temporal autocorrelacionado e variação de qualidade
de geocódigo; testes multiescala não apenas locais;
eventos de onset independentes de detector; e
ensaios de resolução de geometria controlada GA com
crosswalk estável. Um detector global não informa
automaticamente qual área deve receber atenção.

## Arquivos

- src/crtf/global_composition.py
- scripts/r66_global_composition_audit.py
- scripts/r66_K_ablation.py
- tests/test_r66_global_composition.py
- data/runtime/research/r66_*.json, arquivos agregados
  PRIVADOS, ignorados no Git.

Sem GitHub conector, push, publicação, MySQL, Screenshot,
produção, ativação de score, exposição de localização,
ou abertura do holdout cego 2027B1.
