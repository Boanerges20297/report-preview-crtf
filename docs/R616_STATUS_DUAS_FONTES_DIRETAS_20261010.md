# R6.16 — Consolidação direta CVLI/CVP pelo código de fonte do Status

**10/10/2026 | STI01 | Consulta e download autenticados, sem MySQL.**

## Decisão simplificada

Conforme solicitação do usuário, NÃO enumerar roubo de veículo, roubo a pessoa, homicídio etc.
O catálogo `GET /status/source` da própria API identificou os códigos exatos:

- **202 — CVLI**;
- **204 — CVP**.

Para `POST /status/event/occurrences`, o filtro correto é **`sourcesId`**, singular em valor e com `s` no nome do campo. Foi testado diretamente:
`sourceId`, `sourceIds`, `sources` e `source` foram ignorados, devolvendo
a mesma contagem do controle sem filtro. O controle **`sourcesId=-999999` devolveu zero**.
A primeira linha de cada grupo tinha `sourceName` exatamente igual a CVLI ou CVP.
**Não confiar em um campo de filtro não testado**.

Além da fonte, são passados `cityId=64` (Fortaleza) e
`dateFilter.beginDate/endDate`, com paginação ordenada por ID.

## Resultado real do download: 2023–2025

**72 blocos coletados e validados (36 meses × 2 fontes).**
O coletor valida `totalElements` ao longo de todas as páginas,
rejeita repetição de IDs por bloco, recusa retorno de outra cidade/fonte/data,
grava de modo atômico e registra **SHA-256** individual por mês.

| Ano | CVLI Status | CVLI SSPDS publicado | CVP Status | CVP SSPDS publicado |
|---|---:|---:|---:|---:|
| 2023 | **738** | **738** | 169 | 29.121 |
| 2024 | **834** | **834** | 92 | 25.085 |
| 2025 | **743** | **743** | 10.256 | 19.033 |
| **TOTAL** | **2.315** | **2.315** | **10.517** | **73.239** |

**Importante:** a igualdade ANUAL dos CVLIs é verificação NUMÉRICA contra o
total SSPDS, não concordância 1:1 entre vítimas nem certificação
dos nomes de bairros/coordenadas. A discrepância de CVP é muito grande:
em 2023 a resposta do Status equivale a 0,58% do total oficial,
em 2024 0,37%, em 2025 53,89%. Essas razões também NÃO são "cobertura"
certificada de ocorrências, pois a unidade/semântica dos registros da API
ainda precisa ser conciliada.

**CVLI é a fonte promissora para o alvo de Belém; CVP do Status não é
histórico completo para 2023–2025.** Não converter registros que
não aparecem no Status em "zero crime" nem distribuir CVP por bairro.

A API tem origem 202=CVLI, 203=CIOPS, 204=CVP.
Maria da Penha histórica de 2024 foi investigada inicialmente por ID
de natureza e retornou zero; **essa investigação por tipo foi substituída
pelo contrato de duas fontes para o fluxo principal do CRTF**.
A API CVP de setembro/2024 retornou 12 ocorrências por source 204
contra 1.859 oficiais; a inconsistência é histórica/semântica,
e não resultado de tentar filtrar 43 subtipos.

## Código simplificado / origem isolada

- `scripts/status_direct/status_source_collector.py`: coletor principal,
  parâmetros `--categoria CVLI|CVP|AMBOS --inicio AAAA-MM-DD --fim AAAA-MM-DD`.
  Os únicos códigos de fonte autorizados são **202 e 204**, com validação
  ativa no catálogo da API e no conteúdo retornado.
- `scripts/status_direct/status_api.py`: funções de autenticação,
  catálogo e chamadas API copiadas do projeto local
  `dados/_status/processar_dados_status_mysql.py`,
  sem funções de banco e sem copiar arquivo de credenciais.
- `scripts/status_direct/probe_category_filter.py` e
  `scripts/status_direct/confirm_source_category.py`:
  testes autenticados do campo do filtro e controle negativo.
- `scripts/status_direct/summarize_source_categories.py`:
  audita os manifestos/hash e agrega a quantidade anual,
  consultando os números SSPDS publicados **somente como
  referência numérica EXTERNA**, jamais integrando linhas.
- `tests/test_status_source_category_collector.py`:
  validação sintética offline de filtros, privacidade,
  período, integridade, repetição e falha fechada.

**Armazenamento local separado (ignorado pelo Git):**

```text
data/raw/status_direto/fontes/
  CVLI/2023-01.jsonl ... 2025-12.jsonl
  CVP/2023-01.jsonl  ... 2025-12.jsonl
```

Em cada arquivo estão somente categoria, código, data/hora, AIS fornecida,
coordenadas (se disponíveis), consolidação e hash de ID; nunca
`victimName`, `victimAge`, `victimSex`, `cpf`, `uniqueId` ou
dados de pessoas. O próprio payload remoto CVLI pode incluir nome e
idade da vítima, e por isso NÃO guardamos o payload bruto, somente os
campos explicitamente permitidos pelo minimizador.

A coleta acessa credenciais autorizadas **em memória**, no mesmo STI01.
Não usa MySQL, não altera banco, não inclui credenciais no commit.
Arquivos Status e SSPDS XLSX permanecem em pastas INDEPENDENTES e
**nunca são juntados, mesclados ou usados para completar ocorrência ausente**.

## Condição para a pesquisa

Para investigar Belém: podemos fazer um estudo com a fonte **CVLI 2023–25
numérica e anualmente conciliada**, mas antes da previsão espacial
é indispensável verificar qualidade de coordenadas/bairro e unidade
da vítima em cada registro. A fonte **CVP Status** não pode entrar como
covariável bairro×mês histórica integral até conciliação específica.
Não repetir o atalho de assumir que os dados inexistentes são
ocorrências de valor zero. O holdout **2027B1 não foi aberto**.

Este trabalho foi somente download e auditoria, sem re-treinar modelos,
sem deploy, push GitHub, publicação de mapa ou acionamento operacional.
