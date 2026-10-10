# Decisão: CRTF como ponto de partida, legado como acervo

Esta branch é um novo produto experimental. NÃO foi feito merge do Report Preview
antigo e nenhuma alteração foi realizada no diretório original ou em sua main.

## Mantido
- Mapa, navegação e detalhes de territórios ARTE-35
- Baseline, heating, consolidated, cooling
- Estados relativos, geometria versionada e API
- Linha temporal e nuvem visual opcional
- Comando de sincronização, APENAS manual
- Limite oficial do município de Fortaleza (IBGE) e testes

## Fora desta versão
- Scripts locais de captura/merge do legado: duplicariam responsabilidade
- CSV de ocorrências individuais embarcado: não é fonte operacional
- Geocodificador e catálogo auxiliar usados somente pelos scripts removidos
- Dependências duplicadas (segundo requirements)
- Workflow CI antigo e disparos automáticos
- Simuladores, exportações, mapas concorrentes, dashboards de outros modelos

Os itens removidos existem no histórico Git do repositório da tese.
Todas as funções do Report Preview antigo permanecem preservadas no outro
diretório do STI01. Nada foi apagado de maneira irreversível.

## Para reintroduzir uma função
1. Qual a pergunta que essa funcionalidade responde ao gestor?
2. O CRTF já responde isso? Se sim, não duplicar.
3. Ela lê a mesma fonte consolidada? Nunca criar captador paralelo.
4. Qual o teste e qual dado será persistido? Qual a regra de retenção?
5. A interface fica mais clara, sem exportações redundantes?
6. Se for modelo científico, há avaliação cronológica independente?

## Próximo incremento candidato
Histórico comparativo das transições por território; primeiro conferir se
o painel CRTF atual já cumpre esse papel. Nenhum novo exportador por enquanto.
