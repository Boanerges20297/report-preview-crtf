# CHECKPOINT PERMANENTE — REPORT PREVIEW / CRTF / SUPERTese

**ÚLTIMO CHECKPOINT: docs/R618_BUSCA_ARQUIVOS_SSPDS_2024_20261010.md (R6.18, 10/10/2026). LEIA PRIMEIRO.**

**R6.18 ACHADO MAIOR — PLANILHAS SSPDS 2024 RECUPERADAS E VERSÕES ORIGINAIS DATADAS AUTENTICADAS.** Usuário desconfiava que arquivos XLSX 2024 sumiram do site. Varredura ampla portal SSPDS/SUPESP, sites antigos WP, fontes TCE/SINESP e INTERNET ARCHIVE/CDX. Dados oficiais 2024 NÃO perdidos: planilhas atuais XLSX 2009–25 (Maria 2012–25) previamente baixadas e preservadas STI01 em data/raw/sspds_publicacoes e r616_direto CONTÊM 2024, auditadas via scripts/sspds/r618_audit_official_2024_workbooks.py, com cidade/data/AIS por linha, SEM bairro/coord. Fortaleza 2024: **CVP 25085, CVLI 834, FURTO 34700, Maria da Penha 8959, crimes sexuais 604, LINHAS de apreensão de arma 1556, LINHAS de entorpecentes 4512**; Ceará 2024 respectivamente **35657,3272,60532,25779,2044,6130 linhas,11456 linhas**, não confundir armas quantidade ou drogas peso com linhas. **EXISTÊNCIA DOCUMENTADA DE VERSÕES HISTÓRICAS QUE SAÍRAM DA NAVEGAÇÃO ATUAL**: Wayback captura SUPESP 2024-11-03T13:22:35Z de https://www.supesp.ce.gov.br/estatistica-sspds/ apresenta LINKS DE 11 XLSX publicadas em 2024/10: CVLI_2024-1.xlsx, CVP_2024.xlsx, Entorpecente_2024.xlsx, Arma-de-Fogo_2024.xlsx, Furto_2024.xlsx, Crimes-Sexuais_2024.xlsx, Lei-Maria-da-Penha_2024-2.xlsx, Incendio_2024.xlsx, Salvamento_2024.xlsx, Homofobia-e-Transfobia_2024.xlsx, Indigenas_2024.xlsx. URL velha arquivos/hash PDF de 2024 retorna 404 APÓS MIGRAÇÃO, mas CDX tinha capturas preservadas de 2024 (NÃO provar remoção intencional). **Fizemos DOWNLOAD REAL DIRETO DO INTERNET ARCHIVE DE 5 XLSX ORIGINAIS datados novembro/2024**, salvos local separados em data/raw/sspds_publicacoes/arquivo_web_2024/ (GITIGNORED): CVP_2024.xlsx, Lei-Maria-da-Penha_2024-2.xlsx, Crimes-Sexuais_2024.xlsx, Arma-de-Fogo_2024.xlsx, Incendio_2024.xlsx. PRIMEIROS QUATRO tiveram SHA256 IDÊNTICO ao relatório oficial HASH-SITE.pdf de OUT/2024 (CVP SHA e9e514ef..., Maria ff94d1ad..., sexuais 4202d764..., arma 3880735f...): autenticados contra hash emitido na época, prova robusta de versão histórica. Outros três XLSX tiveram capturas CDX mas downloads falharam rede; CVLI/Furto/Entorpecentes no CDX timeouts, sem afirmar ausência. Planilhas autenticadas por 2024/11 só cobrem **JAN–SET/2024**, NÃO ano completo. Fortaleza jan-set CVP vintage 2024 **19779** vs versão final atual **19773**; diferença SOMENTE abril 2217→2211 (6 linhas). Maria vintage e atual 6642 ambos, crimes sexuais 445 ambos; armas vintage **1543** vs atual **1169 linhas** (jan 262→131, fev 240→120, mar 246→123), provável correção/duplicação/reclassificação, CAUSA INDETERMINADA e sem atribuir má-fé. Assim dados têm VERSÕES as-of e correções futuras. NÃO misturar arquivos com STATUS API/MySQL ou entre versões; preservar assinatura de origem. Registros antigos preservados não são totais anuais. Fontes secundárias SINESP só agregação UF; GMF outra definição. Docs/R618_BUSCA_ARQUIVOS_SSPDS_2024_20261010.md relatório completo, scripts/sspds/r618_*.py reproduzíveis, tests/test_r618_historical_xlsx_recovery.py (5 verificações), resultados JSON local gitignored data/runtime/research/r618*.json. **PRÓXIMA ETAPA** definir experimento Belém com SOMENTE unidades espaço-temporais cientificamente disponíveis (município/AIS), versionamento de AIS e vintage as-of; não fingir dados bairro onde não existem. Sem treinar, conector Github, push, deploy, Screenshot, escrever no MySQL, ou abrir 2027B1.



**R6.17 AUTORIZAÇÃO PONTUAL DE CONSULTA MYSQL, SEM ESCRITA/MISTURA:** O usuário solicitou verificar dados_status.tipo='CVP' no MySQL para Fortaleza no ano de 2024. Executada transação SOMENTE LEITURA usando as credenciais locais de dados/_status/.env, sem printá-las ou copiá-las. Resultado real **2024 9800 registros CVP, 9800 id_evento distintos**, muito mais que os 92 retornados pela API Status atual sourcesId=204, mas somente **39,1%** das 25085 ocorrências oficiais SSPDS. Por mês [Jan..Dez]=[1175,1108,1263,1047,1113,1055,628,672,651,355,215,518] versus SSPDS=[2254,2127,2536,2211,2330,2162,2118,2176,1859,2042,1792,1478]. Razão primeiros seis meses ~47–52%, cai para 17,4% outubro e 12,0% novembro, forte descontinuidade da base; não tomar ausência como crime inexistente. Contexto banco por tipo CVP 2023=15503, 2024=9800, 2025=13441 (mesmo filtro cidade). **NÃO MISTURAR** dados do MySQL legado com JSONL Status nem XLSX SSPDS; uso dos totais oficiais SOMENTE como comparação agregada. Não treinar B1 Belém com esta fonte incompleta. Evidência em docs/R617_MYSQL_CVP_2024_AUDITORIA_READONLY_20261010.md, scripts/status_direct/audit_mysql_tipo_cvp_2024.py e compare_mysql_2024_official_months.py; JSON diagnóstico local ignorado data/runtime/research/mysql_readonly/r617_tipo_CVP_Fortaleza_2024.json. Nenhuma mutação no banco, push, deploy, Screenshot ou acesso 2027B1.



**R6.16 — COLETA REAL DIRETA DA API STATUS, SOMENTE CÓDIGOS CONSOLIDADOS CVLI 202 E CVP 204.** O usuário explicitamente recusou a enumeração de tipos de roubo/homicídio e mistura de bases com MySQL. O conector original fica no STI01 Projetos/dados/_status/processar_dados_status_mysql.py. Foi VENDORIZADA APENAS a camada API/auth/catálogos em scripts/status_direct/status_api.py (scripts/status_direct/vendor_connector.py reproduz o procedimento), sem funções de banco nem .env. **Descoberta CRÍTICA:** o campo POST /status/event/occurrences CORRETO é **sourcesId** (com s no fim de sources), NÃO sourceId, sourceIds, sources, source: estes outros campos são ignorados pelo endpoint! Controle negativo sourcesId=-999999 retorna zero; sourceName é CVLI para 202 e CVP para 204, cityId Fortaleza=64. Código scripts/status_direct/status_source_collector.py usa SOMENTE sourcesId=202|204, datas 2023–25, checa origens e cidade em cada registro, verifica paginação totalElements/id estável e salva ARQUIVOS MINIMIZADOS sem nomes/idades/documentos de vítimas em data/raw/status_direto/fontes/CVLI|CVP/AAAA-MM.jsonl, hash SHA256/metadados mensais; credenciais lidas somente em memória no STI01, dados RAW gitignored, nunca MySQL. **72 BLOCOS MENSAIS realmente coletados e hash verificado, 36×2**. Totais API separados comparados SOMENTE por número ao total oficial SSPDS (NÃO mesclar linhas): **CVLI fonte 202: 2023=738/738, 2024=834/834, 2025=743/743, total=2315/2315 EXATO NOS TRÊS ANOS!** Prova forte de compatibilidade quantitativa, mas NÃO prova concordância 1:1 de vítimas, fonte espacial, coordenadas ou bairro, que exigem auditoria. **CVP fonte 204: 2023=169/29121, 2024=92/25085, 2025=10256/19033** (total10517/73239); origem API historicamente incompleta ou diferente, NÃO usar como série completa nem zeros ausentes. API /source indica 203 CIOPS (Maria da Penha), 204 CVP, 202 CVLI; categorias por cenário e /algorithms/load_events igualmente incompletas 2024, logo parar exploração de dezenas de naturezas. **ATENÇÃO:** leitura completa de páginas de API NÃO É a mesma coisa que completude histórica. Metadata explicitamente bloqueia certificação, zero do endpoint nunca zero crime verdadeiro. scripts/status_direct/summarize_source_categories.py auditou 72 blocos e SHA256; testes tests/test_status_source_category_collector.py; relatório docs/R616_STATUS_DUAS_FONTES_DIRETAS_20261010.md. Próxima etapa: auditar geocodificação/coordenadas e unidade CVLI na fonte 202 para organizar o estudo à la Belém; CVP Status permanece AUXILIAR NÃO HOMOLOGADO até existir fonte histórica integral. Não rodar novos modelos, não acessar 2026/2027B1, não usar GitHub conector/push/deploy, Screenshot, não misturar dados SSPDS XLSX e STATUS ou espelho MySQL.



**R6.15 = NOVO RUMO DEFINITIVO BELÉM, SEM NOVOS MODELOS E SEM DUELO GEOMÉTRICO.** Usuário ordenou **PARAR** comparação GA hex contra Voronoi porque ambos ainda são fracos; aprofundar estudo **Ribeiro et al. (Belém, Pred2Town), arxiv 2008.06979, IntelliSys 2021**. Lemos texto original PDF pp5-10 e repositório público. A pesquisa de Belém agregou 507065 boletins brutos (453932 após limpeza) em **2004 linhas bairro×mês, 34 atributos contagens criminais incluindo HOMICÍDIO ANTERIOR, variável mês e classe binária HOMICÍDIO NO MÊS SEGUINTE**. RF 76% ACC, LGBM/XGB 75%; classes 1034 sim/970 não; teste 602 (311 positivos, 291 negativos). **CRUCIAL: 70% treino / 30% teste com divisão ALEATÓRIA ESTRATIFICADA, com TODOS ANOS nos dois conjuntos!** Não é validação cronológica cega; 76% NÃO equivale a 76% de assassinatos localizados no futuro. Texto contraditório entre fonte anos 2016-18 e introdução 2016-19. Repositório público https://github.com/josesousaribeiro/Pred2Town foi usado apenas via HTTPS comum, **NENHUM CONECTOR GITHUB**. CSV público baixado para data/runtime/research/r615_public_belem.csv (gitignored), auditado por scripts/r615_belem_public_catalog.py: **2004x36, 1034 positivas e 970 negativas**, delimitador ';', 34 contagens+mes1..12+Class, **NÃO CONTÉM ANO NEM BAIRRO**, assim não reproduz backtest cronológico original só com CSV público (não presumir ordem de linhas). Auditoria fonte REAL STI scripts/r615_belem_data_feasibility.py: data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv 129319 registros brutos, Fortaleza 2023–25 **60339**, sendo 2023 17172, 2024 11654, 2025 31513, 55 nomes tipo_evento; grupos CVP 38747, CRIME 17056, CVLI 4536 (NÃO CONFIRMADOS). Fonte SSPDS INDIVIDUAL VERIFICADA CVLI é apenas **2315** total (2023=738,2024=834,2025=743) e CVP individual verificado 8011; CVP oficial amplo diferente: 2023=29121,2024=25085,2025=19033, com fonte completa MAS SOMENTE município/AIS (não bairro/coord por evento). NÃO ALIMENTAR RF com 55 tipos que mudaram de cobertura brutalmente, NÃO classificar evento ausente como 0, NÃO usar 4536 CVLIs espelho como verdade, NÃO imputar CVP de AIS para bairro/hex. **ALVO PRINCIPAL FECHADO:** (bairro oficial FIXO, mês t) → P(≥1 CVLI SSPDS VERIFICADO no mês t+1), usando CVLI anterior como referência e crimes não letais do mês t apenas se cobertura bairro×mês confirmada externamente. **UMA ABLACAO:** B0 RandomForestClassifier fixado CVLI histórico+calendário versus B1 mesmo RF+tipos criminais com proveniência e completude confiável. Baseline simples opcional, nada de 11 modelos/GA/NN. Treino/teste estritamente CRONOLÓGICO, métricas PR-AUC por prevalência, Brier/logloss/calibração, falsos alertas e recall cota fixa, uso somente futuro realmente independente para confirmação. 2024/25 já inspecionados = EXPLORATÓRIO, 2026 parcial não cego, **2027B1 lacrado**. **GATE: B1 BLOQUEADO** até conciliação oficial de outras naturezas por bairro×mês; próxima entrega é AUDITORIA DE COBERTURA, não outra arquitetura. Script scripts/r615_belem_data_feasibility.py, scripts/r615_belem_public_catalog.py; tests/test_r615_belem_data_readiness.py; relatório docs/R615_BELEM_TRANSFERENCIA_METODOLOGICA_20261010.md; saídas ignoradas data/runtime/research/r615*.json/csv. Manter arquitetura antiga GA hex/Voronoi como trabalhos separados e inativos. ZERO deploy, push, alterações no Screenshot, banco, 2027.



