# Laboratório criativo — direção de03/12/2026

O dono aprovou os exemplos das forças fundamentais e pediu unir Experimentos,
Malha e Camadas para que cada pessoa monte suas próprias perguntas: combinar
A, B e C, variar a intensidade de B e observar a interação. A visão foi
apresentada antes de continuar, como solicitado. Esta prioridade substitui o
adiamento da integração de14–21/11; mantém o rigor e os exemplos aprovados.

## Experiência pretendida

Um laboratório na visualização principal, com painel retrátil e uma cena
identificável. Montar, evoluir, observar e comparar são partes do mesmo
experimento. A malha e os campos são instrumentos da cena. Exemplos continuam
guiados; editar uma cópia preserva sua referência inicial. Salvar, restaurar,
reiniciar e comparar devem ser ações explícitas e reversíveis.

O usuário deve conseguir responder: o que existe nesta cena, o que está
interagindo, qual instante estou vendo, o que cada camada representa e como
voltar ao estado anterior. Estados vazios, falhas e incompatibilidades devem
oferecer uma ação utilizável.

## Primeiro percurso executável

1. Abrir Laboratório pelo atalho normal e escolher um modelo gravitacional
   pronto, conservar o experimento atual ou copiar os quatro centros do Atlas.
2. Criar/editar corpos com os controles já existentes, mantendo IDs, origem,
   referencial e unidades. Montar uma lista de alterações no mesmo instante:
   fatores de massa e impulsos de velocidade em corpos escolhidos.
3. Aplicar a lista inteira em uma fase pausada, com guarda de identidade,
   revisão e tempo. Se uma alteração for inválida, nenhuma é aplicada. As
   intervenções e seus balanços permanecem no checkpoint físico existente.
4. Iniciar/pausar a evolução, observar campos das massas ativas e referências
   espaciais/magnéticas no mesmo painel. Identificar as leituras congeladas;
   fechar referências antes de editar ou retomar a evolução, preservando a fase.
5. Guardar uma versão, variar uma condição, comparar com a versão guardada e
   retornar ao Atlas. Validar com mouse/teclado em100% e150%, pelos3cmd originais.

## Compatibilidade inicial

| Recurso | O que calcula | Relação com a evolução |
| --- | --- | --- |
| Corpos ativos | Gravidade newtoniana recíproca já existente | Mesma fase, todos os corpos ativos gravitam |
| Fatores de massa/impulsos | Intervenções externas explícitas em SI | Alteram a fase; registram massa, energia e momentos |
| Mapas gravitacionais | g, potencial e tensor das fontes admitidas | Medição sob pedido; indicar quando o estado evoluiu |
| Malha espacial | Referência exterior isolada de Schwarzschild | Congelada; ampliação gráfica separada da leitura |
| Referência magnética Terra/Júpiter | IGRF14/JRM33 nas coordenadas e época admitidas | Congelada; não acrescenta força à órbita das massas |
| Exemplos das quatro forças | Modelos e domínios já aprovados | Preservados; cópia para outro modelo exige adaptador explícito |

Nuvem de teste e maré material conservam suas restrições atuais. A composição
inicial rejeita mudanças de fontes nesses modos, como o editor físico já faz.
Agrupar painéis não autoriza misturar unidades, somar métricas de corpos ou
declarar interações nucleares universais.

## Sequência de construção e aceites

- L1: composição atômica no processo físico e persistência/reabertura dos
  balanços. Testes físicos com alteração simultânea, erro parcial, guarda
  antiga, conservação entre intervenções e checkpoint.
- L2: painel comum retrátil, cena/estado sempre legíveis, montar/observar/
  comparar, controles existentes preservados e bloqueios com recuperação.
- L3: candidata separada e percurso completo nos atalhos originais,100/150%,
  incluindo edição, combinação, evolução, campos, malha/camadas, restauração
  e retorno. Preservar a sessão0326 antes de qualquer troca.
- L4: eventos em tempos diferentes e versões de experimento completas;
  adaptadores adicionais para os modelos de partículas, E/B e redes nucleares
  conforme compatibilidade científica efetivamente implementada.

Estado inicial: direção e primeiro recorte definidos; nenhuma entrega de
laboratório integrado é alegada. A camada Gaia0326 permanece entregue e a
seleção Gaia fica preservada fora do produto. O serviço isolado de seleção
passou nas fronteiras HTTP03a, sem conexão com o motor; UI/nativo pendentes.
