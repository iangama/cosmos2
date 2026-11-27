# Auditor de quadros próprio da resolução já contratada

27d concluiu duas janelas,199amostras1Hz e retorno ao Atlas sem erro. O
observador pareado teve6.486polls aceitos: gap≤124,317ms, duração≤102,537ms,
intervalo interno dos pares≤86,3µs. Auditor-perfil-v2 recusou ao aplicar
frames() compartilhado, que exige1920×1080, à captura real1440×900. O contrato
dos mapas de26/11 já exigia1440×900. Não há aceite gráfico27d nem alteração
de seus dados/recusa; a discrepância é do auditor frente à receita congelada.

Nova função de quadros preserva integralmente o algoritmo/limites anteriores,
incluindo amostras positivas/contíguas, capacidade, exclusão apenas do
intervalo inicial,60s úteis, quantis e zero intervalos>100ms. Exige o
framebuffer original1440×900 e o registra no resumo. Não trocar dimensões
no dado capturado nem alegar1080p. O helper compartilhado fica intacto para
os perfis antigos. Auditor-perfil-v3 usa o novo helper nas duas fases.

Antes de nova coleta, fixture deve comparar os mesmos intervalos sintéticos
com a regra anterior em sua dimensão e a regra nova na dimensão dos mapas;
estatísticas iguais, sem alterar dados de produção. Rejeitar dimensão1080p
no helper dos mapas, truncamento, índices faltantes, NaN/negativos, duração
incorreta e um intervalo longo interno. Validar a exclusão somente inicial.
Preparador-v4 exige esse fixture e congela fontes antes de executor-v4.
Preservar27d recusado e medir novamente sob a receita corrigida.
