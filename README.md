# Report Preview — base limpa CRTF/ARTE

**Repositório próprio:** https://github.com/Boanerges20297/report-preview-crtf (branch main). Dados raw, inteligência e credenciais permanecem somente locais no STI01, ignorados pelo Git.

**R4 mais recente: comparação nos mesmos bairros oficiais + 100 geometrias locais pareadas por área/suporte:** `docs/R4_OVERLAP_AREA_SUPORTE_20261010.md`. Persistência promissora, mas não provada contra nulo geométrico independente.

**R4 exploratório anterior (2022 candidato, controles temporais/geométricos e robustez 2026B1):** `docs/R4_CANDIDATO_2022_NULOS_20261010.md`. Os resultados canônicos continuam bloqueados; estudo apenas local.

**Checkpoint entre conversas:** leia `CONTINUIDADE_PROJETO.md` antes de
qualquer nova alteração. O protocolo e o resultado multiquadrimestral
estão em `docs/GA_WALKFORWARD_2025_2026.md` e
`docs/CROSSWALK_E_R4_20261010.md` (último experimento, R4 preliminar).

**R6.22: SSP-SP 2025 e 2026 oficialmente baixados, auditados e separados do Ceará:**
veja docs/R622_SP_2025_2026_FONTES_ORIGINAIS_QUALIDADE_20261010.md.
Três arquivos originais 2024–2026, 1.241.099 linhas da capital.
Ano 2025 completo; 2026 só janeiro–agosto. Coordenadas numéricas
SP 2025=423967 e 2026=288354; índices de coluna mudaram em 2025.
SP VIDA ainda necessário para homologar alvo letal/vítima antes de treinar.
Sem MySQL, GitHub connector, push, deploy ou 2027B1.

**R6.21: SSP-SP permite laboratório espacial com dados criminais públicos e georreferenciados:**
veja docs/R621_SAO_PAULO_FONTE_PUBLICA_GEO_20261010.md.
Fonte 2024 ORIGINAL baixada e SHA256 verificado: 476.913 linhas da
capital, 420.436 com lat/lon numéricas, 382.301 em bbox ampla,
BAIRRO em 475.478; rubricas incluem 283.640 furtos, 127.746 roubos
e 1.062 homicídios (LINHAS, não estatísticas de crimes/vítimas!).
Dados SP 2022-2026 disponíveis em arquivos oficiais. Falta deduplicação,
homologação municipal, desfecho SP Vida e avaliação cronológica 2025,
antes de testar transferência metodológica para Fortaleza.
Sem treinamento, push, deploy ou abrir holdout 2027B1.

**R6.20: B0 classifica melhor que o ingênuo, mas DESCALIBRADO na mudança 2025→2026:**
veja docs/R620_CALIBRACAO_ESTABILIDADE_2025_2026_20261010.md.
Treino 2025 bairros-meses positivos 29,66%, 2026 observados 14,33%;
B0 previsão média 23,18%, espera 252 bairros-meses positivos,
observa 156. B0 Brier .118318 vs baseline treino fixo .146247:
Brier Skill +19,1%, porém ECE .088554 e superestima trimestre a trimestre.
B1 com CVP Status incompleto piorou Brier/PR-AUC. Modelos fixos,
sem calibrar com próprio 2026, sem push, deploy ou abrir 2027B1.

**R6.19: Direcionamento Belém com fonte Status CVLI/CVP 2025 e jan-set2026:**
veja docs/R619_BELEM_STATUS_2025_2026_TESTE_REAL_20261010.md.
Testou RF idêntico 2025→2026 com 121 bairros fixos: B0 só CVLI
(PR-AUC=.345747, Brier=.118318) e B1 +CVP Status observado
(PR-AUC=.310369, Brier=.121802). B1 piorou; não perseguir ganho
mudando hiperparâmetros. CVP é incompleto, 2026 não é ano fechado,
2027B1 blind intocado, sem outros dados/DB misturados.

