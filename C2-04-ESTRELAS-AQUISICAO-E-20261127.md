# Recuperar o prefixo íntegro e subdividir o trecho ainda não adquirido

27d terminou recusada por timeout na primeira página de(12,5,15], após
72.917IDs de faixas completas até>15mas. Zero linhas completas. O último
pedido falhou sem bytes; todos os pedidos anteriores têm respostas completas
com statusOK, hashes e ordem. Preservar27d como tentativa incompleta.

A nova tentativa usa esses pedidos seletivos íntegros como entradas
arquivadas, sem repetir a rede nem reclassificar o recibo27d. Antes de novo
pedido, verificar fontes, hashes, parâmetros, campos, status, contagem,
ordem, cursor e término de faixa; copiar bytes exatos para novo namespace e
registrar o recibo pai e cada índice herdado. O pedido que falhou permanece
no pai, explicitamente referenciado, sem contribuir IDs ou ser omitido do
histórico. Nenhuma linha com erro/overflow ou faixa incompleta é herdada.

Faixas acima de15mas permanecem as mesmas. A parte ainda não adquirida
usa passos de0,25mas de15até5, inferior exclusivo/superior inclusivo.
Páginas≤1000/cursor e todos os cortes científicos/meta/33campos intactos.
Os mesmos limites60s por consulta,20min para novo trabalho,96MiB de respostas
acumuladas (incluindo herdadas),130páginas e CSV+índice256MiB permanecem.

Auditor novo reconcilia também cada pedido herdado com seus bytes originais
e comprova que o prefixo termina em faixa completa. Isso é recuperação de
unidades de aquisição independentes, não salvamento de amostras inválidas,
aceite da tentativa antiga ou relaxamento de meta/qualidade.
