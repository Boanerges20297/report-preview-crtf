# CRTF R6.2 — tendência e possíveis rupturas, sem previsão

**10/10/2026 | STI01 | Observacional retrospectivo, NÃO operacional.**

## Distinção central

O R6.1 ordenou BAIRROS por incremento futuro mensal: não detectou
um regime. O R6.2 usa somente o passado de cada cutoff para
detectar **sinais de possível ruptura estrutural observada** ou
**tendência preliminar**. Não prevê o começo de ruptura futura
e não equivale a comprovação criminológica causal.

## Implementação efetiva

Arquivo src/crtf/regime_detector.py: entrada de contagens reais
em 7 janelas independentes de 30 dias, excluindo eventos em ou
após o cutoff. A medida é a **fração de CVLI de toda a cidade**
representada por cada território; não confundir alta municipal
com ascensão local. Em cada um dos 35 territórios:

1. Binomial GLR busca pontos de ruptura com >=2 janelas antes
   e depois e maximiza ganho da verossimilhança.
2. Bootstrap n=1024 sob constância da participação territorial
   preserva os totais municipais por janela e calibra o MÁXIMO
   da busca, não um ponto escolhido depois dos resultados.
3. Benjamini–Hochberg FDR=10% para os 35 testes por cutoff.
   Atenção: NÃO corrige os 29 cutoffs mensais correlacionados.
4. Candidato a ruptura exige q<=0,1, mínimo de 4 CVLIs
   no segmento anterior e posterior, efeito >=1,4× ou
   <=1/1,4× e manutenção do efeito nos últimos 60 dias.
5. Screen de tendência usa janelas anteriores de 90 dias
   vs 60 dias mais recentes, comparação posterior Beta e
   efeito >=25% com posterior >90%; este screen NÃO é
   corrigido por multiplicidade e não é previsão probabilística.
6. Saídas descritivas adicionais: volume alto SEM ruptura;
   evidência insuficiente. O algoritmo não é obrigado a
   encaixar cada território em quatro regimes.

## Auditoria real 2024–2026B1

- SSPDS de CVLI individual com origem verificável:
  2023=737, 2024=834, 2025=743, 2026=168 no arquivo;
  sem 2022 candidato.
- Geografia FIXA KMeans35 estimada somente com CVLIs 2023,
  seed 42. Não misturar mudança de malha com mudança de eventos.
- 29 cutoffs mensais de 01/01/2024 a 01/05/2026; cada
  janela usa somente 210 dias ANTES da decisão.
- 29×35 = **1.015 avaliações território-cutoff**,
  não 1.015 amostras independentes.

| Tipo de sinal (classificação hierárquica) | Quantidade |
|---|---:|
| Candidato ascendente de ruptura | 5 |
| Candidato descendente de ruptura | 4 |
| Screen de tendência ascendente | 65 |
| Screen de tendência descendente | 70 |
| Concentração elevada, SEM ruptura | 192 |
| Sem evidência suficiente de mudança | 679 |
| **Total** | **1.015** |

**Persistência:** nove flags de ruptura em oito cutoffs são
**sete episódios** de território+direção. Apenas **um episódio**
permaneceu em três cutoffs mensais consecutivos, descendo
(A10, índice da geometria fixa de 2023, 01/12/2025–01/02/2026,
maior q da sequência 0,079675). Os demais seis episódios
foram pontuais. A10 é um ID matemático, NÃO um bairro ou AIS.

Os mesmos eventos aparecem nos 210 dias de múltiplos cutoffs
(autocorrelação forte), portanto três flags consecutivos NÃO
equivalem a três replicações independentes. Os resultados
são apenas CANDIDATOS retrospectivos. Não há comparação
com verdade externa de início de regime nem lead time.

## Regras futuras de produto e pesquisa

- No observatório, separar volume/persistência absoluta,
  variação de PARTICIPAÇÃO relativa, tendência observada,
  possível ruptura observada e predição experimental.
- Nunca chamar posterior estatística de "probabilidade de crime".
- Não publicar alertas territoriais operacionais sem validação,
  proveniência e decisão sobre alertas falsos; permitir abstenção.
- R6.3: definir ground truth independente de episódios,
  controlar tempo e geografia, testar temporal placebo,
  conferir duração e falso alarme por episódio, computar
  atraso/antecedência antes de introduzir o LambdaRank de
  previsão da mudança. 2025 e 2026B1 NÃO são cegos.
- O holdout 2027B1 continua reservado para período futuro,
  a partir de 01/05/2027, sem abertura antecipada.

## Reprodução local

- src/crtf/regime_detector.py
- scripts/r62_detectar_regimes_observados.py
- scripts/r62_resumir_persistencia.py
- tests/test_crtf_regime_detector.py
- tests/test_r62_persistencia.py
- JSON somente agregado, ignorado pelo Git:
  data/runtime/research/r62_observed_break_trend.json

Sem escritas MySQL, registry operacional, Screenshot, Telegram,
GitHub remoto, deploy ou publicação de previsões.