**R6.18: Acervo SSPDS 2024 recuperado, incluindo cópias ORIGINALMENTE publicadas em 2024:**
veja docs/R618_BUSCA_ARQUIVOS_SSPDS_2024_20261010.md.
XLSX 2009–25 oficiais contêm 2024 integral: CVP Fortaleza 25085,
CVLI 834, furto 34700, Maria da Penha 8959, crimes sexuais 604.
Wayback SUPESP novembro/2024 preservou 11 URLs XLSX originais,
5 arquivos antigos resgatados; 4 SHA256 idênticos aos hashes
institucionais publicados em outubro/2024 (CVP, Maria, sexuais, armas).
A versão antiga cobre somente janeiro-setembro 2024; diferença
abril CVP original 2217 vs consolidado atual 2211 evidencia revisão.
Sem bairro/coord nos arquivos: somente AIS/município/data/hora.
Nada mesclado com Status ou MySQL, 2027B1 intacto.

**R6.16: STATUS API DIRETO por fontes consolidadas, sem tipos individuais:**
veja docs/R616_STATUS_DUAS_FONTES_DIRETAS_20261010.md.
Filtro correto POST /status/event/occurrences: sourcesId=202 (CVLI)
ou sourcesId=204 (CVP), cityId=64; sourceId é IGNORADO pela API.
Coletados 36 meses para cada fonte 2023–25, JSONL separados em
data/raw/status_direto/fontes (ignorados pelo Git), hashes, sem dados pessoais.
CVLI Status 2023/24/25: 738/834/743, IGUAIS aos totais anuais SSPDS;
CVP Status: 169/92/10256 contra SSPDS 29121/25085/19033.
CVP incompleto, não pode alimentar painel Bairro×Mês com zeros.
Fonte Status nunca mesclada com Excel SSPDS, nem com banco MySQL.
Sem novo treino, push/deploy e sem abrir o holdout 2027.

**R6.15: foco Belém Pred2Town — prever homicídio futuro por crimes anteriores:**
veja docs/R615_BELEM_TRANSFERENCIA_METODOLOGICA_20261010.md.
Pred2Town 2004 linhas, 34 crimes + mês + classe futura, RF 76%
com divisão ALEATÓRIA 70/30, não coorte temporal inédita.
CSV público possui apenas mês 1..12, sem ano/bairro:
backtest cronológico impossível sem metadados adicionais.
Fortaleza espelho 60339 registros 2023–25 e 55 tipos,
mas 2023/24/25 coberturas desiguais; CVLI espelho 4536
vs fonte SSPDS confirmada 2315, NÃO substituir rótulos.
Nova hipótese ÚNICA: B0 CVLI anterior vs B1 mesmo RF +
outras naturezas SE cobertura bairro×mês for comprovada,
com próximo mês CVLI como alvo e split cronológico.
GA hex vs Voronoi SUSPENSOS, nenhum treino, holdout2027 lacrado.

**R6.14: GA na COLMEIA HEXAGONAL REGULAR ORIGINAL vs GAP histórico:**
veja docs/R614_GA_COLMEIA_GAP_HISTORICO_20261010.md.
Colmeia g=(dx,dy,theta,R) no legado crime-predict_mosaico;
NÃO confundir com ARTE Voronoi de 35 centroides.
Bug no fitness legado com cutoff fixo dez2025; corrigido
via ensaio novo de pesquisa com treino/validação temporal.
CVLI 2023/24 gap90=198,gap180=386,gap365=831,gap730=1567.
Teste GA 90/180/365/540d em mesmo dez2024, sementes7/19;
35±5 hex efetivos, cobertura municipal integral, sem leakage;
365d é promissor numa seed mas instável, SEM GAP VENCEDOR.
Escore é log-densidade espacial por evento, NÃO acurácia,
probabilidade de CVLI nem validação cega. Holdout2027 intacto.

