# CRTF — território matemático não depende da AIS

Decisão arquitetural (10/10/2026): as divisões administrativas das AIS mudaram ao longo dos anos. **Não usá-las como unidades territoriais estáveis** no treinamento, ajuste, validação e memória do CRTF. O GA propõe geometrias próprias G_t (Voronoi/ARTE), evoluindo conforme os dados georreferenciados disponíveis **até cada cutoff**. Isso não cria novas AIS oficiais: cria territórios experimentais, com IDs e versões próprios.

## Fonte territorial e controle temporal

- Variáveis para aprender a malha: coordenadas geográficas verificadas, data/hora, tipo e elegibilidade do evento. O limite válido é a área de estudo acordada (IBGE Fortaleza, neste experimento), não o mapa administrativo da AIS.
- Não incluir AIS no fitness, nas restrições geométricas ou no cálculo de continuidade entre geometrias. A troca de nomenclatura/limites das AIS não deve alterar a solução, mantendo os demais dados idênticos.
- Cada geometria G_t guarda versão, cutoff, fingerprint da fonte, semente e matriz de sobreposição com G_t-1. Alterações de área e reatribuições não significam deslocamento criminal.
- Preservar a AIS **original de cada registro** na camada administrativa/operacional, junto com a vigência da divisão, se conhecida. Não sobrescrever retrospectivamente a AIS histórica com a atual.
- Para um painel comparativo por AIS, projetar os eventos por coordenadas sobre **uma única malha AIS de referência explicitamente datada**, ou usar a AIS vigente em cada período com advertência de que não há comparabilidade direta. Sem malha oficial/versionada, não apresentar tendência longitudinal por AIS.
- Comparações robustas entre anos para o CRTF usam as geometrias G_t e o crosswalk; para comparação externa independente, os mesmos bairros oficiais e seus limites versionados. Geometria independente de AIS **não resolve** falhas de cobertura de CVLI/CVP ou de proveniência dos eventos antigos.
- Uma AIS pode aparecer como filtro de exibição em inteligência, mas não como preditor oculto nem rótulo de território genético.

## Teste de invariância

tests/test_crtf_adaptive_ga.py contém um teste que altera as AIS sintéticas sem mudar data/coordenadas. O GA deve produzir proposta idêntica para a mesma política e semente. A observabilidade do operador permanece separada do modelo.

**Sem alteração de AIS oficial, banco, screenshot ou Telegram.** A validação científica e a liberação de publicações permanecem pendentes.
