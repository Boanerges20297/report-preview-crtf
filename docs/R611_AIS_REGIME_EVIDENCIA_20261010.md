# CRTF R6.11 — Geografia versionada e critério independente de ruptura

**10/10/2026 | Pesquisa local STI01 | Sem adaptação de modelos ou previsões.**

## Resultado

A análise R6.1–R6.10 aprendeu a prever certos volumes
CVLI retrospectivos, mas NÃO comprovou antecipação
de uma transição real de violência letal.
O R6.11 resolveu preparar uma REFERÊNCIA AUDITÁVEL,
não um novo ranker ou detector.

**Resultados efetivamente executados:**
- 121/121 polígonos IPLANFOR conciliados na geometria
  de referência, usando dados locais originais.
- 10 correspondências de NUMERAÇÃO de AIS histórica
  (1–10) para a numeração mais nova (05,06,08,16–22).
  Essa bijeção NÃO certifica que os polígonos sejam
  exatamente os mesmos ao longo do tempo.
- Três casos de **divergência ou incompletude das
  listas territoriais publicadas** sinalizados.
- Um caso verificado de simples **mudança legal
  de nome de bairro**, sem deslocamento geográfico.
- ZERO episódios de regime CVLI documentados com
  independência adequada; sem precisão/recall ou
  antecedência real estimáveis.
- Testes que recusam automaticamente comparações
  não versionadas, evidências geradas pelo modelo,
  avaliações humanas não cegas e onset retroativo.

Saída agregada local
data/runtime/research/r611_ais_and_ground_truth_readiness.json.

## 1. O que a documentação oficial mostra

**(a) Renomeação de Dendê para Rachel de Queiroz.**
O Decreto Legislativo municipal **1.089 de 08/03/2023**
(documento promulgado, publicação em 14/03/2023)
formalizou a alteração:
https://sapl.fortaleza.ce.leg.br/norma/13603

As tabelas SSPDS históricas ainda trazem Dendê,
enquanto página atual traz Rachel de Queiroz.
Isso é um alias legalmente comprovado, NÃO
uma evidência de mudança das fronteiras ou crime.

**(b) Reestruturação administrativa em 2026.**
Portaria nº 0034/2026 GS/SSPDS institui RISPs e
reestrutura AIS. A publicação cita para a Capital:
Oeste: AIS05,06,17,18,20,21; Leste: AIS08,16,19,22.
Fonte:
https://www.supesp.ce.gov.br/wp-content/uploads/sites/89/2026/03/PORTARIA-NORMATIVA-N_-034_2026-%E2%80%93-GS_SSPDS.pdf

As publicações de 2025 identificam as 10 áreas
da Capital como AIS1,2,3,4,5,6,7,8,9,10.
Não inferir que AIS5 de 2025 = AIS05 de 2026.

A correspondência nominal preliminar,
derivada de composição de bairros publicada,
é 2025→2026:
1→08, 2→17, 3→16, 4→05, 5→06,
6→18, 7→19, 8→20, 9→21, 10→22.
Não é o mesmo que validar 10 interseções
cartográficas oficiais versionadas.

**(c) Omissões e divergências detectadas:**
1. Praia de Iracema integra AIS1 nos PDF SSPDS
   2025. A página atual de AIS8 não a lista
   textualmente; entretanto uma notícia oficial
   de MAIO/2026 a identifica como AIS8.
   Pode ser OMISSÃO na página, não um
   deslocamento. **Sem conclusão sobre troca
   de limite por essa diferença textual.**
2. AIS7 em publicação CVLI 2025 omite
   Jardim das Oliveiras; listas mais completas
   de referência a incluem em equivalente AIS19.
   Há divergência de LISTA, não necessariamente
   divergência física.
3. AIS9 em publicação CVLI 2025 omite Aracapé
   e Novo Mondubim, encontrados em publicação
   retrospectiva 2025 e na referência nova
   AIS21. Também exige documentação da vigência
   territorial, sem assumir mudança verdadeira.

Fontes:
- https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2025/10/CVLI_AIS.pdf
- https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2026/02/Relatorio-Geral-de-Avaliacao-FIC-2025.pdf
- https://www.ce.gov.br/sspds/ais/
- https://www.ce.gov.br/2026/05/15/suspeito-de-trafico-de-drogas-e-capturado-pela-pmce-na-praia-de-iracema/

Uma fonte retrospectiva oficial foi localizada via
indexação, porém seu PDF não permaneceu diretamente
acessível nesta rodada: o confronto de listas continua
como **pendência documental a resolver**, não como
determinação cartográfica confirmada.

### Conclusão geográfica concreta

Os R6.9 e R6.10 reconstruíram AIS 2023–25 de
forma EXPLORATÓRIA com nomes de bairros e as
numerações da planilha detalhada.
Conservar esses resultados como pesquisas piloto;
a equivalência oficial de 2023 e os contornos
de vigência não foram comprovados com fontes
arquivadas da época, e 2026 usa nova estrutura.

O contrato AIS_versioned:
- ID de versão + início e fim administrativo,
  sempre com grau de certeza e URL/hash
  da documentação;
- IDs de bairros e geometria de referência
  preservados, não sobrescrever registro
  histórico de AIS com o código atual;