**R6.14 EXECUTADO NO STI01 — GAP HISTÓRICO E GA NA COLMEIA HEXAGONAL REGULAR ORIGINAL, NÃO VORONOI.** Usuário recuperou ideia ORIGINAL: g=(dx,dy,theta,R), grade de hexágonos REGULARES por algoritmo genético, otimiza posição/rotação/raio; NÃO é o ARTE35 Voronoi irregular de src/crtf/arte/geometry.py nem GA de deslocamento de centroides src/crtf/arte/adaptive_ga.py. Código original preservado SEM alterações em repo separado crime-predict_mosaico/src/grid_generator.py e genetic_algorithm.py; config legacy best_hex_grid.json tinha 181 hex totais, 173 ativos (meta180) — NÃO confundir com K35. **BUG do GA LEGADO**: src/predictor.py evaluate_model usa train_split_date=2025-12-31 fixo; se treinarmos somente eventos 2023/2024 com gap curto, avaliação fica vazia, MSE NaN e fitness não discriminante. Assim R6.14 REUSOU o gerador original de hex regular, mas separou temporariamente fitness de pesquisa próprio com holdout causal e operadores GA equivalentes (não disse que reproduziu fitness antigo). DIAGNÓSTICO 2023/24 CVLI SSPDS provenienciado, as-of 2025-01-01 exclusivo: gap 90/180/365/730 dias com respectivamente **198/386/831/1567 CVLI**, 14/27/53/105 semanas; raio teórico K35 gerou **52-54 hex recortados**, não 35! Experimento genético controlado com **GAPS 90,180,365,540d terminando EXCLUSIVO 2024-12-01**, removendo ÚLTIMOS 28d Nov/2024 para fitness interno comum, teste externo mesmo **dezembro/2024 78 CVLI** não vistos pelo GA. Treino eventos FIT 90d=134, 180d=321, 365d=766, 540d=1143. Parâmetros: target=35±5 células REAIS, IBGE Fortaleza, raio 0.019–0.03 graus, 6 população x 5 gerações, seeds 7/19, rejeita cobertura poligonal menor 99.5%, shrinkage 35 pseudoeventos ponderados área, FIT fitness densidade espacial futura 28d por km², não Poisson de contagem nem PR-AUC (não comparar score bruto sem normalização de área); modelo FIXO g=(0,0,0,.023) dá 32 células e área100%, GA selecionou 34–36 e 100% cobertura. **Resultados log-densidade externa por CVLI contra referência uniforme (MAIOR melhor), [GAP:fixo,GAseed7,GAseed19]: 90d [.168837,.181304,.168824], 180d [.187792,.189198,.225220], 365d [.233555,.213814,.266732], 540d [.199673,.188795,.263856].** 365d promissor mas ga seed7 PIOR que fixo, seed19 melhor; 540d também muito instável; NENHUM GAP vencedor comprovado. O teste automatizado adulterou TODAS coordenadas externas dezembro/2024 e constatou genes g selecionados IDÊNTICOS enquanto score externo mudou (sem leakage futuro). Os 2025/26 registros existentes no CSV staging são FILTRADOS antes de qualquer FIT/score; coorte 2027B1 separada INTACTA. 2024 já foi explorado antes, logo avaliação apenas exploratória, não cega, e não prova previsão de probabilidades CVLI nem melhora GA sobre Voronoi. Relatório docs/R614_GA_COLMEIA_GAP_HISTORICO_20261010.md; scripts/r614_hex_historical_gap_preflight.py, scripts/r614_regular_hex_ga_gap_experiment.py, tests/test_r614_honeycomb_history_gap.py; JSON local ignorado data/runtime/research/r614*.json. PRÓXIMO: integrar **colmeia hex regular como alternativa geométrica** na análise ÚNICA preditiva R6.13 com cutoffs e malha de referência comuns, e não reabrir busca interminável de modelos/GA usando 2024/25. Congelar duração L sem usar pontuação de dez/2024 para escolher o vencedor; avaliação futura precisa PR-AUC e Brier/logloss com CVLI verdadeiro. No GitHub conector/push, deploy, produção, Screenshot, banco, AIS ou abertura 2027B1.



**R6.13 — MUDANÇA DE RUMO DA TESE APÓS REVISÃO BIBLIOGRÁFICA GLOBAL, SEM NOVO MODELO/RESULTADO.** Usuário pediu parar com infinitos experimentos e pesquisar Chicago e >80%. Fonte PRIMÁRIA Chicago **Rotaru et al. (Nature Human Behaviour 2022 DOI 10.1038/s41562-022-01372-0)** reporta **AUC-ROC média ~.90** para previsão SEMANAL de crimes violentos + patrimoniais em células ~1000 ft (305m), **não 90% de homicídios acertados nem acurácia simples**. Código público Cynet https://github.com/zeroknowledgediscovery/Cynet (web pública apenas, NUNCA GitHub conector; possui dependências nativas). Artigo mais diretamente relevante é **Ribeiro et al. (Belém/PA arxiv 2008.06979)**: previsão presença/ausência homicídio MÊS SEGUINTE usando 34 categorias de outros crimes; RF reporta 76% de acerto por classe. Outro forte **Mohler et al., JASA 2015, doi 10.1080/01621459.2015.1077710**, modelos ETAS/Hawkes em LA/Kent capturaram 1.4–2.2x crimes comparados a analista, efeitos no patrulhamento LA 7.4% em crimes principalmente patrimoniais (não CVLI). Stec/Klabjan 2018 (arxiv 1806.01486) reporta Chicago 75.6% na CLASSIFICAÇÃO de faixa de CONTAGEM diária geral, não evento homicídio. Delhi 2026 preprint arxiv 2602.23750 KDE spatiotemporal colaborando polícia, não dado de letalidade. **PIVÔ APROVADO COMO RECOMENDAÇÃO METODOLÓGICA (não novo resultado):** abandonar como ALVO PRIMÁRIO encontrar regimes reais/onsets sem verdade independente; focar em **P(≥1 CVLI na próxima QUINZENA em territórios matemáticos K35)** e contagem esperada nos próximos 14/30 dias, com geometria GA podendo evoluir usando só passado e comparação em geometria de avaliação comum. AIS oficial NÃO entra como unidade estável nem geografia inventada. CVP somente como covariável exógena se cobertura real permitir; agregado AIS **JAMAIS** redistribuído a K35/bairros por falsa precisão; se necessário, CVP municipal explícito ou excluir. **Um único modelo challenger: Hawkes/ETAS espaço-temporal regularizado com cross-effects CVP→CVLI quando dado viável, inspiração Chicago/Cynet; referências obrigatórias CVLI-only intensidade adaptativa e CVLI-only Poisson/NB temporal regularizado.** MÉTRICA primária PR-AUC (com prevalência), co-obrigatórias logloss e Brier calibrados, AUC ROC só comparabilidade Chicago, recall sob teto de 20% de território (descritivo sem plano de patrulha), bloqueio de leakage e incerteza por blocos de tempo. 2024/25 já extensamente explorados, 2026 parcial também; NÃO podem ser holdout independente. 2027B1 continua lacrado. **REGRA DE PARADA:** UMA rodada comparativa com mesmo cutoff/malha, não tentar 30 arquiteturas; meta pré-PROPOSTA ≥10% de ganho RELATIVO PR-AUC e sem piora de Brier/logloss, com evidência consistente na COORTE TEMPORAL FUTURA genuinamente cega; se não cumprir → resultado negativo documentado, parar. Todos percentuais são métricas de artigos ou METAS, nenhum é ganho CRTF obtido. Documento docs/R613_REVISAO_GLOBAL_E_RUMO_CRTF_20261010.md; R6.13 de AIS geométrica fica rotina documental secundária, NÃO bloqueia CVLI com coordenada verificada e própria geometria. Não executar novo treino, não empurrar alertas Screenshot, não push/usar GitHub conector, não deploy, não abrir 2027B1.



**R6.12 EXECUTADO STI01 — ENCONTRADO ARQUIVO CONTEMPORÂNEO SSPDS 2023 DE COMPOSIÇÃO DAS AIS.** Novas fontes oficiais CVLI/CVP 2023 listam os bairros das antigas 10 AIS (2023/11), não somente publicação 2025/26; listas transcritas em src/crtf/ais_roster_coverage.py. Fonte de 2023 explicita **117** bairros, a página/Portaria SSPDS 2026 explicita **120**, contra **121** polígonos oficiais da malha IPLANFOR 2019/2022 no repo. **116 bairros comuns NOMINALMENTE**, sem conflito de remapeamento entre códigos nesses 116, cobrindo **302,09054 km² = 96,7579%** da área de referência **312,21279 km²**. **ESSA É COBERTURA TEXTUAL sobre malha FIXA, NÃO certificado jurídico-cartográfico de fronteiras históricas AIS**. A lista de 2023 omite **Aracapé, Cocó, Jardim das Oliveiras, Novo Mondubim** (área conjunta na malha fixa 9,58902 km²); notícias oficiais datadas de 2023 atribuem Aracapé AIS9 (15/06/2023), Cocó AIS10 (11/08/2023), Jardim das Oliveiras AIS7 (14/02/2023): omissões de texto muito plausíveis, NÃO novas zonas. Novo Mondubim com notícia em 2023 demonstra EXISTÊNCIA do bairro, mas não AIS explícita na referência encontrada; em 2024 notícia SSPDS o liga AIS9, não inferir automaticamente que vigência 2023 era idêntica. A lista 2026 omite Praia de Iracema (0,53323 km² na malha) apesar de notícia governamental em maio/2026 chamá-la AIS08; fonte contraditória, NÃO concluir realocação. Dendê→Rachel de Queiroz nome legal, sem alteração geográfica. **R6.11 código corrigido:** src/crtf/ais_version_audit.py/version_at agora RECUSA atribuir efetividade da AIS 2026 a 01/01/2026 (data real de implantação ainda por verificar), e comparable retorna False sem data autenticada. Readiness antiga R6.11 atualizada: arquivo 2023 ENCONTRADO, mas 4 bairros omissos e geometria de 2023 ainda sem dados digitais específicos. SEM importar AIS antigas como atuais por rótulo, SEM distribuir CVP agregado para bairros, SEM mudar geometria GA CRTF. scripts/r612_versioned_roster_audit.py gerou data/runtime/research/r612_archival_2023_roster_coverage.json (IGNORED); tests/test_r612_ais_roster_coverage.py; relatório docs/R612_AIS_ARQUIVO_2023_COBERTURA_20261010.md; minuta docs/R612_SOLICITACAO_MALHAS_OFICIAIS_20261010.md **NÃO ENVIADA**. Ledgers de verdade CVLI em 0 episódios confirmados, 2027B1 holdout FECHADO. **PRÓXIMO R6.13:** obter/arquivar arquivos geocartográficos OFICIAIS por ano com vigência, autor/fonte/CRS, criar interseções entre geometrias DATADAS para um crosswalk verdadeiro e viabilizar revisão externa de onset/duração, sem mais tuning 2024/25. Tudo SOMENTE STI01 Remote, sem conector GitHub/push, banco, Screenshot, produção ou deploy.



