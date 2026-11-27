# Perfil dos mapas — revisão independente aceita em27/11

c214-maps-profile-review-20261127f aceita a captura completa20261127d da0.30.1, na resolução1440×900/100% definida antes dos dados. O executor e o coletor completaram as duas janelas e restauraram o Atlas. O auditor anterior continua recusado por ter exigido1080p; a revisãoF registra a correção do validador, sem modificar dados/limites. A repetição27e permanece recusada por perda de primeiro plano.

| Janela | Pontos originais desenhados | Intervalos úteis | Mediana | p95 | p99 | Máximo | >100ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| static-curvature | 36 | 4503 | 13.3304ms | 14.5074ms | 15.2369ms | 18.5278ms | 0 |
| internal-radial | 2250 | 4503 | 13.3342ms | 14.5374ms | 15.1900ms | 16.6159ms | 0 |

Cada janela tem30s de aquecimento,60s úteis e66amostras1Hz abrangendo a captura;200amostras totais e6.486polls nativos. Nenhum nó foi reduzido. Maior gap nativo124.3163ms; pares QPC/FILETIME conferidos sob os mesmos limites10ms/250ms, com intervalo interno≤1ms.

Máximos amostrados do produto: RAM1.0806GiB, GPU dedicada2.8410GiB. Medidas1Hz, não máximos contínuos. Intervalos nativos incluem VSync. IDs/handles/saídas, fontes/arquivos protegidos, geraçãoHTTP/CEF, avanço da animação e retorno foram conferidos.

Esse resultado fecha o perfil próprio dos dois desenhos novos no recorte contratado. Não mede150%,1080p, todos os mapas, solver, produto integrado ou C2-14 inteiro. Nenhuma promoção de C2-14/IS6/K5A por esta revisão. Perfis aceitos anteriores de órbitas/residênciaF permanecem no seu escopo; não foram repetidos.