- versões distintas só são comparáveis
  se houver matrizes físicas de interseção
  documentadas ou reenquadramento individual
  sob malha fixa, com cobertura auditada.
- renomeações não equivalem a redistribuição.

Implementação src/crtf/ais_version_audit.py.
Função comparable() REJEITA todos os anos
desta auditoria para inferência CONFIRMATÓRIA,
inclusive quando só os códigos são reconciliados.

## 2. O que é uma mudança de regime real?

Separar TRÊS entidades diferentes:

**A. Candidato do detector.**
R6.2–R6.8 podem marcar um desvio ou série
de alarmes estatísticos. Isso não atesta
mudança de regime, e seus próprios sinais
NÃO podem construir o padrão de referência.
R6.6 encontrou um candidato global; R6.7
mostrou que ele desaparecia com um nulo
de maior persistência temporal.

**B. Episódio de contexto externo documentado.**
Um acontecimento contextual pode ser descrito
por pelo menos duas origens independentes,
datas válidas e dois avaliadores cegos às
previsões do CRTF, com concordância de onset
e fim na geografia versionada. Ele só ganha
o rótulo ADJUDICATED_EXTERNAL_CONTEXT_ONLY.
Mesmo esse contexto NÃO comprova causalidade
de CVP sobre CVLI ou existência estatística
de regime letal.

**C. Evento de alteração observado no CVLI.**
É metodologicamente legítimo que a previsão
feita no dia D seja avaliada contra
CVLI documentado DEPOIS de D. Para isso,
os resultados prognósticos precisam
estar congelados antes do período-alvo,
e a interpretação dos CVLIs futuros deve
seguir definição de referência previamente
estabelecida, preferencialmente por dois
avaliadores que não viram o modelo.
É uma referência CEGA AO MODELO,
mas não é uma amostra estatística exógena
nem explica o mecanismo criminológico.

A construção independente de onset/fim
permanece PENDENTE; hoje não há revisões
reais ou eventos rotulados desse modo no
STI01. Não incluir confirmação falsa.

Validador em src/crtf/independent_episodes.py:
- proíbe confirmação com evidência
  derivada de output do CRTF;
- exige fonte HTTPS e verificação documental,
  datas e 2 origens independentes para contexto;
- exige dois revisores cegos independentes;
- exige geometria comprovadamente alinhada;
- permite leitura cega de CVLI FUTURO como
  endpoint de previsão, com termo explícito
  NOT_EXTERNAL_CAUSAL_TRUTH;
- mantém banco de episódios inicial VAZIO
  e sem rótulos de regimes inventados.

## 3. Protocolo preparatório congelado LOCALMENTE

docs/R611_PROTOCOL_FREEZE_MANIFEST.json foi
escrito automaticamente, com serialização
determinística e hash SHA256 do conteúdo:
**348de76e2ea3b4cd8cc5f340a3eb5065f039d037926429c4353c93f85dbafb06**.

O hash serve apenas para detectar mudanças
da minuta. **Não é timestamp independente,
registro de pré-análise externo ou garantia
de que seja pré-registrado cientificamente.**

Regras propostas para futura coorte não vista:
- uma regra de eventos definida ANTES da
  avaliação e revisada sem acesso a predições;
- comparação no mesmo cutoff e mesma
  malha oficial versionada;
- baseline CVLI-only obrigatório;
- janelas 14/30/60 dias com 30d como
  exposição CVP principal;
- medir PR-AUC apenas se houver eventos
  verdadeiros suficientes; medir recall
  de episódios, falsos alarmes por região/ano,
  dias reais de antecedência e abstenções;
- quando o padrão de referência faltar,
  reportar explicitamente N/A, jamais
  substituir por proxy otimizado em 2025;
- examinar o holdout futuro SOMENTE mediante
  autorização e com protocolo realmente
  congelado; **nenhum dado 2027 foi lido**.

O modelo de validação ainda depende de
um dossiê para a revisão humana e das fontes
externas de referência que o usuário vier
a autorizar, e deve distinguir risco
estatístico de fatos confirmados.

## 4. Próxima etapa experimental, sem repetir ajustes fracos

R6.12 recomendável: finalizar correspondência
jurídica/cartográfica de 2023 e 2026,
documentar quais AIS/bairros existiam em
cada vigência e fazer auditoria com
matriz de sobreposição validada.
Depois disso, preparar rótulos independentes
com especialistas sem lhes mostrar previsões.

**Não treinar outro filtro nem escolher outro
K para voltar aos mesmos resultados de
2024 e 2025 já examinados.**

## Arquivos

- src/crtf/ais_version_audit.py
- src/crtf/independent_episodes.py
- scripts/r611_regime_truth_geography_readiness.py
- tests/test_r611_ais_and_episode_truth.py
- docs/R611_PROTOCOL_FREEZE_MANIFEST.json
- data/runtime/research/r611_ais_and_ground_truth_readiness.json
  (diagnóstico local ignorado pelo Git)

**Não se alterou código de produção, geometria
canônica do GA, AIS oficial, banco, fontes CVLI/CVP,
screenshot, app, push GitHub, deploy ou holdout
2027B1.**
