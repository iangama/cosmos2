# C2-14 — contrato do serviço de mapas antes da coleta HTTP

Criar staging separado a partir do produto0.29.0, sem modificar seus arquivos
nem trocar a configuração/servidor/sessão do dono. Copiar o adapter CPU aceito
sem alteração e estender apenas o timelike_force_adapter.py da nova revisão
e a declaração de procedência em science_contracts.py.

O adapter da bancada já possui o resultado original em memória antes de
aplicar as intervenções. Usar exatamente esse baseline e as36 sondas
herdadas para construir timelike.diagnostic_maps. A configuração física
confirmada e os operadores aplicados acompanham os diagnósticos. Desligar
atuação/efeito não transforma o resíduo da referência em resíduo da reta.
Visibilidade continua apenas apresentação. A configuração confirmada de
outro cenário permanece utilizável se um cálculo falhar ou for cancelado.

Novo código do adapter diagnóstico entra nos hashes da geração científica;
o identificador/versão do modelo físico geodésico permanece o mesmo, pois
o núcleo e sua física não foram alterados. O formato diagnóstico possui
sua versão própria. Salvos de geração anterior devem ser identificados,
com resultado completo apenas após novo cálculo. Sem migração silenciosa.

Antes da execução, congelar fontes/receita e preservar hashes de session.json,
config/local-working-product.json e manifesto do produto atual. Usar portas
loopback livres e armazenamento privado do staging; nenhum comando no4700.

Verificação HTTP prevista: catálogo e job completo; equivalência exata dos
diagnósticos com o adapter CPU sobre o mesmo baseline; equivalência das
grandezas antigas com o produto0.29.0, depois de retirar apenas o campo
diagnóstico novo; visibilidade independente; intervenções marcadas como
referência; cancelamento preserva último resultado confirmado; recusa de
parâmetros/tokens inválidos; salvar/exportar/carregar/reiniciar na mesma
geração; identificar geração antiga; saída0 do servidor. Dados brutos e
saídas devem ser guardados. Não é aceite de UI, percurso nativo, desempenho
ou de todo C2-14. Não repetir o perfil de órbitas anterior.
