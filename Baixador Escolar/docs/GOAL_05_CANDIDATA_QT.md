# GOAL 05 — Campanha da candidata Qt

Este documento registra os ensaios da candidata e as limitações observadas naquela etapa. A [conclusão do GOAL 05.9](GOAL_05_9_CONCLUSAO.md) registra a composição oficial aprovada, a entrada de produção e a homologação posterior com os componentes reais.

## Reproduzir a execução de laboratório

No PowerShell, a partir da raiz do repositório e com o ambiente Qt do laboratório preparado, execute os comandos abaixo. A janela usa o perfil separado `EduDownloader-Laboratorio/DownloadsQt` e as preferências de janela `JanelaQt`.

```powershell
Set-Location 'Baixador Escolar'
$env:QT_QPA_PLATFORM = 'windows'
& '..\.qt-lab\python.exe' -E -s -B -m ui_qt.main
```

Em um ambiente dedicado novo, o arquivo `requirements-qt-candidate.txt` fixa as dependências Python e os hashes para CPython 3.14 x64 no Windows. A instalação nesse ambiente usa `python -m pip install --require-hashes --only-binary=:all: -r requirements-qt-candidate.txt`. Os componentes externos têm seus próprios contratos de aquisição e integridade. A área **Configurações → Componentes e atualizações** permite consultar o estado efetivo. A demonstração sintética e a galeria têm entradas próprias em `ui_qt.demo` e `ui_qt.gallery`.

### Importar um perfil anterior

Para homologar um perfil, use o JSON anterior e uma pasta de destino nova. A opção `--aparencia-ini` permite importar também o INI de uma sessão Qt anterior. A partir de `Baixador Escolar/`, o comando tem esta forma.

```powershell
& '..\.qt-lab\python.exe' -E -s -B -m ui_qt.main --perfil 'C:\Teste\PerfilQt' --importar-preferencias 'C:\Teste\Anterior\settings.json' --aparencia-ini 'C:\Teste\Anterior\JanelaQt.ini'
```

Nas próximas aberturas, informe apenas `--perfil` e o mesmo destino. O importador publica uma cópia separada após validar os arquivos. Tema e escala válidos do INI têm precedência, inclusive Sistema, 125% e 150%. O JSON fornece os valores históricos nas chaves restantes. O perfil anterior continua disponível para a entrada oficial. A propriedade e atualização de componentes têm verificação própria.

O spec `Qt-Experimento.spec` compõe um diretório de homologação com `frozen_qt_experiment.py` e a mesma função de despacho auxiliar do portátil. Para repetir o ensaio, indique diretórios temporários em `--distpath` e `--workpath` ao chamar PyInstaller no ambiente de build Qt.

## Situação e paridade das 17 interfaces

