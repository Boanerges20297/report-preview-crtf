# R6.18 — Varredura ampla por planilhas SSPDS de 2024 (fontes preservadas)

**10/10/2026 | STI01 | Pesquisa pública e auditoria local, sem novo treino.**

## Conclusão curta

**Os DADOS de 2024 NÃO desapareceram.** O portal atual SSPDS possui
planilhas Excel de séries HISTÓRICAS consolidadas (CVLI/CVP/furto etc.
2009–2025; Lei Maria da Penha 2012–2025) com linhas individuais
de cada ocorrência/vítima do indicador. Sete planilhas originais,
baixadas diretamente do portal oficial em ocasião anterior, já estavam
preservadas no STI01 sob data/raw/sspds_publicacoes/
e data/raw/sspds_publicacoes/r616_direto/.

**Os ENDEREÇOS e versões antigas de 2024, sim, apresentam indícios
verificáveis de substituição/migração:** um PDF de outubro/2024 com
HASHES SHA256 das planilhas foi indexado em buscas públicas, mas
URL original agora retorna HTTP 404. A API de arquivo público Wayback
registra uma captura HTTP 200 do mesmo PDF em
**03/11/2024 13:00:24 (timestamp do arquivo web)**.
Além dele, o PDF mensal de agosto/2024 e o relatório anual CVP
2024 publicado em janeiro/2025 retornaram 404 nos antigos
endereços testados, ao mesmo tempo em que os XLSX consolidados
atualmente retornaram HTTP 200. **Isso prova mudança ou quebra de
acesso aos links antigos, NÃO remoção intencional de arquivos,
apagamento de dados ou adulteração.**

## Fontes institucionais

- SSPDS dados detalhados (portal ATUAL):
  https://www.ce.gov.br/sspds/estatisticas/dados-detalhados/
- SUPESP estatísticas:
  https://www.ce.gov.br/supesp/estatistica-sspds/
- SSPDS estatísticas / solicitação de dados:
  https://www.ce.gov.br/sspds/estatisticas/
- Página informativa de transparência oficial em fevereiro/2024:
  https://www.policiacivil.ce.gov.br/2024/02/23/destaque-pela-transparencia-governo-do-ceara-passa-a-contar-com-mais-detalhamento-nos-dados-da-seguranca-publica/
- Fonte complementar controle por Tribunal de Contas CE 2024:
  https://www.tce.ce.gov.br/jurisdicionado/fiscalizacao-e-controle/relatorios-de-contas-de-governo/send/335-documentos-das-contas-do-governo-2024/4653-relatorio-de-instrucao-inicial-diretoria-de-contas-de-governo

A página atual oferece séries detalhadas por indicador (no HTML),
em dois níveis: resumos mensais/anuais e planilhas XLSX HISTÓRICAS.
Usar a versão correta, não confundir PDF-resumo com registro detalhado.

## Auditoria REAL dos registros XLSX oficiais no STI01

script: scripts/sspds/r618_audit_official_2024_workbooks.py
arquivo agregado local (gitignored):
data/runtime/research/r618_sspds_2024_official_xlsx_recovery.json

Foram abertos os XLSX originais e percorridas as linhas em XML OOXML,
sem extrair/persistir identificadores de vítimas ou coordenadas.
A contagem usa a DATA de ocorrência e o texto do município.

| Indicador | Fortaleza 2024 | Ceará 2024 | Unidade / detalhe |
|---|---:|---:|---|
| CVP | **25.085** | **35.657** | ocorrência |
| CVLI | **834** | **3.272** | vítima |
| Furto | **34.700** | **60.532** | ocorrência |
| Maria da Penha | **8.959** | **25.779** | vítima |
| Crimes sexuais | **604** | **2.044** | vítima |
| Apreensão de armas | 1.556 | 6.130 | LINHAS, não quantidade de armas |
| Apreensão de entorpecentes | 4.512 | 11.456 | LINHAS, não peso em kg |

