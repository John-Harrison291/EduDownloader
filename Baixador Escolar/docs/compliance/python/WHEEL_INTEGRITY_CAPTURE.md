# Integridade dos wheels de compilação

## Recaptura de 15 de dezembro de 2026

A candidata local usa CPython 3.14.11 x64. Foram substituídos pip 26.3.1, setuptools 84.2.1, cryptography 51.0.1, PySide6-Essentials e Shiboken6 6.12.1. Os 12 demais arquivos conservam os hashes anteriores. O inventário da captura A é `3B3C3A3F46F5039267041DA749A9E17B3F4E26D735434EA3CF9EB608B6A32DD9`. A conferência cobre tamanho, SHA-256 externo, METADATA e o RECORD interno de cada wheel antes da instalação. O pip isolado usa somente wheels com hash, sem índice, cache ou configuração externa. Pip check, ambiente e 16 imports passaram. Sem os arquivos, o resolvedor recusou a instalação. As capturas anteriores abaixo registram o histórico.

## Composição Qt Widgets de 11 de dezembro de 2026

O lock daquela data exigia 17 wheels Windows x64 para Python 3.14.6. Quinze identidades permanecem iguais à captura anterior. Os dois novos artefatos são PySide6-Essentials e Shiboken6 6.12.0. Tamanho, SHA-256 do wheel e SHA-256 de METADATA foram conferidos nos registros públicos de [PySide6-Essentials](https://pypi.org/pypi/pyside6-essentials/6.12.0/json) e [Shiboken6](https://pypi.org/pypi/shiboken6/6.12.0/json). A árvore instalada forneceu o RECORD e a lista de módulos nativos.

A captura inicial foi registrada como `B_PARTIAL` em `PYTHON_WHEEL_PROVENANCE.json`. A compilação local de homologação usou os arquivos instalados.

## Recaptura de 14 de dezembro de 2026

Classe A pelo validador do projeto. O PyPI forneceu os 17 wheels exatos, inclusive setuptools 84.0.0. O download usou `--no-deps --only-binary=:all: --require-hashes`. A instalação em venv novo usou o lock com `--no-index --no-cache-dir --find-links` e hashes obrigatórios. Passaram pip check, validate_build_environment.py, imports isolados dos 16 módulos de IMPORT_SMOKE_MODULES e Ruff 0.15.21. Em outro venv novo com apenas 16 wheels, a instalação recusou a ausência de setuptools. Só então foi feita a recaptura, com lock idêntico e validação do inventário contra os arquivos. Esse registro atesta identidade e instalação offline, sem certificar ausência de vulnerabilidades.
