# Errata da avaliação visual dos textos Gaia —03/12

A revisão visual do assistente interpretou incorretamente como ausentes os
prefixos e nomes de painel em capturas antigas e novas. A auditoria independente
native-text-review-audit-20261203a passou seis PNGs originais, incluindo as
capturas da0.32.2/default de28/11. Os hashes continuam iguais aos recibos de
captura. Windows.Media.Ocr reconheceu os títulos, mensagens e controles
completos. No caso conferido diretamente, a área do nome contém790pixels
claros e os pixels são idênticos antes e depois da transição; uma leitura
ASCII dos pixels também mostra CamadaGaia. O transporte view_image devolveu
os mesmos bytes do PNG. Não há evidência nesses quadros de desaparecimento
dos textos; a interpretação visual anterior estava errada.

Os arquivos, recibos e revisões anteriores são mantidos como histórico.
Esta errata substitui as conclusões sobre prefixos ausentes nesses seis
quadros e impede usar aquelas conclusões como admissão de defeito de GPU,
CEF, fonte, transparência, zoom ou depuração. As operações e guardas
funcionais medidas continuam sendo resultados próprios. A recusa dos pontos
enormes da0.32.0 e a correção nativa de tamanho da0.32.1 são independentes.

Não se deve atualizar CEF nem transportar flags, CSS ou reconstruções DOM
por causa da suposta perda textual. O demoCEF158 fica isolado; o motor e o
produto não receberam essa atualização. O próximo candidato conserva os
bytes app/data da0.32.2 e o navegador padrão. A aceitação deve ser concluída
no atalho original, com mouse, câmera/fase/céu/favoritos preservados, e com
OCR dos PNGs para confirmar os rótulos sem repetir a leitura visual falha.
A auditoria de capturas não entrega sozinha a camada nem conclui C2-04.
