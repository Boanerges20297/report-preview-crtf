# CRTF — auditoria SSPDS e ligação ARTE35 × 121 bairros
Data de revisão: 10/10/2026. Execução no STI01, repositório report-preview-crtf, main.

## Regra de engenharia

O CRTF NÃO treina pela AIS histórica e NÃO recria as AIS oficiais.
Aprende regiões matemáticas a partir de pontos, tempos, geometria própria
e funções de memória/criticidade, com cortes temporais reprodutíveis.
As AIS permanecem metadados administrativos originais, nunca rótulos
estáveis para comparar automaticamente anos distintos. Consultar
docs/CONTRATO_TERRITORIAL_SEM_AIS.md.

## Fontes oficiais locais — sem Git

A SSPDS disponibiliza planilhas detalhadas 2009–2025:
- CVLI: https://www.ce.gov.br/sspds/wp-content/uploads/sites/66/2026/01/CVLI_2009-a-2025.xlsx
- CVP: https://www.ce.gov.br/sspds/wp-content/uploads/sites/66/2026/01/CVP_2009-a-2025.xlsx

Arquivos ficam em data/raw/sspds_publicacoes, ignorados pelo Git.
CVLI público conta VÍTIMAS; CVP público conta OCORRÊNCIAS.
O detalhamento não contém ID individual do sistema nem latitude/longitude.
Não tratar equivalência de contagens como prova de identidade de eventos.

Scripts de auditoria (nenhuma alteração em MySQL):
- scripts/sspds/auditar_planilhas_publicas.py — agrega planilha oficial.
- scripts/sspds/conciliar_contagens_oficiais.py — mês a mês, Fortaleza.
- scripts/sspds/conciliar_ceara.py — totais Ceará com mesma unidade.
- scripts/sspds/auditar_municipios_2022.py — comparador oficial x MySQL
  por município x mês.
- scripts/sspds/exportar_cvli_2022_candidato.py — exporta candidato 2022
  SEM nome de vítima, apenas local, com guarda de identidade técnica,
  reexecução idempotente e rótulo sem comprovante JSON.

Todos os produtos tabulares ficam em data/runtime/research/
(ignorados pelo Git). Os dados individuais CSV em data/raw/ são privados.

## Auditoria CVLI 2022 (Ceará)

A planilha SSPDS e dados_status MySQL (somente leitura) registram:
- 2.970 unidades estaduais em 2022.
- 923 de 923 combinações município/mês coincidentes, SEM diferença.
- 850 unidades Fortaleza 2022.
- Dos 2.970 registros técnicos do MySQL: 2.970 IDs distintos,
  coordenadas presentes, 307 sem AIS e três pontos da capital não
  associados a um dos 121 bairros.
- Reexportar candidato resultou UNCHANGED, confirmando idempotência.

**CLASSIFICAÇÃO: CANDIDATO DE PESQUISA, NÃO FONTE CANÔNICA.**
Não existe documento SSPDS JSON individual para aqueles IDs de 2022.
O confronto de contagens é evidência forte de qualidade agregada, mas
insuficiente para afirmar origem e identificação individual de cada
vitima/ocorrência. Não incluir 2022 no treinamento canônico ainda.

A proteção src/crtf/arte/source_admission.py faz os carregadores
ARTETrainer e ARTEOperationalTrainer REJEITAREM arquivos que tragam
explicitamente nivel_proveniencia=MYSQL_AGGREGADO_923_923_SEM_JSON.
Essa proteção não prova automaticamente a origem de arquivos sem
metadado: a proveniência desses depende de outras verificações.

## Cobertura CVLI e CVP na capital (2022–2025)

| Ano | CVLI oficial vítimas | CVLI legado CSV | CVLI MySQL IDs | CVLI JSON verificado | CVP oficial ocorrências | CVP MySQL IDs | CVP JSON verificado |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 850 | 810 | 850 | 0 | 31.271 | 20.960 | 168 |
| 2023 | 738 | 1.456 | 1.476 | 738 | 29.121 | 15.503 | 154 |
| 2024 | 834 | 1.632 | 1.668 | 834 | 25.085 | 9.800 | 75 |
| 2025 | 743 | 1.448 | 1.491 | 743 | 19.033 | 13.441 | 7.782 |

A aparente duplicação do CVLI em 2023-25 não deve ser "resolvida"
apagando IDs: várias camadas de ingestão convivem no banco e,
apesar da correspondência agregada por mês, podem existir diferentes
unidades (vítimas versus incidentes). Exige reconciliação por chave
de origem ou validação de unidade. CVP ainda incompleto; proibido
inferir volume real por simples contagem do espelho.

## Crosswalk geométrico, NÃO baseado em AIS

A ferramenta src/crtf/arte/bairro_crosswalk.py calcula a matriz
real de interseção entre K=35 regiões e 121 polígonos IPLANFOR,
com área em km² na projeção EPSG:31984.

Resultado observado com KMeans35 2023-24 (CONTROLE DE PESQUISA;
não é ARTE-SA canônico da tese):
- Município IBGE: 312,124439 km².
- União bairros IPLANFOR: 312,212788 km².
- Área municipal sem bairro: 0,039563 km².
- Área de bairros fora do município: 0,127908 km².
- 35 regiões; 121 bairros; 1 bairro com menos de 98% de cobertura
  da área pelo limite IBGE (mínimo 97,6958%).
- 1.571 CVLI do desenvolvimento 2023-2024 atribuídos à matriz
  região x bairro, sem perda, duplicação ou eventos futuros.
- A área divergente NÃO é corrigida por aproximação ou geocodificação
  externa. Rank ponderado por área NÃO é probabilidade de crime.

Script: scripts/auditar_bairro_crosswalk.py
Resultado: data/runtime/research/arte35_to_121_bairros_crosswalk.json

## Passos científicos antes do produto

1. Verificar histórico CVLI 2022 com origem e definição de unidade
   por evento/vítima (se necessário, comparar API/metadata SSPDS).
2. Conciliar CVP e completar agosto/setembro de 2026 da extração.
3. Sobre a base candidata isolada, planejar reproduções do ARTE/GA
   claramente rotuladas como EXPLORATÓRIAS, sem ativar geometria.
4. Executar o R4 canônico com controles nulos e placebo temporal;
   validar a antecipação D14/D30/D60 contra baseline 90d e
   targets externos comuns, sem vazamento ou ranking forçado.
5. Risco no screenshot só após contrato, calibração e privacidade
   demonstrados. Telegram e Git remoto de screenshot bloqueados.

Nenhum dado pessoal/identificador individual está nesta documentação.
Nenhum INSERT/UPDATE no MySQL, nenhum push, screenshot, Telegram ou
treinamento científico foi feito durante esta auditoria.
