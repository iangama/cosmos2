# Aquisição particionada, mesma seleção e campos completos

O job anterior terminouABORTED após600s entre início/fim, sem texto de erro;
follow-up27a conserva XML/fase. Nenhum job anterior segue ativo. A causa
interna não foi demonstrada. Mudar o plano de consultas, mantendo a seleção
canônica, os33campos, unidades, IDs,100mil fontes e tolerâncias originais.

1. Selecionar apenas source_id/parallax na gaia_source_lite, pelos mesmos
   cortes. Faixas de paralaxe emmas: >100;50–100;25–50;20–25;17,5–20;
   15–17,5;12,5–15;10–12,5;7,5–10;5–7,5. Limite inferior exclusivo,
   superior inclusivo. Dentro de cada faixa: paralaxeDESC/source_idASC;
   TOP da quantidade ainda faltante. Parar exatamente em100mil.
2. VOTable/TABLEDATA, MAXREC=TOP+1, com QUERY_STATUS presente e somenteOK;
   recusarERROR/OVERFLOW, índices duplicados, desordem, campos/unidades
   incorretos ou valores fora da faixa. Isso protege faixas incompletas por
   truncamento, conforme o protocolo[TAP](https://www.ivoa.net/documents/TAP/20190927/REC-TAP-1.1.html).
3. Buscar TODOS os33campos na gaia_source por lotes de1.000IDs exatos,
   preservados como texto na aplicação. Não substituir os15campos ausentes
   da tabela leve. Exigir conjunto/contagem exatos e paralaxe compatível
   entre serializaçõesVOTable/CSV (relativo≤5e−15), além dos cortes originais.
4. Arquivar cada pedido antes da resposta, bytesHTTP/headers/hashes e todas
   as faixas/lotes. Montar CSV na ordem canônica, sem mudar valores dos
   campos. O arquivo montado é derivado das respostas originais arquivadas;
   sua serializaçãoCSV pode diferir em aspas, não nos valores.

Essas faixas disjuntas cobrem(5,+infinito) em ordem decrescente; completar
faixas anteriores e tomar oTOP restante na última reproduz a seleção
canônica. Se não houver100mil fontes, se a tabela leve divergir da completa
ou se houver truncamento/erro, recusar tudo; não reduzir a meta ou os campos.
Uma consulta por vez, timeout60s por consulta, prazo total20min e96MiB de
respostas acumuladas; manter CSVmontado+SQLite≤256MiB. Sem perfil gráfico
concorrente. O índice/ciência/UI só recebem aceite em auditores separados.

Congelar receita/builder antes da aquisição. Auditar de novo os brutos de
seleção/lotes e a montagem exata; o auditor antigo do jobUWS não é prova desta
nova cadeia. Fixture prévio: rejeitar overflow/erro, falta de status, fonte
numérica malformada/duplicada, desordem e faixa incorreta; preservar IDs>2^53.