**R6.13: revisão internacional e pivot METODOLÓGICO (sem novo treino):**
veja docs/R613_REVISAO_GLOBAL_E_RUMO_CRTF_20261010.md.
Chicago Rotaru et al. 2022: AUC-ROC~0,90 (NÃO 90% homicídios).
Belém Ribeiro et al. 2020: RF 76% em presença/ausência homicídio
no mês seguinte a outros crimes. Mohler et al. 2015: Hawkes/ETAS
avaliado prospectivamente. NOVA DIREÇÃO: prever P(>=1 CVLI)
na próxima janela de 14 dias, K35 matemático com GA adaptável e
crosswalk de avaliação; CVP só se origem espacial real for possível.
Um challenger Hawkes regularizado versus CVLI-only baseline.
Métricas PR-AUC, Brier/logloss, calibração e captura área fixa.
Um teste, uma regra de parada; 2024/25 e 2026 parcial já vistos,
2027B1 cego LACRADO. Nenhum modelo operacional novo.

**R6.12: arquivo contemporâneo AIS SSPDS 2023 encontrado e auditado:**
veja docs/R612_AIS_ARQUIVO_2023_COBERTURA_20261010.md.
Comparação NOMINAL: 117 bairros listados em 2023, 120 em 2026,
116 comuns dentre 121 da malha IPLANFOR, 96,76% da área da
referência fixa; 4 omissões 2023 e 1 omissão 2026.
Três notícias de 2023 corrigem OMISSÕES TEXTUAIS de AIS,
mas ainda NÃO existem polígonos AIS datados e validados.
Atribuição automática de vigência a jan/2026 bloqueada.
Documento de solicitação técnica SUPESP salvo SEM ENVIO.
Nenhum episódio independente de regime CVLI confirmado.

**R6.11: auditoria AIS versionada e referência independente de regime:**
veja docs/R611_AIS_REGIME_EVIDENCIA_20261010.md.
Tabelas históricas AIS1..10 não equivalem automaticamente às
AIS05/06/08/16..22 de 2026. Dendê→Rachel de Queiroz foi
RENOMEAÇÃO oficial em 2023; três divergências de listagens
territoriais ainda sem crosswalk de vigência validado. Resultado
R6.9/R6.10 é exploratório; 0 episódios de regime confirmados
por evidência independente. Criado ledger vazio e protocolo local
com fingerprint (não é pré-registro externo). Sem qualquer
novo modelo ou promoção de alertas operacionais.

**R6.10: CVP oficial diário 14/30/60d vs CVLI futuro:**
veja docs/R610_CVP_14_30_60_ANTECEDENCIA_CVLI_20261010.md.
CVP data×AIS 2023–25 conciliado 11.739 combinações dia×AIS,
121 bairros oficiais mapeados em 10 áreas, 18 pares vizinhos reais.
Experimento primário CVP 30d→CVLI 30d, split ano temporal:
2024 deviance CVLI 2.776 vs CVP-vizinho 4.292 (PIOR);
2025 CVLI 2.064, CVP-local 1.955, CVP-vizinho 1.957.
AP de crescimento CVLI piora com CVP em ambos anos.
O ganho da vizinhança sobre CVP-local inclui zero nos
intervalos exploratórios; placebo temporal inconsistente.
9 combinações de janelas NÃO sustentam antecipação robusta,
nem são verdade-terreno independente de ruptura. NÃO OPERACIONAL.

**R6.9: CVP oficial local/vizinho testado contra CVLI futuro:**
veja docs/R69_CVP_LOCAL_VIZINHO_CVLI_20261010.md.
Planilha oficial CVP com 832770 ocorrências, totais Fortaleza
2023=29121/2024=25085/2025=19033; 121 bairros cruzados,
10 áreas históricas compatibilizadas e 18 pares vizinhos reais.
Teste futuro mensal: CVP vizinho melhora muito o desvio 2024
mas PIORA contra CVLI somente em 2025; AP para aumentos de
CVLI piora nos dois anos. 28/48 placebos de vizinhança ganham
em 2025. Sem sinal robusto de antecipação de regime. Não é
causalidade, risco operacional ou validação blindada.

