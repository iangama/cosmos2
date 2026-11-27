# Cena Gaia — preparação admitida, integração pendente

Exportação scene27a:100000linhas,9797396bytes, CSV SI/GALACTIC/Name textual.
Scene-audit27a ACEITO:64referências80dps,6eixos,20recusas, erro relativo
máximo4.914223891897153e-16; parsec2.5574265578212436e-17; ortogonalidade
4.440892098500626e-16,determinante0.9999999999999997.

Cpp-parser27a ACEITO:300000valores bit a bit iguais à previsãofloat32 e
100000nomes iguais. MSVC19.44,exeSHAa60f8fee3b9361a4b4223b52739e63f2c4f1aecfa0e8d01eeb7117ee8b831c90.
É conversor standalone comstd::from_chars, não o carregadorGhoul completo,
OpenSpace/GPU ou seleção. Binário de dados4183962bytes preservado.

Máximo de quantização espacial106874642458.71031m(~0.714AU), relativo
5.777161135047196e-8 e0.0005133637225739222do sigma radial formal. A última
razão não é incerteza3D. Antes de permitir aproximação estelar, tratar origem
local/âncora e precisão:um ponto absolutofloat32 não serve de fotosfera ou
posição de câmera precisa em escalas menores. A seleção autoritativa conserva
float64; tamanho/cor de ponto são de exibição. Não inventar raio/massa.

Preflight nativo somente de leitura27c ACEITO:Root=(0,0,0),CatalogStars e
MilkyWaySky existem/Enabled=true, nova CosmosGaiaDR3Fixed2016 ausente. Guardas
confirmam câmera/tempo/fase intactos. USER_ASSETS=user/data/assets; perfil
ativo usa galaxy.asset próprio. Pré-flights27a/b recusados preservados:
primeiro assumia nomes upstreamStars/SunStar;segundo errou caminho da cópia.
Nenhuma dessas tentativas carregou asset/mudou a cena. Não repetir descoberta.

Próximo passo:preparar candidata isolada de integração com controle explícito
de camadaGaia; usar asset/CSV já admitidos, medir NumberOfDataPoints=100000
no renderer, ler erro/carregamento/recuperação e preservar/restaurar Enabled
de CatalogStars/MilkyWaySky para não confundir acervos. Não contar céu
fotográfico/modelo galáctico como fontesGaia novas. Depois resolver seleção/
âncorafloat64/precisão de aproximação e viagem/retorno pelo caminho comum.
Não adicionar asset por atalho de agente ao produto atual como entrega.
Não alterar0.31.1 enquanto prepara. Preservar Salvar/sessão antes de troca.
O asset proposto está desativado e não foi carregado. Perfil próprio e jornada
nativa100/150% futuros. Consulta0.31.1 continua entregue; C2-04 parcial.
