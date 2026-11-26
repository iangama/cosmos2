# C2-14 — adapter de mapas com verificação CPU aceita

O adapter puro c214.orbit-maps/0.1.0 passou na coorte
evidence/c214-orbit-maps-offline-20261126a.json. Fontes executadas imutáveis
em output/c214-orbit-maps-staging-v1/orbit_maps.py e
scripts/verify-c214-orbit-maps-v1.py. Receita anterior aos casos, ZIP de
fontes e nove saídas brutas estão em output/c214-orbit-maps-offline-20261126a.
Contrato21/11 e receita26/11 preservados, sem alterar tolerâncias.

Nove casos cobrem círculo, e=0,2 e0,6, ambos os sentidos, L/r_s de1000 a
100000000 e uma grade de4097 pontos. Há verificações adicionais de escala
conjunta2/0,5, duas rotações de sondas e três combinações de intervenções.
Vinte e uma recusas incluem nó radial corrompido, ausência de tempo, arrays
inconsistentes, não finitos, metadados incoerentes e limites de amostragem.

Decimal80 conferiu cada sonda e cada ponto da grade/nós. Nos nove casos,
maior diferença absoluta de resíduo radial3,39196e-16 e métrico4,46688e-16;
maior erro relativo de ritmo6,81350e-17 e de curvatura3,19450e-16. O vetor
GR−Newton foi conferido em cada t por cálculo Decimal independente. Máximos
reconstruídos satisfizeram1e-13 contra os máximos originais, mantendo os
limites2e-10/2e-12. Entradas permaneceram iguais e a repetição do adapter
produziu JSON idêntico. Python3.12 Windows; versões de NumPy/SciPy no recibo.

O resultado conserva36 posições3D, escalas/legendas explícitas, déficit emppm,
K em m^-4 e log10(K/[1m^-4]). Resíduos são assinados, adimensionais e ligados
à grade/nós da geodésica de referência; nunca são inventados como campo no
volume ou atribuídos à reta de intervenção. A separação Newton/GR é uma
diferença física em coordenadas, não erro numérico ou distância própria.

Este aceite é do recorte CPU. Serviço, UI100/150%, atalhos originais e
curadoria nativa da nova visualização ainda não foram realizados. Produto
selecionado continua0.29.0 e C2-14 permanece incompleto. Próximo: revisão
separada do serviço e da visualização, usando este adapter sem editá-lo.