**R6.11 EXECUTADO STI01 — AUDITORIA DE GEOGRAFIA AIS 2023/2025/2026 + REFERÊNCIA INDEPENDENTE PARA REGIMES, NENHUM MODELO NOVO.** Após R6.1–R6.10 demonstrarem apenas associação retrospectiva instável e nenhum início real de regime confirmado, criados src/crtf/ais_version_audit.py e src/crtf/independent_episodes.py e scripts/r611_regime_truth_geography_readiness.py. FONTES oficiais: Portaria 0034/2026 SSPDS reestrutura RISPs/AIS; PDFs 2025 AIS1..10, lista SSPDS 2026 AIS05/06/08/16–22; 2025→2026 correspondência NOMINAL 1→08,2→17,3→16,4→05,5→06,6→18,7→19,8→20,9→21,10→22 **NÃO É PROVA DE IDENTIDADE POLIGONAL**. Confirmado decreto municipal 1089/2023 muda nome **Dendê→Rachel de Queiroz**, NÃO novo bairro nem novo crime. **3 DIVERGÊNCIAS DOCUMENTAIS** nas listas de AIS: Praia de Iracema listada na 2025 AIS1 mas omitida na página web 2026 AIS8, embora notícia oficial 2026 inclua-a AIS8 (possível omissão da web, NÃO provar movimento); Jardim das Oliveiras omitido em uma lista SSPDS CVLI 2025 AIS7 mas presente noutra lista retrospectiva 2025 e na atual AIS19; Aracapé/Novo Mondubim omitidos numa lista CVLI 2025 AIS9 mas aparecem em lista retrospectiva e AIS21. O PDF FIC retrospectivo foi indexado mas o link direto estava inacessível na pesquisa, portanto há PENDÊNCIA DE RECUPERAÇÃO DOCUMENTAL. Crosswalk 121/121 bairros IPLANFOR, mas 2023 completo/2026 versão de fronteira efetiva não autenticados: comparações geográficas CONFIRMATÓRIAS foram BLOQUEADAS. Os resultados R69/R610 permanecem **EXPLORATÓRIOS**, e 2026 não deve ser tratado com numerador geográfico antigo. Protocolo schema separa (A) candidatos do detector (jamais truth labels), (B) episódios de contexto externo suportados por 2 origens e 2 revisores cegos com data/geografia válida, e (C) CVLI FUTURO anotado por revisores cegos ao modelo como OUTCOME, **não causalidade**. Ledger inicial vazio: **0 episódios REAIS CVLI confirmados**, nenhuma precisão/recall real estimável; R6.6 único candidato não passou robustez R6.7. Minuta local docs/R611_PROTOCOL_FREEZE_MANIFEST.json SHA256 **348de76e2ea3b4cd8cc5f340a3eb5065f039d037926429c4353c93f85dbafb06**, apenas fingerprint local, NÃO registro externo ou timestamp independente. Resultados privados data/runtime/research/r611_ais_and_ground_truth_readiness.json (ignored), docs/R611_AIS_REGIME_EVIDENCIA_20261010.md e tests/test_r611_ais_and_episode_truth.py. PRÓXIMO R6.12: auditoria de crosswalk territorial com fontes cartográficas datadas e coleta independente de documentação/onsets; não continuar testando rankers/arquiteturas usando 2024/25 já inspecionados. Não mexer no repo remoto, GitHub connector, deploy, dados fonte, Screenshot, mapa de risco operacional, banco, nem abrir 2027B1.



**R6.10 EXECUTADO NO STI01: TESTE CVP DIÁRIO EM JANELAS L14/30/60 ANTES CONTRA CVLI FUTURO H14/30/60; RESULTADO NÃO GENERALIZÁVEL PARA RUPTURA, CVP LOCAL 2025 GANHA POUCO EM VOLUME MAS NÃO ANTECIPA CRESCIMENTO.** Dados CVP oficiais 2009–2025 XLSX detalhados, já verificados no R69; scripts/sspds/r610_cvp_daily_ais.py extraiu **11.739 dia×AIS** somente 2023–25, conciliando TODOS mês×AIS anteriores e totais Fortaleza CVP 2023=29121,2024=25085,2025=19033. Ausentes AIS=1218,1003,943 eventos (4-5%), excluídos de variáveis locais; nunca atribuir bairro. CVLI JSON SSPDS (2023=738, 2024=834, 2025=743), 121 bairros cruzados com 10 AIS históricas, 18 pares geográficos reais de vizinhos. Teste rigorosamente temporal sem target overlap: para H14/H30/H60, cutoffs espaçados H dias dentro de cada ano, treino 2023 Jul-Dec para 2024, treino 2023 Jul–2024 Dec para 2025; jamais usa eventos após cutoff para features, primeira janela histórica de até 180d, 2026/2027 SEM ACESSO. Modelos PoissonRegressor alpha=.3 congelado: M0 CVLI lags 14/30/60 + sazonalidade/identidade da AIS/tendência, M1+CVP município (somente AIS conhecida), M2+CVP LOCAL volume+aceleração dos últimos L dias, M3+CVP das AIS VIZINHAS (grafo fronteira >=50m). PROTOCOLO PRIMÁRIO FIXADO antes de resultados: L30 → H30, outros 8 braços são SENSIBILIDADE, NÃO selecionar a posteriori. **2024**, M0 deviance **2.775747** vs M1 4.279057, M2 4.334144, M3 **4.292265** (CVP PREJUDICOU); AP proxy crescimento M0 **.619469**, M3 .486839. **2025** M0 deviance **2.063945**, M1 2.080429, M2 **1.954789**, M3 1.956802 (só CVP LOCAL melhorou pouco o volume; vizinho NÃO ganha sobre local); AP proxy crescimento M0 **.507315**, M3 .398980 (PIOR). Teste primário cobre 120 ÁREA×JANELAS DE 30 DIAS por ano (360d dos 365/366), contabilizando 818 CVLI testados 2024 e 736 em 2025; nulos não avaliados da sobra anual não confundidos. Delta deviance incremental espacial M3−M2 (REDUÇÃO positiva=ganho), 2024 +.041879 CI bootstrap descritivo 95% [-.977124,+1.165642]; 2025 **-.002013** CI [-.060734,+.059865] — SEM ganho robusto de vizinhos. Delta total M3−M0 2024 -1.516518 e 2025 +.107142 CI [-.031695,+.239684]. Grid 9 janelas: para futuro60d ganho 2025 M3−M0 negativo nos 3 lookbacks; para futuro14d ganho positivo fraco, para futuro30d ganho pequeno mas 2024 frequentemente negativo. Placebo TEMPORAL CVP defasado ainda MAIS 60 DIAS: 2024 modelo M3 CVP recente dev 4.292265, defasado dev **2.726471** (!), M0 2.775747; 2025 M3 recente 1.956802 < defasado 2.242066 (ano-inconsistente). Placebo ESPACIAL 48 grafos embaralhados 30/30: 2024 20/48 melhores que real; 2025 12/48 melhores que real; aparente informação topológica em 2025 versus grafos aleatórios NÃO produz ganho marginal sobre CVP local, não alegar causalidade/difusão; permutações não preservam grau da AIS por rótulo. **IMPORTANTE:** R69 mensal teve ganho CVP enorme em 2024, mas R6.10 com janelas dias e alpha=.3 teve reversão; evidência de ALTA SENSIBILIDADE da modelagem, SEM escolha oportunista do experimento positivo. 2024/25 já explorados em etapas prévias, NÃO holdout cego. Não existe rótulo de mudança de regime independente, só target contagem e proxy crescimento. Código scripts/r610_cvp_lagged_future_cvli.py, scripts/r610_primary_uncertainty_placebo.py, scripts/sspds/r610_cvp_daily_ais.py; testes tests/test_r610_cvp_daily_lags.py; saídas agregadas ignored data/runtime/research/r610*.json; relatório docs/R610_CVP_14_30_60_ANTECEDENCIA_CVLI_20261010.md. **PRÓXIMO:** congelar novos modelos CVP→CVLI até definir regime independentemente, documentar AIS 2023/2026 versionadas e planejar validação verdadeiramente futura e cega. Sem misturar AIS 2026, facções, reprocessar fonte operacional, rankings/alertas no Screenshot, GitHub conector/push, BD, deploy. Holdout 2027B1 intacto.



**R6.9 EXECUTADO NO STI01: CVP OFICIAL DA SSPDS E VIZINHANÇA PARA ANTECIPAÇÃO DE AUMENTO CVLI. RESULTADO MISTO, NÃO GENERALIZA.** Respondendo à hipótese do usuário: existe padrão QUANTITATIVO de CVP local/vizinho antes de acréscimo ou ruptura de CVLI? O banco interno CVP era incompleto, mas recuperamos planilha oficial detalhada data/raw/sspds_publicacoes/CVP_2009_a_2025.xlsx com 832770 ocorrências Ceará e 575631 Fortaleza ao longo de todo período, dados AIS, município, data/hora SEM BAIRRO/COORDENADA do CVP individual. scripts/sspds/r69_cvp_ais_monthly_aggregate.py extraiu com stdlib OOXML 2023 29121 CVPs, 2024 25085, 2025 19033 EXACTAMENTE conciliados com SSPDS; sem AIS 1218/1003/943 respectivamente (4–5%) são reconhecidos mas NÃO imputados. DOCUMENTADO: rótulos XLSX de AIS novas (05,06,08,16..22) DIVERGEM da numeração dos PDF antigos AIS1..10; correspondência histórica pelos BAIRROS e meses oficiais 2024/25 verificada (Jan2024 AIS08 = PDF AIS1 =153, Jan2025 =108; AIS16=PDF AIS3=163, AIS05=PDF AIS4=111). Criado src/crtf/cvp_historical_crosswalk.py com nomes de AIS publicados SSPDS e geometria IPLANFOR: 121/121 bairros, 10 áreas, 18 pares geográficos de vizinhos reais compartilhando borda >=50m, sem regiões isoladas; compatibilização 2023/25 é EXPLORATÓRIA porque AIS 2026 mudou — 2026/2027 excluídos. CVLI provenienciado staging SSPDS JSON: 2023 **738**, 2024 **834**, 2025 **743**, agrupados bairro→AIS. Aqui 2023=738 versus 737 de experiências R6.2–R6.8 por filtro do carregador geoespacial; NÃO comparar amostras como idênticas. scripts/r69_cvp_neighbor_incremental_benchmark.py gerou painel de 10 AIS por mês, features CVLI somente de t-1..t-3 mais sazonalidade/tendência e quatro braços PoissonRegressor alpha .1: M0 CVLI; M1 +CVP conjunto municipal de AIS reconhecidas; M2 +CVP local; M3 +CVP nas áreas adjacentes. Alvo: CVLI MÊS SEGUINTE, não regime validado; adicional proxy heurístico de aumento CVLI com AP. Temporal 2024 treino Jul–Dez2023 60 área-meses/teste 120; 2025 treino Jul2023–Dez2024 180 área-meses/teste 120. Desvio Poisson 2024 M0=7.367755,M1=5.629760,M2=5.607722,M3=**3.213082** (forte mas só 60 amostras treino!); 2025 M0=**2.056214**,M1=2.129233,M2=2.072313,M3=2.137073: CVP NÃO ganha em 2025. AP proxy crescimento em 2024 M0=.498604 vs M3=.207708, em 2025 M0=.331085 vs M3=.259442; CVP piora justamente capacidade de detectar CRESCIMENTOS. Incremento espacial isolado M3-M2 (redução de deviance positiva=melhora): 2024 **+2.394640** CI bootstrap blocos 3 meses [+.791730,+4.123149]; 2025 **-0.064761** CI [-.288143,+.114081], de modo que NÃO generalizou. Placebo 48 topologias de AIS embaralhadas em 2025: deviance grafo verdadeiro 2.137073, mediana aleatório 2.110523, **28/48 grafos falsos melhor**; sem evidência de contiguidade preditiva estável. scripts/r69_direct_cvp_increments.py e tests/test_r69_cvp_neighbor_benchmark.py. Docs R69 completos docs/R69_CVP_LOCAL_VIZINHO_CVLI_20261010.md e resultados agregados ignorados data/runtime/research/r69_*.json. **NÃO afirmar que CVP causa ou explica ruptura real**: apenas CVLI contagem e proxy crescimento; não há ground truth regime independente, no treino 2023 demasiado pequeno, 2024/25 JÁ inspecionados em outras pesquisas. Próximo R6.10 possível: explorar datas diárias de CVP oficial por AIS (janelas14/30/60) com desenho pré-fixado e validação rigorosa, sem otimizar valores 2025 e SEM abrir 2027B1 ou aplicar 2026 malha diferente. Não exportar ranking territorial, não ativar Screenshot/prod. No GitHub conector/push, DB, API, deploy.



