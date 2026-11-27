# Índice GaiaDR3 — implementação isolada, dados completos pendentes

33campos/unidades/IDs64bits confirmados pelo esquemaTAP. O recibo original
de esquema descreve32no texto, mas seus dados/critério contêm33; preservar
o original. source-admission-20261127a reconcilia33e o eco exato da consulta
no job do servidor, com prazo600s e MAXREC100001. Não representa aquisição
concluída. A tabela leve recomendada pelo serviço não fornece15campos
necessários desta receita; não substituir o conjunto ou inventar dados.

output/c204-stars-staging-v1/app/star_catalogue.py contém parser, IDs em
texto, estimativa por inversão da paralaxe e busca/leituraSQLite. O builder
e o auditor separado estão preparados. boundaries-20261127a ACEITO:
três IDs distintos ao redor de2^53 preservados por JSON, seis eixos exatos,
nulos conservados e20casos inválidos recusados, incluindo unidade/época,
NaN, duplicatas e truncamento. Não aceita o catálogo real nem sua interface.

Aquisição27a síncrona recusada por timeout180s/zero bytes. Aquisição27b usa
um único job assíncrono, https://gaia.ari.uni-heidelberg.de/tap/async/1795785527584.
Estado e cliente em output/c204-stars-acquisition-20261127b/progress.json;
acompanhar o processo existente até o prazo. Não criar outro job enquanto
este estiver pendente. request.json e job-created.xml guardam a receita/eco.

Se27b completar, executar build-c204-stars-index-v1.py --label20261127a
--acquisition-label20261127b, depois audit-c204-stars-index-v1.py
--label20261127a. O auditor exige as100mil linhas, reconcilia todos os campos,
confere64amostras80dps e consultas somente de leitura. Respeitar256MiB de
CSV+SQLite. Uma recusa mantém dados/fontes originais; corrigir em revisão nova.

Se o cliente27b encerrar sem adquirir e o job ainda existir, o resumer
resume-c204-stars-acquisition-v1.py --label20261127c --previous-label20261127b
foi preparado para consultar/baixar o MESMO job apenas comGET. Exige recibo
final da tentativa anterior para não competir com cliente ativo. Ainda não
executado. Não reinicia a consulta nem redefine seu orçamento no servidor.

Próxima entrega depois do índice aceito: definir exposição no Atlas pelo
painel/atalho comuns, seleção/busca, leitura de procedência e erro/retorno,
épocaJ2016.0TCB e conversão de referencial explícitas. Não tratar o ponto
gráfico como raio/massa de uma estrela nem propagar velocidade radial ausente.
Produto0.30.1/sessão do dono continuam sem alteração; integração final adiada.