O indicador da Maria da Penha em Fortaleza 2024, antes
representado por zero em parte do espelho Status/MySQL,
contém **8.959 linhas oficiais de vítimas no arquivo XLSX**.
As categorias de furto, CVP e crimes sexuais também apresentam
registros ao longo de TODO o ano.

As séries 2024 publicadas não podem ser recuperadas preenchendo
lacunas da API Status com zero. Os XLSX da SSPDS são fontes originais,
devendo permanecer separados tanto dos registros da API Status
quanto do MySQL.

**CONTROLE DO ARQUIVO:** número 35.657 CVP estadual confere
com relatório anual SSPDS 2024 e com referência TCE;
25.085 CVP Fortaleza confere com agregação R6.9,
834 CVLI Fortaleza confere com Status API fonte 202.
O PDF oficial atual registra 25.779 vítimas da Lei
Maria da Penha, 60.532 furtos e 2.044 vítimas de crimes
sexuais no estado; todos iguais à contagem respectiva
de linhas do XLSX original aqui verificado.

### Campos efetivamente disponíveis

- CVP: AIS, Município, Dia da Semana, Data, Hora.
- Furto: AIS, Município, Dia da Semana, Data, Hora.
- Maria da Penha: AIS, Município, Data, Hora, Dia da Semana,
  gênero, idade, escolaridade e raça (NÃO exportadas
  individualmente na auditoria).
- Crimes sexuais: AIS, Município, Data, Hora, Dia da Semana,
  atributos de vítima que NÃO foram reproduzidos.
- CVLI: Município, AIS, Natureza, Data, Hora e atributos
  demográficos e tipo de arma (não exportados).
- Apreensão de armas: AIS, Município, Dia da Semana,
  Data, Hora, Quantidade.
- Apreensão de entorpecentes: AIS, Município,
  Dia da Semana, Data, Hora, Quantidade (kg), tipo.

**NENHUM desses sete arquivos possui uma coluna de BAIRRO
ou coordenadas da ocorrência** no cabeçalho verificado.
A granularidade temporal permite agregação diária/mensal,
a espacial é município+AIS. Portanto o estudo Belém
"34 crimes no BAIRRO -> homicídio no bairro no mês
seguinte" NÃO é reproduzível literalmente só com XLSX.
Um estudo por município ou AIS exige protocolo de
comparabilidade territorial e não atribuição sintética
de eventos a bairros.

## Evidência das versões antigas / migração de URLs

1. Documento **INDICADORES CRIMINAIS 2024 — DETALHADOS**,
   inicialmente publicado em 2024/10:
   https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2024/10/HASH-SITE.pdf

   A versão indexada registra hashes SHA-256 em 2024:
   CVP: e9e514ef56d2e801c411b8ef46765d30d234d907487e4d80f81d2a5799ea9225
   Lei Maria da Penha:
   ff94d1ad14e1a7b09657f2cd74d06197ccfebec290dfd9710c1d6c0e281d843c

2. URL original: HTTP 404 em 10/10/2026,
   após redirecionamento para novo domínio ce.gov.br.
   Wayback CDX tem captura 200 da versão de
   **2024-11-03T13:00:24Z**:
   https://web.archive.org/web/20241103130024/https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2024/10/HASH-SITE.pdf
   A existência do registro de captura foi confirmada
   na API CDX, mas a integridade do PDF recuperado
   ainda não foi comparada byte a byte.

3. A publicação mensal agosto/2024:
   https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2024/09/CVP-Estatisticas-Mensais.pdf
   também retorna HTTP 404 no antigo caminho.
   O relatório anual 2024:
   https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2025/01/CVP-Anual.pdf
   idem. Seus conteúdos antigos permanecem
   identificados no índice de buscas e os totais
   nos documentos atuais / TCE.

