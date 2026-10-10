# CRTF R6.9 — CVP local e vizinho como antecedente de CVLI

**10/10/2026 | execução real no STI01 | experimento exclusivamente de pesquisa.**

**DECISÃO:** o CVP oficial histórico completo foi localizado, conciliado
por AIS e cruzado com todos os 121 bairros IPLANFOR. No teste
de 2024, adicionar CVP de vizinhos melhorou muito o desvio de
previsão de QUANTIDADE de CVLI, mas isso NÃO generalizou em 2025.
Para identificar o crescimento de CVLI, o CVP PIOROU Average
Precision nos dois anos. **Não existe neste experimento sinal
espacial precursor suficientemente robusto; não foi detectada
ruptura real confirmada.**

## Pergunta científica

Existe aumento de CVP na região ou nos bairros/territórios
adjacentes que forneça informação adicional sobre o CVLI
do mês seguinte, após controlar o próprio CVLI observado,
efeitos sazonais e tendência municipal?

**Associação preditiva não é causalidade.** Um volume maior
de CVP pode refletir denúncias, intensidade de registro, áreas
mais frequentadas, mudanças de patrulhamento, economia,
sazonalidade e violência sem relação causal direta.

## Fonte oficial CVP integral — nova recuperação

Planilha pública oficial SSPDS:
https://www.ce.gov.br/sspds/estatisticas/
Arquivo local: data/raw/sspds_publicacoes/CVP_2009_a_2025.xlsx
Leitor OOXML streaming somente bibliotecas padrão de Python:
scripts/sspds/r69_cvp_ais_monthly_aggregate.py

Reprocessados **832.770 registros de ocorrências** dessa publicação
no estado, sendo **575.631 com município Fortaleza** ao longo de
todos os anos. A planilha tem os campos AIS, Município, Dia
da Semana, Data e Hora; NÃO possui coordenadas ou BAIRRO
para cada CVP. **Não converter artificialmente CVP da AIS em
CVP observado de um bairro individual.**

Totais oficiais exatos encontrados em Fortaleza:

| Ano | CVP em Fortaleza | AIS não identificada | Fração não localizada |
|---|---:|---:|---:|
| 2023 | 29.121 | 1.218 | 4,18% |
| 2024 | 25.085 | 1.003 | 4,00% |
| 2025 | 19.033 | 943 | 4,95% |

Os valores em AIS não identificada são preservados na
conciliação municipal, mas EXCLUÍDOS de variáveis locais
e de vizinhança. Não imputar sua localização.

Esta publicação resolve a lacuna de CONTAGENS MUNICIPAIS
e registros classificados por AIS em 2023–25; NÃO resolve
o problema dos eventos CVP individualizados
georreferenciados no banco legado.

## Reconciliação histórica de AIS

A mesma área recebia na publicação de 2024/25 um código
AIS 1 a 10, mas o XLSX atual grava códigos:
05,06,08,16,17,18,19,20,21,22.

Foi proibido igualar números de códigos sem confirmar
os BAIRROS/MESES correspondentes. Fontes verificadas:

- 2024 PDF histórico AIS:
  https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2024/02/CVP_AIS.pdf
- 2025 PDF histórico AIS:
  https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2025/09/CVP_AIS.pdf
- Publicação SSPDS com membros dos bairros AIS:
  https://www.ce.gov.br/sspds/ais/

Controles independentes da identidade por mês:
- Janeiro/2024 XLSX AIS08=153; PDF histórico AIS1=153.
- Janeiro/2025 XLSX AIS08=108; PDF histórico AIS1=108.
- Janeiro/2025 XLSX AIS16=163; PDF histórico AIS3=163.
- Janeiro/2025 XLSX AIS05=111; PDF histórico AIS4=111.

