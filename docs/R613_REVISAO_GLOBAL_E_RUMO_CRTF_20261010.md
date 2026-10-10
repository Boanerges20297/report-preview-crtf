# CRTF — R6.13: revisão internacional e decisão de rumo da dissertação

**10/10/2026 | Revisão bibliográfica e decisão de pesquisa (NÃO é resultado experimental).**

## Decisão executiva

**PIVOTAR:** sair da corrida de detectores estatísticos para um objetivo
empírico simples, verificável e mais próximo da literatura internacional:
**prever a presença e o número de CVLIs na PRÓXIMA janela temporal
em territórios matemáticos de Fortaleza**, com CVP como variável
antecedente OPCIONAL e validação por dados realmente posteriores.
Os regimes tornam-se interpretação exploratória/secundária e
NÃO o alvo primário da dissertação. Não acrescentar arquiteturas
até um teste forte dessa pergunta.

Título provisório:
**Além dos hotspots: previsão probabilística temporal de violência letal
com interação espacial adaptativa e sinais criminais antecedentes.**

Pergunta:
**CVP local/vizinho e interações espaço-temporais conseguem melhorar
a previsão futura de CVLI em relação ao seu próprio passado, sob uma
malha matemática evolutiva validada por comparação territorial?**

Não copiar porcentagens de "acurácia" de artigos de classificação
de tipos de crime para previsão de homicídio raro. AUC-ROC é
estatística discriminativa, NÃO porcentagem de CVLIs acertados.

## Artigos internacionais consultados (fontes primárias)

### 1. EUA — Chicago, 2022, alto impacto

Rotaru, Huang, Li, Evans, Chattopadhyay,
*Event-level prediction of urban crime reveals a signature of
enforcement bias in US cities*, **Nature Human Behaviour 6:1056–1068**
(2022). DOI **10.1038/s41562-022-01372-0**.
https://www.nature.com/articles/s41562-022-01372-0

Método: inferência estocástica da dependência espaço-temporal,
rede de Granger/Cynet, usando registros de crimes violentos e
patrimoniais. Alvo: incidência por SEMANA em células de
aproximadamente **1.000 ft / 305 m**; oito cidades.
Resultado do artigo: **AUC-ROC média ~0,90 em Chicago**.
NÃO foi "90% dos homicídios previstos corretamente".
Há um sistema de código público dos autores:
https://github.com/zeroknowledgediscovery/Cynet
O README informa dependência de ferramentas nativas
xGenESeSS/cynet/flexroc; avaliar compatibilidade antes
de executar localmente. Não é obrigatório instalar,
nem substituir por módulo rebatizado "Cynet" sem validação.

Lição: estabelecer unidade território×tempo e previsão
probabilística ANTES de buscar explicação causal;
analisar cuidadosamente viés de registro e policiamento.

### 2. BRASIL — Belém, Pará, 2020/2021

Ribeiro, Meneses, Costa, Miranda & Alves,
*Prediction of Homicides in Urban Centers: A Machine Learning
Approach*. Pré-publicação arXiv **2008.06979** (2020).
https://arxiv.org/abs/2008.06979
Código/reprodutibilidade pública:
https://github.com/josesousaribeiro/Pred2Town

Alvo: presença/AUSÊNCIA de homicídios no MÊS SEGUINTE,
com dados anteriores de **34 categorias de crime** e
atributos temporais e espaciais. Comparou 11 modelos;
relata **76% de acerto nas duas classes** com Random
Forest. Não é a mesma métrica, nem evento/escala de
Chicago ou CRTF. A validação completa e composição de
classes devem ser auditadas antes de comparações numéricas.

**Artigo MAIS PRÓXIMO da nossa hipótese CVP→CVLI**:
outros tipos de crime como antecedência de homicídio
futuro, sem definir um onset de "regime" por detecção interna.

### 3. EUA + Reino Unido — ensaios prospectivos, 2015

Mohler et al., *Randomized Controlled Field Trials
of Predictive Policing*, **Journal of the American
Statistical Association 110(512):1399–1411** (2015).
DOI **10.1080/01621459.2015.1077710**.
https://www.ojp.gov/library/publications/randomized-controlled-field-trials-predictive-policing
https://www.tandfonline.com/doi/abs/10.1080/01621459.2015.1077710

Usou modelos **ETAS/Hawkes self-exciting** de hotspots
dinâmicos. Em Los Angeles e Kent, reporta capturar
**1,4 a 2,2 vezes** mais crimes que previsão humana
sob comparação e cobertura territorial dos testes;
nas condições experimentais de LA, queda média de
**7,4%** de volume crime por tempo de patrulha,
não extrapolável automaticamente para Fortaleza/CVLI.
Aqueles desfechos envolviam crimes patrimoniais.