**R6.8: previsão composicional dinâmica online, realmente testada:**
veja docs/R68_LOGISTIC_NORMAL_PREQUENTIAL_20261010.md.
Implementado filtro logístico-normal de partículas com emissão DM,
comparado a estático e média adaptativa sobre 48 quinzenas /1266
CVLI avaliados: log-score médio -0,60167 estático, -0,58485
adaptativo, -0,58493 dinâmico. O modelo complexo não superou
a média adaptativa com consistência ou intervalo de incerteza;
detector de rupturas sintéticas 0/36 sob limiar calibrado para
persistência forte. Não publicar como risco ou detecção de regime.

**R6.7: autocorrelação temporal e stress de persistência global EXECUTADOS:**
veja docs/R67_AUTOCORRELACAO_PERSISTENCIA_CONTROLES_20261010.md.
R6.6 encontrou um candidato real marginal, mas o R6.7 mostrou
que seu limiar ficou vulnerável a dependência temporal forte.
Em nulos sintéticos autocorrelacionados, limiar R6.6 deu
38/80 falsos alarmes; controle adversarial mais forte reduziu
para 4/80, MAS anulou sensibilidade aos choques simulados.
O candidato real desapareceu sob essa hipótese de stress;
NÃO é prova de ausência de regime, nem detector operacional.
Sem mudanças de produto ou push remoto. Próximo R6.8: inferência
temporal composicional com verdade-terreno independente.

**R6.6: detector GLOBAL de composição espacial com 3 escalas e 3 agregações:**
veja docs/R66_DETECTOR_GLOBAL_COMPOSICAO_20261010.md.
Detecta primeiro diferença na distribuição dos CVLIs de Fortaleza,
antes de procurar contribuições regionais; usa GLR multinomial
normalizado por graus de liberdade, malhas aninhadas de 2023,
e controle simulado de múltiplas resoluções/olhares repetidos.
Em macro mudança sintética sob dispersão phi75 acertou 8/40 vs
0/40 do local, porém 4/40 falsos alertas em surto municipal geral.
Apenas um candidato GLOBAL marginal na retrospectiva real,
sem confirmação independente de regime; NÃO USAR OPERACIONALMENTE.

**R6.5: detecção multiescala com ablação de sobredispersão EXECUTADA:**
veja docs/R65_MULTIESCALA_SOBREDISPERSAO_20261010.md.
Quatro escalas 14/28/56/84d, suavização parcial pelas proporções
oficiais 2023, teste de alarmes sequenciais sob IID e sobrevariação.
Limites de alarme otimistas produziram centenas de falsos episódios
nos nulos sobredispersos; limites calibrados também para
sobredispersão não detectaram aumentos sintéticos de 3x nem quedas
0,3x com sensibilidade suficiente. Concentração de trabalho
phi75 inferida só com 2023 tampouco corrigiu a baixa sensibilidade.
Próximo R6.6: primeiro detectar mudanças na DISTRIBUIÇÃO espacial
global, depois localizar regiões, sem afirmar regime validado.

**R6.4: detector SEQUENCIAL bayesiano testado, sem validação operacional:**
veja docs/R64_BOCPD_POISSON_BETABINOMIAL_REGIMES_20261010.md.
Poisson-Gamma e Beta-Binomial em janelas quinzenais, calibração
apenas em simulações nulas a partir de 2023, comparação com R6.2.
Detectaram somente 2/24 das rupturas sintéticas grandes de subida,
0/24 das descidas, com falsos alertas sob surto municipal. Em dados
reais só há candidatos históricos, sem verdade externa. Modelo
proibido para alertas de operação, sem score de risco validado.

**R6.3: modelos de ranking pesquisados e benchmarkados:**
veja docs/R63_PESQUISA_RANKERS_PROFUNDOS_REGIME_20261010.md.
Executados LightGBM XE-NDCG, XGBoost LambdaMART, CatBoost YetiRank,
MLP pequeno e dois controles em proxy de aumento persistente de
participação territorial, SEM facções, com e sem features de vizinhança.
2024 teve apenas 22 rótulos positivos de treinamento; NÃO é
base suficiente para promover redes profundas ou afirmar predição de
regimes. O grafo de vizinhança piorou o AP LightGBM em 2025.
Modelos STID/STAEformer/Chronos-2/TimesFM apenas pesquisados,
NÃO treinados, sem deploy nem mudança no produto.