Assim, foi construída uma correspondência EXPLÍCITA
de 2023–2025 por lista de bairros, e não por número
histórico de AIS; 2026 foi EXCLUÍDO porque sua divisão
AIS sofreu alterações e requer outra matriz versionada.
A comparação mensal 2023-25 pressupõe identidade
territorial retroagregada nos códigos atuais: verificar
metadados de versionamento originais antes de elevar
o piloto a resultado confirmatório.

## CVLI com proveniência, e topologia

CVLI por bairro: eventos com proveniência individual
dados_status_json em
data/raw/sspds_cvli_cvp_verificados.csv.
Contagens usadas 2023=738, 2024=834, 2025=743
(o valor 737 de outros pilotos R6.2–R6.8 decorre
do respectivo filtro geoespacial, não usar séries
como se fossem sempre o mesmo numerador).

Os nomes dos 121 bairros foram conciliados sem
imputação automática de bairros não identificados.
A geometria de 121 polígonos IPLANFOR, unida
explicitamente nas 10 áreas correspondentes,
gerou um grafo de fronteiras compartilhadas
com pelo menos 50m, **18 pares de áreas vizinhas**,
zero áreas isoladas. Nem facções nem AIS administrativas
foram usadas para inferir ligação de contágio.
Essas AIS são apenas uma malha EXPERIMENTAL
fixada para sincronizar fontes oficiais.

## Protocolo comparativo temporal

A amostra é um painel área×mês de 10 áreas, 2023–25.
Alvo de previsão principal: CONTAGEM CVLI no mês t.
Features são calculadas EXCLUSIVAMENTE a partir de
meses anteriores t−1, t−2, t−3, comparando CVP
recentes com três meses anteriores a estes.
Controle de CVLI por atraso de 1 e acumulado 3 meses,
ano/tendência, mês/sazonalidade, efeitos das 10 áreas
e CVLI municipal passado.

Quatro braços FIXADOS sem leitura de resultados teste:
- M0: histórico CVLI + tempo + região.
- M1: M0 + CVP total das 10 áreas no município,
  excluindo categoria AIS desconhecida.
- M2: M1 + CVP da própria área, volume passado
  e variação nos meses anteriores.
- M3: M2 + CVP médio das áreas geograficamente
  vizinhas, volume passado e variação comparada
  a meses anteriores.

PoissonRegressor regularizado alpha=0,1,
mesmas épocas, mesmos parâmetros de regularização
em todos os braços; StandardScaler ajustado
APENAS ao conjunto de treino. Para testar 2024:
treino julho–dezembro de 2023=60 área-meses;
teste jan–dez 2024=120 área-meses. Para testar
2025: treino julho 2023–dezembro 2024=180
área-meses, teste jan–dez 2025=120 área-meses.
**2024/25 JÁ foram examinados em outros passos do
CRTF: esta não é validação cega.**

Alvo SECUNDÁRIO heurístico de aumento de CVLI
é quando contagem t supera um limiar fixado a
partir da média dos últimos três meses, mínimo
duas ocorrências; não é episódio nem regime
real independentemente confirmado. Sua métrica
é Average Precision (AP), calculada pela cauda
Poisson de cada previsão. Não interpretar AP
como probabilidade calibrada de ruptura real.

## Resultados em 2024 e 2025

Menor desvio de Poisson = melhor previsão média
de volume condicional às informações já disponíveis.

| Método | Desvio 2024 | Desvio 2025 | AP aumento 2024 | AP aumento 2025 |
|---|---:|---:|---:|---:|
| M0 CVLI apenas | 7,367755 | **2,056214** | **0,498604** | **0,331085** |
| M1 +CVP cidade | 5,629760 | 2,129233 | 0,436085 | 0,262250 |
| M2 +CVP local | 5,607722 | 2,072313 | 0,451692 | 0,260517 |
| M3 +CVP vizinhos | **3,213082** | 2,137073 | 0,207708 | 0,259442 |

