# Observador dos mapas — intervalo único, mesmos limites

Coleta26a recusada após duas janelas:6.541polls, três intervalos com diferença
de aproximadamente30ms entre FILETIME e duração monotônica. O wrapper registrava
FILETIME antes de entrar no observador legado, mas usava o início monotônico
posterior do legado para duração/gap. Uma preempção nesse trecho era incluída
em um relógio e excluída do outro. Não afrouxar o limite10ms, não apagar polls
e não reclassificar26a como aceita.

Novo owned_process_history_maps_v1.py conserva descoberta/handles/FILETIME e
o restante do observador. Usa o início monotônico do próprio wrapper também
para duração/gap/máximo, incluindo o trecho anterior ao legado nos dois
relógios. Todos os polls, inclusive o inicial, continuam registrados. Duração
e gap≤250ms, concordância<10ms e todos os demais critérios permanecem.

O executor-v2 também mantém o clique de retorno dentro da conexão Page aberta.
26a fechava a conexão antes de usá-la; recuperação separada owner-recovery26a
voltou por clique real e conferiu fase/câmera/época/favoritos/arquivos. O produto
0.30.1 não mudou. Validar o intervalo por fixture com atraso de35ms antes do
início legado, depois congelar nova receita e repetir somente estes mapas.