Lição: referências de hotspot e métricas de CAPTURA
sob área/tempo limitados podem ser mais operacionais
que "acurácia" solta. Efetividade de patrulhamento
necessita ensaio próprio e não é inferível de CVLI
retrospectivo.

### 4. EUA — Chicago e Portland, 2018

Stec & Klabjan, *Forecasting Crime with Deep Learning*,
arXiv **1806.01486** (2018).
https://arxiv.org/abs/1806.01486

Previsão de **faixa de CONTAGEM total diária** por
divisão urbana, com clima, censo e transporte;
**75,6%** de classificação da FAIXA correta em
Chicago e **65,3%** em Portland.
Isso NÃO é recall ou precisão de CVLI nem AUC.

Lição: alvo de contagem categorizada é diferente
de ocorrência binária ou probabilidade de letalidade.

### 5. ÍNDIA — Delhi, 2026

Sriram, Sinha & Choudhary, *Predictive Hotspot Mapping
for Data-driven Crime Prediction*, arXiv **2602.23750**
(preprint de fev/2026), com DOI vinculado.
https://arxiv.org/abs/2602.23750

Modelo NÃO-paramétrico espaço-temporal por kernels,
validado em aplicação com Polícia de Delhi a crimes de
rua; disponibiliza algoritmo e dados anonimizados.
É alternativa eficiente para baseline KDE/risco
espacial, não prova específica de antecipação de
homicídio. Não há "80% de CVLI" informado no resumo.

### 6. Visão panorâmica de métodos e métricas

Mandalapu et al., *Crime Prediction Using Machine
Learning and Deep Learning: A Systematic Review
and Future Directions* (2023), arXiv 2303.16310.
https://arxiv.org/html/2303.16310

Reúne classificação de tipo, reconhecimento por
vídeo, regressão de contagem e risco futuro, cada
qual com métricas incompatíveis. Alguns papers
relatam 88%+ de classificação de TIPO, vídeo
ou região — NÃO confundir com captura de CVLI
futuro em datas não vistas.

## Contrato de pesquisa ÚNICO — próxima etapa

### Hipótese principal H1 — antecipação probabilística CVLI

Por território matemático e a cada quinzena
(14 dias), estimar **P(≥1 vítima CVLI nos próximos 14 dias)**,
utilizando SOMENTE histórico existente no cutoff.
O alvo secundário é contagem esperada de CVLIs em
14/30 dias. A probabilidade é de EVENTO NA ÁREA,
não de indivíduo. O modelo deve ABSTER-SE quando
não houver amostra/qualidade suficientes.

Geografia: iniciar em **K35**, malha matemática já
desenvolvida ARTE/GA, desvinculada de AIS históricas.
O GA PODE EVOLUIR geometria usando somente fatos
anteriores ao cutoff, mas scores e alvos devem ser
reprojetados para uma **malha de avaliação comum**
sem atribuir mudanças da malha a crimes. Evitar
escolher K com dados do futuro.

Não usar a falta de documentos de AIS como justificativa
para continuar indefinidamente em burocracia geográfica;
a geografia MATEMÁTICA por coordenadas CVLI verificadas
é independente das AIS. O CVP somente existe como
agregado AIS em 2023–25, portanto seu uso em K35
precisa de cobertura espacial REAL e proveniência;
**NÃO inventar CVP bairro nem espalhar média AIS
uniformemente em células K35**. Caso não haja fonte
georreferenciada defensável, passar CVP só como
**indicador exógeno municipal** ou excluir do teste
confirmatório. A ablação CVP local/vizinho fica
condicionada a dado realmente observável na malha
e não pode contaminar o resultado primário.

### Um desafiante e referências OBRIGATÓRIAS

**Modelo desafiador único:** processo espaço-temporal
regularizado do tipo **Hawkes/ETAS com interação entre
vizinhos e influência entre modalidades CVP→CVLI**,
inspirado em Mohler e em dependência espaço-temporal
de Granger (Chicago). Especificar número mínimo de
parâmetros e pooling para CVLI raro; NUNCA denominar
isso uma implementação exata do Cynet de Chicago.
A versão CVP cruzada é ablação, sujeita à cobertura
territorial/temporal documentada.

