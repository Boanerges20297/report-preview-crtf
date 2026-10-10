# Contrato único de saída operacional — CRTF, screenshot, Telegram

## Fonte e integridade

- SSPDS -> MySQL dados_status + dados_status_json -> CSV local auditado.
- Geolocalização Fortaleza: data/geography/fortaleza_bairros_oficiais.geojson
  (121 polígonos oficiais IPLANFOR, malha 2019).
- O bairro passa a ser calculado no momento do UPSERT e ao republicar
  o CSV histórico. Nenhuma chamada a Nominatim ou Mapas Google.
- AIS vem exclusivamente da SSPDS (id/aisName), pode ficar nula.
- Para municípios do Ceará que não são Fortaleza, **não fabricar bairros**
  a partir da malha restrita a Fortaleza; exigiria polígonos locais.
- Exportação local confirmada: 12.779 registros CVLI/CVP com origem
  SSPDS comprovada; Fortaleza 12.594 com bairro e 185 sem correspondência
  espacial (todos CVP); 461 sem AIS. Os não localizados não recebem
  bairro mais próximo por suposição.
- Dados brutos permanecem privados em data/raw/ e data/intelligence/.

## Só uma saída analítica

scripts/publicar_crtf.py lê SOMENTE o CRTF com geometria ARTE já
treinada, registrada E sincronizada com o dataset ativo. Sem essa condição,
o comando **falha** e não escreve nada.

A saída JSON agrega 35 territórios e seus estados; não contém identidade
de vítimas, pontos individuais, endereços, facções ou JSON bruto.
Os estados são RELATIVOS ao quadrimestre de referência, não uma previsão
da próxima ocorrência e não prova de migração de crime.

Executar quando a geometria estiver aprovada:

    .venv\Scripts\python.exe scripts/publicar_crtf.py --aplicar

Saídas locais ignoradas pelo Git:
- data/runtime/publicacao/crtf_operational_v1.json
- data/runtime/publicacao/crtf_telegram_preview.txt

## Screenshot — validação separada sem publicar

O frontend CRFT foi criado na branch
feat/crtf-snapshot-operacional-20261010, worktree separado:
Projetos/screenshot-crtf-validacao.

O novo endereço local é /crtf.html, com mapa ARTE e 4 estados, respeitando
a identidade do screenshot operacional. /index.html antigo continua
intacto; esta versão *não foi enviada à Vercel*.

Após o JSON validado, testar antes de qualquer release:

    .venv\Scripts\python.exe scripts/copiar_crtf_screenshot.py --aplicar

O comando recusa branch screenshot main, exige uma branch
feat/crtf-* e copia somente crtf_operational_v1.json para
public/data. Não cria push, merge ou deploy.

**Não converter** dados CRTF em risk_snapshot.json (predição ST-GAT):
são contratos científicos diferentes.

## Telegram — mesmo boletim, não outro modelo

Preview da mensagem (somente leitura):

    .venv\Scripts\python.exe scripts/enviar_crtf_telegram.py

O envio é desabilitado por padrão, e requer:
- Telegram bot token definido em TELEGRAM_BOT_TOKEN.
- Lista explícita CRTF_TELEGRAM_CHAT_IDS.
- --enviar e --chat-id de destino autorizado.
- Snapshot CRTF local válido, gerado com dados reais e integridade.

Não foram enviados dados ao Telegram. O gateway legado de atendimento
continua disponível e não sofreu alterações; o novo módulo é um emissor
pequeno apenas para o boletim de estados CRTF, sem reaproveitar scores
ST-GAT nem abrir credenciais do serviço antigo.

## Pendências antes da publicação operacional

1. Resolver lacunas no histórico CVP e completar importação SSPDS.
2. Auditar a fonte canônica e gerar uma geometria ARTE real,
   **sem modificar snapshots científicos originais**.
3. Testar snapshot e a página /crtf.html com dados reais no worktree.
4. Validar destinatários Telegram e regras de acesso ao screenshot.
5. Só então aprovar push/release pelo pipeline oficial da aplicação screenshot.

Nenhum trabalho agendado, reprocessamento MySQL, push, mensagem ou
publicação externa foi realizado nesta etapa.
