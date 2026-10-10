# Integrações do produto CRTF — levantamento real do legado

## Fluxo adotado

SSPDS API -> validador -> MySQL dados_status + dados_status_json ->
data/raw/sspds_cvli_cvp_verificados.csv (staging) ->
CONCILIAÇÃO com a SSPDS + versão de dados -> CRTF/ARTE ->
snapshot público exclusivamente agregado -> screenshot-report_preview;
comunicações Telegram autorizadas são uma saída separada.

Não duplicar os coletores nem usar o screenshot como fonte de dados.
Não publicar nomes, IDs, coordenadas individuais ou dados de facção sem
revisão formal da política de acesso ao operacional.

## 1. ORCRIMS / Google My Maps em KML/KMZ

Fonte antiga: data/raw/inteligencia/import_orcrim_kml.py (1.693 linhas).
Ela tenta URL KML direta, perfis Chrome, cookies de navegador e download
via interface. Havia script start_chrome_orcrims.bat com depuração
remota ampla; NÃO transportar isso como dependência do novo produto.

Prova de acesso não autenticado ao endpoint Google My Maps /maps/d/kml
com o ID do mapa atual: HTTP 403, resposta HTML (09/10/2026).
Portanto NÃO existe download direto anônimo funcional para esse mapa.

Caminho seguro a testar: navegador automatizado com perfil dedicado,
autorizado por login normal do titular, download gravado diretamente
em data/intelligence/inbox; sem interceptar ou descriptografar cookies
da conta pessoal e sem desativar mecanismos de segurança do Chrome.
Após o download, validar KMZ (ZIP e doc.kml), conferir município,
versão, contagem de geometrias, hash e publicar atomicamente
data/intelligence/ORCRIMS 2026.kml. Publicação só após qualidade
verificada. Não se tentou fingir que o 403 era sucesso.

**Estado**: fonte KML migrada; download automatizado autenticado
AINDA não desenvolvido/validado no Chrome do STI01.

## 2. Screenshot operacional (Vercel)

Repositório distinto: Projetos/screenshot-report_preview, branch main.
O frontend atual consome public/data/manifest.json, risk_snapshot.json,
top30_capital.geojson, top30_rmf.geojson, top30_interior.geojson,
polygons.geojson, territory_details.json e explainability*.json.
Código consumidor principal: src/lib/snapshot.ts.

Exportador legado scripts/export_static_snapshot.py importa app.py do
motor antigo (~4.800 linhas) e solicita APIs ST-GAT. NÃO é
compatível diretamente com os contratos JSON do CRTF/ARTE.

Nova etapa necessária: exportador que transforme SOMENTE agregados
CRTF oficiais (geometria, estado, transição, versão, data e critérios)
num schema VERSIONADO e validado pelo frontend screenshot.
É preferível criar contrato CRTF explícito a colocar valores CRTF
dentro de risk_snapshot.json com semântica antiga de previsão.

Sem uma geometria ARTE real sincronizada, a exportação deve falhar;
não inventar score/ranking para preencher interface.
Validar em branch separada do screenshot; só então publicar pelo
pipeline Git local, em lote. O screenshot é o canal do operacional.
Nenhum push/deploy feito nesta fase.

## 3. Telegram

Gateway legado: powershell/telegram_gemini_gateway.py (~175 KB).
É um serviço independente, com autenticação de usuários e mensagens,
usando a API do Telegram e os artefatos Hermes antigos (por exemplo
risk_snapshot_latest.csv). O texto das mensagens ainda identifica
ST-GCN/ST-GAT, portanto requer adaptação semântica.

A versão CRTF deve produzir alertas/resumos agregados de heating,
cooling, consolidated e baseline com data e incerteza, sem alegar
predição ST-GAT ou deslocamento causal de facções.
Não reaproveitar diretamente os CSVs Hermes nem divulgar os dados
brutos no Telegram. Nenhuma mensagem foi enviada.

## Evolução realizada nesta branch (10/10/2026)

Os canais screenshot e Telegram agora possuem adaptadores sobre o mesmo
JSON agregado `crtf-operational-v1`, gerado por `scripts/publicar_crtf.py`
SOMENTE quando a geometria ARTE está sincronizada.
A página `/crtf.html` foi construída e compilada no worktree screenshot
`feat/crtf-snapshot-operacional-20261010` (sem merge/deploy).
`/index.html` legado permanece inalterado.
O texto Telegram é gerado de forma determinística a partir do mesmo
snapshot, sem scores ST-GAT. Envio não realizado.
Bairro de Fortaleza agora é resolvido na importação usando os 121
polígonos oficiais; AIS vem da SSPDS quando presente.

## 4. Ordem para terminar

1. Concluir reconciliação SSPDS/JSON e corrigir lacunas CVLI/CVP.
2. Sincronizar versão real ARTE e validar runtime.
3. Exportar snapshot CRTF versionado e conferir o screenshot local.
4. Adaptar o Telegram somente aos estados e agregados aprovados.
5. Conectar My Maps via sessão dedicada autorizada para importação
   automática de KMZ, testando o download real antes de agendá-lo.
