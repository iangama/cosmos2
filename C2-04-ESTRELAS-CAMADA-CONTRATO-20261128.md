# Camada Gaia — incremento antes da seleção estelar

Preparar uma candidata separada de0.31.1, sem editar seus arquivos selados.
Reutilizar CSV/asset/manifesto scene27a admitidos e os aceites de bytes
inalterados. A carga será iniciada por controle visível no Atlas, alcançável
também por Dados e fontes → GaiaDR3 → Mostrar camada no Atlas. Não carregar
o asset automaticamente na abertura do aplicativo.

Antes da primeira mutação, guardar em diário atômico os Enabled individuais
de CatalogStars e MilkyWaySky. Carregar o asset inicialmente desativado;
só depois de confirmar NumberOfDataPoints=100000 habilitar Gaia e ocultar
essas duas camadas anteriores. MilkyWayVolume permanece independente.
Ocultar Gaia conserva as anteriores ocultas; Sair e restaurar céu remove
Gaia e devolve cada Enabled ao valor original, inclusive estados mistos.
Troca de página conserva o controle/estado da camada. Relógio, câmera,
experimento físico e favoritos não são modificados por carregar/ocultar/sair.

Carregamento e restauração em trabalhador separado, estado de progresso,
falha legível e tentativa de recuperação. Erro depois de mutação preserva o
diário e oferece restaurar; backend reiniciado com diário pendente exige
recuperação explícita. Sem apresentar sucesso até confirmação nativa.
Recusar comandos malformados, concorrentes e conflitos com instrumentos.

Verificações focadas: integridade dos artefatos copiados, inicialização sem
carga, falhas de pacote/renderizador, rollback após carga parcial, restauração
dos quatro pares de Enabled, reinício com diário e concorrência. Depois,
caminho comum real100/150% desde os atalhos, descoberta/carregamento/contagem,
visibilidade/erro/recuperação/retorno e revisão das capturas. Isolados não
entregam o percurso nativo. Confirmar processos antes da troca: se não houver
sessão viva, preservar disco e registrar que o processo anterior terminou;
se houver, usar Salvar original antes de fechar/trocar.

Contagem nativa comprova ingestão do arquivo pelo renderer, não identidade
ou picking de cada ponto/GPU. A auditoria das coordenadas/IDs permanece a
admitida27a. Posição fixaJ2016.0TCB, SSB/GALACTIC, pontos azuis de exibição;
sem raio/luminosidade física ou cinemática. Seleção/âncora de precisão,
viagem/retorno e perfil de desempenho são incrementos seguintes. Este recorte
não conclui C2-04 nem antecipa a integração visualC2-16/17.
