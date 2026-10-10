# CRTF R4 — malha comum de bairros e geometrias locais pareadas (10/10/2026)

## Resumo científico

**Resultado: PROMISSOR MAS NÃO CONFIRMATÓRIO.** A inércia das classificações territoriais ARTE-SA supera o KMeans quando projetada numa malha espacial EXTERNA comum, porém o ARTE-SA **não apresenta superioridade robusta entre geometrias vizinhas com áreas e suportes históricos pareados**. Um controle simples, pela contagem direta de CVLI dos bairros oficiais, também permanece competitivo. Nenhuma probabilidade futura foi calibrada.

Este estudo complementa `R4_CANDIDATO_2022_NULOS_20261010.md`, sem substituí-lo.

## Método fixo

- Desenvolvimento ARTE-SA35 de 2022–2024: 847 eventos CVLI 2022 candidatos reconciliados por agregado, **sem JSON individual**, mais 737 de 2023 e 834 de 2024 SSPDS JSON verificados; total **2.418**.
- O candidato 2022 entra SOMENTE como base isolada em memória no script de pesquisa; nunca nos treinadores canônicos via CSV de produção. Nenhum registro pessoal é exportado.
- Avaliação 2025: 743 CVLI SSPDS verificados, três quadrimestres. Sensibilidade 2026B1: 104 CVLI completos; sem usar agosto/setembro incompletos.
- Cinco sementes SA/KMeans: 7, 19, 42, 73, 101; 500 iterações SA; nenhuma atualização do registry de geometria.
- Comparador EXTERNO: 121 bairros IPLANFOR, com matriz real de interseções Voronoi × bairro em EPSG:31984. **120** bairros têm cobertura da malha de Fortaleza ≥98%; excluímos **o mesmo bairro em todos os métodos e anos** para comparações projetadas. Não ajustamos contornos artificialmente.
- Em cada quadrimestre observacional, classificamos contagem relativa por território; projetamos seus ranks para bairros com ponderação por área; classificamos P75 no mesmo conjunto de 120 bairros; medimos persistência ano contra ano. São **estados observados**, nunca predições CVLI nem chance causal de deslocamento de facções.
- Controle externo também sem geometria CRTF: estados P75 pela contagem de CVLI diretamente em cada bairro oficial, tanto nos 121 quanto nos 120 comparáveis.

## Resultado nos mesmos bairros oficiais

| Seed | Projeção 2025 KMeans | Projeção 2025 ARTE | Projeção 2026B1 KMeans | Projeção 2026B1 ARTE |
|---|---:|---:|---:|---:|
| 7 | 0,3476 | 0,2926 | 0,0431 | 0,2171 |
| 19 | 0,3186 | 0,5506 | 0,1736 | 0,3701 |
| 42 | 0,2788 | 0,5796 | 0,2606 | 0,3911 |
| 73 | 0,2321 | 0,4122 | −0,0439 | 0,3476 |
| 101 | 0,4414 | 0,4998 | 0,2171 | 0,3476 |
| **MÉDIA** | **0,323710** | **0,466948** | **0,130120** | **0,334687** |

ARTE-SA > KMeans: **4/5 sementes em 2025; 5/5 em 2026B1**. A semente 7 é CONTRAEXEMPLO real da vantagem no ano 2025, apesar de o SA ter ganhado em sua própria malha.

Comparador de **contagem direta**, independente do CRTF:
- 2025: inércia **0,398926** em 121 bairros; **0,397373** exatamente nos mesmos 120 bairros da projeção.
- 2026B1: **0,365979** em 121; **0,364583** nos mesmos 120. Essa memória descritiva direta supera a média da projeção SA em 2026B1. A média das sementes **não é uma amostra independente**.

Assim, o crosswalk não elimina totalmente a vantagem de memória do ARTE sobre KMeans, mas impede atribuir um ganho definitivo frente ao histórico simples.

## Área e suporte: controles geométricos locais pareados

Geramos **20 alternativas por seed (100 no total)**. Cada geometria vizinha parte do SA otimizado no desenvolvimento; seleciona 2–6 centroides e tenta deslocamentos aleatórios de 0,15–0,65 km, com limite municipal IBGE. A aceitação examina **somente 2022–2024**:
- Distância de variação total entre participações da área oficial das 35 regiões: `TV_area = 0,5 × Σ|área_SA_i − área_nulo_i|` ≤ **0,03**.
- Variação total entre participações dos 2.418 CVLI de treino por território: `TV_suporte ≤ 0,04`.
- Pelo menos **0,4%** de reatribuição de eventos históricos, evitando perturbações idênticas.
- Contornos de Voronoi reprojetados para EPSG:31984 antes de medir área. Sem escolher nulos por avaliação 2025/2026.

Maior desvio observado dentre os 100 controles aceitos: área **0,025138** e suporte **0,031431**, ambos abaixo dos limites.

| Seed | Inércia SA 2025 em territórios | Média de 20 vizinhos pareados | SA supera quantos % dos vizinhos |
|---|---:|---:|---:|
| 7 | 0,402597 | 0,382155 | 65% |
| 19 | 0,525974 | 0,519427 | 35% |
| 42 | 0,538462 | 0,544751 | 35% |
| 73 | 0,463486 | 0,415505 | 75% |
| 101 | 0,392857 | 0,434288 | 15% |

**CONTRA-ACHADO:** SA vence a mediana de suas geometrias vizinhas em **apenas 2/5 sementes**. Portanto, escolher a solução "ótima" do treinamento não assegura máxima memória fora do treino, mesmo com área e suporte muito semelhantes.

**Limitação forte, sem eufemismo:** estes controles LOCAIS partem da própria geometria ARTE-SA. Por isso, **herdam o sinal temporal que o SA usou no treino**. Servem como análise de sensibilidade geométrica, NÃO como nulo independente capaz de falsear por completo a hipótese R4. Não usar estatística de cauda ou número de controles como p-valor confirmatório.

## Decisões e sequência obrigatória

1. O resultado territorial SA, e a melhoria frente ao KMeans sobre bairros comuns, continuam **descritivos**. A ausência de vantagem robusta frente aos vizinhos é um resultado negativo que deve permanecer visível.
2. Próximo teste científico: gerar **malhas independentes treinadas SEM componente de inércia temporal**, condicionadas a distribuições de área e suporte comparáveis, e testar separadamente antecipação de **heating/cooling/consolidated** com critérios explícitos e baseline por contagem histórica.
3. Testar diferentes quadrimestres e anos com separação de treino/avaliação cronológica. 2025/2026 já foram vistos, portanto não são um holdout cego. A proveniência JSON individual do candidato 2022 continua pendente.
4. Não usar rank relativo, projeção por área ou inércia como probabilidade absoluta de CVLI, risco 0–100 ou certeza de movimentação territorial.

## Reexecução local e segurança

Código: `scripts/r4_area_suporte_bairros.py`.
Testes: `tests/test_r4_area_suporte_bairros.py`.
Resultado agregado privado e ignorado pelo Git: `data/runtime/research/r4_area_suporte_bairros.json`.

```powershell
.venv\Scripts\python.exe scripts\r4_area_suporte_bairros.py --iterations 500 --seeds 7 19 42 73 101 --wanted 20 --attempts 250 --save-research
.venv\Scripts\python.exe -m pytest -q tests
```

**Não houve escrita MySQL, aprovação de geometria ativa, modificação do screenshot, Telegram, deploy, Git remoto ou publicação.**
