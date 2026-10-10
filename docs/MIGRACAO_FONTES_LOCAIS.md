# Migração local de fontes — STI01 — 09/10/2026

## Estado

O Report Preview CRTF possui cópias locais de suas fontes operacionais, cuja
integridade foi conferida por SHA-256. Nenhum dado original foi alterado.

Pasta do produto: C:\Users\STI01\Desktop\Projetos\Report Preview CRTF
Fonte única lida por padrão: data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv

## Nove arquivos migrados

1. data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv (28.355.210 bytes)
2. data/raw/dados_status.json (27.211.628 bytes)
3. data/intelligence/bairros_faccoes_2026.csv
4. data/intelligence/micronodos_faccoes_2026.csv
5. data/intelligence/micronodos_faccoes_2026.geojson
6. data/intelligence/ORCRIMS 2026.kml (fonte de 24/09/2026)
7. data/intelligence/archive/current_orcrim_2026-08-26.kml
8. data/intelligence/archive/orcrim_update_status_2026-09-24.json
9. data/intelligence/reference/import_orcrim_kml.py (referência apenas; não executado)

inteligencia_faccoes.csv é idêntico por SHA-256 ao bairros_faccoes_2026.csv;
não se duplicou esse conteúdo.

Manifesto com caminhos, tamanhos e hashes individuais:
data/migration/migration_sources_20261009.json (local, ignorado pelo Git).

## Validação com a cópia local

- sync_arte.py --status-only leu o CSV do NOVO projeto, sem variável de ambiente.
- 5.701 CVLIs Fortaleza de 2022-01-01 a 2026-09-27.
- Fingerprint: 39af8cdaeb4c7510a4fead497dba801d39cc6fb72451780952a070b7360863ac
- 11 testes aprovados usando a cópia local.
- Ainda não há snapshot ARTE registrado; sincronização/treinamento NÃO realizados.

## Intencionalmente não migrado

Backups brutos duplicados, modelos ST-GAT antigos, processed pickles,
cache e milhares de outputs e previsões históricas. Esses arquivos
não são dependências do CRTF e permanecem preservados no projeto antigo.

Os KMLs/micronódulos/facções vieram de períodos e fontes diferentes.
São FONTES DE CONTEXTO, não variáveis já integradas ao ARTE.
Não atribuir causalidade nem alimentar o núcleo científico sem validação.

## Próxima decisão de arquitetura

Migração inicial NÃO é atualização recorrente. O próximo passo é designar
a publicação do consolidado novo diretamente em data/raw do produto.
Enquanto isso, a cópia do novo projeto é a fonte local usada pelo CRTF,
mas futuras coletas ainda não a atualizam automaticamente.

data/raw/, data/intelligence/ e data/migration/ estão ignorados no Git
para proteção de dados sensíveis. Nenhum push, deploy ou escrita no banco.
