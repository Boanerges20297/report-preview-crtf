# R6.22 — SSP-SP 2026 original BAIXADO; 2025 incorporado e auditado

**10/10/2026 | STI01 | Fonte pública original da SSP-SP, read-only.
Nenhum modelo treinado, nenhum risco por bairro divulgado.**

## Intenção do usuário e resultado entregue

Usuário: "Ok, baixe o de 2026 então e vamos em frente".
Resultado real: **2026 baixado integralmente** e verificado no STI01;
também **2025 baixado e auditado** para fechar a sequência
cronológica 2024→2025→2026. Não houve download de 2022/2023
nesta rodada. Os dados não foram mesclados aos dados do Ceará.

Portal oficial SP Dados:
https://www.ssp.sp.gov.br/estatistica/consultas
Diretório real:
https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/

| Fonte SSP-SP original | Bytes | SHA256 | Situação |
|---|---:|---|---|
| SPDadosCriminais_2024.xlsx | 197574881 | b58715efaf1128c971fc5113b5a856cbb29e3e09ece8706e2eec1827fbf10d26 | R6.21 completo, auditado |
| SPDadosCriminais_2025.xlsx | 195899014 | 4ab5b40229d245a0f50b65e74ea9e9b7750bbdb3bff7b02d961d78b9c4143d8c | R6.22, fechado e auditado |
| SPDadosCriminais_2026.xlsx | 126209129 | a2f003954f8c1c9912d242081fabb5736439af5fb2f7792298f9dc13305eff29 | R6.22, janeiro a agosto auditado |

**Downloads completos por HTTP 206 Content-Range, validação
de ETag/bytes, ZIP interno sem erros, SHA-256 local**.
2025 snapshot último modificado em 2026-06-30
(HTTP Last-Modified); 2026 snapshot em 2026-10-08.
O arquivo de 2026 **NÃO é ano completo**: mês
estatístico disponível somente 1 a 8.
Os três arquivos ficam ISOLADOS E GITIGNORED:
data/raw/sspds_sp_publico/SPDadosCriminais_20XX.xlsx

## Mudança de esquema detectada / corrigida na auditoria

2024 possuía 29 colunas, com BAIRRO=L,
LATITUDE=O e LONGITUDE=P. 2025 e 2026
contêm **30 colunas**, incluindo DESCR_TIPOLOCAL
e DESCR_SUBTIPOLOCAL; BAIRRO=M,
LATITUDE=P e LONGITUDE=Q. O processamento
2025/26 agora localiza cada coluna PELO
NOME do cabeçalho, rejeitando esquema inesperado.
Continua com DATA_OCORRENCIA_BO, DATA_REGISTRO,
NUM_BO, ANO_BO, RUBRICA, DESCR_CONDUTA,
MES_ESTATISTICA e ANO_ESTATISTICA.

O nome da cidade na tabela é frequentemente
S.PAULO (e não literal SÃO PAULO). A seleção
de São Paulo foi confirmada por sharedStrings,
evitando falsos zeros.

## Auditoria EXAUSTIVA do município de São Paulo

**Unidade = linha do registro policial, não
número de crimes consumados, BO únicos ou vítimas.**

| Indicador | 2024 (R6.21) | 2025 completo | 2026 jan-ago |
|---|---:|---:|---:|
| Linhas do município SP | 476913 | **467904** | **296282** |
| Campos bairro preenchidos | 475478 | **467298** | **296258** |
| Latitude/longitude numéricas | 420436 | **423967** | **288354** |
| Numericas numa CAIXA METROPOLITANA ampla | 382301 | **375720** | **255420** |
| Coordenadas não numéricas/ausentes | 56477 | **43937** | **7928** |
| Coordenadas numéricas fora da caixa ampla | 38135 | **48247** | **32934** |
| Data do fato preenchida | 476913 | **467904** | **296282** |
| Campos BO+ano repetidos na mesma tabela | Não homologado | **2640** | **2061** |

Coordenadas numéricas em 2025 = 90,61% das linhas,
2026 = 97,32%. Na caixa larga:
2025 80,30%, 2026 86,20%.
**CAIXA METROPOLITANA NÃO equivale à cidade de
São Paulo; NÃO fazer afirmação de geocodificação
válida dentro do município sem ponto-no-polígono.**
Campos bairro preenchidos podem conter nomes
incorretos ou literal NULL. BO+ano repetidos
não representam necessariamente duplicação
criminológica; podem ser várias naturezas
no mesmo boletim.

De fato foram percorridas as duas planilhas
em cada XLSX:
- 2025 estado 585427 + 575707 = 1161134 linhas
  (capital 234461 + 233443 = 467904).
- 2026 estado 555404 + 177404 = 732808 linhas
  (capital 223712 + 72570 = 296282).
- 2024 estado 1191814 linhas (R6.21).
TOTAL da capital nos três arquivos:
**1241099 LINHAS** (não vítimas/crimes únicos).

