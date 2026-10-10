# R6.17 — Consulta MySQL CVP 2024 (somente leitura)

10/10/2026 | STI01 | Consulta EXPLICITAMENTE autorizada pelo usuário.

## Resultado

Fonte: tabela dados_status, cidade Fortaleza, ano 2024,
coluna tipo = CVP (com trim/normalização). Transação
READ ONLY CONSISTENT SNAPSHOT; apenas SELECT/SHOW.
Credenciais existentes em dados/_status/.env, utilizadas
somente em memória e nunca incluídas no projeto.

| Base independente | Fortaleza CVP 2024 |
|---|---:|
| API Status atual, sourcesId=204 | 92 |
| MySQL legado, dados_status.tipo=CVP | **9.800** |
| SSPDS oficial, XLSX histórico | **25.085** |

MySQL: 9.800 linhas e 9.800 IDs id_evento distintos
no recorte filtrado. A relação MySQL/SSPDS é **39,1%**,
somente comparação numérica e NÃO cobertura comprovada.

## Série mensal independente — NÃO unir registros

| Mês | MySQL | SSPDS oficial | Relação |
|---|---:|---:|---:|
| Jan | 1.175 | 2.254 | 52,1% |
| Fev | 1.108 | 2.127 | 52,1% |
| Mar | 1.263 | 2.536 | 49,8% |
| Abr | 1.047 | 2.211 | 47,4% |
| Mai | 1.113 | 2.330 | 47,8% |
| Jun | 1.055 | 2.162 | 48,8% |
| Jul | 628 | 2.118 | 29,7% |
| Ago | 672 | 2.176 | 30,9% |
| Set | 651 | 1.859 | 35,0% |
| Out | 355 | 2.042 | 17,4% |
| Nov | 215 | 1.792 | 12,0% |
| Dez | 518 | 1.478 | 35,0% |
| Total | **9.800** | **25.085** | **39,1%** |

A forte queda de disponibilidade do MySQL no segundo
semestre de 2024 NÃO se reproduz na escala das
estatísticas oficiais; o padrão sugere perda de
cobertura/classificação/sincronização do espelho,
não queda criminológica na mesma proporção.

Contexto MySQL com o mesmo filtro: 2023=15.503,
2024=9.800 e 2025=13.441 linhas CVP.
MySQL possui CVLI=1.668 e CRIME=222 linhas
em Fortaleza em 2024, mas essas rubricas NÃO
são automaticamente comparáveis aos 834
CVLIs vítimas verificados pela SSPDS.

## Decisão metodológica

A consulta COMPROVA que o banco armazena muitos CVPs
de 2024 ausentes da API atual, mas ainda não dispõe
de uma série histórica CVP completa de bairro×mês.
O MySQL não foi alterado e não será misturado
com registros do Status ou do XLSX oficial.

A fonte CVLI Status com código 202 continua sendo
a melhor candidata a rótulo (após validação espacial);
o CVP parcial não está autorizado como entrada
multivariada completa no experimento de Belém.
Não treinar modelo até superar a barreira de qualidade.

Scripts: scripts/status_direct/audit_mysql_tipo_cvp_2024.py
e scripts/status_direct/compare_mysql_2024_official_months.py.
Agregado de auditoria privado e ignorado pelo Git:
data/runtime/research/mysql_readonly/r617_tipo_CVP_Fortaleza_2024.json.

Sem escrita no MySQL, nenhum push, deploy, Screenshot
ou acesso ao holdout 2027B1.
