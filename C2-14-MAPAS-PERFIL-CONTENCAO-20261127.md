# ObservadorD sob contenção, sem manipular a interface

Contrato antes dos dados:32s de observador nativo real sobre a sessão
selecionada, mantendo todos os polls. Uma thread concorrente lê repetidamente
o objetoHTTP arquivado de2.498.985bytes da tentativa27b com json.loads e
espera5ms entre leituras. Não consultar CDP, enviar comandos ao simulador,
ativar janela ou fazer captura da área de trabalho. Sem perfil gráfico
concorrente. O arquivo de entrada e fontes ficam selados antes do ensaio.

Exigir≥500polls completos e≥100leituras JSON; duração total entre32e40s,
FILETIME/QPC<10ms, duração/gap≤250ms, pares internos≤1ms e frequência fixa.
Aplicar integralmente os auditores de polls-v3/v4 e identidade nativa já
usados. Conservar todos os polls/identidades/snapshots e hash dos brutos.
Se qualquer limite falhar, preservar a recusa; não retirar observações.

Este ensaio investiga o observador com contenção real do interpretador,
sem inferir a causa do poll829 anterior. Não aceita desenho dos mapas,
RAM/GPU do perfil, frequência astronômica ou experiência integrada. O
perfil gráfico completo continua pendente de uma janela estável de uso.