2024: 834 CVLI, proxy de aumento positivo 17/120
área-meses; desenvolvimento com só 60 área-meses
induz alta incerteza do modelo de referência,
possivelmente explicando parte do grande ganho
de 2024. 2025: 743 CVLI, proxies positivos
14/120 área-meses, maior amostra desenvolvimento,
nenhum CVP recupera ganho no erro principal.
A AP piora COM CVP nos dois anos.
Não selecionar 2024 favorável omitindo 2025 negativo.

### Efeito incremental específico do CVP e da vizinhança

Deltas positivos = desvio Poisson MENOR ao acrescentar
cada grupo de variáveis ao braço anterior. Intervalos
pareados exploratórios por bootstrap circular de
3 meses (2000 resamples sobre resíduos já previstos):

| Adição | Ganho 2024 / intervalo95% | Ganho 2025 / intervalo95% |
|---|---|---|
| M1−M0 CVP cidade | +1,737995 [0,521323;3,164837] | −0,073019 [−0,168709;0,014938] |
| M2−M1 CVP local | +0,022037 [−0,077849;0,126430] | +0,056920 [−0,089443;0,191319] |
| M3−M2 CVP vizinhos | **+2,394640 [0,791730;4,123149]** | **−0,064761 [−0,288143;0,114081]** |

**Interpretação:** o aparente efeito espacial do
CVP vizinho em 2024 NÃO generalizou para 2025.
Este bootstrap não re-ajusta os modelos durante
a reamostragem e os anos foram examinados
antes; não declarar significância confirmatória.

### Placebo de geografia

Em 2025, reexecutado M3 com 48 grafos
obtidos da PERMUTAÇÃO dos identificadores
da vizinhança oficial. Resultado:
desvio geografia verdadeira **2,137073**;
mediana placebo **2,110523**;
melhor placebo **2,018383**.
**28/48 topologias falsas tiveram desempenho
melhor** que a topologia real.
Sem evidência de vantagem consistente das
arestas de contiguidade; a permutação não
preserva obrigatoriamente o mesmo grau por
AIS real, por isso é controle negativo, não
teste formal de p-valor.

## O que NÃO podemos afirmar

- Que CVP foi a causa de um aumento de CVLI.
- Que CVP adjacente antecipou uma ruptura
  de regime definida externamente (não
  existem rótulos reais independentes).
- Que uma AIS específica exige policiamento,
  intensidade de patrulhamento ou alocação.
- Que ausência de geolocalização equivale
  à ausência de roubo, especialmente nos
  4–5% sem AIS.
- Que o resultado de 2024 deve ser escolhido
  após observar resultados contraditórios
  de 2025.
- Que CVP em AIS possa ser redistribuído a
  bairros/vizinhos individuais sem informação
  adicional da SSPDS.

## Próxima hipótese: R6.10

Dados oficiais XLSX têm data diária e AIS;
portanto é possível projetar testes
não operacionais de aumento de CVLI em
14/30/60 dias na mesma malha versionada,
com placebo temporal e múltiplas janelas
sem vazamento. Porém 2025 já inspecionado,
e 2026 exige harmonização documentada.
A pesquisa precisa de evento independente
de início/fim de regime e de futura
coorte para validação cega.
Não adicionar mais modelos só para
maximizar o desempenho em 2024.

## Artefatos executados

- scripts/sspds/r69_cvp_ais_monthly_aggregate.py
- src/crtf/cvp_historical_crosswalk.py
- scripts/r69_cvp_neighbor_incremental_benchmark.py
- scripts/r69_direct_cvp_increments.py
- tests/test_r69_cvp_neighbor_benchmark.py
- data/runtime/research/r69_*.json, TODOS ignorados no Git;
  sem registros de pessoas nem ranking AIS exportados.

**Somente STI01 Remote; sem GitHub conector, push,
upload operacional, banco, Screenshot, deploy, 2026
como validação e holdout cego de 2027B1.**