4. Arquivo consolidado atual **CVP_2009-a-2025.xlsx**:
   https://www.ce.gov.br/wp-content/uploads/sites/66/2026/02/CVP_2009-a-2025.xlsx
   status HTTP 200, 22.080.018 bytes.
   SHA-256 no STI01:
   f74c7313c2655fe147e884c95edf305ab5f08561826d725a0be9850c08f48c71.
   É uma VERSÃO POSTERIOR (inclui 2025), logo não
   corresponde ao HASH público da cópia parcial de
   outubro/2024, e NÃO deveria corresponder.
   Nunca usar o hash de 2024 para rejeitar a
   planilha consolidada de 2026.

5. Arquivo consolidado atual de Maria da Penha:
   https://www.ce.gov.br/sspds/wp-content/uploads/sites/66/2026/01/Lei-Maria-da-Penha_2012-a-2025.xlsx
   status HTTP 200, 11.485.768 bytes, SHA256
   e08bd59e9e1d1a540eaae88a1e449d3fabf8a6d666fa5c35bcddee0b8e1353b0.
   Também é versão POSTERIOR.

As verificações simples de disponibilidade foram feitas
via HEAD. O servidor legado ofereceu certificado TLS
que impediu validação normal no STI01; as requisições
de disponibilidade dos URLs foram conduzidas sem
validação de certificado, explicitamente registradas
como tal. NÃO usar isso como prova de integridade
de arquivo legado.

## Fontes secundárias avaliadas

- SINESP/MJ: conjunto de dados agregados por UF,
  NÃO substitui ocorrências SSPDS por AIS/bairro;
  URL:
  https://www.gov.br/mj/pt-br/acesso-a-informacao/dados-abertos/ocorrencias-criminais-sinesp
- Dados Abertos Fortaleza: ocorrências da Guarda
  Municipal (2021–fev/2024) são OUTRO fenômeno
  administrativo e não podem ser confundidas com
  CVP/CVLI SSPDS;
  https://dados.fortaleza.ce.gov.br/dataset/?organization=gmf&tags=ocorrencias
- Em fontes oficiais SUPESP/SSPDS existe previsão
  de solicitação de dados adicionais via SIC no
  portal Ceará Transparente, caso seja necessária
  microgeografia de bairro não publicada.

## NOVO ACHADO — acervo ORIGINAL de 2024 recuperado pelo Internet Archive

A busca no **CDX público Internet Archive** encontrou uma captura
com HTTP 200 de **03/11/2024 13:22:35Z** da página original:
https://web.archive.org/web/20241103132235id_/https://www.supesp.ce.gov.br/estatistica-sspds/

Extração real de hyperlinks dessa página datada, feita pelo script
scripts/sspds/r618_extract_archived_links.py, identificou
**11 planilhas próprias do ano de 2024**, todas na pasta
supesp.ce.gov.br/wp-content/uploads/sites/89/2024/10/:

- CVLI_2024-1.xlsx
- CVP_2024.xlsx
- Entorpecente_2024.xlsx
- Arma-de-Fogo_2024.xlsx
- Furto_2024.xlsx
- Crimes-Sexuais_2024.xlsx
- Lei-Maria-da-Penha_2024-2.xlsx
- Incendio_2024.xlsx
- Salvamento_2024.xlsx
- Homofobia-e-Transfobia_2024.xlsx
- Indigenas_2024.xlsx

Outra captura de **11/03/2025** da página demonstra
que os links já apontavam para arquivos próprios de
2025, com nomes CVP_2025.xlsx, Furto_2025.xlsx etc.
Logo, o site foi atualizando os arquivos por competência,
e a edição atual depois os reuniu em 2009–2025.

### Arquivos realmente RESGATADOS (não apenas URLs)

Das 11 referências, 8 tinham ao menos uma captura 200
confirmada pelo CDX nesta rodada. Foram recuperados
**5 XLSX originais** de capturas datadas de novembro/2024:

| Arquivo original | SHA256 coincide com HASH-SITE outubro/2024? |
|---|---|
| CVP_2024.xlsx | **SIM** |
| Lei-Maria-da-Penha_2024-2.xlsx | **SIM** |
| Crimes-Sexuais_2024.xlsx | **SIM** |
| Arma-de-Fogo_2024.xlsx | **SIM** |
| Incendio_2024.xlsx | Sem hash nesse documento |

