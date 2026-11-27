# Páginas limitadas dentro das mesmas faixas

Aquisição27c recusada por timeout60s na faixa(17,5,20], após quatro faixas
completas/31.244IDs; nenhum registro completo foi baixado. Preservar recibo,
respostas e a requisição que falhou. Não reclassificar o conjunto incompleto.

Nova receita mantém faixas/cortes/campos/meta/limites deC e limita oTOP de
cada seletor a min(1000,restante). Uma página cheia continua a mesma faixa
com chave estritamente posterior na ordem paralaxeDESC/source_idASC:
paralaxe menor, ou igual comID maior. A paralaxe do cursor é serializada
com17algarismos significativos, que preservam o double recebido; oID
decimal é exato. Não usarOFFSET ou omitir uma faixa por retornar mil linhas.
Página menor que oTOP, semOVERFLOW/ERROR, encerra a faixa. Parar somente
com100mil IDs únicos;≤130páginas seletoras,20min/96MiB e uma consulta por vez.

Auditor independente reconstitui cursor,TOP,faixa e ordem em cada pedido,
verifica avanço estrito e término de faixa e reconcilia todos os campos
completos. Fixture prévio verifica limite/cursor exatos, IDs>2^53 e a parada
sem perder empates de paralaxe. Os demais critérios permanecem os mesmos.
