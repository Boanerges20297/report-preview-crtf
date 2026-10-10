# Processador de crimes — MySQL

Instalação (Python 3.10+):

    python -m pip install -r requirements_mysql.txt

Copie .env.example para .env na pasta do script e preencha STATUS_CPF, STATUS_PASSWORD e MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE. Não substitua um .env existente: adicione apenas as variáveis que faltam. Use UTF-8. Nenhuma credencial do arquivo antigo foi copiada.

Execução sem abrir página/janela:

    python processar_dados_status_mysql.py

O login usa requests diretamente no Keycloak: inicia authorization_code com PKCE/state/nonce novos, normaliza CPF para somente dígitos, envia o formulário HTTPS e troca o código por token via HTTPS. Usa o redirect_uri HTTP exato registrado pelo site apenas como parâmetro; não navega para esse callback. Não depende de Playwright ou Chrome aberto. Tokens ficam na memória. Login automático e consulta de Fortaleza foram testados com sucesso com o .env local; nenhuma gravação no MySQL foi executada neste teste. Se houver MFA/CAPTCHA, interrompe em vez de contornar.

Período explícito:

    python processar_dados_status_mysql.py --inicio 2021-10-07 --fim 2026-10-07

Atualizar períodos já concluídos:

    python processar_dados_status_mysql.py --reprocessar

A escrita usa dados_status, compatível com o esquema do script original. Insere e atualiza por id_evento; não deduplica por nome de vítima. Campos bairro, area_faccao, editar e excluir existentes não são sobrescritos. AIS usa o mapeamento original quando disponível. Dados ausentes na API ficam nulos. Tipo recebe cvli/cvp conforme associação aos cenários correspondentes e crime nos demais. tipo_evento conserva a classificação retornada, limitada pela largura existente no banco. O JSON integral vai para dados_status_json. dados_status_coletas registra os blocos concluídos (mês/tipo) para retomada. Essas duas tabelas auxiliares são MySQL; não se usa SQLite. Nenhuma tabela existente é apagada ou alterada estruturalmente. Se id_evento tiver UNIQUE, usa upsert. Sem UNIQUE, consulta por ID antes de inserir e atualiza pela chave primária id. IDs já duplicados interrompem a importação. GET_LOCK impede concorrência entre instâncias deste script; outros sistemas que não usam essa trava ainda podem criar duplicidades. Campos omitidos ou nulos na API preservam os valores existentes. Nenhum índice é criado automaticamente.

A coleta consulta /event/occurrences com cityId descoberto (Fortaleza=64), eventTypesId escalar e datas; pagina 100 registros, ordenados por ID, e busca /event/{id} para detalhes. O nome plural eventTypesId é enganoso: uma lista retornou 400; um único ID retornou 200 e filtrou latrocínio corretamente (39 registros no recorte testado). O script percorre cada tipo separadamente, sem duplicá-lo, em blocos mensais. Valida município, data, tipo, ID e contagem antes de concluir cada bloco. Interrupções preservam páginas já gravadas; blocos incompletos são reconsultados e atualizados por ID. Base alterada durante paginação interrompe quando a contagem muda; não existe snapshot transacional remoto.

## O que conta como crime nesta versão

Descobre os cenários do ambiente Fortaleza e reúne eventTypes dos cenários cujo nome contém CVLI, CVP, ROUBO, FURTO, LESÃO CORPORAL, LATROCÍNIO, FEMINICÍDIO, HOMICÍDIO, TRÁFICO, MARIA DA PENHA ou DISPARO DE ARMA. Não usa mais IDs de cenários fixos. Não inclui COMÉRCIO ABERTO, AFOGAMENTO ou teste. PERTURBAÇÃO AO SOSSEGO não entra por padrão. STATUS_CENARIOS_EXTRA permite incluir cenários adicionais por nome exato.

