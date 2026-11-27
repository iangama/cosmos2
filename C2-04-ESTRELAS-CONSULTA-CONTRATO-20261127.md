# Consulta do catálogo pelo caminho comum — próximo incremento

Depois do aceite dos dados/índice, expor consulta somente de leitura por
Iniciar-Cosmos2.cmd → Dados e fontes → Catálogo GaiaDR3. Lista paginada,
busca por identificador/designação, seleção e ficha com unidades, época,
incertezas, nulos e procedência. A consulta é um incremento de dados; não
representa visita3D, propagação estelar, C2-04completo ou integraçãoC2-16/17.

Não alterar a sessão física/câmera/época/favoritos para consultar um registro.
Retornar à mesma consulta de Dados e fontes e ao Atlas. Não mostrar botão
de viagem ou raio/massa/luminosidade inventados. Identificadores permanecem
texto em toda a cadeia. Leituras correspondem à astrometriaJ2016.0TCB;
distância é estimativa inversa com sigma radial formal, sem sistemáticas.

Carregamento assíncrono não bloqueia o servidor do simulador. ConexõesSQLite
somente de leitura são abertas/fechadas no mesmo thread de cada pedido;
verificação completa de hashes ocorre em trabalhador separado. Fonte ausente,
índice incompatível, busca vazia e falha de rede têm mensagem e controle
funcional de recuperação. Não expor scripts/paths internos no fluxo comum.

Curadoria futura100/150% por mouse/teclado desde o atalho e Dados e fontes:
descobrir entrada, buscar/limpar/paginar/selecionar, ler ID completo sem
arredondamento, conferir unidades/nulos/limites, provocar erro e recuperar,
rolar ficha/lista, retornar mantendo contexto. IsoladosHTTP/Chromium são
evidência suplementar, sem entregar a experiência acessível ao dono.
