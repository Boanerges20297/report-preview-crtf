# R6.21 — São Paulo: primeira fonte geoespacial pública para laboratório de generalização

10/10/2026 | STI01 | Evidências reais da SSP-SP e auditoria de 2024.
Esta rodada AUDITA dados e fixa protocolo; **não treina modelos**.

## Objetivo

Após constatar cobertura parcial de CVP no Status Ceará,
o usuário determinou procurar base de São Paulo como
laboratório metodológico: descobrir e testar padrões
com dados mais densos e depois verificar quais
aprendizados se reproduzem em Fortaleza.

Não transferir pesos, mapas, coeficientes ou probabilidade
absoluta de São Paulo para Fortaleza sem validação.
Transferência pretendida: hipótese, representação espaço/
tempo, janelas, regras de qualidade e protocolo de
calibração; adaptação local das geometrias pode ser
avaliada somente após um teste controlado.

## Fonte pública efetivamente confirmada

Portal SSP-SP, seção SP Dados:
https://www.ssp.sp.gov.br/estatistica/consultas

URLs de Excel estadual individual por ano, todos
respondendo HTTP 200 em 10/10/2026, via HEAD
no STI01 (sem baixar 2022/23/25/26 nesta rodada):

| Ano | Tamanho do XLSX estadual |
|---|---:|
| 2022 | 199.282.273 bytes |
| 2023 | 218.413.769 bytes |
| 2024 | 197.574.881 bytes |
| 2025 | 195.899.014 bytes |
| 2026 | 126.209.129 bytes (ano parcial) |

Padrão de URL real:
https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2024.xlsx

**2024 REALMENTE BAIXADO, em bytes completos, sem alterar
dados ou Git**. Primeiro GET streaming caiu após 61.865.984
bytes; retomada HTTP 206 Content-Range em chunks de 4 MB
concluiu e validou ZIP Excel.

Arquivo RAW na pasta ignorada pelo Git:
data/raw/sspds_sp_publico/SPDadosCriminais_2024.xlsx
Tamanho: 197.574.881 bytes.
SHA256:
b58715efaf1128c971fc5113b5a856cbb29e3e09ece8706e2eec1827fbf10d26

Três worksheets: sheet1 informativa, sheet2 e sheet3
contêm registros; XML inflado cerca de 737 e 754 MB.
Cabeçalho das duas planilhas de registros: 29 colunas,
incluindo NOME_MUNICIPIO, NUM_BO, ANO_BO,
DATA_REGISTRO, DATA_OCORRENCIA_BO, HORA_OCORRENCIA_BO,
BAIRRO, LATITUDE, LONGITUDE, RUBRICA, DESCR_CONDUTA,
NATUREZA_APURADA, MES_ESTATISTICA, ANO_ESTATISTICA,
CD_IBGE e campos de circunscrição. NÃO exportar
LOGRADOURO ou NUM_BO em relatórios.

**Detalhe crítico:** município São Paulo vem codificado
como S.PAULO em parte dos registros. A primeira
auditoria com filtro literal SAO PAULO retornou falso
zero; corrigimos para os IDs de sharedStrings
S.PAULO / SÃO PAULO, reconstruímos integralmente
os agregados. Nunca aplicar filtro de município
baseado apenas em nome bonito sem verificar a
representação real na planilha.

## Auditoria REAL 2024 (ambas as worksheets)

A contagem usa linhas de planilha, não vítimas únicas
nem estatísticas criminais homologadas.

| Controle | Total |
|---|---:|
| Estado SP — linhas tabulares 2024 | **1.191.814** |
| Município de São Paulo — linhas | **476.913** |
| Linhas com campo DATA_OCORRENCIA_BO preenchido | **476.913** |
| Linhas com célula BAIRRO preenchida | **475.478** |
| Coordenadas numéricas latitude+longitude | **420.436** |
| Sem coordenadas numéricas | 56.477 |
| Coordenadas numéricas dentro de caixa metropolitana ampla | **382.301** |
| Numéricas fora da caixa metropolitana ampla | 38.135 |
| Campo MES_ESTATISTICA e ANO_ESTATISTICA preenchido | 476.913 |

