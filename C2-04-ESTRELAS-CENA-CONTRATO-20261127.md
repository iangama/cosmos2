# Posições Gaia na cena — contrato antes da execução

Próximo incremento de C2-04, separado da consulta local0.31.1 já aceita.
Não alterar a sessão/produto atual. Reutilizar100mil fontes do índice aceito;
não adquirir dados nem repetir sua auditoria. Preparar coordenadas e IDs para
o renderer existente, depois seleção/visita/retorno no caminho comum.

## Coordenadas e identidade

ICRS, origemSSB, astrometria fixaJ2016.0TCB. Usar a posição estimada já
auditada, sem cinemática ou preenchimento de velocidade ausente. Rotacionar
para os eixosRoot/GALACTIC pela mesma convenção SPICE J2000→GALACTIC do Atlas.
Isso define coerência com o referencial de exibição existente; não alegar
transformação FK5/equinócio de data ou nova realização astrométrica.
A documentação [NAIF sobre frames](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/frames.html#ICRF%20vs%20J2000)
explica o uso histórico do nomeJ2000 para dadosICRF em SPICE.

Converter pc→m pela definição648000/π au, com au=149597870700m.
O [texto primário da resoluçãoIAU2015B2](https://arxiv.org/pdf/1510.06262)
explicita a definição do parsec e sua relação com a unidade astronômicaIAU2012.
Usar Unit=m no renderer:distanceconstants.h local tem Parsec=3.0856776E16,
aproximação que não será usada na nova exportação. Não alterar esse código
global nem o renderer dos outros modelos.

CSVnovo:x,y,z,id; valores espaciais em metros/RootGALACTIC,17algarismos
significativos, ID canônico gaia:dr3:<decimal> em colunaName textual. Não
enviar IDs64bits a canais numéricos. CarregadorCSV nativo guarda posiçãofloat32
e o texto original da colunaName; funções/bytes locais serão registrados.
Banco/seleção conservam a posiçãofloat64 e a identidade autoritativa.

## Aceite do novo artefato, antes do teste nativo

-100000linhas/IDs/ordem iguais ao índice, CSV≤24MiB, campos finitos e unidade,
época, referencial, matriz e origem explícitos no manifesto.
-Matriz ortogonal/determinante+1 com erro≤3e-15, invariância temporal como
frame inercial e fixtures dos6eixos. Parsec comparado a80dps:relativo≤3e-16.
-Reconciliar100mil linhas apenas do NOVO arquivo com o índice aceito.64casos
uniformes:trigonometria/unidade/rotação independentes80dps, relativo≤2e-14.
-Quantizaçãofloat32 prevista:erro vetorial/distância≤1.2e-7. Informar máximo
absoluto e razão com sigma radial formal, sem tratar essa razão como nova
incerteza3D. Isso é previsão do parser, não medição do renderer.
-Recusar IDs alterados/numéricos, duplicação/truncamento, campos extras,
NaN/Inf, época/unidade/frame/matriz incompatíveis; manter originais intactos.

CSV, manifesto e asset proposto ficam isolados. Construção concluída não é
admissão científica, carregamento nativo, disponibilidade no produto ou
perfil de desempenho. Não alterar dados/receitas/adapterGaia já selados.

## Próxima jornada, depois da admissão das coordenadas

Carregar a nuvem sem confundir com o acervoDigitalUniverse existente; separar
visibilidade/representação e preservar seu estado para retorno. Pontos e
marcador de seleção têm tamanho/cor de exibição, não raio/massa/luminosidade
observados. Não inventar sistemas planetários de estrelas do catálogo.
Posições fixasJ2016.0 ficam identificadas mesmo se o relógio planetário mudar.

Selecionar por ID/ficha, mostrar posição no Atlas, usar câmera e retornar com
contexto/época/fase/favoritos preservados. Candidata nova deve testar entrada,
erro/recuperação e retorno pelo atalho/painel real100/150%. Antes de alegar
desempenho, congelar perfil próprio sob o orçamento global vigente. Nuvem,
transporte/picking, hierarquia/LOD e percurso multiescala seguem pendentes.

Este incremento não conclui30luas/50menores, galáxias, C2-04 ou integração
C2-16/17. Não repetir testes completos do produto sem alteração pertinente.