**R6.8 REALMENTE EXECUTADO LOCAL STI01 — LOGISTIC-NORMAL DINÂMICO COM FILTRO DE PARTÍCULAS, PREVISÃO COMPOSICIONAL PREQUENTIAL. RESULTADO NEGATIVO PARA DETECTOR REGIME, QUASE EMPATE COM MÉDIA ADAPTATIVA.** Pesquisa atual: Saxena/Chen/Silverman AISTATS2025 PMLR 258:442–450 para MLN-DLM; comparação Katz/Brusch/Weiss 2024 B-DARMA. IMPLEMENTADO src/crtf/logistic_normal_filter.py: logits gaussianos AR1 rho=.90 sd estacionário=.50 em K10 aninhado de K35-geografia fixada SOMENTE 2023; transformação softmax(log proporções2023 + estado), emissão Dirichlet-multinomial phi75 (hipótese 2023 do R6.5), bootstrap particle filter 256 partículas, ESS, resampling sistemático com seed. NÃO É Fenrir, modelo MLN-DLM inteiro, nem B-DARMA real. COMPARA três objetivos idênticos para proporção espacial condicional ao TOTAL MUNICIPAL N_t OBSERVADO na mesma quinzena: DM estático p_2023, DM média dinâmica com desconto .80/35 pseudoeventos e DM particle logistic-normal. NÃO prevê total futuro absoluto CVLI. 60 quinzenas completas 2024-01–2026-04-20 exclusive, **1675 CVLI**, 12 bins de aquecimento, **48 bins /1266 CVLI avaliados**. Log-score médio por CVLI estático -0,6016677, simples adaptativo **-0,5848525**, PF -0,5849337; PF - simples = **-0,000081** por CVLI, não avanço. Bootstrap circular por blocos pareados 4 quinzenas, 2000 repeats: diferença PF vs simples IC95% exploratório **[-0,006447,+0,007582]**, vs estático [+0,016734], IC [-0,002632,+0,043039]. 2024 (15 bins/447 CVLI) PF vs simples -0,009639; 2025 26/738 +0,002736; 2026B1 apenas 7 bins/81 CVLI +0,026999 sem generalização. Modelo adaptativo um baseline competitivo e barato; 2025/26 JÁ INSPECIONADOS; malha K10 escolhida em R6.6 retrospectivo (sem blind). Simulação: escore de não-estacionariedade = soma últimos 4 ganhos log-likelihood PF-vs-estático, limite global max de 64 quinzenas calibrado 40 nulos IID phi75, surto total municipal e nulo forte macro AR1 rho=.90 sd=.85 + phi75; pior q95 **43,444985**. 36 trajetórias independentes por cenário: **0/36** detecções nas rupturas macro para cima/baixo, 0 alarmes nos 3 nulos observados; máximo real 10,743954 < 43,444985, 0 candidatos, NÃO provar ausência de transições. Verificação Monte Carlo 5 seeds cada 256 e 1024 partículas: PF vs adaptativo em 1024 entre -0,0021014 e +0,0003197 (média -0,0009309), portanto sem ganho consistente mesmo reduzindo erro Monte Carlo. Artefatos docs/R68_LOGISTIC_NORMAL_PREQUENTIAL_20261010.md; scripts/r68_dynamic_composition_benchmark.py, scripts/r68_score_uncertainty.py, scripts/r68_particle_stability.py; testes tests/test_r68_logistic_normal_filter.py; saídas agregadas r68*.json em data/runtime/research ignorada. **CONCLUSÃO:** modelos R6.1–R6.8 ainda não validam onset de regime, nem previsão operacional; mais complexidade não superou baseline adaptativo. **R6.9 EXECUTADO (ver topo)**: CVP oficial geograficamente agregado e testado local/vizinho contra contagem futura e proxy de crescimento CVLI. Ainda faltam rótulo real INDEPENDENTE de ruptura, revisão de qualidade de registro e validação prospectiva; 2025/26 previamente examinados, observatório factual ainda pendente. Nenhum uso de facções, AIS históricos, dados 2022 candidato ou futuro 2027B1, GitHub conector/push, MySQL, Screenshot, app, deploy ou pipeline.



**R6.7 EXECUTADO NO STI01 — CONCLUSÃO NEGATIVA, CANDIDATO GLOBAL R6.6 NÃO RESISTIU A DEPENDÊNCIA TEMPORAL FORTE.** A partir do detector global R6.6 GLR multinomial normalizado G²/(K-1), 35 territórios KMeans fixo de 2023 e K10/K15 aninhados, janelas 28/56/84d, histórico 168d, horizonte 64 bins de 14d; foram criados nulos sintéticos com AR1 sobre log-proporções de território, phi75 Dirichlet, surto urbano sem mudança territorial, deriva espacial gradual e perturbação fictícia de classificação. **Primeiro AR1 moderado rho=.75, sd=.35**: 120 trajetórias nulas por tipo (IID phi75, surto municipal + phi75, AR1 phi75), maior dos q95 sobre máximos globais em todas K/escalas/cutoffs; limiar R6.6=5,28603 passou a **5,442958**; ainda 6/60 séries estacionárias com falsos alarmes no AR1; **macroárea observada autocorrelação lag1 mediana só 0,0286**, stress visível inadequadamente fraco; no histórico 60 quinzenas 2024-01 até 2026-04-20 (1675 CVLI), candidato R6.6 ainda sobrevivia max 5,761785 >5,442958. **SEGUNDO STRESS ADICIONAL EXPLORATÓRIO PÓS-HOC**: nulo AR1 COERENTE DE MACROÁREA rho=.90, sd log-odds=.85, phi75; 128 trajetórias para calibrar; autocorr lag1 OBSERVADA nas contagens =0,4331 mediana, limite nulo q95 subiu a **9,413075**; simulação independente com 80 trajetórias estacionárias de forte persistência: limiar R6.6 38/80 FALSOS alertas, moderado 34/80, forte 4/80; choque abrupto macrorregional positivo sob AR1 moderado R6.6 21/80 séries alarmadas, moderado 17/80, forte **0/80** (sacrifica sensibilidade). No histórico real o MESMO escore max 5,761785 FICA ABAIXO de 9,413075, portanto **ZERO candidatos sob stress forte**. Logo o único candidato R6.6 não é robusto a um modelo plausivelmente mais persistente, mas essa persistência forte é HIPÓTESE DE SENSIBILIDADE não parâmetro validado; não provar que mudanças não existem. Avaliação histórica 2025/26 JÁ INSPECIONADA; não usar métricas para escolher limiar, não declarar tese resolvida. O zero de alarmes sob stress não é sucesso preditivo. O piloto NÃO implementa DARMA nem logistic-normal state space FITADO, nem block-bootstrap real; apenas geração sintética de cenários autocorrelacionados. Literatura recente discutida em docs/R67_AUTOCORRELACAO_PERSISTENCIA_CONTROLES_20261010.md. Código src/crtf/temporal_nulls.py; scripts/r67_temporal_null_audit.py, scripts/r67_persistent_macro_stress.py; tests/test_r67_temporal_nulls.py, tests/test_r67_persistent_stress.py; saídas agregadas privadas e ignoradas data/runtime/research/r67*.json. **R6.8 FOI EXECUTADO (VER TOPO):** logistic-normal AR1 com filtro de partículas e baseline temporal adaptativo, sem ganho prequential consistente do modelo complexo. **PRÓXIMO R6.9:** definição externa/independente de onset e duração, auditoria de geocoding e protocolo de validação prospectiva ANTES de nova seleção de modelos. R6.1–R6.7 não demonstraram detector de regime preditivo operacional. **SEM GitHub conector/push, deploy, DB, Screenshot, API/app, geolocalização, ou abrir holdout 2027B1.**



**R6.6 EFETIVAMENTE EXECUTADO NO STI01 — PESQUISA ESTATÍSTICA, SEM DEPLOY OU PREDIÇÃO OPERACIONAL.** Voltamos ao problema de raiz: 35 detectores locais exigem evidência forte demais para contagens CVLI esparsas. Implementado detector GLOBAL de ruptura DISTRIBUCIONAL multinomial entre histórico 168d e últimos 28/56/84d em janelas atômicas de 14d. Teste GLR global G² normalizado por (K-1) para remover tendência MATEMÁTICA do GLR bruto a escolher sempre K35 por flexibilidade, com limiar Monte Carlo sobre máxima estatística em 3 RESOLUÇÕES K10, K15, K35, 3 escalas, 64 cutoffs simulados (896d), comparando 2023-K35 fixo contra super-regiões K10/K15 formadas por uniões de células K35 com KMeans ponderado em eventos 2023 (não são malhas GA dinâmicas, não usar AIS). Para evitar FALSO positivo de mudança geográfica a partir de surto municipal, calibração nula foi EXPANDIDA, antes de fechar o resultado, a 3 tipos: IID multinomial, Dirichlet φ75, aumento apenas no total municipal 1,8x + φ75. Cada nulo 96 trajetórias, corte conservador de MAIOR q95 entre três, sem usar 2025/26 para escolher limiar. R65 local recalibrado com mesma janela e nulos para controle direto. Limiar R66 5,28603, local 9,35082; 40 simulações INDEPENDENTES/cenário. Aumento 3x SOMENTE em uma região fina: R66 0/40 detecções, R65 local 1/40; mudança MACROÁREA 2,5x sob φ75 (forte e coordenada): **R66 8/40** detectou (atraso mediano condicional em 8 casos 63d), R65 local 0/40; macro 2,5x iid: R66 1/40; macro descida .3x iid 0/40. Falsos alarmes R66: IID 0/40, φ75 estacionário 0/40, surto total municipal com mesma composição 4/40, stress φ35 4/40; controle FWER simulado 5% NÃO robusto para todos contextos reais. Ablação com limiares PRÓPRIOS por resolução no mesmo null K10/K15/K35: no macro aumento phi75 detectou respectivamente **8/40, 4/40, 1/40**; K10 maior sensibilidade experimental mas é mais grosso e efeito MAUP; não selecionar K10 posthoc com 2025/26. Histórico real SSPDS oficial 2024-01 a 2026-04-20 exclusivo (60 quinzenas COMPLETAS, 1675 CVLI): R66 combinado **UM CANDIDATO GLOBAL** ligeiramente acima do limiar (max 5,7618 vs 5,2860), vencedor K10; R65 local 0, ablação K15/K35 0. ISSO NÃO PROVA REGIME NEM INÍCIO REAL, sem verdade independente, e **nenhuma localização, coordenada ou ranking de regiões foi exportado**. Código src/crtf/global_composition.py, scripts/r66_global_composition_audit.py, scripts/r66_K_ablation.py, testes tests/test_r66_global_composition.py, docs/R66_DETECTOR_GLOBAL_COMPOSICAO_20261010.md, dados agregados ignorados data/runtime/research/r66_*.json. **Próximo R6.7:** nulos/autocorrelação temporal e qualidade de geocoding, detectar episódios globais com início/duração por fonte independente, eventualmente testar geometria GA versionada e validação real futura; não declarar a detecção operacional, muito menos correlação com facções. Todos os dados 2025/26 previamente inspecionados, 2027B1 blind holdout intocado. Sem GitHub conector, push, app, DB/MySQL, Screenshot, deploy, Telegram, registry.


