# Relógios do observador — leitura pareada dentro de uma chamada nativa

Contrato anterior à implementação/fixture da revisãoD. A tentativa27b foi
recusada: perdeu primeiro plano durante a segunda captura e o coletor encontrou
um poll com diferença37,4221ms entre FILETIME e duração monotônica. O retorno
ao Atlas foi confirmado; a recusa não muda. Nenhum número gráfico é aceito.

No poll829, FILETIME mediu50,9368ms e o contador monotônico13,5147ms.
A leitura FILETIME termina em uma chamada ctypes.WinDLL, e perf_counter
ocorre depois do retorno ao Python. Uma espera entre as duas chamadas é
compatível com os dados; sua causa específica não foi observada. A biblioteca
ctypes libera o GIL nas chamadas externas, conforme sua
[documentação](https://docs.python.org/3.12/library/ctypes.html#ctypes.CDLL).
Não atribuir o evento medido definitivamente ao GIL.

O novo auxiliar nativo captura QPC anterior, FILETIME e QPC posterior em uma
única chamadaC++, com frequência e ABI explícitos. Cada par registra todos
esses inteiros; o instante monotônico usa o ponto médio do intervalo QPC.
Exigir intervalo interno≤1ms, frequência idêntica em toda a série e recomputar
início/duração/gap dos pares brutos. A chamada pode demorar a devolver o GIL;
isso não separa os dois instantes registrados. Preempção dentro do auxiliar
fica exposta pelo intervalo interno e causa recusa quando excede1ms.

Permanecem intactos os limites de concordância<10ms e duração/gap≤250ms,
incluindo o primeiro poll, todos os registros e a cobertura integral. O
auditor adicional primeiro executa o auditor-v3 existente, depois confere
os pares. Não derivar QPC de FILETIME, descartar polls, ignorar zeros/erros,
relaxar limites ou aceitar tentativas anteriores por reinterpretação.

Fixture anterior ao perfil: quatro polls com atraso real35ms após a captura
nativa inicial e antes da retomada do observador devem continuar incluindo
o atraso nos dois relógios. A leitura antiga nas mesmas condições deve ser
recusada. Alterar duração/pares e retirar um poll também devem ser recusados.
Fixar hashes de fonte, builder, compilador, DLL e recibo antes da coleta.
Essa prova é de instrumentação; não aceita ciência, GPU ou desempenho.

[FILETIME preciso](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-getsystemtimepreciseasfiletime)
é o relógioUTC;
[QPC](https://learn.microsoft.com/en-us/windows/win32/api/profileapi/nf-profileapi-queryperformancecounter)
mede intervalos. A implementação usa essas duas APIs diretamente.