Caixa de sanidade geográfica AMPLA, não município:
latitude de -24,2 a -23,2; longitude -47,15 a -46,1.
**O fato de estar na caixa NÃO prova ponto dentro de
São Paulo; precisa polígono municipal e auditoria
dos códigos 0/0, inversões e coordenadas repetidas**.
Campo BAIRRO preenchido pode ser string NULL/sem
correspondência, ainda exige limpeza e referência.

Rubricas contadas na capital, como linhas e não
BO únicos ou crimes consumados:

| RUBRICA | Linhas |
|---|---:|
| Furto (art. 155) | 283.640 |
| Roubo (art. 157) | 127.746 |
| Lesão corporal (art. 129) | 37.017 |
| Homicídio (art. 121) | 1.062 |

Esses números NÃO correspondem necessariamente à
estatística oficial de roubos, furtos, homicídios ou
vítimas: rubricas podem envolver tentativa,
duplicação do BO por evento/natureza,
rubricas múltiplas e revisões posteriores.
A própria SSP-SP ressalva diferença entre registro
de boletim e indicadores estatísticos.
Precisamos ver o campo DESCR_CONDUTA e cruzar
as definições com SP Vida, sem extrair nomes/vítimas.

Amostra SP 2024 tem cerca de 80% das linhas da
capital com coordenadas dentro de uma caixa
metropolitana ampla; suficiente para qualificar
a base como candidata espacial, NÃO suficiente
para anunciar geocodificação homologada ou
cobertura oficial completa.

## Decisão metodológica: laboratório SP, prova em Fortaleza

1. Auditar e coletar 2022/2023/2025 SSP-SP, só
   com as mesmas verificações de schema,
   data, categoria, geografia e deduplicação.
2. Definir ALVO correto por período a partir
   de homicídio doloso consumado, feminicídio,
   latrocínio e lesão corporal seguida de morte,
   conforme definições e disponibilidade SP Vida.
   Não confundir linha rubrica Homicídio (art.121)
   com vítima CVLI do Ceará. Antes de juntar
   qualquer dado, harmonizar unidade de medida.
3. Construir uma grade espacial comparável
   (unidade geográfica estável, mesma escala
   efetiva) e janelas históricas causais; se
   usar GA, avaliar a geometria própria de
   cada cidade sem olhar resultados futuros.
4. Congelar modelos/variáveis em São Paulo;
   treinar 2022–2024 e avaliar 2025 de forma
   cronológica (somente após gates de qualidade).
   B0 somente crimes contra a vida anteriores
   vs B1 acrescido crimes patrimoniais
   realmente observados, com mesma fonte e
   cobertura adequada. Sem 11 modelos.
5. Transferir APENAS procedimento e hipóteses
   que resistirem a São Paulo para avaliação
   temporal e territorial de Fortaleza usando
   suas fontes locais: CVLI Status 2025
   743 e Jan–Set/2026 220, CVP 2025 10.256
   mas PARCIAL. Não imputar dados ausentes.
   2026 Fortaleza já é RETROSPECTIVO não cego;
   2027B1 permanece SELADO.
6. Calibração é meta separada da localização:
   R6.20 demonstrou B0 CVLI Fortaleza com
   PR-AUC ~0,346, Brier ~0,118 mas nível
   23% previsto vs 14% observado.
   Nenhum resultado SP substituirá calibração
   independente local.

## Código e provas

Scripts reproduzíveis sem fontes pessoais e sem
MySQL/GitHub connector:
- scripts/sp_public/verify_sp_archive_urls.py
- scripts/sp_public/download_sp2024_resume.py
- scripts/sp_public/inspect_sp2024_xlsx_schema.py
- scripts/sp_public/audit_sp2024_geo_availability.py
- tests/test_r621_sp_public_data_gate.py

Relatório agregado local (gitignored):
data/runtime/research/r621_sp2024_original_city_geo_audit.json

Esta etapa **não** produziu modelo, score de bairro,
risco para cidadãos, nova malha ou alerta operacional.
Nada de push, deploy, CI, Screenshot, MySQL ou 2027B1.
