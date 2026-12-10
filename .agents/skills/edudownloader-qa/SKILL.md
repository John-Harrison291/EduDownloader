---
name: edudownloader-qa
description: "Selecionar e executar regressões proporcionais do EduDownloader, incluindo testes de serviços, CustomTkinter, Qt Widgets e homologação visual."
---

# QA do EduDownloader

Leia o [AGENTS.md](../../../AGENTS.md). Identifique os caminhos alterados, seus consumidores e as invariantes que a mudança pode afetar. Em uma revisão, use o diff e a baseline acordada para delimitar a análise. Execute Python a partir de `Baixador Escolar/` e reutilize o ambiente isolado correspondente.

## Escolha dos testes

| Área | Módulos em `tests` |
| --- | --- |
| Entrada oficial, navegação e renderização Tk | `test_bootstrap`, `test_navigation`, `test_ui_fluency`, `test_ui_rendering`, `test_ui_lifecycle` |
| Downloads e ciclo da fila | `test_downloader`, `test_download_queue`, `test_download_queue_ui`, `test_downloader_job_lifecycle` |
| Arquivos e prévias | `test_files_ui`, `test_local_files`, `test_file_preview`, `test_file_content_previews` |
| Ferramentas | `test_pdf_tools`, `test_pdf_to_docx`, `test_pdf_word_ui`, `test_poster_tools`, `test_print_layout`, `test_media_tools`, `test_documents_tools` ao afetar o serviço correspondente |
| Persistência e componentes | `test_settings`, `test_settings_ui`, `test_tool_preferences`, `test_paths`, `test_component_updates`, `test_component_transactions` |
| Fundação Qt | `test_qt_isolation`, `test_qt_task_contracts`, `test_qt_foundation` |
| Composição e instalador | `test_build_pipeline`, `test_edition_builds`, `test_distribution`, `test_community_installer` |

No ambiente oficial, um recorte de Tk pode usar `python -B -m unittest tests.test_navigation tests.test_ui_fluency tests.test_ui_rendering -q`. Use Ruff e `git diff --check` quando pertinentes. Para Qt, use o ambiente separado e as dependências fixadas em [requirements-qt-demo.txt](../../../Baixador%20Escolar/requirements-qt-demo.txt). Em sessão de teste, use `QT_QPA_PLATFORM=offscreen` para o backend sem janela e `windows` para o backend nativo no Windows. Execute `python -B -m unittest tests.test_qt_isolation tests.test_qt_task_contracts tests.test_qt_foundation -v` e registre os backends testados.

O [runner público](../../../Baixador%20Escolar/run_test_suite.py) enumera `tests/test_*.py` e chama cada módulo em subprocesso. Os próprios testes de proveniência, avisos, wheels e candidato congelado podem criar commits sintéticos e clones locais. A [fixture Git](../../../Baixador%20Escolar/tests/git_fixture.py) valida a raiz temporária independente, sem remotes para o commit, e isola identidade e configuração. Antes de usar a suíte integral, verifique o recorte, os insumos e os efeitos. Distinga os efeitos da fixture de operações no Git do projeto e respeite as restrições expressas da tarefa. Se excluir casos, registre o motivo.

## Evidência

Use fixtures sintéticas e pastas temporárias separadas do perfil pessoal. Confira entradas originais, saída verificável, limpeza e recuperação quando aplicável. Em navegação, teste troca rápida, retorno, foco, seleção, rolagem e resultado de operação em página oculta. Para concorrência, verifique progresso, falha, cancelamento pendente e ativo, descarte de gerações antigas e fechamento com subprocessos.

Quando houver acesso à interface, verifique temas, teclado, contraste, texto ampliado, janela mínima, resize e trabalho em andamento. Registre leitor de tela e DPI real apenas quando exercitados. Teste automatizado, backend nativo e inspeção visual são evidências distintas. Entregue os comandos executados, ambientes, aprovações, falhas, skips, efeitos e limitações. Use a [fundação Qt](../../../Baixador%20Escolar/docs/GOAL_04_QT_WIDGETS_ARCHITECTURAL_FOUNDATION.md) para os cenários sintéticos.
