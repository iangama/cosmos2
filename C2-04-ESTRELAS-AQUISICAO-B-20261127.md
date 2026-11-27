# Mesma seleção GaiaDR3, transporte assíncrono

A aquisição27a síncrona terminou recusada por timeout de leitura180s, antes
de receber bytes/cabeçalho. Preservar seu recibo. A consulta pequena do mesmo
serviço respondeuHTTP200/CSV; a tabela e os campos básicos existem.

Para a consulta completa, usar o modoTAP assíncrono
[documentado pelo ARI](https://gaia.ari.uni-heidelberg.de/help.html).
Não alterar QUERY, MAXREC, colunas, cortes, ordenação ou tolerâncias.
Novo executor cria um único job, registra imediatamente sua URL e acompanha
as fases. Prazo solicitado ao servidor600s e acompanhamento local≤660s;
download≤300s/96MiB. Não iniciar outro job enquanto este estiver pendente.
Conservar erro, XML, respostas de fase e recibo; não aceitar HTML como CSV.

A mudança trata o transporte da aquisição, não altera a admissão científica
nem reclassifica27a. O índice permanece separado da versão selecionada.
