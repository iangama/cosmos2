# C2-14 — receita CPU anterior à execução dos mapas

Contrato preservado: C2-14-MAPAS-CONTRATO-20261121.md. Candidata pura em
output/c214-orbit-maps-staging-v1/orbit_maps.py, formato
c214.orbit-maps/0.1.0. Não integra ODE nem modifica a saída recebida. Lê
saída completa do núcleo aceito e as36 sondas originais da bancada.

Núcleo imutável: output/original-flow-hotfix-product0.29.0/app/timelike_orbits.py,
SHA256 fb742a77da5ea3c111987a8ebecad3c8a047aa7309a7b1c0e2707856405a8270.
As sondas são obtidas pelo timelike_force_adapter.py aceito, sem alterar a
sua geometria. Configuração/hash, constantes, unidades, tamanho dos arrays,
tempos correspondentes, estados iniciais e invariantes são conferidos antes
de publicar um resultado completo. Não reduzir os nós para fazer passar.

Matriz prevista: círculos nos dois sentidos, excentricidade0,2 emL/r_s=1000
nos dois sentidos, excentricidade0,6 em10000 e100000000 nos dois sentidos.
Uma volta/ciclo por caso;257 pontos, mais uma grade circular de4097 pontos.
GM nominal solar×10. A fronteira permanece1r_s. Fatores conjuntosq=2 e1/2
escalam GM, L e r_s a partir de um caso excêntrico; nenhuma escala ultrapassa
o domínio original. Rotação de sondas usa rotação oblíqua e permutação dos
eixos, preservando raio e posição3D sem refazer campo volumétrico.

O verificador usa Decimal80 independente para ritmo, déficit estático,
curvatura, vetor da diferença física e resíduos por ponto, reconstruindo U
na grade a partir do produto escalar da velocidade e da posição. Nos nós
usa os estados originaisR,U,phi,J e seus tempos próprios correspondentes.
O oráculo não importa auxiliares de resíduos ou normalização do adapter.

Critérios congelados:

- Ritmo, déficit emppm e K: erro relativo≤2e-14 contraDecimal80.
- Resíduos assinados por ponto: diferença absoluta≤2e-15 contraDecimal80;
  máximos conjuntos versus originais≤1e-13; limites originais2e-10/2e-12.
- Vetor GR−Newton em cada t: diferença absoluta≤2e-14·max(L,|vetor|).
  Separação inicial≤1e-12L. Não chamar separação coordenada de distância própria.
- Rotação das sondas conserva escalares e legendas; a escala conjunta
  conserva ritmo e muda K porq^-4, com erro relativo≤2e-14.
- Círculo deve ter legenda constante e cor0,5; cores de todas as outras
  amostras ficam em[0,1], com extremos e unidades explícitos. Cores não
  substituem os valores brutos assinados.
- Configurações de intervenção só recebem diagnósticos da geodésica de
  referência, identificados como referência. Nunca atribuir seus resíduos à reta.
- Repetição sobre as mesmas entradas produz JSON idêntico; a serialização
  das entradas antes/depois deve ser idêntica. Rejeitar dados incompletos,
  não finitos, tipos inválidos, hashes/constantes/unidades incoerentes,
  arrays de tamanho diferente, nó sem tempo, nó corrompido e orçamentos excedidos.

O driver salva receitaJSON com todas as configurações, critérios, hashes das
fontes e ZIP de fontes antes de chamar qualquer experimento desta coorte.
Guarda saídas brutas e hashes, inclusive falhas. Uma falha não autoriza
editar estas fontes executadas nem relaxar critérios; uma correção exigirá
nova revisão, preservando o recibo recusado.

Não é ensaio de UI/HTTP/nativo ou perfil de órbitas. Após aceiteCPU, criar
revisão separada para visualização e serviço, validar100/150% e finalmente
entregar por atalhos originais com preservação da sessão. Não antecipar o
painel integrado final ou promover C2-14 com este resultado isolado.
