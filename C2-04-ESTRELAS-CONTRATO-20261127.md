# C2-04 — primeiro índice estelar verificável

Recorte técnico autorizado pelo roadmap: preparar100mil fontes selecionáveis
com identidade, busca, posição e incertezas verificáveis. Nesta etapa,
construir aquisição versionada e índice local isolado; não alterar a0.30.1
aberta. A seleção visual/navegação nativa terá contrato e curadoria próprios
depois. Dados/índice isolados não entregam o percurso do dono nem C2-04 inteiro.

O fundo estelar existente usa Digital Universe8.10, GaiaDR3/XHIP, com112.768
linhas totais e aliases no arquivo. Sua licença e bytes permanecem intactos.
O novo índice consulta a tabela GaiaDR3 diretamente e não soma os dois
conjuntos para contar fontes. Não transformar zeros de velocidade do fundo
antigo em velocidades observadas.

## Fonte e seleção congeladas antes da aquisição completa

Tabela gaiadr3.gaia_source, serviço institucional
[ARI](https://gaia.ari.uni-heidelberg.de/help.html), CSV/TAP. A
[ESA](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html)
estava temporariamente indisponível na consulta; conservar explicitamente
DR3, sem trocar release. Campos/unidades também documentados pelo
[AIP](https://gaia.aip.de/metadata/gaiadr3/gaia_source/).

SELECT TOP100000, paralaxe>5mas, parallax_over_error≥50, RUWE<1,4,
astrometric_params_solved em31/95 e magnitudeG presente. Ordenar paralaxe
decrescente, source_id crescente. É um recorte de fontes com cortes de
qualidade; não é catálogo completo de estrelas próximas nem garantia de
estrela simples. Receita exata, campos, parâmetrosTAP e hashes em arquivo.
Sem fallback silencioso de release/consulta ou truncamento para passar.
Limite de resposta96MiB e consulta/rede com prazo; preservar erros/parciais.

## Contrato científico e de identidade

ID canônico gaia:dr3:<source_id>, sempre texto, inclusive JSON e SQLite.
source_id e solution_id não passam por double/JavaScript Number. Preservar
designation, erros formais, correlações e nulos. Coordenadas angularesICRS;
[época J2016.0 emTCB](https://gaia.aip.de/cms/data/gdr3/), não UTC de2026.
Não propagar posições ou fabricar velocidade radial/planetas/massa/raio.
pmra é movimento próprio com cos(dec), emmas/ano, conservado como dado.

Posição3D inicial é estimativa derivada por d_pc=1000/paralaxe_mas e direção
ICRS. Incerteza radial formal linearizada=1000*erro_paralaxe/paralaxe².
Rotular a inversão como estimativa: sem prior bayesiano, correção de ponto
zero, sistemáticas ou propagação de covariância3D. Os cortes reduzem erro
formal relativo, sem garantir precisão física total. Guardar os dados brutos
e permitir substituir o estimador em outra geração sem mudar IDs.

## Admissão anterior aos dados

Exatamente100mil linhas únicas, cabeçalho exato, ordem da consulta, IDs
decimais canônicos≤2^63−1 e números obrigatórios finitos. RA em[0,360),
dec em[−90,90], paralaxe/erro positivos, cortes publicados respeitados.
Erros não negativos e correlações presentes em[−1,1]. Razão paralaxe/erro
confere com campo publicado com tolerância relativa5e−7 e absoluta2e−6
para formatos de ponto flutuante do arquivo. Nulo permanece nulo.

Conferir direção/normalização e inversão com referência independente80dps:
64linhas uniformemente distribuídas na ordem do arquivo e casos de eixos,
com erro normalizado≤2e−14. Testar IDs dos dois lados de2^53, polos/RAzero,
nulos, duplicatas, erros de unidade/época, NaN e entrada malformada. Auditor
separado reconcilia100mil linhas brutas com índice e amostras científicas.
JSON preserva IDs como texto; busca parametrizada e limitada. Arquivos
brutos+índice≤256MiB. Sem alegar perfil do produto por temporizar consultas.

Crédito dos dados: ESA/Gaia/DPAC; identificar ARI como serviço de obtenção,
versãoDR3 e referências da missão. Manter ligação para as
[instruções de crédito](https://gaia.aip.de/cms/credit/). A camada futura
deve apresentar procedência, época, estimador e limites junto à leitura.
