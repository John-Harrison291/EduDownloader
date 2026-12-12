# Integridade dos wheels de compilação

## Composição Qt Widgets de 11 de dezembro de 2026

O lock atual exige 17 wheels Windows x64 para Python 3.14.6. Quinze identidades permanecem iguais à captura anterior. Os dois novos artefatos são PySide6-Essentials e Shiboken6 6.12.0. Tamanho, SHA-256 do wheel e SHA-256 de METADATA foram conferidos nos registros públicos de [PySide6-Essentials](https://pypi.org/pypi/pyside6-essentials/6.12.0/json) e [Shiboken6](https://pypi.org/pypi/shiboken6/6.12.0/json). A árvore instalada forneceu o RECORD e a lista de módulos nativos.

A captura atual está registrada como `B_PARTIAL` em `PYTHON_WHEEL_PROVENANCE.json`. A compilação local de homologação usou os arquivos instalados. Para preparar o próximo pacote distribuível, complete a captura com os 17 wheels originais, valide o ambiente offline e registre os resultados no manifesto de proveniência. O validador de classe A recusa o manifesto enquanto a prova estiver pendente.
