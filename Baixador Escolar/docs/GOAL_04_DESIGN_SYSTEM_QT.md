# GOAL 04 · Design System Qt

**GOAL 04 concluído. O proprietário aprovou o Design System e os refinamentos após utilizar a galeria. Durante sua homologação prática, não observou travamentos.** Recorte histórico 06.1, sobre `45a2d688daa84dfb86cb2ef73a9b526b8d7b19c8`, em 10/12/2026. A galeria usa amostras sintéticas. A entrada do produto segue o fluxo CustomTkinter.

## Abrir e experimentar

Nesta máquina, a partir da raiz do repositório, o ambiente privado e reutilizável abre a janela com o seguinte comando de PowerShell.

```powershell
Set-Location 'Baixador Escolar'
$env:QT_QPA_PLATFORM = 'windows'
& '..\.qt-lab\pythonw.exe' -E -s -B -m ui_qt.gallery
```

O laboratório temporário estava disponível. Copiamos o runtime portátil e os pacotes já instalados para `.qt-lab/`, ignorado pelo Git. O interpretador e os plugins Qt são resolvidos ali. Conferimos o executável por SHA-256 e 2.545 arquivos de PySide6 Essentials e Shiboken contra seus registros de instalação. Os dois pacotes têm versão 6.12.0. O comando ignora variáveis Python e pacotes do usuário. A cópia dispensa download, reinstalação, ativação e mudanças globais.

