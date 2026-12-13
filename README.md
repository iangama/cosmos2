# Cosmos 2

**Atlas astronômico e laboratório de física para Windows · Versão experimental 0.36.1**

Como muda uma órbita quando dobramos a distância inicial? E quanto divergem os relógios de uma partícula em órbita e de um observador distante? O Cosmos 2 permite explorar essas perguntas com modelos físicos, condições editáveis e resultados comparáveis.

**[Demonstração interativa offline](portfolio/Cosmos2.html)** · [Código da aplicação](output/original-flow-hotfix-product0.36.1/app) · [Validação numérica](C2-14-ORBITAS-CPU-RESULTADO-20261114.md) · [Créditos](TERCEIROS.md)

Baixe o arquivo `Cosmos2.html` e abra-o no navegador. No GitHub, use **Download raw file** na página do arquivo. A demonstração contém os dados, gráficos e capturas necessários. Apenas os links para o GitHub exigem conexão.

![Malha espacial e referência magnética de Júpiter na interface do Laboratório](output/native-laboratory-guidance-20261212b/jupiter-2026-1.png)

*Captura do aplicativo Windows em 0.33.3. O laboratório apresenta a malha espacial e a referência magnética de Júpiter em uma cópia pausada de 2026.*

## Um experimento em um minuto

Na demonstração, selecione a excentricidade **0,80** e mova o tempo do início até o fim do ciclo radial. Newton e Schwarzschild partem da mesma posição e velocidade coordenadas. Depois de 128,22 segundos de tempo coordenado, os pontos estão separados por cerca de 29.124 km no plano de coordenadas e a diferença entre tempo coordenado e próprio é de 34,64 ms. Experimente **0,05** e compare.

A página percorre quatro casos calculados pelo simulador, com 257 amostras cada. Os marcadores representam posições calculadas. A estrela central é ilustrativa. Os dados vêm de um modelo de partícula de teste em torno de uma fonte esférica estática com parâmetro gravitacional equivalente a dez massas solares nominais.

## O que há no aplicativo

| Área | O que é possível fazer | Evidência |
|---|---|---|
| Atlas | Consultar dados e exibir 100 mil posições do Gaia DR3 na época J2016.0. | [Camada estelar](evidence/c204-stars-layer-delivery-20261203a.json) |
| Laboratório | Começar com um sistema vazio, criar corpos, agendar mudanças de massa e velocidade, comparar versões e restaurar o ponto de partida. | [Criação](evidence/native-laboratory-empty-20261212c.json) e [agenda](evidence/native-laboratory-overview-20261212b.json) |
| Modelos físicos | Editar cópias de uma órbita, de uma carga sob campos elétrico e magnético, de fusão D–T, de captura eletrônica e da cadeia próton-próton I. | [Percurso das cópias](evidence/laboratory-samples-delivery-20261212a.json) |
| Relatividade | Comparar órbitas, medir ritmos de relógios e consultar curvatura e resíduos de integração. | [Mapas quantitativos](C2-14-MAPAS-ENTREGA-20261126.md) |

![Exemplo e cópia com distâncias de uma e duas unidades astronômicas na versão 0.36.1](output/native-laboratory-samples-20261212a/precisao-1.5.png)

*Na versão 0.36.1, uma cópia pode conservar o parâmetro gravitacional de um corpo pausado e registrar a origem da amostra. Editar a massa remove essa associação. Os modelos evoluem de forma independente.*

## Engenharia e validação

- **Visualização.** OpenSpace renderiza a cena. O painel em HTML, CSS e JavaScript reúne as ações de montar, observar e comparar. [Interface](output/original-flow-hotfix-product0.36.1/app/ui)
- **Simulação.** O núcleo em Python usa REBOUND na dinâmica gravitacional e NumPy/SciPy no módulo de órbitas relativísticas. A agenda interrompe o avanço no instante de cada evento. [Composição de eventos](output/original-flow-hotfix-product0.36.1/app/experiment_composer.py) e [cópias de modelos](output/original-flow-hotfix-product0.36.1/app/force_studies.py)
- **Verificação científica.** O módulo integra geodésicas em tempo próprio com DOP853. Uma quadratura independente conferiu precessão e períodos em 20 cenários. O maior erro absoluto de precessão por ciclo foi de 1,72 × 10⁻¹² rad nesses testes. [Cálculo](output/original-flow-hotfix-product0.36.1/app/timelike_orbits.py) e [resultados](evidence/c214-orbits-numerics-20261114a.json)
- **Uso real.** O percurso automatizado passou pelos três atalhos locais com mouse e teclado, em 100% e 150%. Foram 14 verificações dos modelos na 0.36.0 e sete de precisão e procedência na 0.36.1. [Relatório do percurso](evidence/native-laboratory-samples-20261212a.json)

## Escopo e reprodução

Esta é uma versão de portfólio do projeto em desenvolvimento. A demonstração abre em um navegador moderno. O aplicativo completo depende do ambiente Windows preparado, de uma compilação própria do OpenSpace, dos ambientes Python e de dados externos. O clone por si só não instala o simulador.

A seleção individual de estrelas na camada Gaia e a restauração conjunta de todos os componentes de um experimento continuam em desenvolvimento. Os exemplos das quatro forças têm domínios físicos próprios. A integração das quatro forças em uma única simulação dinâmica está fora do resultado demonstrado.

Para gerar a apresentação a partir das evidências incluídas, execute `python3 portfolio/gerar.py` na raiz das fontes com Python 3.10 ou posterior. O gerador verifica os hashes dos quatro casos, das capturas e do código orbital. Usa apenas a biblioteca padrão. (Planos de retomada no futuro e maior integração entre experimentos e visualização mas suspenso no dia 13/12/2026)


Dados estelares de ESA/Gaia/DPAC obtidos via ARI. [Fontes e limites do recorte](C2-04-ESTRELAS-CONTRATO-20261127.md) · [Tecnologias e créditos](TERCEIROS.md) · [Conteúdo do snapshot](SNAPSHOT-GITHUB.md) · [Documentação de novembro](README-20261126.md)