O catálogo contém 883 tipos de eventos, inclusive atendimentos, e não oferece uma flag é_crime. Portanto, esta seleção cobre a união dos cenários criminais reconhecidos, não uma garantia de todos os crimes tipificados no catálogo. Não se aplica a restrição sources dos cenários: coleta todas as fontes acessíveis dos tipos escolhidos. A seleção de cenários é por nomes; alterações sem esses termos exigem revisão. status_ultima_coleta.json registra os cenários e tipos efetivamente selecionados, datas e contagens para auditoria.

Validação realizada: consultas autenticadas reais de cidade, catálogo, cenários, um detalhe, paginação de 100 e filtro escalar de tipo; compilação Python. Login direto com o .env e leitura da API foram validados. Conexão/gravação no MySQL e coleta integral ainda não foram executadas. O total 50.873 observado anteriormente era de todos os eventos, e não corresponde ao total de crimes desta seleção.


## Verificacao adicional de duplicidade

Antes de inserir um id_evento novo, compara data, hora (segundos), municipio, latitude/longitude (precisao do banco), natureza, nome/sexo/idade da vitima, agencia e arma. Coincidencia em todos esses campos interrompe a coleta antes da insercao e registra os IDs e criterios em status_duplicidades.jsonl. Nenhuma linha existente e apagada ou unificada. IDs ja presentes continuam sendo atualizados, permitindo reprocessamento. Campos temporais/espaciais incompletos nao comprovam duplicidade. CVLIs com vitimas anonimas/desconhecidas coincidentes sao registrados para revisao e preservados, pois podem representar multiplas vitimas. O indice de comparacao e carregado uma vez e atualizado em memoria a cada escrita, incluindo o lote atual. A trava do coletor continua ativa; gravacoes concorrentes de outros sistemas nao participam deste indice. Blocos interrompidos nao sao marcados como concluidos; paginas anteriormente confirmadas permanecem no banco.

## Integridade obrigatória dos disparos (09/10/2026)

O catálogo da SSPDS tem um cenário FORTALEZA - DISPARO DE ARMA com quatro tipos,
mas a API também lista um tipo direto homônimo, fora do cenário. O coletor agora
inclui esse tipo adicional, por descoberta do catálogo, para cobrir futuras migrações.

Em outubro de 2026, o endpoint paginado e /algorithms/load_events devolveram
zero disparos recentes. A consulta independente de controle CVLI obteve 70
ocorrências entre julho e setembro de 2026. Portanto, a ausência dos disparos
**não equivale a zero casos reais**.

Antes de qualquer inserção, execute (pasta deste projeto):

    .\.venv\Scripts\python.exe processar_dados_status_mysql.py --validar-fonte --inicio 2026-07-01 --fim 2026-10-09

Essa opção não acessa nem altera o MySQL. O relatório agregado fica em
status_validacao_fontes.json; lacunas geram saída diferente de zero. A execução
normal também valida antes de acessar o banco, impedindo que intervalos sem
disparos sejam aceitos silenciosamente como completos. Não desabilite o gate
para produzir dados supostamente completos.

Quando a SSPDS restabelecer ou indicar a fonte correta de disparos, validar
a cobertura e só então usar --reprocessar para recuperar blocos já gravados.
Não houve importação ou reparo retroativo na base MySQL nesta intervenção.


## Modo CVLI/CVP de Fortaleza — 09/10/2026

Foi identificado que os cenários CVP Capital Leste e Capital Oeste incluem tipos
adicionais de roubo não presentes no cenário CVP Fortaleza. O script descobre
esses tipos pelo catálogo da API, une os IDs e não soma cenários duplicados.
A união verificada tem 4 tipos CVLI e 43 tipos CVP. Furto não faz parte desse
escopo.

Validação real sem MySQL:

    python processar_dados_status_mysql.py --somente-cvli-cvp --validar-fonte --inicio 2026-07-01 --fim 2026-10-09

O retorno foi ok_cvli_cvp em 09/10/2026, com 70 registros nos controles
parciais de CVLI e 466 nos controles parciais de CVP, de julho a setembro.
O teste de cobertura usa tipos sentinela; NÃO comprova todos os registros.