## As naturezas realmente existentes em cada período

| Rubrica | Linhas SP 2025 | Linhas SP 2026 jan-ago |
|---|---:|---:|
| Furto, artigo 155 | 288569 | 183961 |
| Roubo, artigo 157 | 108412 | 62666 |
| Lesão corporal, art.129 | 40754 | 29485 |
| Homicídio, art.121 | 1096 | 631 |
| Feminicídio | 136 | 132 |

**RUBRICA homicídio/feminicídio NÃO equivale
a homicídio doloso CONSUMADO nem número
de vítimas.** Pode envolver classificação
distinta, BO repetido/retificado, tentativa.
Não chamar essas linhas de CVLI sem
homologar SP VIDA e definição vítima.
Não usar a queda de contagem de furto/roubo
de 2025 para 2026 como queda anual real,
pois 2026 só tem 8 meses.

## Inconsistências TEMPORAIS importantes

2025 ano estatístico = 2025, todos os
467904 registros selecionados, 12 meses
estatísticos de janeiro a dezembro.
2026 ano estatístico = 2026, todos os
296282 registros selecionados, mas apenas
janeiro a agosto de 2026.
Alguns boletins de ano estatístico posterior
se referem a DATA_OCORRENCIA_BO em anos
anteriores. Por exemplo, 2026 publicação
contém 3982 linhas cujo FATO ocorreu em
dezembro de 2025, e a estatística de
2025 contém 4242 linhas com fato de
dezembro/2024. Não misturar automaticamente
competência estatística, data de fato e data
em que BO ficou disponível.

**PROTOCOLO CAUSAL (a ser implementado):
nenhuma feature pode usar BO cuja DATA_REGISTRO
seja posterior ao cutoff da previsão.**
Uma revisão que chega em 2026 não podia
entrar em previsão de 2025. Necessário
estabelecer qual campo melhor representa a
disponibilização pública da informação e
atraso de consolidação; DATA_REGISTRO
não equivale automaticamente a data de
publicação do XLSX.

## Limite municipal ORIGINAL já obtido

Malha oficial município IBGE código 3550308
baixada em 10/10/2026:
https://servicodados.ibge.gov.br/api/v3/malhas/municipios/3550308?formato=application/vnd.geo+json

Em data/raw/sspds_sp_publico/
IBGE_3550308_snapshot_20261010.geojson:
- FeatureCollection com um Polygon VÁLIDO;
- SHA256:
  f1bdf75deb96e3f7a990387b2e74cde752ddb8e87eebe448de006e36926bb718;
- lat/long WGS84, caixa [-46.8262,-24.0084,-46.3651,-23.3564].
O polígono ainda NÃO foi aplicado evento a evento.
É uma versão territorial obtida em 2026,
não presumir que é idêntica à divisão histórica.
GeoSampa fornece distritos administrativos
com revisões em 2024/25/26; não tratar nomes
do campo BAIRRO como polígonos oficiais estáveis.
Fonte:
https://metadados.geosampa.prefeitura.sp.gov.br/geonetwork/srv/api/records/51f75eab-6d90-451e-9f80-c21c1ac72630

## Portão metodológico da transferência SP → Fortaleza

**Gate de antecedentes PASSSOU**: três anos de
boletins públicos, centenas de milhares
de linhas por ano, espaço+tempo+rubrica,
campos de localização em grande proporção,
esquemas auditados e datas em cada ocorrência.

**Gate de ALVO LETAL ainda NÃO passou**.
É indispensável validar ocorrência letal
consumada/vítima e sua granularidade.
Fonte oficial SP Vida dados 2023+:
https://www.ssp.sp.gov.br/estatistica/spvida
O portal SSP distingue indicadores de vítimas
e boletins gerais:
https://www.ssp.sp.gov.br/estatistica/dados-mensais

Não passar ao RF B0/B1 antes de harmonizar
CVLI SSPDS de Fortaleza vs homicídios SP;
não usar coluna rubrica como true label
completamente certo. Não transportar
pesos/modelos/mapas de SP para Fortaleza.

## Arquivos e verificação

- scripts/sp_public/inspect_sp2026_xlsx_schema.py
- scripts/sp_public/audit_sp2026_geo_availability.py
- scripts/sp_public/audit_sp2025_geo_availability.py
- scripts/sp_public/obtain_ibge_sp_city_geometry.py
- tests/test_r622_sp_2025_2026_public_source_gate.py
- data/runtime/research/r622_sp2026_schema.json
- data/runtime/research/r622_sp2025_capital_source_quality.json
- data/runtime/research/r622_sp2026_capital_source_quality.json
- Os downloads resilientes usados ficaram no
  data/runtime/research/r621_resume_sp2026.py
  e data/runtime/research/r622_resume_sp2025.py.

Sem MySQL, conector GitHub, push, deploy, CI,
Screenshot, anotações de crime individual
ou acesso ao holdout 2027B1.
