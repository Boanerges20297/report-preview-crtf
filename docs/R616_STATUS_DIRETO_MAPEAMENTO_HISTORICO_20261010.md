# R6.16 — Auditoria do Status e cobertura histórica

10/10/2026. Consultas autenticadas diretas à API Status, sem MySQL e sem misturar fontes.

## Origens e mapeamentos constatados

Catálogo Status: 883 tipos de eventos e seis fontes: 202 CVLI, 203 CIOPS, 204 CVP, 205 PRISÃO, 206 BOMBEIROS e 2486608 CIOPS/IPQ. Os cenários de Lei Maria da Penha usam a fonte 203 CIOPS e três a cinco tipos de violência física, psicológica, patrimonial, moral e sexual. Os cenários CVP usam a fonte 204 CVP: Fortaleza 27 tipos, Capital Leste 43 e Capital Oeste 41. Foram consultados 43 IDs CVP únicos em Fortaleza, sem duplicar IDs de cenários coincidentes.

| Mês | SSPDS oficial CVP Fortaleza | Soma por ID retornada pela API Status | Relação entre fontes |
|---|---:|---:|---:|
| Setembro 2024 | 1.859 | 10 | 0,54% |
| Março 2025 | 1.716 | 892 | 52,0% |

Essas relações NÃO são taxa certificada de completude: o denominador SSPDS é ocorrência oficial, enquanto Status retorna linhas operacionais de tipos com semântica e cobertura potencialmente distintas.

Em setembro/2024 somente ROUBO A PESSOA (ID 3842; 9) e ROUBO A ESTABELECIMENTO COMERCIAL (ID 3802; 1) tiveram linhas na API. Os demais 41 tipos consultados retornaram zero. Em março/2025 houve 20 tipos positivos, incluindo ROUBO A PESSOA 410, ROUBO TENTATIVA 150 e ROUBO DE VEÍCULO MOTO 125.

Endpoint alternativo de cenários (não somar cenários potencialmente sobrepostos):

| Cenário | Set/2024 | Mar/2025 |
|---|---:|---:|
| Fortaleza CVP | 8 | 519 |
| Capital Leste CVP | 2 | 369 |
| Fortaleza Maria da Penha | 0 | 1.306 |

Cinco tipos específicos de Maria da Penha deram zero em março e setembro de 2024 na API, inclusive sem filtro de cidade para tipos ativos em 2025. Quatro desses tipos somaram 1.322 linhas em março de 2025. Isso NÃO representa o número de CVLIs, que em Fortaleza é da ordem de 60 a 70 vítimas por mês; a série CVP oficial supera mil ocorrências mensais. As estatísticas oficiais SSPDS têm Maria da Penha em 2024; logo zeros da API NÃO são ausência real da violência.

## Conclusão limitada e defensável

Os IDs das fontes 203 CIOPS e 204 CVP foram confirmados no próprio catálogo Status. Os endpoints testados exibem forte descontinuidade temporal, mas ainda não sabemos se por importação histórica incompleta, diferenças de classificação, outra origem/backend ou restrições de acesso. A existência da informação em estatísticas públicas SSPDS não garante sua presença integral na API Status.

## Trabalho no STI01, segregado

Conector API clonado a partir do projeto local dados/_status, somente autenticação, catálogo, descoberta e paginação; sem MySQL e sem copiar o arquivo .env. Os dados coletados vão exclusivamente para data/raw/status_direto/AAAA-MM/tipo_ID.jsonl com manifestos SHA256, identificação de mês/tipo e sem nomes de vítimas. As credenciais são consultadas apenas no ambiente autorizado do STI01. O relatório não exporta registros individuais.

A coleta de março/2025 inclui IDs Maria da Penha 4042=874, 4043=44, 4044=398, 4567423=6; nenhum total deve ser promovido a estatística oficial. Os zeros de 2024 são registrados como API_ZERO_NAO_EQUIVALE_ZERO_REAL.

O coletor marca explicitamente api_pagination_complete=True, historical_source_coverage_certified=False e official_reporting_denominator_reconciled=False: paginação completa da resposta NÃO certifica preenchimento do histórico.

Fontes agregadas SSPDS são usadas exclusivamente como controle externo, nunca misturadas aos registros do Status ou ao espelho MySQL. B1 multivariado por bairro do protocolo Belém segue BLOQUEADO até existir série histórica completa, com unidade, categoria, período e área conciliados.

Próximo acesso a confirmar junto ao mantenedor do Status: existência de ingestão SIP/SIP3W histórica 2023–2024, endpoint e filtros corretos, fontes originais dos cenários, datas de implantação, dicionário de naturezas e cobertura por competência.

Nenhum push, deploy, Screenshot ou abertura do holdout 2027.