**R6.2: primeiro detector de tendência e candidatos observados a ruptura:**
veja docs/R62_TENDENCIA_RUPTURA_OBSERVADAS_20261010.md. Experimento
retrospectivo com geometria fixa KMeans35 (2023), 29 cutoffs e
correção de múltiplas regiões por cutoff. Nove flags de ruptura,
apenas um episódio persistiu em três meses; NÃO são regimes
confirmados, nem previsão. A interface NÃO está conectada ao detector.

**R6.1: quatro braços já EXECUTADOS no STI01, SEM publicar:** veja
`docs/R61_QUATRO_BRACOS_RANKING_20261010.md`. O LightGBM LambdaRank foi
testado contra regra simples em bairros fixos e GA temporal (quatro
combinações), 2024 treino, 2025 retrospectivo, 2026B1 sensibilidade.
Alvos externos sempre nos 121 bairros oficiais, meses civis completos.
O ranker mostrou melhor AP de **aumento** que regras simples, enquanto
o histórico de volume obteve maior Capture@20% de CVLI. O ganho
adicional do GA sobre o ranker fixo em 2025 foi pequeno; não promover.
Reexecutar em ambiente isolado com `requirements-research.txt`
além das dependências normais; não serve ao frontend operacional.

**Direção do produto (10/10/2026): observatório natural de tensão territorial.**
O mapa operacional deve informar estados e mudanças observadas usando dados auditados,
enquanto o GA aprende geometrias sensíveis a concentração espaço-temporal e um
ranker aprende a priorizar futuras transições. Não confundir rank com risco
calibrado nem publicar hipótese experimental como previsão. Consulte
`docs/R6_GEOMETRIA_TENSAO_RANKING_20261010.md`. O piloto do novo fitness
GA está em `scripts/r6_genetic_tension_pilot.py`. O LightGBM já foi
avaliado retrospectivamente em 2025/2026, mas NÃO em holdout cego. O observatório
atual também precisa de geometria operacional sincronizada e fonte
validada antes de poder ser considerado pronto para uso.

Produto experimental de análise territorial baseado na dissertação Crime Regime Transition Framework (CRTF).
Esta versão NÃO transporta todos os modelos, exportações e menus do Report Preview antigo.

## O que está disponível

- Mapa Fortaleza com regiões ARTE-35 e geometria versionada
- Estados baseline, heating, consolidated e cooling
- Detalhes territoriais, estado comparável e indicadores relativos
- Linha temporal e nuvem visual opcional (não indica deslocamento causal do crime)
- API CRTF e registro de versões da geometria ARTE

Não inclui os antigos relatórios massivos, captadores duplicados, simuladores nem publicação Git.

## Iniciar sem atualizações ocultas

Instale o requirements.txt em ambiente Python compatível e execute:

    python app.py

O mapa abre em http://127.0.0.1:5001/.
A abertura não acessa MySQL, não captura dados, não treina nem faz exportações.

Sem dados reais publicados e geometria gerada, o mapa exibe erro de fonte ausente.
Não existe base mockada no runtime.

## Fonte única de dados

**Os dados brutos e a inteligência já estão no próprio projeto**, migrados
em 09/10/2026 com verificação SHA-256. Sem configurar variável de ambiente,
o CRTF lê automaticamente:

    data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv

Os insumos contextuais estão em data/intelligence/. Não entram automaticamente
no algoritmo ARTE. Consulte docs/MIGRACAO_FONTES_LOCAIS.md para arquivos,
procedência e limitações. O projeto legado fica apenas como cópia de segurança
até definirmos como as próximas atualizações publicarão diretamente no novo CSV.

Consulta SOMENTE LEITURA antes de sincronizar:

    python scripts/sync_arte.py --status-only

A sincronização aprovada é explícita:

    python scripts/sync_arte.py

