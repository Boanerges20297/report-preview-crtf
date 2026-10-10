# CRTF R6.12 — AIS 2023, geografia histórica e cobertura documental

**10/10/2026 | STI01 | Pesquisa documental, sem refit de modelos.**

## Resultado

**Nova fonte contemporânea:** as tabelas oficiais SSPDS de CVLI e CVP
por AIS em 2023 trazem composição de bairros de Fortaleza, não apenas
dados de 2025/2026. Os documentos estatísticos de 2023 estão aqui:

- https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2023/11/CVLI_AIS.pdf
- https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2023/11/CVP_AIS.pdf
- Relatório FIC retrospectivo 2025: https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2026/02/Relatorio-Geral-de-Avaliacao-FIC-2025.pdf
- Portaria 034/2026: https://www.supesp.ce.gov.br/wp-content/uploads/sites/89/2026/03/PORTARIA-NORMATIVA-N_-034_2026-%E2%80%93-GS_SSPDS.pdf
- Lista SSPDS atual: https://www.ce.gov.br/sspds/ais/

A relação 2023 foi **transcrita manualmente** da publicação original.
A tabela de novembro de 2023 ainda não é tabela de 12 meses; seus
totais numéricos NÃO foram usados para simular fechamento anual.
Abreviações de bairros apenas foram normalizadas segundo aliases
documentados, sem inventar localidades.

## Medição local executada

Projetamos listas TEXTUAIS 2023 e 2026 sobre a mesma referência
IPLANFOR de 121 polígonos (2019/2022). Isso não cria malha AIS
histórica. A área refere-se à INTERSEÇÃO DAS LISTAS DE NOMES,
usando polígonos FIXOS de referência, e NÃO ao limite real AIS
de cada ano.

| Medida | Resultado |
|---|---:|
| Bairros de referência | 121 |
| Listados explicitamente em 2023 | 117 |
| Listados explicitamente em 2026 | 120 |
| Nominalmente comuns | 116 |
| Conflitos de correspondência nominal nesses 116 | 0 |
| Área dos 116 na malha fixa | 302,09054 km² |
| Área total da malha fixa | 312,21279 km² |
| Cobertura textual comum da área | 96,7579% |
| Área dos quatro omitidos na lista 2023 | 9,58902 km² |
| Área do omitido na lista 2026 | 0,53323 km² |

**Não interpretar os km² acima como área que mudou de AIS.**
Um bairro ausente da descrição estatística pode continuar
geograficamente na AIS e ter somente sido omitido editorialmente.

## Cinco omissões e evidências independentes do texto estatístico

**2023 — quatro bairros ausentes da LISTA do relatório:**
- **Aracapé:** publicação datada 15/06/2023 o vincula à **AIS 9**.
  https://www.ce.gov.br/2023/06/15/chefe-de-grupo-criminoso-investigado-por-homicidios-e-preso-pela-policia-civil-em-pentecoste/
- **Cocó:** publicação datada 11/08/2023 o vincula à **AIS 10**.
  https://www.sspds.ce.gov.br/2023/08/11/cbmce-resgata-jiboia-que-estava-em-telhado-de-escola-no-bairro-coco/
- **Jardim das Oliveiras:** publicação datada 14/02/2023 o
  vincula à **AIS 7**.
  https://www.ce.gov.br/sspds/2023/02/14/estudante-de-medicina-veterinaria-e-preso-em-flagrante-em-posse-de-animais-silvestres-em-fortaleza/
- **Novo Mondubim:** notícia de 19/01/2023 atesta o BAIRRO,
  mas não afirma o número AIS no texto recuperado. Publicações
  oficiais posteriores o localizam na AIS 9. **Correspondência
  de 2023 não confirmada explicitamente na fonte encontrada.**
  https://www.ce.gov.br/2023/01/19/policia-civil-apreende-animais-exoticos-oriundos-da-australia-e-da-asia-em-cativeiro-em-fortaleza/

**2026 — um bairro ausente da LISTA da AIS 08:**
- **Praia de Iracema:** o portal de AIS / Portaria enumera
  seis bairros em AIS 08 sem esse nome; notícia governamental
  de 15/05/2026 chama Praia de Iracema de AIS 08.
  A ausência textual NÃO certifica perda da área.
  https://www.ce.gov.br/2026/05/15/suspeito-de-trafico-de-drogas-e-capturado-pela-pmce-na-praia-de-iracema/

Dendê → Rachel de Queiroz é renomeação municipal legalmente
documentada, não alteração criminal/territorial.

## O que está agora permitido e o que continua bloqueado

O experimento pode usar as 116 correspondências nominais comuns
como DIAGNÓSTICO DOCUMENTAL e fonte de perguntas a verificar.
Também podemos projetar eventos CVLI individualizados com
coordenadas verificadas sobre UMA geometria matemática fixa
independente das AIS, com proveniência e versão clara.

Ainda NÃO há polígonos oficiais das versões AIS 2023/2026.
Não há demonstração de fronteira idêntica; NÃO distribuir
CVP AGREGADO por AIS em bairros fictícios. R6.9/R6.10
continuam exploratórios. O código de versionamento passou a
BLOQUEAR inferências de vigência a partir de 01/01/2026:
o início legal efetivo deve ser verificado no ato original
e em seus anexos digitais, não adivinhado pelo ano.

NENHUM episódio CVLI real foi confirmado por referência
independente, e o ledger de R6.11 permanece VAZIO.
A avaliação de previsões futuras contra CVLI FUTURO será
possível após regra de referência definida ex ante e
anotadores cegos ao CRTF; não é prova de causalidade de
CVP sobre CVLI, nem de mudança de facção.

## Arquivos auditáveis no STI01

- src/crtf/ais_roster_coverage.py — transcrição explícita e aliases
- scripts/r612_versioned_roster_audit.py — agregados de cobertura
- tests/test_r612_ais_roster_coverage.py — invariantes
- docs/R612_SOLICITACAO_MALHAS_OFICIAIS_20261010.md — pedido NÃO ENVIADO
- data/runtime/research/r612_archival_2023_roster_coverage.json — local/ignorado
- CONTINUIDADE_PROJETO.md e README.md atualizados

**Próximo R6.13:** obter a malha AIS digital histórica e a
vigência formal de cada versão (SUPESP/SSPDS), executar
crosswalk verdadeiro com interseções datadas e preparar
avaliação humana independente do onset de regimes.
Não treinar outro algoritmo em 2024/25 para selecionar
posteriormente o melhor resultado. Holdout 2027 lacrado.

Sem GitHub conector/push, deploy, banco, Screenshot ou alertas operacionais.