| Ficha | Interface | Operação disponível e evidência |
| --- | --- | --- |
| 01 | Início | Admite um link e encaminha para Downloads. Os quatro atalhos abrem ferramentas reais e a volta preserva o rascunho. O cabeçalho alterna o tema com um botão de 44 × 44. |
| 02 | Downloads | Pedido, formato, qualidade, destino e fila FIFO usam `DownloadService` e `DownloadQueue`. Admissão, estados terminais, cancelamento, repetição e resultado têm regressão. O proprietário confirmou os downloads externos, sem discriminar formatos. |
| 03 | Meus arquivos | Pasta, favoritos, busca, categorias, ordenação, seleção e ações por tipo usam `local_files`, `settings` e `FilePreviewService`. A tabela Model/View e o seletor compacto compartilham a projeção. Exercitados troca rápida, arquivo removido, encaminhamento e retorno com estado preservado. |
| 04 | Ferramentas | Catálogo dividido em PDF e documentos, imagens e impressão, áudio e vídeo. A grade adapta para quatro, duas ou uma coluna. Os oito cartões abrem a página persistente correspondente. |
| 05 | Configurações | Tema Sistema, Claro ou Escuro, seis escalas de 90% a 150%, movimento, restauração da aparência, pasta e acessos internos. Ensaios de perfil anterior e ilegível e da janela estreita com texto ampliado. |
| 06 | PDF para Word | Converte com `PdfToDocxService`, usa o OCR local conforme o documento, permite cancelar e abrir o resultado. O DOCX de texto digital foi inspecionado internamente. O OCR instalado com seus dados reais ainda requer ensaio prático. |
| 07 | Juntar PDFs | Admissão sem duplicar caminho, lista reordenável, prévia do item e união com `PdfToolsService.merge_pdfs`. Verificadas a ordem das páginas e a recusa de substituição de destino alterado. |
| 08 | Extrair páginas | Campo de intervalos, seleção visual de páginas, ordem e repetições intencionais, incluindo `2,2,1`. O PDF exportado foi relido e os testes de conteúdo conferiram a sequência. |
| 09 | Documentos para PDF | TXT usa o conversor local. DOCX e ODT usam `DocumentsConversionService` com LibreOffice validado. A campanha produziu o PDF de TXT e verificou a orientação para componente ausente. A cópia local de Office inspecionada tinha versão incompatível. |
| 10 | Imagens para PDF | Ordem, rotação por imagem, papel, orientação, margens, disposição e prévia da folha usam `image_preparation`, `print_layout` e `PdfToolsService`. A saída abriu como PDF com a paginação esperada. |
| 11 | PDF para imagens | Seleção de páginas, JPG/PNG, 150/300 DPI, previsão dos nomes e confirmação de exportação extensa. Exercitadas geração real em lote, cancelamento e preservação de resultados anteriores. |
| 12 | Criar pôster ou painel | `PosterService` calcula papel, orientação, grade, sobreposição e marcas de corte. A prévia situa a imagem nas folhas. A campanha gerou um painel de quatro páginas e testou sua geometria. |
| 13 | Extrair áudio de vídeo | Metadados pelo FFprobe, vídeo completo ou trecho, qualidade MP3, destino e progresso pelo serviço de mídia existente. FFmpeg e FFprobe verificados produziram áudio com a duração solicitada. |
| 14 | Componentes e atualizações | Consulta local ao entrar, estados, versões, origem e ações explícitas pelos serviços de componentes, atualização e aquisição. Travas de uso e raízes isoladas abrangem downloads, mídia, documentos e OCR. Fluxos de manutenção exercitados com fixtures. |
| 15 | Diagnóstico e suporte | Sondagem local de disponibilidade, resumo sanitizado e feedback com foco acessível. Os testes verificaram a ausência de caminhos pessoais no resumo. |
| 17 | Sobre o EduDownloader | Nome e versão efetivos do produto (3.0.0), crédito e acesso aos avisos e licenças locais. Verificado o acesso solicitado ao texto offline. |
| 19 | Abertura do aplicativo | Uma única janela apresenta o trabalho de preparação da fila enquanto necessário. Prontidão imediata, demorada, falha com acesso às demais ferramentas e fechamento durante a preparação têm cobertura. |

A navegação conserva as páginas, rascunhos, resultados e origem. Alt+Left percorre o histórico. Escape recolhe primeiro o menu expandido e depois retorna à origem contextual. Um segundo encaminhamento do mesmo arquivo preserva a preparação existente. Um arquivo diferente pede confirmação quando há trabalho a substituir. As conclusões de operações em páginas ocultas respeitam a preferência de notificações.

## Referência visual e acessibilidade

As fichas foram confrontadas individualmente com a exportação local `EduDownloader-UI-Lab/EduDownloader para Professores/src` e com a especificação do produto. A comparação privada de 17 fichas identifica as linhas de `App.tsx` e `index.css`, explica cada adaptação e apresenta as capturas em par. A identidade usa EduDownloader Blue, Nunito Sans local, navegação lateral, títulos, ícones e superfícies do Design System. A candidata incorpora as prévias e as opções de preparação que já existiam no produto.

A inspeção revelou truncamento na abertura e na orientação do conversor, seleção pouco visível em **Todos** e retorno de foco inadequado em Diagnóstico. Os quatro pontos foram corrigidos e reinspecionados. O catálogo recebeu cartões com finalidade visível e organização em quatro, três e uma ferramenta por grupo. O cabeçalho usa o tema efetivo para decidir entre sol e lua, inclusive em Sistema. Testes exercitaram teclado, foco, movimento reduzido, as seis escalas e redimensionamento. A captura ampliada usa texto a 150% e DPR 1. A homologação com DPI físico adicional, Narrador, alto contraste do Windows e uso por professores em hardware escolar continua pendente.

