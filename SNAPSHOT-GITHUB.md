# Cosmos 2 • Fontes da versão de portfólio 0.36.1

Referência de 13/12/2026. O [README](README.md) apresenta o projeto e o [arquivo HTML](portfolio/Cosmos2.html) contém a demonstração offline. O [registro anterior](SNAPSHOT-GITHUB-20261126.md) descreve a publicação de 26/11/2026.

## Como localizar a versão

- [Seleção do produto](config/local-working-product.json) e [manifesto da 0.36.1](output/original-flow-hotfix-product0.36.1/build-manifest.json).
- [Fontes](output/original-flow-hotfix-product0.36.1/app) e [dados selecionados](output/original-flow-hotfix-product0.36.1/data).
- [Validação pelos atalhos](evidence/laboratory-samples-delivery-20261212a.json) e [evolução do Laboratório](LABORATORIO-CRIATIVO.md).

O manifesto registra o instante de montagem. Os resultados posteriores de uso vêm dos relatórios de percurso. As diretivas de planejamento e os resultados de versões anteriores preservam o contexto de cada etapa. O arquivo `snapshot-inventory.json` no checkout Git lista os arquivos selecionados, seus tamanhos e hashes SHA-256.

## O que fica fora do Git

O manifesto do aplicativo identifica 300 arquivos. As fontes para Git incluem 299 deles. O índice SQLite de 100 mil estrelas fica fora do repositório. A [descrição do índice](output/original-flow-hotfix-product0.36.1/data/stars-gaia-dr3/index.json), o [catálogo de origem](output/c204-stars-acquisition-20261127e/gaia-dr3.csv) e o [construtor](scripts/build-c204-stars-index-v2.py) documentam sua procedência. Dados ESA/Gaia/DPAC via ARI.

Executáveis, compilações do motor, ambientes, credenciais e arquivos pessoais de sessão ficam fora do pacote de fontes. Os arquivos de validação podem citar caminhos locais, identificadores técnicos e artefatos ausentes. Os componentes e conjuntos de dados mantêm seus [créditos e termos próprios](TERCEIROS.md).

## Histórico Git

O repositório de fontes é [iangama/cosmos2](https://github.com/iangama/cosmos2). Para trabalhar no checkout de manutenção com a identidade do proprietário, preserve os hooks e verifique o histórico antes de qualquer publicação.

```sh
git config core.hooksPath .githooks
python3 scripts/verify-github-authorship.py --history
```