**R6.5 EXECUTADO NO STI01 — META: controlar falsos alarmes em contagens territoriais raras usando escalas temporais e dispersão. RESULTADO NEGATIVO/INSTRUTIVO.** Implementado src/crtf/multiscale_change.py: série 14d atômica, 4 escalas 14/28/56/84d (aproximam 14/30/60/90), baseline anterior 168d, participação relativa no CVLI MUNICIPAL; suavização empírica 20 pseudo-eventos pelas proporções 2023, inflação de variância por Dirichlet-multinomial independente por quinzena. **NÃO É MODELO HIERÁRQUICO NEGATIVO-BINOMIAL COMPLETO; NÃO É BOCPD; NÃO É e-process.** Máximo global de evidência padronizada sobre 35 territórios, 4 escalas e todos os cutoffs, calibrado por SIMULAÇÃO totalizadora de trajetórias nulas estacionárias, alvo 5% FWER NO SIMULADOR APENAS. Testados 4 braços: 14d simples; multiescala sem pooling; multiescala pooling sem correção; multiescala pooling+dispersão. Na calibração de ESTRESSE IID+Dirichlet phi18 (96+96 nulos) limiar robusto=11,79411 e **0/32 detecções** em aumento 3x e queda 0,3x (também 0/32 aumento sob dispersão). Porém calibração ingênua IID (limiar 5,72469) gerou **201 falsos episódios em 32/32 trajetórias nulas sobredispersas**, mesmo quando mostrava acerto 11/32 em deslocamentos sob dispersão: GANHO FALSO, NÃO PROMOVER. Diagnóstico só 2023: 26 quinzenas completas 327 CVLI primeiro semestre e 403 segundo (7 eventos da sobra não usados), discrepância padronizada=371,02; simulação IID p<0,001, phi18 foi estresse exagerado. Grade phi somente 2023 entre 18 e 500 e ∞ encontrou **phi75** com mediana simulada 372,11; decisão sobre parâmetro via 2023H2 **NÃO É HOLDOUT CEGO**, geometria usa todo 2023. Novo piloto com phi75 estimado apenas 2023, calibração INDEPENDENTE 128+128 nulos IID+phi75, limiar 8,17075: 0/32 detecções aumento 3x, 0/32 quedas; apenas 1/32 aumento sob dispersão phi75, nulo sobredisperso 3/32 trajetórias com alarme; no real SSPDS 2024–2026B1 1675 CVLI em 60 quinzenas completas NENHUM candidato passou o limiar. NÃO é prova de ausência de transições, e sim detector demasiadamente CONSERVADOR. Fonte CVLI SSPDS verificada 2023=737/2024=834/2025=743/2026=168; 2022 e facções não usados; holdout 2027 não tocado. Scripts scripts/r65_multiscale_hierarchical_audit.py, r65_calibration_sensitivity.py, r65_2023_dispersion_check.py, r65_fit_dispersion_2023.py, r65_phi75_multiscale_calibration.py; testes tests/test_crtf_multiscale_change.py; agregados ignorados data/runtime/research/r65*.json. **R6.6 FOI EXECUTADO (ver TOPO):** o detector GLOBAL de composição espacial com malhas K10/15/35 e controle de olhares repetidos encontrou sinal exploratório fraco; ainda falta atribuição territorial, data real de início e episódio definido independentemente. Próximo R6.7 é nulo temporal autocorrelacionado e validação mais forte. Observatório factual UX continua pendente. Git remoto/push, app, MySQL, Screenshot, Telegram, registry, deploy BLOQUEADOS.



**R6.4 EXECUTADO NO STI01 — RESULTADO NEGATIVO, SEM REGIME VALIDADO.** Para sair do ranking de contagens, implementado BOCPD sequencial 14d, em src/crtf/bocpd.py, tanto Gamma-Poisson com offset pelos CVLI totais municipais (aproximação que ignora y contido no total) quanto Beta-Binomial condicional de participação territorial, com posterior de run length, hazard 1/26 por quinzena, filtro mínimo de suporte e variação 1,5x, cooldown 3 bins. Calibração separada de limite probabilístico por máxima estatística sob 64 séries SIMULADAS nulas usando proporções territoriais somente 2023, horizonte 48 janelas, meta 5% FWER SOMENTE NO SIMULADOR. Limite Poisson=.677339 e BetaBinomial=.741761. Simulados 24 replicações por cenário com onset conhecido na quinzena 24, alvo = 3º território mais frequente em dados 2023 fixados, 35 regiões KMeans somente 2023: [nulidade 1/24 falso trajeto cada]; [aumento 3x detectado apenas **2/24** por BOCPD Poisson e Beta, R6.2 **0/24**]; [queda a .3x, detectado **0/24** por todos]; [surto municipal 1,8x sem redistribuição, **5/24 trajetórias Poisson** (6 episódios), **3/24 trajetórias BetaBinomial** (4 episódios), R6.2 0/24]. R6.2 foi adaptado experimentalmente a 14d bins mas consultado a cada 28d com bootstrap200 e BH, BOCPD cada 14d — **comparação de atrasos NÃO é justa para superioridade**. Nos dois choques positivos detectados, atraso mediano condicional 35d, amostra n=2: não generalizar. Real SSPDS 60 quinzenas completas 2024-01-01 a 2026-04-20 exclusivo, 1675 CVLI: ambas as versões deram **um episódio candidato ascendente** sem verdade-terreno, não alegar acurácia nem comparar volume de alertas com R6.2. DETECTOR INSUFICIENTE PARA PRODUÇÃO; posterior CP não é probabilidade de crime; sem facções, sem 2022 candidato, sem 2027. Scripts scripts/r64_bocpd_poisson_backtest.py, scripts/r64_beta_binomial_comparison.py; testes tests/test_crtf_bocpd.py e tests/test_r64_bocpd_backtest.py; outputs ignorados data/runtime/research/r64*.json; relatório completo docs/R64_BOCPD_POISSON_BETABINOMIAL_REGIMES_20261010.md. **R6.5 EXECUTADO ACIMA** com multiescala e suavização, ainda sem NegBin hierárquica completa e sem ground truth de episódios; próximo R6.6 global-primeiro, local-segundo. Auditorias R6.1–R6.4 NEGATIVAS quanto à demonstração de detecção ou antecipação confiável de regimes. Nenhuma modificação de API/app/registry, DB, Screenshot, Telegram, GitHub remoto, deploy. Não iniciar exportação operational.



**R6.3: PESQUISA E EXPERIMENTOS NOVOS EFETIVAMENTE EXECUTADOS NO STI01; SEM FACÇÕES, SEM PRODUÇÃO.** Pesquisados oficiais: LightGBM rank_xendcg (XE-NDCG), XGBoost rank:ndcg (LambdaMART), CatBoost YetiRank, BOCPD Poisson, STID, STAEformer, ACSAformer crime GNN, Chronos-2, TimesFM; bibliografia e LIMITES no relatório R63. Resultado concreto: Ground truth de regime AINDA NÃO EXISTE. Criado proxy estrito de crescimento sustentado de SHARE MUNICIPAL em mesma geometria KMeans35 FIXA estimada com dados 2023 SSPDS verificados (sem GA/facções): 2 janelas FUTURAS sucessivas 30d (>=2 CVLI cada) e ambas >1,35x a participação dos 120 dias anteriores. 2024 maio-nov TREINO = **7 queries×35=245 território-cutoffs, SOMENTE 22 positivos**; 2025 janeiro-nov já inspecionado = 11×35, 42 positivos; 2026B1 jan-mar sensibilidade = 3×35, **6 positivos**. Rótulo É HEURÍSTICA NÃO regime confirmado, cutoffs com targets sobrepostos NÃO independentes. Grafo GEOGRÁFICO real com fronteiras >=50m: **80 arestas, 0 regiões isoladas**, criado apenas com geometria 2023. Feitos scripts/r63_auditar_rotulos_regime.py, scripts/r63_benchmark_rankers_regime.py, scripts/r63_resumir_benchmark.py; tests/test_r63_regime_model_selection.py; dados agregados privados ignorados data/runtime/research/r63_*.json. Sete modelos/controles fixados ANTES de ver scoring 2025/26: volume 30d, momentum, LightGBM XE-NDCG sem vizinhos, com vizinhos, XGBoost LambdaMART com vizinhos, CatBoost YetiRank com vizinhos, MLP pequeno 12-neurônios com vizinhos (não é STID). 2025 **AP** respectivamente .145879/.219481/**.271522**/.210643/.221971/.225611/.244891; NDCG@Top7 respectivamente .067592/.227748/**.235612**/.198676/.219267/.187370/.226877. AP LightGBM PIORA ao acrescentar vizinhos em 2025 (.271522→.210643), embora aumente em 2026B1 (.100021→.237048) sob SÓ 6 positivos, sem evidência robusta de influência vizinha. Precisão Top7 do XGBoost em 2025 .181818 = ~82% seleções não confirmam proxy. **NENHUM MODELO atingiu padrão para atuar como detector/preditor operacional de regime**; ANN/GNN profundas com só 22 positivos de desenvolvimento tenderiam a overfit. Deep modelos e Chronos-2/TimesFM pesquisados, NÃO IMPLEMENTADOS; priorizar BOCPD-Poisson/CPD com verdade-terreno independente, falsos alertas, atraso, duração e controles/placebos ANTES de mais ranking. 2027B1 holdout PROTOCOLADO não foi consultado. Dependências xgboost==3.0.5, catboost==1.2.8, lightgbm==4.6.0 apenas .venv STI01 e requirements-research.txt; sem alteração em requirements.txt runtime, app, DB, Screenshot, registry, Git remoto ou deploy. **R6.4 e R6.5 executados acima, negativos; próximo R6.6:** detectar ruptura da composição espacial municipal ANTES de buscar contribuição territorial; observatório factual UX continua pendente.



