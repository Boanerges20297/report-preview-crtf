# Coletor SSPDS reaproveitado — CVLI/CVP

O código fonte desta pasta veio do coletor existente de
Projetos/dados/_status/processar_dados_status_mysql.py.
Não foi reimplementada a autenticação, a descoberta dos 43 tipos de CVP,
a paginação, a atualização idempotente em MySQL ou a proteção contra duplicatas.

## Uma única execução

Executar em ambiente com dependências de requirements.txt.

Validação remota sem nenhuma escrita no MySQL:

    python scripts/sspds/processar_dados_status_mysql.py --validar-fonte --inicio 2026-07-01 --fim 2026-09-30

Reprocessamento incremental de CVLI/CVP para o Ceará, SOMENTE com autorização
explícita de escrita:

    python scripts/sspds/processar_dados_status_mysql.py --inicio 2026-07-01 --fim 2026-09-30 --reprocessar --confirmar-gravacao

Ordem: SSPDS autenticada -> validação de cobertura -> MySQL com IDs oficiais
e deduplicação -> após conclusão integral, CSV local verificado por proveniência.

Se qualquer etapa falhar, o processo informa erro e NÃO altera o CSV
verificado. Transações já confirmadas no MySQL permanecem; retomar com
--reprocessar, não apagar registros manualmente.

## Somente exportação do MySQL existente (sem acesso à SSPDS)

Primeiro diagnóstico somente leitura e sem gravar arquivo:

    python scripts/sspds/processar_dados_status_mysql.py --apenas-exportar-local

Publicar o CSV de STAGING, com validação de ID e hash:

    python scripts/sspds/processar_dados_status_mysql.py --apenas-exportar-local --aplicar-local

Saída local: data/raw/sspds_cvli_cvp_verificados.csv
Relatório: data/migration/sspds_export_last.json
Nenhum campo de nome/idade/sexo da vítima é incluído nessa exportação.

## Bairros na importação (sem Nominatim)

`save_event()` agora cruza latitude/longitude de Fortaleza com a
malha oficial IPLANFOR de 121 bairros em data/geography, sem
requisições externas de geocodificação. AIS continua resolvida da SSPDS.
O CSV de staging também recalcula bairros de eventos históricos.
Dos 12.779 eventos verificados de Fortaleza, 12.594 ganharam bairro
geográfico e 185 (todos CVP) não tiveram polígono correspondente;
461 não possuíam AIS na fonte. Nenhum bairro é atribuído por proximidade.

Para os demais municípios cearenses é necessária uma malha municipal
validada; não aplicar a malha de Fortaleza fora da capital.

## Por que STAGING, e não base ativa ainda?

Auditoria inicial de Fortaleza:
- 2024: MySQL tipo=cvli 1.668 registros; 834 com JSON oficial.
- 2025: MySQL tipo=cvli 1.491 registros; 743 com JSON oficial.
- 2026: MySQL tipo=cvli 370 registros; 168 com JSON oficial.
- Combinados, 2024 e 2025 batem nos totais oficiais SSPDS da pesquisa.
- O CSV antigo também contém 1.722 repetições de id_evento.

Os registros do MySQL sem JSON correspondente foram preservados no banco,
mas EXCLUÍDOS da nova exportação com comprovação de origem. Não presumir
que sejam duplicatas de vítimas; reconciliar item a item antes de excluir.

O CVP histórico permanece INCOMPLETO na fonte comprovada (em Fortaleza,
somente 75 eventos com JSON em 2024, contra 9.800 linhas tipo=cvp no espelho
legado). Não declarar a categoria completa nem trocar o dataset ativo do CRTF.

A base ativa permanece data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv
até a recuperação histórica e a conciliação da nova fonte CVLI/CVP.

## Credenciais e dados sensíveis

O arquivo scripts/sspds/.env foi COPIADO LOCALMENTE do coletor antigo,
sem divulgação do conteúdo. Está ignorado no Git. Em instalações novas,
configurar STATUS_CPF/STATUS_PASSWORD ou tokens autorizados, MYSQL_HOST,
MYSQL_PORT, MYSQL_DATABASE, MYSQL_USER e MYSQL_PASSWORD.

Não publicar o CSV ou JSON bruto em Git, screenshot, Telegram ou Vercel.
Somente agregados CRTF autorizados podem ser exportados para a interface operacional.

## Automação futura

O job agendado usará um intervalo móvel com reprocessamento do período
recente e reconciliação do feed. Não foi cadastrado no Agendador do Windows
nem executado contra o MySQL nesta migração, para evitar alterações
operacionais antes da aprovação do diagnóstico de cobertura.
