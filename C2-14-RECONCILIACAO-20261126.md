# Relógios, observadores e malha — cobertura conciliada

O recibo c214-evidence-reconciliation-20261126a confere hashes, gerações e a
cadeia real de imports da versão selecionada0.30.1. Reutiliza as provas
existentes; não executa novamente ciência, curadoria aceita ou perfis antigos.

| Requisito | Evidência vinculada | Domínio efetivamente coberto |
| --- | --- | --- |
| Estado inicial Newton/GR, precessão e tempo próprio móvel | c214-orbits-numerics-20261114a, service14a e native-working-orbits21b | Mesmo estado inicial coordenado; fonte estática, partícula de teste e velocidade coordenada definida, geodésica exata no domínio fraco adotado |
| Razão e pequeno desvio de frequência | is6-spatial-20261101c e is6-spatial-artifact-20261101a | Emissor/receptor estáticos e sustentados em raios distintos; frequência nos dois sentidos, emissor/receptor explícitos |
| Métrica, corte/observador e comprimentos | is6-spatial-20261101c, body-source01a, product-native02f e native-spatial-roundtrip21b | Corte t constante, raio areal, fonte isolada com GM/raio/época; comprimento radial próprio, limite plano e ampliação apenas gráfica |
| Fonte/lente/observador editáveis | c214-point-lens-offline21b, http21a e native-point-lens21a | Geometria estática de lente fina pontual e deflexão fraca, com posições cartesianas declaradas |
| Grandezas e resíduos3D | CPU/HTTP mapas26a e entrega nativa0.30.1 | Sondas estáticas, diferença física em mesmo t e resíduos assinados nos nós/grade da solução |

A ciência da malha tem1.900comparações com referência80dps e40dígitos de
guarda no tensor. Máximos relativos reutilizados: deslocamento fracionário
de frequência4,5141e−15 contra limite3e−12; comprimento próprio2,0008e−15
contra3e−12; curvatura por tensor2,5766e−16 contra3e−11. A revisão de relógios
preserva a diferença pequena por log1p/expm1, sem subtrair razões próximas1.

Velocidades/potenciais definidos estão cobertos pelo relógio móvel da órbita
e pelo cenário estático separado. Isso não demonstra frequência recebida por
observadores arbitrários em movimento: não há transporte espectroscópico
geral validado. A malha também não representa planetas em órbita como relógios
estáticos, não soma funis de várias massas e não mede distâncias próprias a
partir da projeção3D dos mapas. Essas fronteiras permanecem explícitas.

Próximo fechamento técnico: medir o desenho novo dos mapas na0.30.1 com
receita própria anterior aos dados. Conservar os perfis antigos em seu escopo,
sem nova residênciaF e sem alegar conclusão de IS6/K5A ou integração final.