**CORREÇÃO FUNDAMENTAL DO USUÁRIO: NÓS NÃO DETECTÁVAMOS REGIMES NEM TENDÊNCIAS!** R6.1 só rankeava incremento de CVLI no próximo mês, diferente de detecção de tendência persistente/ruptura/antecipação. R6.2 iniciou DETECÇÃO OBSERVACIONAL real. Implementado src/crtf/regime_detector.py: 7 janelas disjuntas de 30 dias antes de cutoff, participação relativa de cada região em CVLIs municipais; GLR binomial com bootstrap do MÁXIMO da varredura (1024 nulos) e BH-FDR 10% por cutoff 35 territórios; candidata a ruptura exige deslocamento de participação ≥1,4×, mínimo 4 CVLI antes/depois, sustentação últimos 60d. Tendência preliminar separada: posterior Beta 90d antigos vs últimos 60d, efeito >=25%, P>0,90 SEM múltipla correção; não é previsão. Recusa evidência insuficiente e distingue alta CONCENTRAÇÃO sem ruptura. scripts/r62_detectar_regimes_observados.py e scripts/r62_resumir_persistencia.py, tests/test_crtf_regime_detector.py e tests/test_r62_persistencia.py. Dados reais de origem verificada SSPDS 2023+, GEOGRAFIA FIXA KMeans35 construída só em 2023, 29 cutoffs mensais 2024-01 a 2026-05 com janelas somente anteriores, 29×35=1015 avaliações: ruptura ascendente 5, descendente 4, screen subida 65, queda 70, volume alto SEM ruptura 192, sem evidência 679. NOVE flags de ruptura = SETE episódios únicos, SÓ UM repetiu em três cutoffs consecutivos (A10 descendo 2025-12 até 2026-02; id só dessa malha, não bairro/AIS). **CRÍTICO**: não equivalem a nove REGIMES CONFIRMADOS, não há validação externa de verdade-terreno/lead time; autocorrelação entre janelas e FDR por cutoff não controlam pesquisa sequencial. 2025/26 já inspecionados; NÃO É predição validada. Agregado ignorado data/runtime/research/r62_observed_break_trend.json. **R6.3 foi realizado e descrito no topo**: benchmark exploratório de rankers sobre proxy de crescimento sustentado, que NÃO constitui verdade-terreno de regime. R6.4 de BOCPD executado acima; ainda falta ground truth real independente de episódios e calibração seqüencial antes de antecipação. Observatório só publica dados factuais revisados; não ativar flags. Sem Github conector/push, MySQL, Screenshot, Telegram, registry ou deploy.



**R6.1 REALMENTE EXECUTADO NO STI01:** Novo experimento quatro braços, src em scripts/r61_quatro_bracos_ranking.py, resumo scripts/r61_resumir.py, testes tests/test_r61_quatro_bracos_ranking.py. Objetivo CRÍTICO: antecipar *aumento absoluto MENSAL* de CVLI (rótulos 0–3, não P75 nem probabilidade) nos MESMOS **121 bairros oficiais**, comparando [bairro fixo + regra], [bairro fixo + LightGBM LambdaRank], [G_t GA espaço-temporal + regra], [G_t GA espaço-temporal + LambdaRank]. Fonte privada SSPDS individual verificada 2023=737, 2024=834, 2025=743, 2026=168; 2022 NÃO admitido. KMeans base somente 2023; GA adapta a cada quadrimestre usando SOMENTE eventos passados, congela G_t dentro do quadrimestre (sete atualizações/propostas entre 2024-01 e 2026-01, **6/7 aceitas; 2025-01 recusou mudança**). Features recortes antes da data de decisão e 35 regiões projetadas nos bairros por sobreposição real de POLÍGONOS (cobertura >=97% para incluir 121). LightGBM 4.6 instalado SOMENTE .venv e requirements-research.txt separado, 70 trees, 7 folhas, seed42, treino supervisionado nove queries mensais 2024 Apr–Dez (9×121=1089); sem treino em 2025/26. Ajuste fundamental FEITO: alvos de meses civis INTEIROS e contíguos, descontando histórico 30 dias pela duração do mês, sem sobreposição fevereiro nem omissões 31º dia; totais reconciliados **2025 743, 2026B1 104**. Resultados 2025 (NDCG@20 / AP heating / Capture@20 volume): bairro-regra .153771/.206798/.487658; GA-regra .171154/.214843/.334801; bairro-LambdaRank .395381/.372618/.349246; GA-LambdaRank .400943/.380595/.344871. **Ganho majoritário vem do ranker; incremento GA pequeno (NDCG +.005563, AP +.007977, Capture -.004376).** GA-LambdaRank vence por NDCG 7/12 e AP 9/12 meses. False-alert fraction Top25 GA-LGB .62, logo NÃO USAR COMO RISCO OPERACIONAL. 2026B1 sensibilidade: NDCG bairro-rule .151246, GA-rule .203512, bairro-LGB .325601, GA-LGB .364946; Capture GA-LGB .488173 vs bairro-LGB .377762 (somente 104 CVLI, período JÁ INSPECIONADO). 2025/26 não são holdout cego, 2027B1 protocolo permanece fechado. O observatório atual Flask/Leaflet ainda NÃO tem geometria operativa ativa no STI01 e não fica pronto com este experimento. **R6.2, R6.3 e R6.4 já executados acima; R6.5 é a próxima etapa científica:** ampliar robustez dos detectores e construir validação de rupturas contra episódios reais independentes, medindo atraso e falsos alarmes. Ainda pendente a entrega de observatório factual UX com fonte validada e sem promover sinais experimentais. GitHub conector, push, MySQL, Screenshot, Telegram, registry/deploy BLOQUEADOS.



**MUDANÇA DE DIREÇÃO APROVADA PELO USUÁRIO:** O CRTF É UM OBSERVATÓRIO NATURAL, não um repositório exclusivo da dissertação. GA deve aprender geometria que **concentre contrastes ESPAÇO-TEMPORAIS de CVLI**, com regularização de área, suporte e estabilidade; ranker (LightGBM LambdaRank) deve aprender a PRIORIZAR FUTURAS TRANSIÇÕES DE REGIME a partir das séries da geometria, sem jamais usar CVLI após o cutoff. Atenção: total bruto CVLI sobre partição completa é CONSTANTE, não fitness. Produto factual observado (sem predição) deve funcionar independentemente da pesquisa; rank experimental identificado e proibido de divulgação operacional até validação.

**R6.0 PILOTO EXECUTADO NO STI01:** src/crtf/arte/tension_objective.py integra fitness com NDCG interno de janelas históricas + HHI e penalidades de áreas ínfimas e pouco suporte, via GA já existente. scripts/r6_genetic_tension_pilot.py; dados oficiais verificados 2023/24, 1.571 CVLI (últimos 600 dias dentro do cutoff 2024-12-31: 1.328 eventos); 2022 candidato NÃO lido, 2025/26 NÃO acessados para fit/score, holdout 2027B1 intocado. Seed42, população8, 3 gerações: NDCG de treino 0,145537→0,165038; objetivo 0,117506→0,133103; melhora ajustada +0,014664, movimento médio 35m, atribuição alterada 0,191%; gate de treino ACEITO, apenas PROPOSTA, **SEM AVALIAÇÃO FUTURA NEM LightGBM FIT**. Testes tests/test_crtf_tension_objective.py; dados agregados privados data/runtime/research/r6_tension_ga_pilot.json; LightGBM 4.6.0 instalado só .venv, não adiciona dependência runtime. R6.1 EXECUTADO E DOCUMENTADO NO NOVO CHECKPOINT ACIMA; os quatro braços usam o mesmo alvo futuro externo em 121 bairros. 2025/2026 já inspecionados; não tuning neles. A aplicação CRTF tem API e Leaflet mas **a geometria operacional ainda não está registrada** no STI01; sync-status registrou 5701 eventos no CSV legado e ausência de snapshot. Validar fonte operacional antes de ativação. Git remoto/push, MySQL writes, Screenshot, Telegram, deploy, geometrias ativas BLOQUEADOS.



**R5.4 EXECUTADO (STI01, sem produção):** replay congelado R5.2 (5 seeds SA35 de 500 iterações; 2022–24, incluindo candidato 2022 SEM origem individual JSON; controle de fingerprint e igualdade de seleção). Calculou interseções geométricas reais de 35×35 polígonos em EPSG:31984 e casamento por máximo de área, mais Jaccard de vizinhança por fronteira compartilhada ≥50m. Seed 7 dois controles do gerador espacial puro (já elegíveis no R5.2): concordância territorial média por área **0,5218**, Jaccard de vizinhança **0,4714**; condicionados (quantidade 4/2/3/2/1 nas seeds 7/19/42/73/101): área média por seed **0,5061/0,5386/0,5453/0,6099/0,4414** e adjacência **0,4610/0,3627/0,3925/0,5546/0,3417**. Assim pareamento de histogramas NÃO equivale a geografia/topologia equivalente; não atribuir vantagem R5.3 ao fitness temporal do SA. Script scripts/r54_topologia_real.py; testes tests/test_r54_topologia_real.py; agregado local ignorado data/runtime/research/r54_topology_area_overlap.json. R5.4 NÃO calculou risco ou CVLI futuro. **Holdout prospectivo 2027B1 pré-registrado e EMBARGADO até ≥2027-05-01**, manifesto docs/R54_HOLDOUT_2027B1_PROTOCOL.json, SHA256 0fd394e8fb6fb501764de375dee91e94b52eb1e16340abf0edf27c36993a358d, código scripts/r54_holdout_pre_registration.py e testes tests/test_r54_holdout_pre_registration.py. Fonte 2022 não aprovada sem JSON individual; treino até 2026-12-31 ainda incompleto; cinco seeds precisam controles espaciais elegíveis suficientes; NENHUMA previsão 2027 foi feita. O gate de prontidão NUNCA autoriza scoring/deploy sozinho. **R5.5 SUPERADO pelo novo roteiro R6.1 acima:** desacoplar contribuição de geometria GA, ranking LambdaRank, e sua interação; sem olhar holdout 2027. Sem GitHub conector/push, MySQL, Screenshot, Telegram, CI, deploy ou mudança no registry.



**R5.3 CONCLUÍDO, SEM PROMOÇÃO:** STI01, branch main, seeds 7/19/42/73/101, SA35 500 iterações; replay determinístico de geometrias R5.2, mesma coorte e gate por área/suporte 2022–24. Com exigência ≥2 controles por seed, família gerada por KMeans espacial tem 2 controles elegíveis **somente na seed 7** (ARTE Brier2025 0,128030 vs média 0,129165). Família ajustada às marginais SA: 11 controles elegíveis em 4 seeds (7/19/42/73; 101 ABSTENÇÃO). 2025 ARTE vence média condicionada 2/4 seeds, individual 5/11; baseline bairro 0,127766 versus ARTE médio 0,128112, logo NÃO provamos ganho prognóstico. 2026B1 SENSIBILIDADE previamente inspecionada (104 CVLI): vantagem Brier ARTE sobre média dos condicionados 4/4 seeds, 10/11 controles — NÃO holdout cego. Mesmo nos controles de gerador espacial puro, seleção passa pelas marginais históricas do SA; portanto nem esses resultados elegíveis são independentes de todos os resumos ARTE. Sem inferência causal, p-valor, calibração ou previsão operacional. 2022 continua candidato sem JSON individual. Scripts scripts/r53_avaliar_controles_elegiveis.py e scripts/r53_resumir.py, testes tests/test_r53_avaliar_controles_elegiveis.py; artefato agregado privado data/runtime/research/r53_controlled_comparisons.json. R5.4 já executado acima: geometria real auditada; volume futuro RESERVADO no holdout 2027B1, ainda bloqueado. Git remoto, MySQL, Screenshot, Telegram, CI e deploy bloqueados.