## Arquitetura, integridade e revisões independentes

A composição funcional monta uma sessão e páginas persistentes. Serviços fazem I/O, prévias e conversão em workers. A UI recebe resultados referentes à seleção ou operação atual. A biblioteca limita o cache a 32 itens e 16 MiB. A saída das ferramentas passa por preparação na pasta de destino, validação das identidades e publicação. O encerramento solicita cancelamento, aguarda os executores e recolhe os subprocessos. Os testes de isolamento verificam as importações permitidas por adaptador, a independência da galeria e a composição do staging oficial.

| Especialidade | Achado, efeito e tratamento |
| --- | --- |
| Revisão funcional | Três achados de gravidade média. Reencaminhar a mesma fonte podia perder trabalho, Escape disputava dois atalhos e a conclusão fora da página podia passar despercebida. Corrigidos a comparação de identidade, o tratamento de Escape e a entrega de avisos. Regressões cobrem as transições. |
| Arquitetura e migração | Revisão das fronteiras Qt/Tk, da recuperação da fila, das dependências e da preparação de serviços fora da interface. A entrada Qt possui perfil próprio e importa os serviços pelos adaptadores. O teste percorre o grafo da demonstração e da galeria para detectar dependência da candidata. |
| Desempenho | O custo da fila concentra-se na criação simultânea de muitos cartões. As atualizações usuais são incrementais. Para a biblioteca extensa foi adotado Model/View com projeção em worker. As medições e seus limites constam abaixo. |
| Segurança e distribuição | Três achados altos. A conversão e a prévia Office podiam usar a raiz de travas do produto, a seleção de Office gerenciado podia divergir da autoridade do catálogo e o rollback de um lote podia disputar um destino alterado por terceiros. Corrigidos o encaminhamento da raiz, a validação do componente e a preservação do arquivo e da cópia recuperável. Os testes usam diretórios temporários. |
| UX e acessibilidade Qt | Comparação das 17 fichas, reinspeção das correções, das duas aparências e dos recortes estreitos. A indicação de prévia indisponível para TXT aparece inteira nos dois temas e a ação de conversão permanece disponível. As seis pranchas e as 54 referências locais da comparação final foram verificadas. |

Para localizar os pontos revisados nesta candidata, as linhas abaixo são relativas a `Baixador Escolar/`.

| Revisão | Pontos de inspeção |
| --- | --- |
| Funcional | `ui_qt/main_window.py:296` e `:304` para conclusão e Escape, `ui_qt/functional/tools_page.py:459` para encaminhamento |
| Arquitetura | `ui_qt/functional/session.py:103` para a fila e `tests/test_qt_isolation.py:43` para os adaptadores |
| Desempenho | `ui_qt/functional/queue_view.py:158` e `:208` para atualização e montagem da fila, `ui_qt/functional/library.py:487` para projeção |
| Segurança | `documents_tools.py:1417` para o processo e suas travas, `libreoffice_managed.py:463` para a origem autorizada e `ui_qt/functional/tools_publication.py:114` para recuperação do lote |
| UX | `ui_qt/functional/startup.py:12` para a abertura, `ui_qt/functional/internal_pages.py:76` para o conteúdo ampliado e `ui_qt/functional/tools_widgets.py:128` para o catálogo |

As ferramentas reutilizam as mesmas regras de conteúdo, seleção de páginas, dimensões, qualidade, cancelamento e geração de arquivo dos serviços legados. Um diagnóstico do teste de PDF truncado mediu 14,25 s só na importação fria de `pypdfium2_raw` neste executor. A validação estrutural usa pypdf. A carga do PDFium passou para a operação que usa renderização ou geometria nativa. A trava global de acesso ao PDFium cobre as mesmas operações e seus finalizadores. O teste original de rejeição, com limite de 10 s em um processo novo, passou em 0,895 s.

## Campanha de testes

Ambiente Windows 11 x64, build 26300, CPython 3.14.6 e Qt 6.12.0. Os testes Qt usaram os backends `offscreen` e `windows`, diretórios temporários, serviços reais para arquivos e substitutos controlados para falhas, rede e instalação. O teste de mídia recebeu o par FFmpeg/FFprobe 8.1.2 em cópia isolada. Tamanho e SHA-256 foram confrontados com o manifesto local antes do uso.

