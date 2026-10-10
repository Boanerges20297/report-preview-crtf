# CRTF — R5.2: auditoria de suporte comum espacial

**Data:** 10/10/2026 | **Status:** diagnóstico EXPLORATÓRIO de viabilidade geométrica.
**Nenhum teste preditivo futuro foi executado nesta etapa. Nenhuma publicação.**

## Pergunta

Por que nenhum dos 750 controles independentes do R5.1 foi aceito sob
L1 de área <=0,08 e L1 de suporte <=0,16? A ausência de pareamento
decorre necessariamente de incompatibilidade espacial ou da família
limitada de geradores e do processo de busca empregado?

## Implementação e contrato temporal

- Fonte: a coorte do R5.1, com 847 CVLI candidatos de 2022
  dentro de Fortaleza (sem JSON individual) e 737/834 verificados em
  2023/24. Sem adição desses candidatos às fontes canônicas.
- ARTE-SA35 treinado 2022–24, seeds 7,19,42,73,101, 500 iterações.
  Nenhum evento de 2025/2026 entra nas assinaturas ou na seleção.
  O runner R5.2 recebe e repassa ao ARTETrainer SOMENTE o recorte
  de desenvolvimento; rejeita explicitamente eventos futuros.
- Família A, **independente de todos os parâmetros ARTE**:
  KMeans por coordenadas com pesos de densidade espacial calculados
  **sem olhar ano, CVLI futuro ou estado crítico**, na grade
  projetada EPSG:31984 (células 0,8/1,6 km), fatores alfa
  0, 0,5, 1, 1,5, duas seeds por configuração; e dois
  geradores de pontos uniformes no município por seed.
  Total: 18 malhas espaciais brutas/seed, 90 no conjunto.
- Família B, **CONDICIONADA ao resumo geométrico do ARTE**:
  dos quatro controles brutos mais próximos em cada seed,
  32 propostas de deslocamento espacial local por controle;
  aceite por minimizar somente diferença marginal de área
  e distribuição dos 2.418 eventos de desenvolvimento.
  NÃO herda centroides, contornos nem função temporal ARTE-SA,
  porém **HERDA informação do ARTE nas marginais-alvo**;
  portanto NÃO é um controle inteiramente independente do ARTE.
  São 20 controles finais condicionados (4/seed) obtidos após
  640 propostas, NÃO 640 controles estatisticamente independentes.
- Pareamento exigido, invariável ao identificador A01..A35:
  distância L1 de vetores de participações de área *ordenados*
  <= 0,08 E distância L1 de suporte histórico *ordenado*
  <= 0,16; os limites são os mesmos do R5.1.
  Sem relaxamento posterior, sem selecionar por métricas futuras.
- Diagnóstico espacial independente dos IDs: concordância de
  atribuições individuais dos eventos do TREINO após casamento
  ótimo de 35 rótulos por algoritmo húngaro; separação média
  de centroides projetados EPSG:31984 após casamento ótimo.
  Concordância por evento não é sobreposição poligonal exata.
- Arquivo JSON armazena **somente estatísticas agregadas**,
  não coordenadas de eventos, IDs técnicos ou registros pessoais.

## Resultados confirmados

| Seed | Malhas espaciais brutas aceitas / 18 | Controles condicionados aceitos / 4 |
|---|---:|---:|
| 7 | 2 | 4 |
| 19 | 0 | 2 |
| 42 | 0 | 3 |
| 73 | 0 | 2 |
| 101 | 0 | 1 |
| **Total** | **2/90** | **12/20** |

**Conclusão de viabilidade:** existe interseção em pelo menos
uma família de controles espaciais independentes, sem SA, para
a seed 7. Após condicionar marginais, há soluções admissíveis em
todas as cinco seeds. Logo, os 0/750 do R5.1 NÃO autorizam afirmar
incompatibilidade estrutural ou ausência de suporte comum.

**Mas a comparação de cinco sementes com dois controles por seed
continua INCOMPLETA:** somente 4/5 seeds atingem duas geometrias
condicionadas, e os independentes puros pareados limitam-se a
**duas geometrias da seed 7, ambas da MESMA combinação
densidade alfa=1,5 e grade 1,6 km**. Não presumir independência
amostral ou qualidade confirmatória desses controles.

### Distinção entre casamento marginal e semelhança espacial

| Diagnóstico (medianas) | Brutos independentes elegíveis (n=2) | Condicionados elegíveis (n=12) |
|---|---:|---:|
| L1 área ordenada | 0,062903 | 0,048223 |
| L1 suporte ordenado | 0,149710 | 0,105873 |
| Concordância de atribuição dos CVLIs históricos | 0,574442 | 0,577337 |
| Distância de centroides casados (km) | 2,607165 | 2,421625 |

As malhas aceitas dividem em torno de 57–58% dos eventos
históricos nos mesmos territórios após renomeação ótima,
mostrando diferenças reais de alocação. Isso **não demonstra**
que áreas correlatas tenham mesmo volume, conectividade,
forma, cobertura por bairro ou contexto social. Pareamento
de histogramas **não é pareamento topológico nem espacial local**.

### Controle de interpretação

- Não foi medido ganho de AUC, Brier, heating, cooling,
  Capture@20% ou volume absoluto futuro neste R5.2.
- 2022 ainda não tem proveniência individual comprovada.
- Cada seed usa os mesmos dados. Centroides de inicializações
  diferentes são dependentes do mesmo universo histórico.
- A ausência de nulos em sementes distintas na família A
  sugere baixa taxa de aceitação, mas esta busca finita não
  comprova impossibilidade matemática de parear controles puros.
- Ajustar o modelo à distribuição de áreas/suporte do ARTE
  pode herdar informação do treinamento temporal
  **indiretamente**, mesmo sem executar fitness temporal.
- Estar abaixo dos dois limiares é condição necessária
  para o teste, não suficiente para atribuir ganhos ao modelo.

## Decisão R5.3

1. **Sem promover ARTE**: permanecem os resultados negativos
   de antecipação 2025 dos R5/R5.1.
2. Para comparação equilibrada, definir protocolo congelado
   que exija múltiplas geometrias independentes por seed E
   avalie proximidade espacial efetiva, não só histogramas.
3. Se o pareamento puro não tiver positividade em todas as
   sementes, relatar comparações **exploratórias estratificadas**
   e não fabricar cinco pares equivalentes.
4. Se avaliar futuros dados já inspecionados, rotular
   **retrospectivo exploratório**; holdout verdadeiramente
   novo só depois da proveniência individual 2022 e
   de um período futuro não consultado.
5. Candidato para evolução da SuperTese: tratar como tarefas
   distintas a representação de memória e a antecipação
   de transições, incorporando sinais temporais robustos
   ao GA adaptativo com abstenção e crosswalk temporal,
   sem assumir que maximizar persistência melhora previsão.

## Artefatos e reexecução

- scripts/r52_support_comum.py
- scripts/r52_resumir.py
- tests/test_r52_support_comum.py
- Agregados locais IGNORADOS pelo Git:
  data/runtime/research/r52_spatial_overlap_feasibility.json
- Reproduzir com seeds 7 19 42 73 101,
  iterations 500, variants 2, top 4, moves 32;
  executar r52_resumir.py e a suíte de testes.

**Política invariável:** nada no Screenshot, Telegram, MySQL,
registry ativo, deploy, CI, Git remoto ou código de produção.
