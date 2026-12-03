## Entrega local confirmada depois da errata

A candidata0.32.6 mantém app/data idênticos à0.32.2 e o navegador padrão.
O recibo c204-stars-layer-delivery-20261203a consolida os três atalhos e a
jornada por mouse em100/150%:carregar100mil pontos,ocultar,exibir,restaurar
céu e voltar aoAtlas. Fase/câmera/época/ritmo/céu/favoritos foram guardados
durante a jornada. A fase salva de quatro corpos foi carregada no processo
novo; não há alegação de continuidade do processo encerrado.

A auditoria OCR150% confirmou as mensagens e rótulos completos. Em100%,
a transcrição OCR de texto pequeno é imperfeita; os registros conservam essa
limitação e as verificações exatas de DOM/contagem nativa/controles comuns.
Não foi aplicada correção de GPU,CSS,CEF ou física. A errata abaixo corrige
as antigas interpretações visuais; os artefatos históricos permanecem.

Ainda faltam seleção/vista local,perfil próprio da camada e demais recortes
C2-04. Próximo:HTTP/UI da seleção isolada-v2,guardas mútuas e aceite nativo.

A interpretação de textos ausentes abaixo é histórica e foi corrigida em [C2-04-ESTRELAS-PINTURA-ERRATA-20261203.md](C2-04-ESTRELAS-PINTURA-ERRATA-20261203.md). Consulte a auditoria independente antes de usar as recusas visuais.

# Camada Gaia — pintura nativa em 03/12

A candidata 0.32.3 preserva os 150 módulos Python, dados, CSV e comportamento
JavaScript da 0.32.2. Só o CSS cancela o zoom herdado do painel Gaia e aumenta
as métricas reais. A verificação isolada anterior passou, mas a revisão
nativa de 03/12 recusou a entrega visual: no estado visível novamente o
bitmap CEF perde o início da mensagem; após restaurar, uma captura Windows
perde também o nome do painel. Textos fora do painel também podem desaparecer.
Essa hipótese CSS não resolveu o defeito. Recibos e imagens recusados foram
preservados em native-stars-local-scale-20261203a/b e
c204-stars-layer-visual-review-20261203a.json.

O percurso em 100% concluiu suas operações. O auxiliar de entrada antigo
recusou 150% por multiplicar coordenadas pelo zoom do body mesmo dentro do
painel cujo zoom líquido é 1. A versão ordinary_native_input_v10 calcula
separadamente a escala de cada ancestral para observar as coordenadas;
cliques, rolagem e teclas continuam sendo eventos Windows. O complemento
150% passou operações, contagem nativa de 100 mil pontos e preservação exata
da fase, câmera, relógio e céu, mas permaneceu recusado visualmente.

Salvar da 0.32.3 e a cópia dos mutáveis passaram (preservação03b). O retorno
pelo atalho original à 0.31.1 e Load da fase de quatro corpos também passaram
(working-stars-baseline-restored03a). Os processos são novos; o processo
histórico de 28/11 já estava encerrado antes desta retomada.

## Próximo diagnóstico delimitado

A observação cef-renderer-observation03a lê o próprio Chromium127 por
SystemInfo.getInfo: compositor GPU e rasterização GPU permanecem enabled,
com ANGLE/D3D11 na RadeonRX7600. O seletor DisableAcceleratedRendering do
OpenSpace controla a transferência de textura do browser e não demonstra
rasterização CPU no Chromium. A tentativa anterior não testou esse estado.

A candidata 0.32.4 contém app/data idênticos à 0.32.2. O launcher-v15 passa
--disable-gpu-rasterization, cujo significado é rasterizar na CPU no código
primário do [Chromium](https://chromium.googlesource.com/chromium/chromium/+/HEAD/content/public/common/content_switches.cc).
É uma hipótese a testar: confirmar o estado efetivo com SystemInfo antes de
executar o recorte nativo e revisar as imagens. Não comprova a causa do
problema nem autoriza herdar perfis de desempenho anteriores. A renderização
3D científica não recebeu alteração de código ou parâmetros.

A seleção estelar e a vista local continuam isoladas; a camada não foi
entregue visualmente. C2-04 permanece parcial, V1=7/21 e integração final
C2-16/17 pendente. Não houve push.

## Recusa da rasterização CPU isolada

A observação03b confirmou rasterization=disabled_software e
GPUcompositing=enabled. A candidata0.32.4 passou os controles e guardas
100/150% em native-stars-rasterization03a. A revisão visual03b recusou:
o bitmap CEF150% visível novamente perde o prefixo do status e parte do
rótulo Capturar imagem; a captura Windows posterior pode repintar completa.
Logo, CPU apenas para rasterizar não resolveu o defeito observado.

Salvar0324/preservação03d passou557arquivos antes do fechamento normal.
Próximo recorte0.32.5 conserva app/data0322 e troca o único argumento de
Chromium para --disable-gpu. Confirmar compositor/raster em software e
revisar os pixels antes de qualquer entrega. A0.31.1/entry-v9 está preservada
em03c para o retorno. Não atribuir os perfis anteriores à nova configuração.

## Navegador integralmente em software também recusado

A observação03c confirmou glRenderer=Disabled e rasterização/compositor em
software com --disable-gpu. Native-stars-software03a passou as operações e
guardas100/150%, mas a revisão03c recusou os pixels: o estado visível
novamente no CEF perdeu textos e o restaurado Windows perdeu nome/prefixo;
uma captura CEF seguinte repintou completa. As duas novas configurações de
GPU foram efetivamente medidas e não solucionaram o defeito. Não repetir
esses ensaios nem atribuir causalidade à GPU.

Salvar0325/preservação03e passou558arquivos. Restore-baseline03c restaurou
0311/entry-v9, abriu nova sessão e retomou a fase pelo Load original. O próximo
diagnóstico compila cefclient oficial127 a partir do SDK já disponível, em
output separado, para reduzir o caso de texto sem o motor OpenSpace e sem
alterar a sessão do dono. Esse teste isolado não entrega a camada.
