# Report Preview limpo — arquitetura inicial

Report Preview NOVO — um único diretório ativo
  data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv (fonte real)
  data/raw/dados_status.json (insumo histórico local)
  data/intelligence/ (KML e microterritórios, contexto)
                    |
                    v
           Report Preview CRTF
            - Estados e transições
            - Geometria ARTE versionada
            - Observabilidade territorial
            - API e mapa
            - Nuvem derivada opcional

Report Preview LEGADO permanece preservado como acervo e histórico.
A partir da migração, o CRTF lê diretamente seu próprio data/raw.

## Contratos de integração

CRTF não importa dados diretamente do MySQL nem mantém outro pipeline de aquisição.
A fonte padrão é o consolidado em data/raw dentro do novo produto.
CRTF_CONSOLIDATED_CSV permite substituição explícita para testes.
Registro de geometria: CRTF_ARTE_REGISTRY ou data/runtime/arte.

Abrir app.py NÃO dispara sincronização nem treinamento.
scripts/sync_arte.py exige execução explícita.
Falta de dados não produz mock nem fallback.
Os 121 bairros e ARTE-35 são representações diferentes, não tipos de CVLI.

A nuvem descreve um campo visual, não suposta migração causal de facções.
Regimes relativos, ranking e confiança possuem interpretações distintas.
O produto operacional não altera parâmetros/holdouts científicos congelados.

O legado permanece em seu próprio repositório: novas funcionalidades só serão
trazidas se apresentarem utilidade, contrato, testes e consumidor real.