**R5.2 VERIFICADO:** STI01, main, 5 seeds SA35 × 500 iterações, dados de desenvolvimento 2022–2024 (2022 CANDIDATO sem JSON individual). 90 controles espaciais puros por KMeans ponderado em densidade e amostragem uniforme de fronteira, **2/90** pares elegíveis pelos limites R5.1 área L1≤0,08, suporte L1≤0,16; ambos seed 7. Quatro sementes restantes sem controles puros pareados. Ajustes a 20 iniciações espaciais, com 640 tentativas condicionadas às *marginais de área/suporte* aprendidas pelo ARTE (SEM usar coordenadas/fitness temporal SA ou futuros): **12/20** aceitos, distribuídos 4/2/3/2/1 por seed 7/19/42/73/101. Estes 12 **NÃO são totalmente independentes de ARTE** e não satisfazem a exigência de ≥2 controles em todas as seeds. Concordância mediana de atribuição histórica, após correspondência ótima de regiões: puros 0,574442 e condicionados 0,577337; não equivale à sobreposição espacial plena. R5.2 NÃO testou AUC, heating, cooling nem CVLI futuros: viabilidade geométrica somente, sem promoção. Scripts scripts/r52_support_comum.py, scripts/r52_resumir.py; testes tests/test_r52_support_comum.py; dados agregados ignorados em data/runtime/research/r52_spatial_overlap_feasibility.json. **R5.3 foi executado e documentado acima;** o R5.2 permanece como auditoria anterior, sem avaliação futura. Screenshot/MySQL/deploy/push PROIBIDOS.

**R5.1:** 5 seeds ARTE-SA35, 500 iterações, 120 bairros externos. Controle nulo independe dos centroides SA, aceita somente se L1 de área ordenada ≤0,08 e L1 de suporte histórico ≤0,16, sem olhar futuro. Foram examinadas 750 propostas (150/seed); **0 pareadas elegíveis**: comparação com controles pareados metodologicamente **BLOQUEADA**, não vitória nem derrota ARTE. Ablação real um vs dois anos homólogos: em 2025 Brier histórico direto 0,137583→0,127766; ARTE 0,138463→0,128112; o histórico simples se mantém superior ao ARTE em 2025. 2026B1 é somente sensibilidade. Fonte 2022 candidata sem proveniência JSON individual; NÃO há holdout cego. Scripts scripts/r51_pareamento_ablacao.py e scripts/r51_resumir.py; testes tests/test_r51_pareamento_ablacao.py. R5.2 já executado e documentado acima; conservar o resultado negativo deste pareamento R5.1 como etapa histórica. MySQL/Screenshot/publicação/push continuam proibidos.


**R5 VERIFICADO:** 5 seeds SA-35, 500 iterações, 30 controles KMeans independentes de fitness temporal; alvo externo 120 bairros comuns; treino de classificação até 2024, avaliação 2025, 2026B1 apenas sensibilidade. Brier 2025: histórico direto 0,127766; ARTE 0,128112; controles 0,126362. ARTE superou apenas 2/30 controles, NÃO comprovando antecipação. 2026B1 ARTE 0,134992 vs controles 0,134403; 16/30 vitórias individuais. Controles independentes **AINDA NÃO PAREADOS** por área/suporte, e 2022 continua candidato sem JSON individual. R5.1 já executado e registrado acima; não repetir como pendência. Código scripts/r5_independent_transitions.py, sumário scripts/r5_resumir.py, testes em tests/test_r5_independent_transitions.py; 92 testes aprovados. Git remoto, MySQL, Screenshot e publicação BLOQUEADOS.

**Atualizado: 2026-10-10 (Fortaleza). Leia este arquivo PRIMEIRO ao continuar em outro chat.**

**Repositório canônico:** https://github.com/Boanerges20297/report-preview-crtf
**Pasta canônica STI01:** C:\Users\STI01\Desktop\Projetos\Report Preview CRTF
**Branch atual:** main. O diretório Report Preview CRTF Integration preserva a branch histórica anterior e não é mais o projeto principal.

## Decisão estratégica do usuário

Há UM novo produto experimental **Report Preview CRTF**, derivado da
dissertação SuperTese/CRTF. O código antigo Report Preview é **acervo**
e fonte de componentes, não base da nova interface. O operacional vê
o **screenshot-report_preview**, não o backend de pesquisa.

Objetivo: geometrias evolutivas que se adaptem ao contexto temporal,
por GA ou ARTE, mas sem confundir observação, detecção de estados
territoriais e previsão estatística. Manter memória territorial
entre versões, rastreabilidade, controle de falsas sinalizações,
abstenção quando faltar evidência e nenhuma causalidade artificial
sobre crime/facções.

## AIS: decisão revisada de modelagem (10/10/2026)

**Não harmonizar AIS antigas como pré-requisito para a geometria genética.**
O GA/ARTE aprende unidades matemáticas próprias com latitude, longitude,
tempo, elegibilidade do CVLI/CVP, geometria versionada e cutoff.
A AIS administrativa pode ter mudado de divisão/numeração e não entra
como variável de treinamento, fitness ou limite das regiões genéticas.

O número AIS original fica preservado apenas para referência operacional.
**Territórios CRTF não são novas AIS oficiais.**
Se algum painel exigir tendência por AIS, usar uma malha oficial
explicitamente datada ou não comparar períodos. A independência da AIS
não elimina a necessidade de validar proveniência, duplicações e cobertura
histórica de CVLI/CVP.

Contrato completo: docs/CONTRATO_TERRITORIAL_SEM_AIS.md.
Teste: tests/test_crtf_adaptive_ga.py (AIS distintas, mesma geometria).

## NOVO CHECKPOINT — conciliação pública CVLI/CVP e bairros

**Leia docs/AUDITORIA_SSPDS_E_GEOMETRIA_20261010.md** para as
métricas completas e scripts reexecutáveis. As planilhas oficiais
2009–2025 da SSPDS foram salvas em data/raw/sspds_publicacoes/
(ignoradas pelo Git). CVLI público é por VÍTIMA; CVP é por
OCORRÊNCIA. Não presumir unidade idêntica ao dado MySQL.

CVLI Ceará 2022: 2.970 vítimas oficiais e 2.970 IDs técnicos
no MySQL; correspondência EXATA nos 923 agrupamentos
município×mês. Export candidato sem nomes em
data/raw/cvli_2022_mysql_candidato_nao_comprovado.csv; 307 sem
AIS, 3 eventos da capital sem bairro. Reexecução idempotente.
Proveniência individual NÃO comprovada por JSON: camada deve
permanecer separada e NÃO alimentar automaticamente modelo
científico. Carregadores ARTE rejeitam a marca
MYSQL_AGGREGADO_923_923_SEM_JSON.

CSV legado CVLI da capital em 2022 tem 810, mas fonte
oficial e MySQL têm 850. 2023–25 MySQL apresenta mais
registros que os totais oficiais apesar dos JSONs com volumes
conciliados; NÃO apagar duplicações por inferência.

Novo módulo src/crtf/arte/bairro_crosswalk.py: cruza
35 territórios matemáticos com 121 bairros por interseção
EPSG:31984, SEM qualquer AIS na otimização. Diagnóstico
conta 1.571 CVLIs 2023–24 na malha, com 0 perdas; um
bairro apresenta cobertura mínima 97,6958% em vez de
simular cobertura integral. Nunca interpretar rank de área
como probabilidade de crime.

**Próximo passo:** resolver unidade dos dados 2022 e CVP,
reconciliar 2026, então discutir benchmark adaptativo com
proveniência e R4 de memória territorial. Screenshot, Telegram
e pipeline operacional continuam BLOQUEADOS.

## Onde está cada coisa, no STI01

Projeto ativo:
  C:\Users\STI01\Desktop\Projetos\Report Preview CRTF
Branch Git local:
  main (novo repositório independente)

Legado PRESERVADO:
  C:\Users\STI01\Desktop\Projetos\Report Preview

Coletor fonte original PRESERVADO:
  C:\Users\STI01\Desktop\Projetos\dados\_status

Estudo científico paralelo PRESERVADO:
  C:\Users\STI01\Desktop\Projetos\Report Preview Audit

Screenshot operacional atual PRESERVADO:
  C:\Users\STI01\Desktop\Projetos\screenshot-report_preview (main)

Worktree EXPERIMENTAL do screenshot (sem deploy):
  C:\Users\STI01\Desktop\Projetos\screenshot-crtf-validacao
  branch feat/crtf-snapshot-operacional-20261010

**NÃO usar o conector GitHub ou Codex Cloud**: usuário pediu STI01
via Remote Desktop Commander, evitando consumo de franquia.
Sem automações/CI, pushes, releases ou merges sem pedido explícito.
Não gravar no MySQL sem autorização expressa e teste de conciliação.
Credenciais e dados brutos nunca entram no Git.

## Dados locais e integridade

data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv:
  fonte legada consolidada; não substituir sem conciliação.
data/raw/sspds_cvli_cvp_verificados.csv:
  base SSPDS com JSON de proveniência (12.779 ocorrências CVLI/CVP).
  SHA-256 usado no walk-forward:
  f6e59b022e92eceaaacc48c73a313b0d4875280a019fb4ce1e6b003db9b08ce4

O coletor scripts/sspds/processar_dados_status_mysql.py vem de
dados/_status; grava MySQL apenas com --confirmar-gravacao.
scripts/sspds/publish_local.py exporta staging sem campos pessoais.
A importação enriquece BAIRRO pelo ponto-no-polígono oficial de
Fortaleza (121 bairros; shapefile/GeoJSON em data/geography).
AIS vem da SSPDS, pode ser ausente. Nominatim é dispensado
para bairros de Fortaleza. Não atribuir bairros a outros municípios
com a malha da capital.

CVLI fonte comprovada: Fortaleza 2022=0 (lacuna!), 2023=738
(737 na filtragem espacial do ARTE), 2024=834, 2025=743,
2026=168 até jul/2026. Na referência direta SSPDS faltam no
espelho com JSON 25 eventos de agosto e 26 de setembro/2026.
CVP histórico ainda incompleto. Não treinar/promover com essa base
como se fosse integralmente conciliada. Dados sensíveis estão
ignorados via .gitignore.

Artefatos detalhados de fonte em docs/COLETOR_SSPDS_INTEGRADO.md e
docs/MIGRACAO_FONTES_LOCAIS.md.

## CRTF, ARTE e algoritmos

CRTF é o framework científico de baseline/heating/consolidated/
cooling e memória relativa por quadrimestre.
ARTE-35 originalmente usa SIMULATED ANNEALING, não GA.
GA-35 histórico da tese foi controle com resultado negativo.
O novo GA em src/crtf/arte/adaptive_ga.py é um **protótipo
evolutivo distinto**: seleção, crossover, mutação, penalidade por
movimentos/reatribuição e possibilidade de abstenção.
A geometria NÃO fica congelada para sempre: congelar somente
durante cada janela de avaliação para impedir vazamento futuro.
Novas versões G_t -> G_t+1 podem ser propostas depois, após
teste causal; nunca redesenhar retrospectivamente relatórios.

## Novos experimentos — resultado e onde encontrar

1. Protótipo inicial, um quadrimestre:
   docs/CRTF_GEOMETRIA_ADAPTATIVA_GA.md
   scripts/estudar_adaptacao_ga.py
   2025B3: fitness histórico GA melhorou, mas
   AUC D60->D120 fixo .97436 contra GA .97009;
   Capture@20% ambos .77778. Não é prova científica.

2. Walk-forward multiquadrimestral — CONCLUÍDO em 10/10/2026:
   scripts/avaliar_ga_walkforward.py
   docs/GA_WALKFORWARD_2025_2026.md
   Dados de resultados (locais e ignorados pelo Git):
   data/runtime/research/ga_walkforward_2025_2026.json

   Quatro quadrimestres completos 2025B1/B2/B3 e 2026B1;
   três seeds 7,19,42; checkpoints D14/D30/D60.
   Modelo GA evolui SEQUENCIALMENTE, cada decisão baseada
   só nos eventos até o quadrimestre anterior.
   Controle fixo KMeans35 2023-24; todos avaliados sobre
   MESMOS 121 bairros oficiais (CVLI apenas APÓS checkpoint).
   Capture@20% (futuros eventos no topo25 bairros):
      CONTROLE VOLUME90: 51,038%
      MALHA FIXA:        42,725%
      GA seed7:          41,986% (2 mudanças, 2 abstenções)
      GA seed19:         41,200% (4 mudanças, 0 abstenções)
      GA seed42:         41,384% (3 mudanças, 1 abstenção)
   AUC futuro CVLI>=1/bairro:
      FIXA 0,60597;
      GA 0,60637 / 0,61333 / 0,60398, respectivamente.
   Gate conservador hipotético 0,030 seed42 recusou 4/4
   atualizações (não usar como hiperparâmetro escolhido no
   período testado — foi um teste de sensibilidade).

   **Conclusão NEGATIVA honesta**: GA adaptativo viável, pode
   abster-se, porém ainda NÃO melhorou a concentração futura
   dos CVLI. Não inferir que fitness melhorado representa
   previsão melhorada; checkpoints/seeds não independentes.
   Este é experimento retrospectivo exploratório; 2025/2026
   já foram examinados e 2022 está incompleto.