Na pasta `Baixador Escolar`, com o ambiente Qt da [fundação](GOAL_04_QT_WIDGETS_ARCHITECTURAL_FOUNDATION.md#abrir-a-demonstração) ativado, execute:

```powershell
python -B -m ui_qt.gallery
```

Para avaliar a marca a partir da exportação irmã, forneça o arquivo local. O executor confere o SHA-256 antes de decodificar a imagem e mantém suas proporções.

```powershell
python -B -m ui_qt.gallery --marca-local "../../EduDownloader-UI-Lab/EduDownloader para Professores/src/assets/edudownloader-logo.png"
```

Em **Controles**, alterne Sistema, Claro e Escuro, experimente as seis escalas e navegue por Tab. Limpe o nome e acione **Salvar exemplo** para ver o erro e o foco. Em **Arquivos**, use o teclado, arraste uma amostra da lista ou abra o seletor e cancele por Escape. Em **Feedback**, alterne o progresso indeterminado e abra os detalhes. Reduza a janela a 420×320, maximize e restaure. Para experimentar uma fila em andamento nas quatro páginas da fundação, execute `python -B -m ui_qt.demo` em outro processo.

## Verificação complementar após a aprovação preliminar

**Controles.** O indicador de checkbox e rádio media 14 px tanto a 100% quanto a 150%. Agora mede 17 e 25 px, respectivamente, com linhas clicáveis de 36 e 44 px de altura em toda a largura. O foco tem recuo próprio. O estado parcial, a marca, o hover, o pressionamento e a exclusividade continuam associados aos controles Qt. O progresso determinado usa trilho plano e arredondado de 8 px. O indeterminado usa o mecanismo de animação de Fusion e conserva o rótulo com movimento reduzido. Listas e tabelas têm recuo de leitura, linhas de pelo menos 44 px, cabeçalhos alinhados aos dados, seleção com faixa de 3 px e foco na célula.

**Ícones.** Informação, pasta e documento usam três desenhos geométricos originais com a mesma grade de 20 unidades e tinta da paleta. Os ícones são rasterizados sobre fundo transparente no DPR solicitado. Avaliamos também os pictogramas do Qt e a coleção Lucide. A última exige os avisos ISC e, para os desenhos derivados do Feather, MIT. Os três desenhos locais dispensam ativos externos e dependência gráfica adicional. A marca permanece separada. [Licença do Lucide](https://lucide.dev/license) · [API de ícones do Qt](https://doc.qt.io/qt-6/qstyle.html#standardIcon)

**Revisões.** O `qt-ux-reviewer` mediu a região de clique e identificou o recuo insuficiente do foco e dos títulos da tabela. O `reviewer` detectou fundo não inicializado nos pixmaps e tinta ilegível no botão selecionado. Corrigimos ambos e testamos transparência, estabilidade e cor em DPR 1, 1,5 e 2. A inspeção visual foi feita nos recortes nativos, em tela a 96 DPI. [Opções a 150%](galeria-qt/refinamentos/opcoes-150.png) · [Andamento escuro](galeria-qt/refinamentos/andamento-escuro.png) · [Lista](galeria-qt/refinamentos/lista-clara.png) · [Tabela](galeria-qt/refinamentos/tabela-escura.png) · [Ajuda](galeria-qt/refinamentos/icone-ajuda.png) · [Pasta](galeria-qt/refinamentos/icone-pasta.png)

**Desempenho.** O `performance-auditor` comparou a entrega preliminar e o refinamento em quatro processos intercalados, na ordem A/B/B/A, com 12 alternâncias por condição, janela 960×640 e backend offscreen a 96 DPI. Na galeria, 12 trocas de tema geravam 96 eventos `StyleChange` nos oito avisos ocultos. A pintura local eliminou os 96 eventos. Os pedidos de layout em 12 trocas de escala continuaram em 240. O cache guarda uma fonte por papel da escala ativa e devolve cópias independentes. Um ensaio intermediário encontrou cerca de 636 chamadas a uma nova sobrecarga global de `pixelMetric` por troca de escala na fundação. A geometria final usa apenas o caminho dos controles de escolha.

| Medida da galeria, intervalo das duas passagens | Preliminar | Refinada |
|---|---:|---:|
| p95 até início da pintura do cabeçalho ao trocar tema | 16,10–21,46 ms | 12,35–15,49 ms |
| p95 até início da pintura do cabeçalho ao trocar escala | 17,98–34,83 ms | 13,39–23,08 ms |
| CPU por troca de tema | 16,93 ms | 13,02–15,62 ms |
| CPU por troca de escala | 32,55–33,85 ms | 29,95–35,16 ms |

Na fundação, o p95 de escala até pintura foi de 11,88–12,24 para 8,88–16,79 ms, e a CPU por troca foi de 16,93–20,83 para 14,32–20,83 ms. Uma passagem refinada apresentou pico de p95 de 41,90 ms no tema. Os pedidos de layout por 12 escalas permaneceram em 156. As duas árvores preservaram as instâncias e não houve pintura observada de widgets ocultos. A propagação nativa da fonte e o recálculo de geometria continuam necessários. Os dados curtos deixam inconclusivo o efeito geral sobre CPU de escala e p95 da fundação.

**CustomTkinter.** O teste original `tests.test_navigation.NavigationTests.test_real_scrollable_shell_all_routes_themes_and_subtools` excedeu os mesmos 120 s em duas execuções sequenciais. O unittest mediu 120,527 s na baseline limpa exportada de `45a2d688` e 120,306 s na árvore atual. Usamos o mesmo CPython 3.14.6 x64, os mesmos pacotes, perfis sintéticos vazios equivalentes e o mesmo comando. O teste e quatro módulos relevantes foram conferidos entre as árvores. As duas registraram fallback para `circle_shapes`. Isso reproduz o sintoma preexistente neste ambiente. Uma execução por árvore não permite atribuir sua causa ao fallback.

**Validação.** O recorte de isolamento, tarefas, fundação e Design System passou nos dois backends sequenciais, com 36 testes em offscreen (10,611 s) e 36 no Windows (23,097 s), sem skips. Na investigação intermediária, identificamos sondas que mediam a geometria antes da entrega da nova fonte; elas passaram a aguardar a condição observada. Uma execução concorrente excedeu o prazo do teste de encerramento da fundação. O reteste final usou os prazos originais e backends sequenciais. Para reproduzir os seis recortes, use `python -B -m tests.capture_qt_gallery docs/galeria-qt/refinamentos --refinamentos` no ambiente Qt e backend Windows.

## Registro da entrega preliminar

As seções abaixo preservam a arquitetura, os resultados, os hashes e as seis capturas apresentados na primeira revisão. O refinamento acima atualiza a pintura dos avisos, os componentes de seleção e os ícones.

### Arquitetura e componentes

O [manifesto aprovado](GOAL_05_DESIGN_TOKENS.json) é lido uma vez por processo. A seção `aprovado` fornece papéis e temas. As medidas de referência e os pesos vêm de `observado_css`. O controlador compartilhado em [appearance.py](../ui_qt/appearance.py) projeta as cores em `QPalette` e converte as medidas tipográficas em pontos antes de aplicar a escala interna. Sistema acompanha `colorSchemeChanged`, com paleta clara quando o backend informa esquema desconhecido. A preferência histórica da fundação continua legível e o padrão é 100%.

[DesignStyle](../ui_qt/style.py) estende Fusion para dimensões mínimas, botões, campos, setas, indicadores de seleção e foco. Os widgets Qt continuam responsáveis pelo teclado, pela acessibilidade e pelos estados. [Os componentes](../ui_qt/components.py) reúnem botões primário, secundário e de ícone, campos rotulados, seções, cartões informativo e acionável, área de arquivos com seletor e drop, estados, progresso, mensagens, lista/tabela, resultado e vazio. As notificações usam cor e texto. O QSS fica localizado na mensagem semântica. O progresso indeterminado conserva o rótulo e suprime a parte animada quando o Windows solicita movimento reduzido.

[A composição da galeria](../ui_qt/gallery_window.py) conecta os sinais às ações sintéticas. A janela nativa tem três grupos persistentes, rolagem e disposição em uma ou duas colunas conforme largura útil e fonte. Uma troca de tema ou escala preserva widgets, campos e seleção. O seletor modal valida a escolha entre as duas amostras conhecidas. Um drop externo não abre arquivos. As preferências da galeria vivem apenas em memória.

## Figma Make e recursos

Conferimos `src/App.tsx`, `src/index.css`, o logo e o favicon na exportação extraída. Os quatro SHA-256 correspondem a `export_extraido_sha256` no manifesto. O ZIP original segue sem reconferência. A hierarquia de título/seção/corpo, os cartões com raio 14, controles com raio 9, alturas de referência de 36/44 e superfícies claras e escuras orientam a adaptação. Os estados usam as cores normativas e foco opaco. A galeria serve à comparação dos componentes das [17 fichas](GOAL_05_SCREEN_MAPPING.md). Não houve comparação pixel a pixel de telas completas.

| Recurso | Origem e condições |
|---|---|
| Nunito Sans variável | Revisão `058bd7a2f33d6ad5ef1df985b3db403622016a8c`, versão interna 3.101. TTF original de 571.240 bytes, SHA-256 `f934d7142fb4784bf828da485b7dcbd90c0c80d514e9d49a5da0ed3a1ae2491d`. [Revisão da família](https://github.com/googlefonts/NunitoSans/tree/058bd7a2f33d6ad5ef1df985b3db403622016a8c) |
| Licença da fonte | SIL Open Font License 1.1. Copyright 2016 The Nunito Sans Project Authors. O aviso e a licença integral acompanham a fonte. Arquivo OFL de 4.393 bytes, SHA-256 `efbb0c9e864cef973982d9a17567e6be5c3d1759695574586f3f18c7ecca064b`. [Licença original local](../ui_qt/fonts/OFL.txt) |
| Registro e pesos | `QFontDatabase.addApplicationFont` registra Nunito Sans no processo. A fonte possui eixo wght 200–1000. `QRawFont` confirmou 500, 700 e 800 e suporte a 26 letras acentuadas e cedilhas maiúsculas/minúsculas. O teste de ausência confirmou diagnóstico e fallback. Todo o carregamento é local. |
| Ícones e indicadores | Ações de arquivo, abertura e informação usam `QStyle.standardIcon` do runtime. Setas, checks e anéis são primitivas desenhadas pelo estilo local. A galeria usa PySide6 Essentials e Shiboken 6.12.0 do ambiente experimental. A revisão de licenças Qt e de seus terceiros para um pacote público depende da composição efetivamente distribuída. |
| Marca | O PNG aprovado tem SHA-256 `db4fffe71b13925bbe2a466e713a270da5ccd847757402a5e6e6d569cb049078`. O logo da interface vigente possui outro hash. O modo local opcional lê o original indicado pelo proprietário. Os gráficos externos e os SVG do TSX ficam fora da árvore pública e das capturas desta entrega até comprovação dos direitos. |

## Revisões independentes e correções

Os cinco especialistas atuaram com herança da sessão e sem override. A interface de delegação expôs os papéis, mas não a variante exata do modelo nem o nível de raciocínio efetivo.

| Especialista | Evidência e decisão |
|---|---|
| architecture-reviewer | Identificou a possibilidade de iniciar em 90% pelo primeiro item da lista e a restauração indevida da paleta Fusion no modo Sistema. As duas janelas usam a mesma projeção, com 100% explícito e compatibilidade dos textos persistidos. |
| qt-ux-reviewer | O contorno decorativo sobre cartão alcançava apenas 1,27:1 no claro e 1,53:1 no escuro. Controles passaram a usar contorno funcional e foco distinto da seleção. Inspeção das seis capturas confirmou legibilidade. O cartão de vazio em Arquivos foi vinculado à escolha de uma amostra e ganhou orientação aplicável. |
| performance-auditor | Reproduziu callback para um rótulo destruído e salto de rolagem após resize de 5 px. O receptor agora pertence ao QLabel. O layout só muda de direção ao cruzar o limiar e o resize preserva a leitura. Ambos os casos foram retestados. |
| security-reviewer | Conferiu os bytes de fonte/licença e os quatro hashes do laboratório. Identificou conversão de finais de linha no checkout. Atributo Git preserva os bytes do OFL. O staging oficial seleciona os recursos explicitamente. |
| reviewer | Reproduziu paleta e tipografia antigas em filhos de cartões estilizados, foco fora da área visível e seleção de lista fora da viewport. A pintura de cartões passou ao QPainter, o foco e a linha corrente acompanham a rolagem. O diálogo ganhou ações em português. Testes verificam ciclos claro/escuro, glifos reais, cancelamento, aceite, erro e seleção. |

## Contraste e inspeção visual

No backend Windows, capturamos o cliente exposto por `QScreen.grabWindow(winId)` e conferimos um pixel do cabeçalho contra o tema antes de salvar. Tela 1366×768, janela 1280×720, DPR 1 e 96 DPI. As quatro capturas de Controles mostram o foco no nome do material. A 150%, o texto cresce nos cabeçalhos e nos controles e a rolagem dá acesso ao conteúdo. Nos exemplos de arquivo e feedback, seleção, status e ações têm representação textual. A inspeção é distinta da homologação pessoal e de ensaio com tecnologia assistiva.

| Pares conferidos na renderização | Claro | Escuro |
|---|---:|---:|
| Texto sobre botão primário / anel interno sobre primária | 5,37:1 | 7,40:1 |
| Contorno funcional sobre superfície | 5,54:1 | 7,80:1 |
| Mensagem informativa | 4,89:1 | 5,50:1 |
| Sucesso | 5,31:1 | 7,23:1 |
| Atenção | 4,94:1 | 8,33:1 |
| Erro | 5,28:1 | 6,89:1 |

O teste procura a cor de primeiro plano em pixels reais das mensagens e mede o fundo pintado pelo widget. O anel do botão focado é amostrado entre a borda e o rótulo. No cabeçalho, um segundo contorno claro dá contraste contra o menu azul.

| Captura Windows | SHA-256 |
|---|---|
| [Claro 100%](galeria-qt/claro-100.png) | `3a1b3061851382e0d83f555ecf2a00ae897ce4109478b5bdac0747c8cc026818` |
| [Claro 150%](galeria-qt/claro-150.png) | `2634793543eaa59767a016721164ae342fa58d89c12030a29bd785a3e80d8510` |
| [Escuro 100%](galeria-qt/escuro-100.png) | `73f086d02514d5fbdeb5d2ab762f2b262bc33b8841953c0c6e6a9659fd4fc176` |
| [Escuro 150%](galeria-qt/escuro-150.png) | `06b0453fbe6f70dd8ea7cbc7aa8c0590d83eeaf828633965382b6f7c1b836559` |
| [Feedback escuro](galeria-qt/feedback-escuro.png) | `84442b3912ee376eafde4241ae2340b6d4b72b5f4b608b38a0c21c336ffa6af9` |
| [Arquivos claro](galeria-qt/arquivos-claro.png) | `f0be8d5c05de74f2cd0e8ec9ac67785b283f3cc2dfb920914668456aff13d065` |

## Medições desta árvore de trabalho

Intel Core i3-10110U, Windows build 26300, CPython 3.14.6 x64, Qt 6.12.0, offscreen a 96 DPI. Em dois processos, o auditor executou 30 mudanças de tema, 30 de escala e 30 redimensionamentos por processo, com 960×640 e 760×640. O filtro no cabeçalho observou 90 eventos de pintura por processo. As mesmas 142 instâncias atravessaram as ações. Os tempos de pintura terminam na entrada do evento Qt. A apresentação pelo compositor e a varredura do monitor exigem outro método.

| Medida | Processo A | Processo B |
|---|---:|---:|
| p95 lógico tema / escala / resize | 5,12 / 2,53 / 7,84 ms | 4,92 / 3,59 / 9,35 ms |
| p95 até pintura do cabeçalho, mesma ordem | 21,05 / 25,90 / 17,15 ms | 21,58 / 21,42 / 16,29 ms |
| CPU ativa, % de um núcleo | 52,82% em 4,50 s | 51,02% em 4,93 s |
| CPU ociosa, amostra de 1,5 s | 0% | 0% |
| Memória privada inicial → final | 31,87 → 32,32 MiB | 31,87 → 32,32 MiB |
| Entrada do script → primeira pintura, incluindo imports | 3,78 s | 1,45 s |

Na fundação, uma comparação da baseline e do candidato, com a mesma carga, preservou 178 widgets em cada versão. Na primeira passagem, o p95 até pintura ao trocar escala passou de 10,40 para 16,89 ms e a CPU ativa de 11,84% para 31,87% de um núcleo. Em ordem inversa, foram 5,18 para 10,27 ms e 19,24% para 25,19%. O desenho e a escala têm custo mensurável. A carga concorrente variou e o ensaio é curto. Os resultados históricos da Commercial estão no documento original.

## Testes, arquivos e aceite pendente

No ambiente Qt isolado, a partir de `Baixador Escolar`, executamos o seguinte recorte em `QT_QPA_PLATFORM=offscreen` e `QT_QPA_PLATFORM=windows`:

```powershell
python -B -m unittest tests.test_qt_isolation tests.test_qt_task_contracts tests.test_qt_foundation tests.test_qt_design -q
```

Em cada backend, 32 testes passaram, sem skips. Cobertura de manifesto e pixels, registro da fonte e fallback, temas, seis escalas, estados, janela mínima, teclado, seleção, diálogo, movimento reduzido, preservação de instâncias, minimização, maximização, ciclo das tarefas e isolamento. A matriz pediu 420×320, 1280×720, 1366×768, 1920×1080 e 3840×2160 em 100% e 150% de texto. Pedidos lógicos acima da tela física não homologam um monitor 4K. O modo Sistema também foi exercitado com mudanças de esquema via QStyleHints, sem gravar a preferência do Windows. Para repetir as capturas use `python -B -m tests.capture_qt_gallery docs/galeria-qt` no backend Windows.

No ambiente CustomTkinter, o recorte `tests.test_bootstrap tests.test_navigation tests.test_ui_fluency tests.test_ui_rendering` executou 49 casos. Foram 48 aprovações e um timeout de 120 segundos no subprocesso de navegação real, repetido isoladamente. O ambiente relatou fallback para `circle_shapes`. Na execução direta sem o limite externo de 120 s, o mesmo cenário terminou com 60 trocas de página, 48 trocas de ferramenta, 88 observações de mapeamento, uma página mapeada por vez e encerramento correto. Preservou campos, rolagem, escala e progresso em segundo plano. As pilhas amostradas mostraram desenho das barras de rolagem e subferramentas Tk. A suíte integral do produto e a composição congelada ficaram fora desta campanha.

Ruff aprovou lint e formatação dos 15 módulos inspecionados. O smoke da entrada da galeria conferiu uma única janela e um ícone válido com o PNG local aprovado. O usuário optou por receber o comando para abertura em seu desktop mantendo o sandbox.

**Inventário do Git.** Modificados `ROADMAP.md`, `Baixador Escolar/.gitattributes`, `ui_qt/appearance.py`, `ui_qt/pages.py`, `ui_qt/shell.py` e o parágrafo de execução em `docs/GOAL_04_QT_WIDGETS_ARCHITECTURAL_FOUNDATION.md`. Novos `ui_qt/style.py`, `ui_qt/components.py`, `ui_qt/gallery.py`, `ui_qt/gallery_window.py`, os dois arquivos de `ui_qt/fonts/`, `tests/test_qt_design.py`, `tests/capture_qt_gallery.py`, este relatório e seis PNG em `docs/galeria-qt/`. Branch `main`, alterações locais fora do stage.

**Limitações após o aceite.** Permanecem pendentes verificações de alto contraste do Windows, leitor de tela, DPI físicos fracionários, troca entre monitores, abertura sob carga e permanência em hardware escolar. A composição pública futura exige verificar redistribuição da marca e dos binários Qt e levar os avisos da fonte junto ao pacote.