| Grupo | Resultado | O que cobre |
| --- | --- | --- |
| Candidata Qt, por backend | Rodada final completa, 82 de 82 em offscreen e 82 de 82 em Windows, sem falhas, skips ou timeouts | 4 da candidata, 5 da biblioteca, 8 da janela, 8 das áreas internas, 12 das ferramentas, 7 de downloads, 5 de isolamento, 14 de design, 11 de contratos e 8 da fundação. |
| Serviços de PDF, documentos, imagens, pôster, mídia e prévias | 239 casos. Após os retestes, 236 aprovados e 3 skips de plataforma | Seis casos de mídia foram reexecutados com o par real. O caso do PDF truncado passou com o limite original. Os três skips envolvem links ou semântica POSIX de renomeação. |
| Regressão após adiar a carga do PDFium | 138 casos, 137 aprovados e um skip de hard link | PDF, OCR, prévias, Word e pôster. A importação fria de `pdf_tools` caiu de 15,08 s para 1,25 s no ensaio isolado. |
| Regressão da composição vigente | 156 casos, 151 aprovados e 5 skips | Bootstrap Tk, abertura, fila, prévias, seleção e controles de ciclo de vida. |
| Preferências e manutenção | 66 de 66 aprovados. Outro agrupamento de 71 terminou com 70 aprovados e um skip de link simbólico | Configurações, sondagens Windows, gerenciador, transações, atualizações, Office e documentos. Há sobreposição entre os agrupamentos. |
| Distribuição em diretórios temporários | 4 casos aprovados | Staging estático, despacho de manutenção da entrada congelada e remoção de dados/componentes em fixtures. |
| Verificações adicionais | Revisor de segurança, 7 de 7. Entrada real `ui_qt.main` no backend Windows encerrou com código zero. | Na entrada real, somente o caminho de dados e o INI foram redirecionados para um diretório temporário. A fila iniciou, oito ferramentas ficaram disponíveis e os workers encerraram. |

As primeiras rodadas revelaram falhas de espera por exposição da janela no ensaio nativo, disputas de foco, e uma barra horizontal transitória em Configurações com texto ampliado. As correções incluíram observar o identificador da janela atual no teste, encerrar os temporizadores de ensaio e dimensionar o conteúdo pela largura efetiva da área de rolagem. Após os ajustes, os 16 casos de janela e áreas internas passaram em ambos os backends. Durante a preparação da evidência houve um timeout de prévia e uma falha do caminho temporário usado pelo FFmpeg para montar o vídeo. A campanha nativa final completou os dois passos e registrou o fechamento dos workers. Os grupos da tabela se sobrepõem e os mesmos casos Qt são executados em dois backends.

O roteiro das oito ferramentas partiu de arquivos sintéticos. A validação reabriu as saídas e registrou o SHA-256 em `evidencias.json`.

| Arquivo | Resultado da verificação |
| --- | --- |
| PDF para Word.docx | Texto da amostra presente no XML do documento |
| Juntar PDFs.pdf | Quatro páginas |
| Extrair páginas.pdf | Duas páginas |
| Documentos para PDF.pdf | Uma página a partir do TXT |
| Imagens para PDF.pdf | Uma página |
| Roteiro de campo-pagina-001.png | PNG decodificado, 1240 × 1755 pixels |
| Criar pôster ou painel.pdf | Quatro páginas |
| Extrair áudio de vídeo.mp3 | MP3 de 2,00 s medido por FFprobe |

## Desempenho e limites das medições

Ensaios locais com DPR 1 a 96 DPI. **Latência lógica** é o tempo até a mudança de estado retornar. **Primeira pintura** é o início do processamento de pintura observado pelo Qt. A apresentação efetiva pelo compositor do Windows exige instrumentação própria. Os dados abaixo são de uma máquina e não estabelecem um limite garantido para computadores escolares.

| Cenário | Amostras | Lógica p95 | Primeira pintura p95 |
| --- | ---: | ---: | ---: |
| Navegação com biblioteca de 10.000 registros | 250 | 20,909 ms | 34,797 ms |
| Alternância de tema | 24 | 4,255 ms | 60,828 ms |
| Navegação durante exportação de 20 PNGs | 83 | 9,805 ms | 14,862 ms |

