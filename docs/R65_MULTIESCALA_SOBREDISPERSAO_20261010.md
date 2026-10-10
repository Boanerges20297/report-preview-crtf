# R6.5 — Auditoria estatística multiescala, 10/10/2026

**Resultado experimental: insuficiente para inferir mudanças de regime reais.**
Somente pesquisa offline; não se destina a decisões operacionais.

## Experimentos realizados

Implementados filtros de contraste de participação territorial com janelas
atômicas de 14, 28, 56 e 84 dias, horizonte histórico anterior de 168 dias,
suavização com proporções verificadas de 2023 e variância ajustada para
sobredispersão. Controle de alarmes por simulação do máximo em regiões,
escalas e inspeções repetidas. Não é ajuste completo de Negative Binomial,
não produz previsão calibrada e não garante inferência anytime-valid.

Fonte real verificada 2023/24/25/26, geografia KMeans35 fixa de 2023.
Dados de 2027 e facções não utilizados.

Calibração inicial: 96 nulos IID mais 96 nulos Dirichlet com phi=18.
Quatro variantes: janela única; multiescala; multiescala com suavização;
multiescala com suavização e dispersão. Limiar robusto do último: 11,79411.
Em 32 séries sintéticas por cenário, nenhuma variante identificou os
choques ascendentes ou descendentes sob controle robusto de alarmes.
O nulo sobredisperso teve 2/32 séries com alertas espúrios.

Sem proteger contra sobredispersão, o mesmo filtro com limite 5,72469
produziu **201 episódios espúrios em 32 séries estacionárias**,
embora detectasse 11/32 deslocamentos simulados sob dispersão forte.
É demonstração de falsa sensibilidade, não ganho de qualidade.

## Evidência sobre a intensidade da variação

No ano de 2023, comparação de 13 quinzenas iniciais (327 ocorrências)
e 13 finais (403) deu discrepância de 371,02. Nulo estacionário IID:
percentil 95 de 296,34, cauda de simulação <0,001.
Modelo de stress phi=18 era excessivamente variável para a amostra.
Grade de dispersão usando somente 2023 escolheu phi=75 como valor
de trabalho pela mediana simulada 372,11; a geometria foi estimada
no 2023 completo, portanto isso NÃO é validação geográfica cega.

Novo limite multiescala phi=75 calibrado por 256 trajetórias nulas:
8,17075. Em 32 testes sintéticos por cenário: 0/32 aumentos
simples detectados, 0/32 quedas, 1/32 aumentos sob dispersão phi75.
Nulo phi75: 3/32 trajetórias tiveram algum episódio falso.
Nos 1.675 CVLIs reais em 60 quinzenas completas de 2024 a
20/04/2026: zero alarmes acima do limite. Isso não prova
ausência de mudanças reais, apenas baixa sensibilidade.

## Próximo experimento R6.6

Mudar unidade de inferência: primeiro testar se a distribuição
espacial da cidade como um todo mudou, controlando a inspeção
sequencial; localizar áreas contribuintes depois, com incerteza.
Comparar agrupamentos K10/K15/K35 e geometrias versionadas sem
tratar deslocamento do limite como mudança observada.
Para falar de antecipação, ainda precisamos de episódios de
regime definidos independentemente e de avaliação prospectiva.

## Arquivos

- src/crtf/multiscale_change.py
- scripts/r65_multiscale_hierarchical_audit.py
- scripts/r65_calibration_sensitivity.py
- scripts/r65_2023_dispersion_check.py
- scripts/r65_fit_dispersion_2023.py
- scripts/r65_phi75_multiscale_calibration.py
- tests/test_crtf_multiscale_change.py
- data/runtime/research/r65_*.json (agregados locais ignorados no Git)

Referências metodológicas:
https://pmc.ncbi.nlm.nih.gov/articles/PMC12433933/
https://www.cambridge.org/core/journals/political-analysis/article/game-changers-detecting-shifts-in-overdispersed-count-data/6A4B2F89AB326DD02F580E0EF384E466
https://www.sciencedirect.com/science/article/pii/S0167715225001579

Sem implantação, push, conectores GitHub, banco operacional,
publicação de mapa ou leitura antecipada do holdout 2027B1.
