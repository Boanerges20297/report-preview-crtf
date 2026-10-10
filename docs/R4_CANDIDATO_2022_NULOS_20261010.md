# CRTF — R4 exploratório com candidato CVLI 2022 e controles (10/10/2026)

**Resultado:** SINAL DE MEMÓRIA TERRITORIAL EM 2025 E 2026B1, MAS R4 CANÔNICO NÃO VALIDADO. Nenhuma promoção científica ou operacional.

## Fonte e delineamento congelado nesta execução

- 2022: 850 CVLI de Fortaleza no MySQL reconciliados por 923/923 agrupamentos município×mês em todo Ceará; apenas 847 dentro da fronteira IBGE. **Não há proveniência JSON individual de 2022.** Usado somente em memória, etiquetado como candidato de pesquisa, sem entrar nos carregadores canônicos.
- 2023: 737 CVLI SSPDS verificados geoespacialmente; 2024: 834; 2025: 743; 2026: 168 (104 no quadrimestre B1 completo).
- Treino 2022–2024: 2.418 eventos; avaliação fora do treino em 2025 e sensibilidade limitada 2026B1.
- Fonte 2023+: SHA256 `f6e59b022e92eceaaacc48c73a313b0d4875280a019fb4ce1e6b003db9b08ce4`.
- Candidato 2022: SHA256 `95f21e4bf32c644189abafa031fd3b162f7e39e6d7289f575648fefe71678a3b`.
- ARTE-SA35, 500 iterações, cinco sementes **7,19,42,73,101**; controle KMeans35 com mesma amostra de treinamento por semente. Sem AIS no treinamento.
- Métrica de memória: P(crítico no ano atual | crítico no ano anterior) menos P(crítico no ano atual | não crítico no anterior). Estados críticos relativos (P75), não risco criminal calibrado.

## RESULTADOS REPRODUZÍVEIS — ordenação corrigida

| Seed | Inércia treino 2024 SA | Inércia 2025 KMeans | Inércia 2025 SA | Inércia 2026B1 KMeans | Inércia 2026B1 SA |
|---|---:|---:|---:|---:|---:|
| 7 | 0,787749 | 0,220545 | 0,402597 | 0,064103 | 0,340000 |
| 19 | 0,659091 | 0,220779 | 0,525974 | 0,113636 | 0,623932 |
| 42 | 0,700855 | 0,215100 | 0,538462 | 0,200000 | 0,217949 |
| 73 | 0,515426 | 0,314815 | 0,463486 | 0,060000 | 0,363248 |
| 101 | 0,707792 | 0,348588 | 0,392857 | 0,340000 | 0,252137 |

**Médias exatas:** treino SA = 0,674183; 2025 SA = 0,464675 vs KMeans = 0,263965 (**5/5 sementes**); 2026B1 SA = 0,359453 vs KMeans = 0,155548 (**4/5 sementes**). 2026B1 compara apenas 2025B1×2026B1 (265×104 eventos) e NÃO tem a mesma escala estatística anual de três quadrimestres.

**Seleção por fitness:** Spearman *descritivo* entre inércia SA treinada 2024 e a observada em 2025, nas mesmas 5 sementes = **−0,5**; não há evidência de que maximizar inércia do treino encontre a malha que mais generaliza. Sementes não representam amostras independentes. Não citar p-valores confirmatórios.

## Nulos realmente executados

Para cada seed, 60 controles temporais e 60 geométricos:

1. **Nulo temporal de identidade:** preserva contagens territoriais por ano e quadrimestre, distribuição de criticidade e a geometria; embaralha apenas a correspondência de IDs dos territórios críticos de 2025 versus 2024, por quadrimestre. O nulo de memória esperado é próximo de zero. ARTE real excedeu todas as 60 permutações temporais em 5/5 seeds. Isto detecta continuidade relativa à identidade, **não prova mecanismo causal e não elimina um hotspot espacial persistente**.
2. **Nulo geométrico:** começa nos centroides KMeans e move cada centro em direção aleatória com magnitude aproximada da movimentação KMeans→SA, dentro da fronteira IBGE; não retuna a função temporal. Esse controle por vezes tem inércia semelhante ou maior que o ARTE-SA (ex.: seed 7 SA 0,4026 e média do nulo 0,3895; SA venceu apenas 55% dos 60 controles geométricos). Logo, ainda há explicação geométrica alternativa.
3. Não igualamos exatamente suporte por território nem a área de todas as regiões nulas. Conservar isso é obrigatório em teste confirmatório posterior.

## Erro de reprodutibilidade encontrado e corrigido

Os primeiros ensaios produziram inércias diferentes ao adicionar 2026 ao arquivo, embora 2026 devesse ser invisível ao treinamento. A origem metodológica plausível foi ordenação instável de muitos eventos com mesma data, alterando a escolha de centroides inicial KMeans dependente da ordem dos pontos. Corrigimos para **ordem estável por (event_time, lon, lat)** em ambos os carregadores ARTE (científico e operacional) e na base isolada desta pesquisa. Os resultados anteriores, incluindo Spearman −1,0, foram **DESCARTADOS**. O valor reexecutado é −0,5. Teste automatizado compara inicialização e SA de conjunto com/sem futuro, além de entrada reordenada.

Esta correção de reprodutibilidade pode alterar métricas de experimentos antigos que dependiam da ordenação anterior; se for reproduzi-los, guardar novos fingerprints/versões e não misturar diretamente séries.

## Próximos critérios de falseamento

- Verificar se a memória SA excede **nulos geométricos com área e suporte territorial pareados**, não apenas KMeans e perturbação aleatória.
- Testar memória no espaço comum de 121 bairros via crosswalk por sobreposição real, evitando semântica inventada dos IDs A01..A35.
- Separar persistência absoluta de hotspots e **transição de regimes**; testar períodos homólogos e controles placebo adequados.
- Validar unidade/proveniência individual de 2022 se houver fonte recuperável; repetir o R4 canônico sem confundir esta análise candidata com a tese registrada.
- Não inferir previsão de CVLI, risco 0–100, causalidade de facções ou publicação operacional destes resultados.

## Reexecução e limites

```powershell
.venv\Scripts\python.exe scripts\r4_2022_candidate_placebos.py --iterations 500 --nulls 60 --seeds 7 19 42 73 101 --save-research
.venv\Scripts\python.exe -m pytest -q tests\test_r4_2022_candidate_placebos.py tests\test_crtf_source_admission.py
```

Resultado privado ignorado por Git: `data/runtime/research/r4_2022_candidate_placebos.json`.
Código: `scripts/r4_2022_candidate_placebos.py`.
Nenhum ID pessoal ou coordenada individual entra nos relatórios. Sem alteração de MySQL, geometria ativa, screenshot, Telegram ou Git remoto.