## Publicações (tudo BLOQUEADO em produção)

scripts/publicar_crtf.py gera JSON agregado de 35 territórios,
somente se houver geometria verdadeira sincronizada.
scripts/copiar_crtf_screenshot.py tem caminho local e fallback
para Git remoto; REMOTE_PUBLICATION_ENABLED=False.
O screenshot antigo exige payload ST-GAT com Fortaleza/RMF/
interior, risco, momentum etc; NUNCA inventar equivalências
entre rank CRTF e risk_score. JSON separado crtf_operational_v1.
scripts/enviar_crtf_telegram.py gera boletim resumido agregado,
sem envio implícito. Nenhuma publicação ou push efetuados.
Google My Maps KMZ retorna 403 sem autenticação; automatização
por sessão dedicada ainda pendente.

## NOVO CHECKPOINT — 10/10/2026, crosswalk e R4 preliminar

**LEIA PRIMEIRO:** docs/CROSSWALK_E_R4_20261010.md
Este documento substitui as comparações SA inicialmente executadas com
carregadores geoespaciais diferentes. O ARTE, KMeans e GA AGORA usam
o mesmo recorte do polígono oficial de Fortaleza; houve 1 ocorrência
com cidade Fortaleza mas coordenada fora do município em 2023.

Implementações:
- src/crtf/arte/crosswalk.py: matriz de áreas (EPSG:31984),
  conservação de região e eventos reatribuídos sem crime novo.
- scripts/auditar_crosswalk_ga.py: 3 seeds, 4 quadrimestres,
  media de area alterada 0,4388% (seed7), 2,0334% (19),
  1,6714% (42); não é movimento real do crime.
- scripts/comparar_arte_sa.py: ARTE-SA verdadeiro, 500 iterações,
  2023-24 desenvolvimento (2022 AINDA FALTA), 2025 avaliação.
- scripts/r4_inercia_multiseed.py: cinco seeds 7,19,42,73,101.
  KMeans -> ARTE-SA (media): AUC territorial 0,892426 -> 0,922763;
  inércia territorial 0,175354 -> 0,529423; estabilidade
  0,859048 -> 0,880000. AUC do ARTE venceu só 3/5 seeds,
  inércia 5/5, estabilidade 3/5.
  Inércia de treino SA 0,740247, fora do treino 0,529423.
  Spearman treino/futuro entre 5 seeds = 0,1: associação FRACA.
  Este NÃO é R4 canônico, sem nulos/2022.
- scripts/comparar_sa_alvo_comum.py: 121 bairros EXATAMENTE
  iguais, eventos futuros D14/D30/D60, quadrimestres 2025B1/B2/B3
  2026B1. Capture@20%: volume90 0,51038; KMeans 0,43020;
  ARTE-SA 0,37391. AUC binária futuro no bairro KMeans
  0,59897, ARTE-SA 0,59228. Não declarar predição superior.

Fontes e relatórios privados, somente no data/runtime/research:
  ga_crosswalk_2025_2026.json
  r4_inercia_multiseed_2023_2025.json
  sa_vs_fixed_common_target_2025_2026.json

Nenhum dado sensível exportado, nenhum registro ARTE ativado, sem
MySQL, screenshot, Telegram, GitHub, push ou release.

## PRÓXIMA TAREFA CIENTÍFICA (não inventar novo classificador)

1. RECONCILIAR 2022 CVLI e 2026 CVLI/CVP: recuperar 2022 na
   SSPDS com proveniência, resolver diferenças de classificação
   histórica, congelar hash, deduplicação e corte cronológico.
2. Executar o R4 CANÔNICO com controles nulos geométricos e
   placebo temporal, sobre a fonte científica 2022-24 íntegra;
   não usar a correlação entre apenas 5 seeds como validação.
3. Aprimorar CROSSWALK: mapa de sobreposição entre ARTE35 e os
   121 bairros oficiais (área e eventos), em vez de atribuir
   um bairro a uma região apenas pelo ponto representativo.
4. Reproduzir ARTE-Simulated Annealing e GA adaptativo com
   mesma população/limites/contratos; avaliar memória territorial
   separada de futuros CVLI e da intensidade absoluta.
5. Só então discutir previsão probabilística calibrada e payload
   do screenshot; Telegram e Git remoto permanecem bloqueados
   até aprovação explícita.

### Para retomar no próximo chat

Diga: "Continue o CRTF pelo checkpoint em
C:\Users\STI01\Desktop\Projetos\Report Preview CRTF\
CONTINUIDADE_PROJETO.md. Use apenas o Remote STI01 e Git local."

O código/checkpoints são a fonte persistente, não uma
promessa de memória automática do ChatGPT.


## CHECKPOINT MAIS RECENTE — 10/10/2026, R4 com 2022 candidato e placebos

**ESTE CHECKPOINT SUPERA O TRECHO ANTERIOR DE "PRÓXIMA TAREFA CIENTÍFICA"** no sentido de que a primeira avaliação de R4 com candidato 2022 e controles foi EXECUTADA. Os controles ainda são exploratórios; R4 canônico NÃO está validado.

LEIA PRIMEIRO: `docs/R4_CANDIDATO_2022_NULOS_20261010.md`.
Código: `scripts/r4_2022_candidate_placebos.py`. Testes: `tests/test_r4_2022_candidate_placebos.py`.
Saída local ignorada por Git: `data/runtime/research/r4_2022_candidate_placebos.json`.

Estudo de sensibilidade isolado:
- 2022: 850 CVLI Fortaleza no MySQL conciliados com fonte agregada; **847 no polígono IBGE**. Proveniência JSON individual ainda NÃO comprovada. Arquivo original mantém rótulo MYSQL_AGGREGADO_923_923_SEM_JSON; foi analisado EM MEMÓRIA APENAS, sem alimentar carregadores oficiais.
- 2023/2024: 737/834 CVLI SSPDS verificados. Desenvolvimento 2022–24 = 2.418 eventos.
- 2025: 743 CVLI verificados; 2026B1 (jan–abr): 104 eventos verificados, só para sensibilidade de 1 quadrimestre.
- SA35 x KMeans35, seeds 7/19/42/73/101, 500 iterações SA, 60 controles temporais e 60 geométricos por seed.
- Médias de INÉRCIA relativas à geografia: **2025 SA 0,464675 vs KMeans 0,263965 (5/5)**. Em **2026B1 SA 0,359453 vs KMeans 0,155548 (4/5)** — não comparar níveis anuais e de quadrimestre.
- Inércia de treinamento SA 2024 média 0,674183; correlação Spearman DESCRITIVA desta inércia com inércia 2025 entre as mesmas cinco seeds = **−0,5**. Não demonstra seleção de geometria pela inércia de treino.
- Placebo temporal por permutação de identidade crítica no ano seguinte foi superado em 60/60 repetições por cada seed, mas não exclui persistência de hotspots estáticos.
- Placebo geométrico aproximando magnitudes de movimento produziu resultados competitivos (seed 7 SA 0,402597 versus nulo médio 0,389545, SA acima de 55% dos nulos). **Não atribuir automaticamente efeito à memória preditiva.**
- 2025 e 2026B1 já foram inspecionados historicamente, NÃO são holdouts cegos. Seeds não independentes; números de cauda dos placebos não são p-valores confirmatórios.
- **Correção crítica de ordem/corte temporal:** ao acrescentar 2026, a ordenação instável de pontos com mesma data mudou o KMeans de treino. Corrigimos carregadores ARTE e estudo para `sort_values(["event_time","lon","lat"],kind="mergesort")`. Primeiros resultados (inclusive Spearman −1) DESCARTADOS; considerar APENAS dados reexecutados com ordenação estabilizada. Teste compara futuras observações e permutação da entrada.
- Este estudo NÃO mostrou melhoria prognóstica CVLI futuro contra baseline 90 dias, NÃO calibrou probabilidades e NÃO promoveu geometria, screenshot ou Telegram.

**Próxima ação experimental correta:** construir NULOS GEOMÉTRICOS pareados em ÁREA, SUPORTE e distribuição histórica, e avaliar TRANSIÇÃO/INÉRCIA via crosswalk ARTE35×121 bairros e janelas homólogas, separando persistência de hotspots de sinal temporal real. Não retunar no próprio 2025/2026.

Git local STI01 apenas; NÃO enviar ao GitHub remoto, nem executar CI, deploy, banco, screenshot ou Telegram sem pedido explícito.


## ÚLTIMO CHECKPOINT — R4 com 120 bairros comuns e área/suporte controlados (10/10/2026)

**LEIA PRIMEIRO: `docs/R4_OVERLAP_AREA_SUPORTE_20261010.md`.** Este experimento já foi EXECUTADO com 5 sementes SA-500 e 100 controles locais, sobre candidato 2022 segregado (847 pontos IBGE Fortaleza) + 2023/24 verificados; 2025 e 2026B1 foram somente avaliação.

- Projeção por INTERSEÇÃO REAL (EPSG:31984) de 35 territórios para o mesmo conjunto de **120 bairros oficiais elegíveis** (1 bairro com cobertura <98% excluído igualmente).
- Inércia 2025 projetada em 120 bairros: **ARTE-SA 0,466948 versus KMeans 0,323710**, SA vence **4/5** sementes. Semente 7 contradiz vantagem.
- Inércia 2026B1 projetada: **ARTE-SA 0,334687 versus KMeans 0,130120**, SA vence 5/5. É só um quadrimestre, não previsão futura.
- Base direta de bairros, mesmo conjunto 120: **0,397373 em 2025 e 0,364583 em 2026B1**. Não demonstramos vantagem universal do ARTE contra essa referência externa.
- **100 controles geométricos locais** (20 por seed) aceitos com TV de área por ID <=0,03, TV de suporte no treino <=0,04 e churn histórico >=0,004. Máximos reais 0,025138 (área) e 0,031431 (suporte). Exclusivamente dados 2022–24 usados para selecionar.
- **ACHADO NEGATIVO PRINCIPAL:** SA venceu mediana das geometrias vizinhas em **apenas 2/5 seeds**. Controles locais INICIAM da malha SA e herdam seu fitness temporal: são TESTE DE SENSIBILIDADE, NÃO nulo geométrico independente. A hipótese de memória genuína do R4 ainda não passou num teste independente.
- Scripts: `scripts/r4_area_suporte_bairros.py`; testes: `tests/test_r4_area_suporte_bairros.py`; diagnóstico privado Git-ignorado: `data/runtime/research/r4_area_suporte_bairros.json`. Não contam como risk_score, previsão CVLI nem confirmação da dissertação.
- **PRÓXIMA EXPERIÊNCIA:** nulos matemáticos INDEPENDENTES da geometria otimizada e da inércia histórica, com pareamento de área/suporte e interpretação por transições CRTF (heating/cooling), sempre na mesma malha e cutoff, além de baselines CVLI.
- Os checkpoints mais antigos permanecem registrados, mas esta conclusão deve prevalecer. Nenhum push remoto, MySQL, deploy, screenshot, Telegram ou ativação de geometria.