Alternativa na inicialização: python app.py --sync-arte
Somente python app.py --train força novo treinamento. Não acontece automaticamente.

O snapshot operacional fica em data/runtime/arte; resultados canônicos da tese
permanecem congelados em seus próprios artefatos.

## Coletor SSPDS integrado

O código original de Projetos/dados/_status/ foi adaptado em
scripts/sspds/. O coletor reaproveita autenticação SSPDS, descoberta
CVLI/CVP, controle de cobertura, deduplicação e MySQL. O CSV novo
(data/raw/sspds_cvli_cvp_verificados.csv) é publicado atomicamente,
mas ainda está em validação e **não substitui a fonte ativa do CRTF**.

Comando de diagnóstico sem gravar no banco:

    python scripts/sspds/processar_dados_status_mysql.py --apenas-exportar-local

Para validar a cobertura na SSPDS (somente leitura):

    powershell -File scripts/sspds/atualizar.ps1

O modo de escrita só funciona com --confirmar-gravacao; não foi
agendado nem executado nesta integração. Consulte
`docs/COLETOR_SSPDS_INTEGRADO.md` e
`docs/INTEGRACOES_KMZ_SCREENSHOT_TELEGRAM.md`.

## Saída para screenshot e Telegram

Foi criado um **contrato agregado único** para ambos os destinos.
Sem geometria ARTE sincronizada a exportação é recusada, sem criar dados
simulados. Com geometria aprovada, o comando de staging local é:

    .venv\Scripts\python.exe scripts/publicar_crtf.py --aplicar

**ATENÇÃO:** o screenshot antigo exige pontuação de risco ST-GAT,
três regiões e rankings; o CRTF só calcula estados relativos em
35 territórios de Fortaleza. Não misturar os contratos nem publicar
previsões não validadas. Consulte docs/CRTF_MODELOS_E_CONTRATO_SCREENSHOT.md.
O fallback Git remoto está preparado, mas com escrita bloqueada até
conclusão científica e aprovação específica.

A página operacional `/crtf.html` está isolada no worktree
`screenshot-crtf-validacao`, sem deploy. O boletim Telegram tem
pré-visualização local e só envia com token, destino autorizado e
`--enviar`. Consulte `docs/SAIDA_OPERACIONAL_CRTF.md`.

**AIS históricas:** o modelo territorial GA/ARTE não depende das divisões administrativas de AIS. A AIS original é metadado operacional; a malha aprendida é matemática e versionada. Consulte `docs/CONTRATO_TERRITORIAL_SEM_AIS.md`.

**Dados históricos SSPDS:** auditoria pública CVLI/CVP 2009–2025,
conciliação MySQL por município/mês em 2022 e crosswalk territorial
ARTE35×121 bairros documentados em
`docs/AUDITORIA_SSPDS_E_GEOMETRIA_20261010.md`. Os registros de 2022
sem JSON de origem permanecem apenas candidatos, não alimentam
automaticamente os modelos canônicos.

## Pesquisa: geometrias adaptativas

O CRTF agora inclui um protótipo **genético evolutivo** separado do
ARTE operacional. Ele propõe novos centroides a partir dos eventos
conhecidos até um cutoff, com penalidade de mudanças espaciais.
Não altera o registry ativo, não publica no screenshot e não prevê
probabilidade de CVLI. Primeira comparação histórica documentada em
`docs/CRTF_GEOMETRIA_ADAPTATIVA_GA.md`.

    .venv\Scripts\python.exe scripts/estudar_adaptacao_ga.py

Resultados e candidatos ficam apenas no diretório ignorado
`data/runtime/research/`.

## Organização

- app.py : servidor Flask simples
- src/crtf : núcleo científico e APIs
- src/crtf/arte : ARTE, geometria, registro, sincronização
- scripts/sync_arte.py : comando manual
- data/geography : limite municipal IBGE (Fortaleza)
- docs/ESCOPO_BASE_LIMPA.md : o que foi retirado e regras para acrescentar recursos

Nenhum merge na main nem deploy foi executado nesta branch.