A exportação durou 4,043 s, consumiu 5,422 s de CPU de processo e produziu 1.288.461 bytes. A memória privada amostrada passou de 99,08 a 128,18 MiB. O pico foi de sete threads Python e o fim do ensaio tinha uma. Encerrar após a carga levou 16,094 ms, com os workers encerrados. A construção até prontidão, com os módulos já importados, levou 792,34 ms. A primeira projeção com primeira prévia fria de uma biblioteca extensa levou 11,529 s fora da thread gráfica. Essa série foi coletada antes do ajuste da carga do PDFium. O ensaio de rejeição de PDF acima mede o efeito isolado desse ajuste.

A projeção por data para 100, 1.000 e 10.000 registros levou, respectivamente, medianas de 0,753, 21,992 e 100,601 ms. Com a busca “MATEMÁTICA”, as medianas foram 0,812, 15,429 e 50,819 ms. As entradas de volume são metadados sintéticos e os ensaios de prévia usam arquivos reais descartáveis.

A fila foi medida em janela de 704 × 480, com cinco repetições e 50 atualizações por série. Para uma linha, montagem mediana de 5,270 ms, primeira pintura em 9,245 ms e 19 widgets descendentes. Para 100 linhas simultâneas, montagem mediana de 253,035 ms, primeira pintura em 467,108 ms e 910 descendentes. Uma alteração em uma fila de 100 custou 1,175 ms no p95 e reaplicar o mesmo estado custou 0,113 ms. A medida histórica de 333,33 ms também se referia à construção em massa. A admissão habitual cria uma linha por interação. Preservou-se a fila aprovada, registrando a recuperação de filas grandes como ponto de atenção.

## Evidência privada e reprodução

A pasta privada da entrega contém 48 PNGs do cliente da janela Windows exposta. São 34 capturas das 17 fichas em claro e escuro, seis de Meus arquivos, Pôster e Configurações a 150% em 1280 × 720 e 520 × 600, e oito dos estados de resultado. A pasta `Resultados` contém os oito arquivos da tabela. O HTML `Comparacao visual.html` reúne as fichas e seis pranchas locais. Os arquivos de referência privados e as evidências volumosas ficam fora do Git.

O vídeo `Percurso da candidata.mp4` mostra a abertura, navegação, alternância de tema, prévias, oito conversões, feedback, áreas internas e redimensionamento. O roteiro encerra a janela e registra o estado dos workers no manifesto. O MP4 reúne 319 amostras temporizadas de `QWidget.grab()` em uma janela real, com duração de 86,96 s e resolução de 1280 × 720, confirmadas com FFprobe. O método registra somente a área cliente e os materiais sintéticos. As medidas de latência vêm dos ensaios instrumentados.

Para reproduzir em uma nova pasta privada fora do repositório, a partir de `Baixador Escolar`, forneça o diretório do par FFmpeg e FFprobe aprovado. O roteiro verifica os binários e prepara um perfil descartável.

```powershell
$env:QT_QPA_PLATFORM = 'windows'
& '..\.qt-lab\python.exe' -E -s -B -m tests.capture_qt_candidate $pastaPrivadaNova $pastaDoParVerificado --video
```

## Avaliação da substituição e riscos de distribuição

A cadeia vigente de fontes é `main.py → bootstrap.py → ApplicationFactory`. No portátil, `frozen_community.py` despacha `--verify-download-attachment`, `--setup-component-updates`, `--uninstall-user-components` e `--uninstall-user-data` antes da criação da janela. Esses contratos, a recuperação da fila, a resolução de caminhos, os identificadores persistentes e a coleta de processos fazem parte de uma futura comutação.

O censo estático de 64 módulos no staging oficial identificou 18 consumidores diretos de Tk. São `app`, `app_factory`, `bootstrap`, `frozen_community`, `image_drag`, `pdf_preview_ui`, `ui_design`, `ui_feedback`, `ui_files_layout`, `ui_lifecycle`, `ui_motion`, `ui_notifications`, `ui_pages`, `ui_resize_cover`, `ui_scroll`, `ui_settings_layout`, `ui_start` e `ui_transitions`. Há um consumidor indireto, `main`, um hook específico, `pyi_rth_edudownloader_tk`, e 44 módulos sem esse vínculo no censo. A análise estática foi complementada pelos testes de importação, staging, despacho e pela execução de ambas as composições.

