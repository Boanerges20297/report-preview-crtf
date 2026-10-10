# CRTF: fechar modelos antes de exportar para screenshot

## Contratos que não podem ser confundidos

O screenshot antigo usa risk_snapshot.json (ST-GAT) e espera 3 áreas
Fortaleza, RMF, interior; score interpretado em 0 a 100; ranking e ID de
nó; momentum 7/14 dias; contagens CVLI e de fatores exógenos; horários,
facções e camadas geojson próprias.

O CRTF opera com 35 territórios ARTE de Fortaleza e calcula estados
relativos de transição. Ele não prevê probabilidade de crime. Seu rank
percentílico NÃO pode virar risk_score multiplicando por 100. Não usar
campos artificiais para manter a estrutura antiga.

Nenhum arquivo risk_snapshot.json ou top30 antigo será sobrescrito.
A página separada crtf.html do screenshot ainda está em validação,
sem publicações.

## Três capacidades diferentes

A. OBSERVAÇÃO: CRTF/ARTE classifica baseline, heating, consolidated,
cooling em quadrimestres progressivos comparáveis. Já implementada.
Não equivale à previsão de próximo incidente.

B. ANTECIPAÇÃO DE TRANSIÇÃO: D14/D30/D60 devem classificar quais
territórios estarão críticos ao fim do quadrimestre (D120), sempre
usando APENAS observações disponíveis no checkpoint. Prioridade
científica a desenvolver e validar. Formação/heating, permanência
e cooling exigem avaliações separadas e regra de abstenção.

C. PREVISÃO ABSOLUTA: se desejarmos volume ou probabilidade de CVLI
nos próximos 30/60/120 dias, precisamos de modelo diferente e
calibrado, com incerteza e limites de extrapolação. Não importar
a estimativa de risco do ST-GAT nem reinterpretar o rank CRTF.

## Protocolo preservando a dissertação

- Completar 2022 da fonte oficial e 2026: faltam 25 CVLIs agosto e
  26 em setembro no espelho com JSON oficial; o acesso direto SSPDS
  já revelou esses totais. CVP não está historicamente reconciliado.
- Fixar unidade do evento, coordenadas e hash da fonte.
- Treinar geometria 2022-2024 sem ler holdout; 2025 como primeiro
  retrospectivo de avaliação e 2026 para robustez temporal com a
  ressalva de que já foi inspecionado exploratoriamente.
- Comparar 121 bairros, 35 KMeans, 35 ARTE e GA-35 controle negativo.
- Medir D14/D30/D60 separadamente em quadrimestres homólogos.
- Comparar AUC, PR-AUC, Capture@20%, sensibilidade, falso alarme,
  Brier/calibração e inércia de estados, não só acerto final.
- Placebo temporal, nulo geométrico, robustez entre seeds e R4
  previsto na tese.
- CVP somente como variável auxiliar após cobertura comprovada.
- Ausência de evidência implica abstenção, não ranking obrigatório.
- Manter estados relativos e intensidade absoluta distintos.

## Auditoria de cobertura executável

Somente leitura, no STI01:

  .venv\Scripts\python.exe scripts/auditar_prontidao_crtf.py
    --referencia-sspds-npz "C:\Users\STI01\Desktop\Projetos\Report Preview Audit\data\processed\cvli_sspds_121_2024_2026.npz"
    --salvar

A saída local fica em data/runtime/research/crtf_prontidao_modelos.json,
ignorada pelo Git. Dados CVLI com proveniência:
2022=0, 2023=738, 2024=834, 2025=743, 2026=168.
A referência direta SSPDS confirma os totais de 2024-25 e demonstra
lacuna de 51 CVLIs em ago-set/2026.

Resultado: fonte não liberada para refit da geometria científica,
predições fora de amostra não validadas, probabilidades não
calibradas, contrato de risco incompatível com screenshot atual.

## Travas de publicação

1. Reconciliar fontes e replicar estudo com geometria congelada.
2. Validar modelo D14/D30/D60, baselines e testes negativos.
3. Só desenvolver um risco absoluto se houver desempenho e calibração.
4. Definir contratos separadamente para estado observado e forecast.
5. Revisar público operacional, privacidade, ausência de PII.
6. Aprovar o Git remoto e a compatibilidade do frontend na branch alvo.

O fallback para Git remoto foi codificado como infraestrutura mas seu
modo de escrita está DESABILITADO enquanto o CRTF permanece
experimental. Dry-run não altera GitHub. Não houve push.
