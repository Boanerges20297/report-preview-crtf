# CRTF — R5.4: sobreposição espacial real e reserva de holdout

**10/10/2026, STI01. RESULTADO EXPLORATÓRIO; NENHUMA PREDIÇÃO PROMOVIDA.**

## Por que este ensaio era necessário

R5.1 e R5.2 mostraram que comparar apenas distribuições de área dos 35
territórios e de suporte histórico de CVLI NÃO assegura que cada modelo
represente os mesmos locais. A identidade A01..A35 é arbitrária.
Comparações temporais de malhas diferentes poderiam atribuir à memória
temporal uma vantagem puramente espacial.

O R5.4 apresenta um **diagnóstico de geometria**, não reexecuta
scores de CVLI futuro e não usa essa geometria para retunar modelos.

## Método auditado

- Reutilização **exata** de seleção R5.2, replay de seeds
  7/19/42/73/101, SA K35, 500 iterações, grades 0,8/1,6 km,
  alfas 0/0,5/1/1,5, dois variantes por grade e 4 controles
  condicionados por seed (32 movimentos por inicialização).
- Mesmo controle de fingerprint/proveniência e cruzamento linha-a-linha
  dos diagnósticos R5.2; aborta se a seleção for diferente.
- Fonte de geometria: somente eventos de desenvolvimento 2022–2024
  (2022 como **candidato sem JSON individual**). O loader também
  checa fingerprints de suas fontes, incluindo arquivos com períodos
  posteriores; NENHUM rótulo ou métrica de avaliação futura entra no
  treinamento da malha ou no cálculo de sobreposição.
- As geometrias são polígonos Voronoi reais, reconstruídos em memória.
  Interseções e linhas de fronteira medidas em EPSG:31984.
  Maior correspondência territorial calculada pelo algoritmo húngaro
  **maximizando a área real da interseção de 35 × 35 polígonos**,
  nunca assumindo equivalência dos IDs A01...A35.
- Concordância espacial: soma das áreas das 35 interseções
  atribuídas / área municipal da malha de referência.
- IoU: interseção / união para cada par de territórios casados;
  descrever mediana e média ponderada por área, quantos >=0,50.
- Topologia: pares de regiões contíguas por linha de fronteira
  compartilhada de pelo menos **50 m**, usando a mesma correspondência
  do casamento espacial. Jaccard de pares de vizinhos entre malhas.
  Não contar contato somente por ponto como vizinhança.
- Auditorias de validade recusam polígonos vazios, buracos nas
  partições, sobreposições e malhas municipais não comparáveis.
  Nenhum limite de IoU/topologia foi usado para selecionar malha
  ou para *mudar retrospectivamente* o pareamento anterior.

## Achado: controles elegíveis não são topologicamente equivalentes

| Seed | Puros elegíveis | Área em comum - puros | Vizinhança Jaccard - puros | Condicionados elegíveis | Área em comum - condicionados | Vizinhança Jaccard - condicionados |
|---|---:|---:|---:|---:|---:|---:|
| 7 | 2 | 0,5218 | 0,4714 | 4 | 0,5061 | 0,4610 |
| 19 | 0 | — | — | 2 | 0,5386 | 0,3627 |
| 42 | 0 | — | — | 3 | 0,5453 | 0,3925 |
| 73 | 0 | — | — | 2 | 0,6099 | 0,5546 |
| 101 | 0 | — | — | 1 | 0,4414 | 0,3417 |

Números são **médias dos diagnósticos geométricos por seed**
(4 casas decimais), sem confundir 12 controles condicionados com
12 amostras temporais independentes. Na seed 101 existe 1 controle
com inspeção geométrica possível, mas NÃO pode haver teste
preditivo pareado (mínimo anterior de 2 continua valendo).

**INTERPRETAÇÃO:** mesmo entre malhas pareadas pelas distribuições
de suporte e área, apenas aproximadamente 44% a 61% do município
fica na mesma região após o casamento ótimo das 35 regiões no
conjunto condicionado, e a concordância de vizinhança pode cair
para cerca de 34% a 55%.

Logo, não podemos atribuir um ganho retrospectivo do ARTE apenas
ao fitness temporal. As diferenças espaciais permanecem fortes.
R5.3 (2025 ARTE sem domínio sobre baseline bairro; 2026B1
sinal favorável ainda visto antes) NÃO recebe upgrade científico.

## Holdout realmente futuro, pré-registrado em 10/10/2026

Arquivo versionável **docs/R54_HOLDOUT_2027B1_PROTOCOL.json**,
gerado idempotentemente por
scripts/r54_holdout_pre_registration.py. Hash SHA-256 de
payload canônico do protocolo:
0fd394e8fb6fb501764de375dee91e94b52eb1e16340abf0edf27c36993a358d

- Período reservado: **Fortaleza CVLI 2027B1, 01/01–30/04/2027**.
- NÃO pode ser aberto antes de 01/05/2027. Nada do target 2027B1
  pode entrar no treino, geometria, ajustes ou calibração.
- Janelas de desenvolvimento devem terminar em 31/12/2026,
  com proveniência INDIVIDUAL de eventos SSPDS, reconciliação
  CVLI vítima/ocorrência e completude de 2026.
- 2022 é REJEITADO por padrão, a menos que sua fonte
  individual oficial seja validada independentemente; o
  desenho alternativo inicia em 2023.
- Comparadores pré-listados: histórico simples em bairros oficiais,
  KMeans35 espacial fixo, ARTE-SA35 e GA35 adaptativo com
  versão G_t congelada durante a janela de previsão.
- Desfecho principal Brier da criticidade P75 futura, auxiliar
  heating AP, cooling AP, AUC, Capture@20% do volume CVLI real,
  calibração e taxa de abstenção. Nunca equiparar
  P75 a chance calibrada de ocorrência criminal.
- Exigir 2 controles espaciais independentes por seed;
  sem isso, relatar ABSTENÇÃO e não selecionar seeds
  convenientes depois de ler o target.
- Verificação de prontidão impede falsa aprovação no presente:
  2027B1 ainda não terminou; dados 2026/2027 incompletos,
  proveniência individual e controles multi-seed pendentes.
  O checker **não executa scores nem autoriza deploy**,
  mesmo se campos de prontidão forem indicados como cumpridos.

O holdout futuro está **RESERVADO, NÃO AVALIADO**.
Não alegar existência de fonte 2027 ou sucesso preditivo.

## Reprodutibilidade

- scripts/r54_topologia_real.py
- scripts/r54_holdout_pre_registration.py
- tests/test_r54_topologia_real.py
- tests/test_r54_holdout_pre_registration.py
- data/runtime/research/r54_topology_area_overlap.json (agregado local,
  ignorado pelo Git, sem coordenada/ID pessoal)
- docs/R54_HOLDOUT_2027B1_PROTOCOL.json (manifesto fixo)
- Corrigir uma mudança futura do protocolo requer
  novo manifesto e nova versão, **nunca sobrescrever a reserva**.

Nenhuma ação de MySQL, screenshot, Telegram, Git remoto,
workflow CI, geometria operacional, release ou dashboard.