As preferências compartilháveis usam o formato JSON histórico em uma raiz de laboratório, incluindo as escolhas das ferramentas e favoritos. As extensões de aparência Qt também usam o INI da janela para as seis escalas. A fusão de preferências tem trava no processo. Antes da eventual troca será necessário decidir como importar essas extensões e validar uma migração reversível em cópias de perfis anteriores, incluindo configurações ilegíveis. A versão distribuída e o pacote vigente usam a composição CustomTkinter.

| Área pendente | Evidência necessária para decidir a troca |
| --- | --- |
| Documentos e OCR | Converter DOCX e ODT com o LibreOffice aprovado e um PDF escaneado com o runtime e dados OCR reais no perfil isolado. Conferir o resultado com amostras autorizadas. |
| Componentes e manutenção | Executar aquisição, instalação, atualização, recuperação e desinstalação no ambiente de homologação apropriado. Conferir integridade, bloqueios durante uso e retorno após reinício. |
| Acessibilidade e desempenho | Uso por teclado e leitor de tela com professor, alto contraste e DPI físico, monitor modesto e apresentação da primeira pintura pelo compositor. Repetir cenário de fila extensa e primeira prévia fria. |
| Empacotamento | Inventariar DLLs, plugins de plataforma, traduções, shiboken e PySide6 Essentials. Conferir avisos e licenças, Nunito Sans, ativos gráficos e direitos de redistribuição. A marca validada para uso local requer autorização para distribuição. |
| Composição da janela | A janela funcional tem cinco destinos principais e 16 rotas, além da abertura. A fundação sintética e a galeria usam entradas de laboratório separadas. |
| Segurança e privacidade | Preservar a autoridade do manifesto, os contratos de saída exclusiva, transações e raízes por perfil. Conferir o conjunto final no pacote e testar upgrade, rollback e manutenção reais antes da comutação. |

## Inventário e estado do Git na campanha anterior à auditoria

A base conferida foi `main` em `8f1162bd99850a3cbed6c82909ea0bcb24ac1c8a`, igual à referência local `origin/main`. A árvore já continha o trabalho do 05.2. O estado final contra essa base tem **25 arquivos rastreados modificados e 30 arquivos locais novos**, incluindo o material preexistente. A área de staging está vazia. O inventário por caminho está no arquivo privado `git-status-final.txt`.

| Área | Arquivos ou grupos alterados |
| --- | --- |
| Janela e Design System | `ui_qt/appearance.py`, `demo.py`, `icons.py`, `main.py`, `main_window.py`, `shell.py`, `sidebar.py` e `style.py` |
| Composição funcional | `ui_qt/functional/` reúne Início, Downloads e sessão, abertura, biblioteca e serviços, catálogo, formulários, prévias, publicação e execução, preferências e manutenção |
| Contratos de serviços | `component_updates.py`, `documents_component.py`, `documents_tools.py`, `download_queue.py`, `file_preview.py`, `file_publication.py`, `libreoffice_managed.py`, `pdf_ocr_runtime.py`, `pdf_to_docx.py`, `pdf_tools.py`, `pdfium_access.py` e `video_preview.py` |
| Ensaios e capturas | `tests/capture_qt_{shell,downloads,candidate}.py`, `test_edition_builds.py` e `test_qt_{candidate,downloads,internal,isolation,library,main_window,tools}.py` |
| Dependências e registros | `requirements-qt-candidate.txt`, relatório do 05.2, este relatório e `ROADMAP.md` |

Na data desses ensaios, a candidata estava disponível para avaliação local e a substituição da entrada aguardava a decisão do proprietário.

[Mapa normativo das telas](GOAL_05_SCREEN_MAPPING.md) · [Especificação mestre](GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md) · [Matriz de migração](GOAL_04_MATRIZ_DE_MIGRACAO.md) · [Registro de Início e Downloads](GOAL_05_2_INICIO_DOWNLOADS_QT.md)