Para os quatro primeiros, os hashes SHA-256 calculados
sobre os bytes recuperados são EXATAMENTE os publicados
pela SSPDS/SUPESP em outubro/2024. Portanto as quatro
versões antigas foram **autenticadas por compromisso
criptográfico publicado à época**.
O quinto XLSX passou na validação OOXML/sem macros, mas
não tem hash equivalente no PDF de sete indicadores.
Três capturas adicionais (Salvamento, Homofobia/Transfobia,
Indígenas) foram encontradas no CDX, porém tentativas
de obter os bytes falharam por conexão; CVLI, Furto e
Entorpecentes tiveram timeout de indexação, logo
suas capturas ainda NÃO foram comprovadas nesta rodada.
Essas três ausências de resultado NÃO significam ausência
de arquivamento.

Arquivos originais preservados SOMENTE localmente,
SEM alteração dos XLSX consolidados:
data/raw/sspds_publicacoes/arquivo_web_2024/
Manifest com timestamp, origem, SHA e resultados:
data/raw/sspds_publicacoes/arquivo_web_2024/
r618_recovered_2024_wayback_manifest.json

Scripts:
scripts/sspds/r618_wayback_archived_links.py,
scripts/sspds/r618_archive_excel_availability.py,
scripts/sspds/r618_download_archived_2024.py,
scripts/sspds/r618_vintage_2024_months.py,
scripts/sspds/r618_compare_publication_vintages.py.

### JANELA efetiva das versões encontradas

A publicação preservada em 03/11/2024 contém registros de
**janeiro a setembro de 2024**, não 12 meses.

| Indicador | Fortaleza jan–set/2024 (arquivo de 2024) | Fortaleza jan–set/2024 (consolidado 2026) |
|---|---:|---:|
| CVP | 19.779 | 19.773 |
| Maria da Penha | 6.642 | 6.642 |
| Crimes sexuais | 445 | 445 |
| Apreensão de armas (LINHAS) | 1.543 | 1.169 |

A diferença CVP é totalmente concentrada em abril:
**2.217 linhas no arquivo antigo versus 2.211 no novo**
(6 registros a menos). Para armas, a diferença de 374 linhas
vem exclusivamente de janeiro (262→131), fevereiro
(240→120) e março (246→123), **exatamente metade**
na versão atual nesses três meses. Isso pode indicar
limpeza de duplicação ou reclassificação retrospectiva,
mas a causa NÃO foi demonstrada. É análise de contagem,
não identificação/pareamento linha a linha.

**IMPLICAÇÃO FUNDAMENTAL PARA UMA TESE PREDITIVA**:
existe diferença entre dados "disponíveis na época do
cutoff" (vintage 2024) e valores corrigidos anos depois
(vintage 2026). Para simular previsões feitas em 2024,
usar versões de publicação historicamente datadas
quando possível, distinguindo correções posteriores.
Jamais tratar a versão incompleta até setembro como
total anual de 2024. O Excel consolidado 2026 continua
sendo o melhor denominador fechado para 2024 inteiro.

## Decisão de pesquisa e preservação

**R6.18 RESOLVE a pergunta sobre disponibilidade de
INDICADORES em 2024**: a série oficial completa
de CVP, CVLI, furto, Maria da Penha e crimes sexuais
está presente na versão consolidada atual,
com data/hora/município/AIS. As originais de 2024
podem ter sido substituídas pelos arquivos maiores;
não há evidência de exclusão da informação anual
nem de intenção de ocultação.

Preservar RAW SSPDS separados do Status API e MySQL.
Não mexer nos 72 JSONL Status anteriores, nem
mesclar linhas de fontes. Próxima hipótese Belém,
se desejada, deve escolher explicitamente unidade
AIS ou município (somente territórios comparáveis),
e considerar fonte SSPDS por categoria como
agregado próprio por AIS×mês, sem inventar bairro.

Sem treino novo, GitHub conector, push, deploy,
Screenshot, alterações MySQL ou holdout 2027B1.