Para uma coleta restrita (somente após revisar salvaguardas e backups),
usar --somente-cvli-cvp sem --validar-fonte; --reprocessar será necessário
para meses anteriormente marcados como concluídos. **Essa importação no
MySQL NÃO foi executada nesta intervenção.**

A lacuna de DISPARO continua registrada separadamente: não é sinal de CVLI
ou CVP e não bloqueia o modo explicitamente restrito a essas duas categorias.
Resultados detalhados no Report Preview Audit/results/CATALOGO_CVLI_CVP_SSPDS.md.


## Escopo estadual (09/10/2026) — regra atual do coletor

**Padrao atual: armazenamento de CVLI e CVP para TODOS os 184 municipios do Ceara.**
Os sinais usados pelo modelo do Report Preview continuam inicialmente apenas
nos 40 bairros escolhidos de Fortaleza; isso nao limita o armazenamento.

Comprovado na API autenticada: em 01/09/2026, o tipo homicidio doloso
retornou 2 ocorrencias com cityId=64 (Fortaleza), contra 6 ocorrencias sem
cityId (estado inteiro). O detalhe dos eventos traz ID municipal reconhecido
pelo catalogo (verificados Pacajus, Fortaleza, Sobral e Russas). Nao inserir
cidade='Fortaleza' indiscriminadamente.

Sem argumento --somente-fortaleza, o request do coletor nao inclui cityId.
Cada detalhe /event/{id} fornece o ID do municipio para gravar o nome oficial
da cidade em dados_status.cidade. IDs municipais desconhecidos ou incoerencia
com a listagem bloqueiam a gravacao da ocorrencia.
A paginacao e deduplicacao por id_evento continuam, com chave de controle
de coleta diferente das consultas antigas restritas a Fortaleza.

Tipos CVLI/CVP = 4 e 43 (respectivamente). Os dez ambientes da API
foram consultados em 09/10 e nao trouxeram tipos adicionais fora dessa uniao.
O modo --somente-cvli-cvp e padrao; --todos-cenarios reabilita o legado
sujeito ao bloqueio da lacuna de disparos.

**Validacao estadual SOMENTE LEITURA** (nao insere no MySQL):

    python processar_dados_status_mysql.py --validar-fonte --inicio 2026-07-01 --fim 2026-10-09

Teste com a API real: ok_cvli_cvp, 338 ocorrencias CVLI no controle sentinela
e 673 CVP no controle sentinela entre julho e setembro de 2026.
Nao sao os totais integrais de CVLI e CVP.

**Importacao estadual**, a executar somente com backup e revisao operacional:

    python processar_dados_status_mysql.py --inicio 2021-10-01 --fim 2026-10-09

Processa meses e tipos com retomada por hash do filtro, preservando os registros
ja presentes pelo ID de evento. O fluxo pode ser longo e faz escrita no MySQL:
nao foi executado nesta etapa. Nenhum arquivo/score do Report Preview foi alterado.
Opcao municipal pontual: --somente-fortaleza.

Valide antes de usar em processamento real a integridade da base, a chave
unica id_evento e o comportamento do controle de duplicidades em volume.


## Mapeamento AIS atualizado — 09/10/2026

O coletor usa ais_id_mapping_verified.json (34 IDs autenticados e testados
na SSPDS) e prioriza aisName; não grava códigos internos da API no campo
INT ais do controlep3.dados_status. Se ID e rótulo divergem, aborta o evento.
Os 37 testes locais do coletor passaram.

Em 09/10 foi executada a correção pontual de 42.432 valores de ais no banco
controlep3; 131.710 linhas mantidas, zero IDs internos remanescentes.
Backup recuperável, auditoria, SQL transacional e pós-checagem na pasta
Report Preview Audit/results/REPARO_AIS_CONTROLEP3_20261009.md.
Não houve reprocessamento do coletor nem alteração das AIS numéricas legadas.
