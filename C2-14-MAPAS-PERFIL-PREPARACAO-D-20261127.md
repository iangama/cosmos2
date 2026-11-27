# InstrumentaçãoD preparada e validada isoladamente

AuxiliarMSVC x64 compilado com saída0, SDK10.0.26100.0. DLL
dca80e2058bc53b9f52b9695b2888d2886b051e538d5829cd986b17c91c934f6,
fontes e compilador selados em output/native-clock-pair-v1/build-receipt.json.
O auxiliar pertence ao observador; produto0.30.1 e seu motor não mudaram.

maps-native-clock-pair-20261127a aceita quatro polls com atraso real35ms
entre captura nativa e retomada do Python. Todos conservaram o atraso nos
dois relógios. Maior intervalo interno entre QPCs:0,6µs, limite1ms. A mesma
espera na leitura antiga foi recusada por divergência dos relógios. Também
foram recusados duração adulterada20ms, FILETIME do par alterado, poll
retirado e intervalo interno alargado para2ms. O fixture não mede GPU, UI,
identidade de processos ou desempenho do produto.

Próxima cadeia, ainda antes de qualquer perfilD: prepare-c214-maps-profile-
plan-v3.py → profile-c214-maps-v4.py → audit-c214-maps-profile-v2.py.
Coletor-v3 usa owned_process_history_maps_v2.py e auditor de polls-v4;
este executa integralmente o auditor-v3 anterior e adiciona a conferência
dos pares. A receita inclui DLL/recibo/C++/CMake/builder além das fontes
anteriores. As duas janelas e todos os limites do produto permanecem iguais.

Tentativas26a,27a e27b permanecem recusadas. Na27b, retorno ao Atlas,
fase/câmera/época/favoritos/arquivos confirmados;1janela concluída não aceita
o perfil incompleto. Não usar seus números como resultados entregues.