**Referências fixas** no mesmo cutoff e mesmas áreas:
(1) intensidade histórica CVLI própria e municipal,
com média temporal adaptativa;
(2) modelo temporal autocorrelativo CVLI-only
regularizado (Poisson ou NB) se houver dados adequados.
Hawkes só é ganho se superar AMBOS.
ST-GCN/ST-GAT/novos GA objectives ficam SUSPENSOS
até esse único desafio encerrar.

### Métricas (todas necessárias)

- **Primária:** PR-AUC de ocorrência CVLI futura
  contra prevalência positiva observada, juntamente
  com diferença para o controle CVLI-only.
- **Co-primária obrigatória:** log-loss e Brier
  probabilísticos, com calibração/reliability.
  Não otimizar classificação acertando só a classe
  mais comum.
- **Operacional descritiva, sem recomendação
  de patrulha:** capture/recover da ocorrência
  futura ao inspecionar até **20% da área** total
  da referência; relatório também de falsos
  alarmes por área×período, com coverage.
- **Somente comparabilidade Chicago:** AUC-ROC,
  sempre junto da prevalência e PR-AUC.
- **Unidade de incerteza:** blocos temporais,
  não tratar área×cutoff correlacionados
  como se fossem observações independentes.

### Corte temporal e cegamento

- 2023: desenvolvimento escasso e pré-experimentos;
  2024/2025: desempenho só EXPLORATÓRIO, pois dados
  e decisões já examinados no CRTF R1–R6.12.
- 2026 parcial também foi consultado em experimentos
  anteriores; **NÃO intitular 2026 holdout cego**.
- Coorte temporal realmente futura, não inspecionada
  previamente, necessária para confirmar ganho.
- O holdout **2027B1 continua intocado**; nenhuma
  coleta, leitura, previsão ou label futuro ocorreu.
  Só abrir depois de autorização e do protocolo
  definido externamente/imutável.
- Confirmar mesmo resultado com baseline forte;
  se houver CVP, exigir ablação plus temporal e
  spatial negative controls.
- Incluir baseline de ausência/constância temporal,
  calibração por quantis e cobertura geográfica.

### Regra de parada: não testar eternamente

**Uma única rodada completa de referência + UM challenger**,
sem escolher retrospectivamente entre arquiteturas
depois de olhar avaliações. O sucesso do modelo
dependerá simultaneamente de:
  * ganho OUT-OF-SAMPLE em PR-AUC versus os dois
    controles, com IC pareado por blocos compatível;
  * não piora de log-loss/Brier e calibração aceitável;
  * sinal estável no tempo, especialmente na futura
    coorte realmente independente;
  * nenhum vazamento temporal ou geográfico;
  * parâmetros e geometria reprodutíveis e auditáveis.

Como critério de RELEVÂNCIA operacional pré-proposto,
mirar melhoria RELATIVA de **≥10% PR-AUC** sem
piora de Brier/log-loss; o número é um **limiar de
decisão proposto, NÃO resultado empírico, poder
estatístico garantido ou p-valor**. Se não cumprir
os critérios na coorte prospectiva, ENCERRAR
o desafio Hawkes/CVP e relatar o resultado
negativo como contribuição rigorosa. Não abrir
ST-GCN, Transformer ou outros 30 modelos por
tentativa e erro.

A explicação de "mudança de regime" passa a
análise SECUNDÁRIA de erros, persistência,
calibração e drift, e não depende de uma
"verdade de ruptura" inventada pelo próprio
modelo. Avaliação contextual/causal de
facções fica fora do escopo.

## Encaminhamento concreto (SEM autorização de treino ainda)

1. Congelar esta definição de alvo + métrica +
   geografia de avaliação e gate de qualidade.
2. Preparar matriz simples território×quinzena
   CVLI com covariáveis existentes ATÉ cutoff,
   rejeitando fonte não comprovada;
   CVP local somente se conciliação espacial
   real permitir, senão CVP municipal como
   ablação explicitamente limitada.
3. Executar uma única comparação temporal
   de baselines versus Hawkes/ETAS restrito.
4. Se houver ganho PROMISSOR retrospectivo,
   congelar código/parâmetros e testar
   coorte inédita; se não, documentar
   falha e fechar a família.

**R6.13 substitui expansão anterior de malhas AIS
como linha principal da tese.** Auditoria de AIS
fica como manutenção documental; não bloqueia
CVLI preditivo em geometria matemática própria,
desde que a origem dos eventos seja confiável.

**Não foram gerados novos modelos, CVLI futuros
nem alertas/policiamento real neste documento.
Sem GitHub conector, push, deploy, Screenshot
ou acesso ao holdout 2027B1.**
