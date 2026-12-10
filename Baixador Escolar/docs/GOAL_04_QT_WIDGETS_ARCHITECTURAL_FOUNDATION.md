# Fundação experimental em Qt Widgets

**GOAL 04 · Commercial 2.5.0 · Windows x64 · 26 de novembro de 2026**

O proprietário experimentou as duas opções Qt da [investigação anterior](GOAL_03_GRAPHICAL_TECHNOLOGY_INVESTIGATION.md) e aprovou Widgets como tecnologia principal. Qt Quick segue como contingência. A fundação foi recuperada do commit `4e214c9f831dd178eafe809b1681f7f74c116c59` da Commercial. A demonstração da Community é independente e trabalha com exemplos sintéticos. A [entrada oficial](../main.py) continua no fluxo CustomTkinter. A [especificação visual](GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md) rege a futura interface.

## Abrir a demonstração

Em Windows x64, use CPython 3.14.6 x64 e um ambiente exclusivo. Os hashes da lista correspondem às wheels Windows AMD64. A partir da raiz do projeto:

```powershell
Set-Location 'Baixador Escolar'
$ambienteQt = Join-Path $env:LOCALAPPDATA 'EduDownloader-Laboratorio\envs\community-qt'
py -3.14 -m venv $ambienteQt
$pythonQt = Join-Path $ambienteQt 'Scripts\python.exe'
& $pythonQt -m pip install --require-hashes --only-binary=:all: -r requirements-qt-demo.txt
& $pythonQt -m pip check
& $pythonQt -m ui_qt.demo
```

Se o launcher `py` estiver indisponível, use o caminho do executável Python x64 para criar o ambiente. No demonstrador, use um nome de amostra em Downloads, filtre até 10.000 registros em Arquivos, selecione um dos dois PDFs em PDF e documentos e ajuste tema, tamanho de texto ou animações em Configurações. A implementação local do [Design System Qt](GOAL_04_DESIGN_SYSTEM_QT.md) compartilha a paleta e as seis escalas entre esta demonstração e a galeria. As medições e descrições históricas abaixo se referem à fundação provisória.

Para verificar a fundação sem exibir janelas, execute em uma sessão de PowerShell dedicada:

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
& $pythonQt -B -m unittest tests.test_qt_isolation tests.test_qt_task_contracts tests.test_qt_foundation -v
```

## Fronteiras e inventário

| Área | Arquivos adicionados ou atualizados | Responsabilidade |
|---|---|---|
| Entrada experimental | [demo.py](../ui_qt/demo.py), [shell.py](../ui_qt/shell.py), [inicialização do pacote](../ui_qt/__init__.py) | Um QApplication no processo, composição local, janela com moldura nativa, coordenação dos comandos, preferências, notificações e saída. O executor recusa execução congelada. |
| Apresentação | [navigation.py](../ui_qt/navigation.py), [pages.py](../ui_qt/pages.py), [appearance.py](../ui_qt/appearance.py) | Ciclo das páginas, foco, controles, temas, tokens e movimento. O Qt é uma dependência desta camada. |
| Modelos e recursos | [catalog.py](../ui_qt/catalog.py), [file_rows.py](../ui_qt/file_rows.py), [amostras](../ui_qt/samples/) | Lista virtualizada, dois PDFs, seis miniaturas e adaptação dos metadados de arquivos já autorizados. O adaptador é Python puro e recebe valores. |
| Aplicação e execução de tarefas | [tasks.py](../ui_qt/tasks.py) | Valida admissão e cancelamento, publica estados e supervisiona tarefas e filhos. Só executa operações sintéticas com a biblioteca padrão. |
| Dependências e QA | [requirements-qt-demo.txt](../requirements-qt-demo.txt), [testes da janela](../tests/test_qt_foundation.py), [tarefas](../tests/test_qt_task_contracts.py), [isolamento](../tests/test_qt_isolation.py) | Ambiente isolado, estado, ciclo de vida, separação de imports e composição e recusa da execução congelada. |
| Contratos da interface futura | [Matriz de migração](GOAL_04_MATRIZ_DE_MIGRACAO.md) e [especificação visual](GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md) | Limites dos serviços, referências de regressão, design e critérios de aceite. |

Os recursos da demonstração são dois PDFs de uma página e seis PNGs de 240 × 160 com cartões numerados. Foram inspecionados na recuperação e ficam ao lado do código que os consome. Os processos de exemplo executam um comando Python fixo e trabalham com os dois PDFs permitidos e temporários próprios.

## Ciclo de vida, navegação e estados

1. O executor prepara o QApplication e as preferências exclusivas da demonstração. Um processo com QApplication existente o reutiliza. Um loop Qt incompatível gera erro. A janela cria quatro páginas pequenas uma vez. No primeiro evento de exibição, inicia a leitura das miniaturas e emite `ready`: o shell já responde; `artwork.changed` informa separadamente quando as imagens ficam disponíveis. Uma futura abertura com marca pode observar prontidão real do shell, sem duração mínima.
2. O registro de página contém chave, instância e controle inicial. Um único QStackedWidget alterna a página atual. O navegador sinaliza desativação/ativação, preserva um histórico de até 64 entradas e admite retorno por botão ou Alt+Esquerda. Ctrl+Tab e Ctrl+Shift+Tab percorrem destinos. Repetir a rota atual é idempotente. Uma nova solicitação feita durante outra troca é consolidada.
3. A página mantém campos, filtros, seleção e rolagem em seus widgets persistentes. O retorno restaura o último controle elegível da própria página, inclusive quando o botão do menu recebeu o foco ao sair. O seletor modal de documentos restaura foco no botão de origem. Fechar impede novas trocas. Não há cortina, ocultação do shell, limpeza integral da árvore, transição entre páginas ou chamada a `processEvents()`.
4. As preferências do demonstrador ficam em QSettings/INI no escopo de usuário, sob **EduDownloader-Laboratorio/FundacaoQtCommunity**. Elas abrangem tema, escala interna, animações e avisos. O construtor usado nos ensaios funciona em memória; os testes de reabertura usam um INI temporário. O aplicativo oficial conserva seus próprios arquivos de preferências.
5. O fechamento normal desabilita a entrada, interrompe o carregamento de imagens, cancela fila e tarefas e retorna ao loop enquanto há workers. O fechamento é aceito quando os workers e o filho supervisionado já saíram. O executor também solicita encerramento em `aboutToQuit`. Seu bloco final aguarda a saída dos workers depois de terminar o loop, incluindo saídas diretas pelo QApplication.

## Tarefas, filas e recursos

A via de downloads é FIFO. A via de documentos também é FIFO e pode trabalhar ao mesmo tempo. São no máximo dois workers de tarefas, iniciados sob demanda. Cada admissão recebe um ID monotônico e reserva capacidade até a leitura do evento terminal. O limite inicial é 32 admissões e, respectivamente, até 128 eventos. A estrutura retém entrada, início, último progresso e terminal por geração. Cancelamento pendente retira o item da espera; um cancelamento ativo permanece sinalizado até a saída efetiva da operação. O subconjunto sintético lê apenas amostras permitidas, calcula um resultado local, usa arquivo temporário e um filho Python de argumentos constantes. O cancelamento também colhe esse processo. A seleção do PDF e as opções alteram o resultado reproduzível.

Um QTimer de 40 ms drena o lote sem esperar por locks e é desligado quando se esgota a atividade. O modelo de aplicação preserva os estados terminais. A apresentação conserva até 64 entradas recentes de downloads e atualiza só a linha alterada. A página oculta recebe o estado atualizado ao voltar, sem interromper trabalho ou refazer cada progresso invisível. A UI textual diferencia fila, processamento, conclusão, falha e cancelamento. O documento tem barra e resultado próprios. Mensagens de exceções do worker recebem texto seguro.

Para o catálogo sintético, QAbstractListModel calcula o conjunto de IDs quando muda consulta, tipo ou volume. Uma mudança de tamanho de janela não faz uma busca nem mede todos os nomes. Expansões/reduções de prefixos usam inserção/remoção incremental; projeções diferentes usam reset com restauração por ID. QListView usa linhas uniformes, elisão do delegate e ícones compartilhados. A fundação recuperada contém o modelo de lista. Ordenação e múltiplas colunas pertencem à futura integração da biblioteca. A fila usa tabela nativa limitada. São seis imagens conhecidas na via de leitura: uma QThread entrega QImage por sinal enfileirado e a thread gráfica cria os QPixmap/QIcon. A prévia é invalidada por ID, recurso e DPR. A ilustração dos dois exemplos é a imagem usada na criação do respectivo PDF. Um decodificador genérico de documentos reais pertence à integração futura.

Os workers Python já homologados dos serviços continuam a ser aproveitáveis. Não há benefício demonstrado em substituir cada um por QThreadPool ou QRunnable. Neste recorte, duas filas independentes permitem cancelamento e ordem observáveis, e a leitura finita de imagens é adequada a uma QThread curta. Um serviço futuro com CPU Python intensiva deve ser perfilado e poderá usar processo separado. Conversores existentes conservam supervisão, arquivos temporários e publicação atômica.

## Layout, temas, movimento e acessibilidade

- **Layout.** QVBoxLayout/QHBoxLayout organizam as regiões e QFormLayout pode levar o campo à linha seguinte. Os formulários usam área rolável vertical. Abaixo do limiar de largura medido em unidades lógicas e métricas da fonte, os mesmos destinos passam do menu lateral para um seletor compacto. A tabela pode rolar horizontalmente. Fontes mantêm a escala solicitada. QGridLayout e QSplitter poderão servir a telas com áreas comparáveis lado a lado; acrescentariam estrutura sem ganho às quatro páginas provisórias.
- **DPI.** Qt 6 administra as unidades lógicas e o fator de dispositivo. O shell consulta o DPR para a prévia e atualiza a versão visível ao mudar de DPR. A fonte deriva da fonte base nos fatores 100%, 125% e 150%, sem acumular multiplicações. As métricas de texto, o espaço disponível e os layouts decidem o reposicionamento. Nenhuma configuração global de tela é gravada.
- **Tokens.** Roles semânticos da QPalette cobrem superfície, texto, borda, destaque, seleção e estados habilitados/desabilitados. Há escala de fonte base, espaçamento normal/compacto, margem, tamanho de miniatura/prévia, ícone padrão e duração de movimento. Botões, seletores e campos seguem métricas, bordas, raios, foco e estados do QStyle/Fusion; o contrato para o futuro design é alterar essa política central ou criar um delegate local quando necessário. A aparência provisória não usa uma folha QSS global.
- **Tema.** Claro e Escuro aplicam uma paleta central. Sistema usa as preferências de aparência do Qt e acompanha `colorSchemeChanged`. A árvore mantém identidade, seleção, campos e workers durante a mudança. O estilo Fusion foi mantido para dar comportamento determinístico aos controles nos dois temas. A moldura, movimentação e redimensionamento são os do Windows. [Preferências de estilo do Qt](https://doc.qt.io/qt-6/qstylehints.html)
- **Animações.** A única microanimação própria é o painel de opções avançadas. Uma QPropertyAnimation de 140 ms pode ser interrompida ou substituída; a desativação aplica o estado final imediatamente. A política consulta `SPI_GETCLIENTAREAANIMATION` no Windows a cada expansão/retração e respeita o controle local. Se a leitura falha, o movimento é suprimido. Navegação, tema, abertura pronta e resize não esperam efeitos. [Preferência de animação do Windows](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-systemparametersinfow)
- **Acessibilidade.** Os controles principais têm nomes em português, buddies de rótulos, tabulação e foco visível nativos. Progresso e resultados incluem texto. O seletor de documentos tem confirmação e cancelamento explícitos. Opções avançadas ficam ocultas na apresentação inicial. O foco retorna a um controle visível ao recolher uma área. Nos pares ativos de cor da paleta provisória, o contraste de texto/campo foi 15,57:1 no tema claro e 15,01:1 no escuro. Na seleção foram 6,91:1 e 9,97:1, respectivamente. A homologação com leitor de tela, alto contraste real e professores continua necessária.

## Isolamento, composição e licenças

A demonstração importa biblioteca padrão, módulos locais, PySide6 e Shiboken. A janela não recebe serviços reais, não usa a rede e só oferece PDFs sintéticos conhecidos. `file_rows.py` pode projetar metadados fornecidos em memória. O teste de modelo usa essa projeção com valores sintéticos. A demonstração usa o catálogo sintético embutido. O executor recusa execução congelada.

Na Community, `main.py` delega a `bootstrap.py`, que trata falhas de criação e loop da fábrica. A entrada congelada `frozen_community.py` despacha os comandos auxiliares antes de abrir a janela CustomTkinter. A lista de composição em `edition_staging.py`, o spec e os requisitos de produção permanecem fora do demonstrador. O [teste de isolamento](../tests/test_qt_isolation.py) preserva os contratos aplicáveis da verificação de origem. Uma futura composição de interface deve evitar carregar Tk e Qt no mesmo processo.

PySide6 Essentials e Shiboken 6.12.0 fornecem QtCore, QtGui e QtWidgets para o demonstrador. A experiência histórica usou CPython 3.14.6 AMD64. Os hashes experimentais fixam as duas wheels Windows AMD64. [PySide6 Essentials](https://pypi.org/project/PySide6-Essentials/6.12.0/) · [Shiboken](https://pypi.org/project/shiboken6/6.12.0/) · [Plataformas Qt](https://doc.qt.io/qt-6.12/windows.html)

Na investigação histórica, o PyInstaller 6.21.0 encontrou traduções e plugins além dos necessários. A estimativa de 41.748.040 bytes para Widgets cobria só os binários identificados. A distribuição futura requer inventário real dos módulos e plugins, análise do CRT, testes em instalação limpa e verificação dos avisos, termos e fontes correspondentes de Qt, Shiboken e terceiros. A rota LGPL exige testar a substituição de bibliotecas compatíveis e cumprir as condições aplicáveis. O formato onedir, sozinho, não demonstra conformidade. [Licenças Qt](https://doc.qt.io/qt-6/licensing.html) · [LGPL 3](https://www.gnu.org/licenses/lgpl-3.0.html)

## Validação histórica do GOAL 04

A revisão independente executou a suíte do cliente de origem num clone de `70b882b761584d9c92c91b6b795e124314d74726` e testou a fundação na árvore de trabalho da Commercial. Os resultados desta seção não são execuções da Community.

A demonstração da Community reduz de 64.000 para 8.000 as iterações de PBKDF2 de cada etapa sintética. A carga anterior excedeu prazos dos testes de ciclo de vida no ambiente da recuperação. Os passos de progresso, o subprocesso e seu cancelamento continuam exercitáveis. Tempos, CPU e hashes de resultado da demonstração adaptada podem diferir das medições históricas.

| Verificação | Resultado observado |
|---|---|
| Suíte do cliente, primeira execução | 2.278 testes, sete skips e três módulos com falhas. Navegação, fluidez e renderização do shell vigente passaram. |
| Diálogo do fluxo Tk legado | Uma asserção em `test_real_save_dialog_is_owned_modal_and_cancels_without_worker` encontrou o botão desabilitado. A falha ocorre no clone anterior à fundação Qt. |
| Fixture de seleção de edição | Uma chamada ao script comercial sem argumentos excedeu 15 s na preparação de um ambiente temporário. O revisor confirmou que o PyInstaller não chegou a executar. Os outros 16 casos do módulo passaram no reteste seguro. |
| Materiais públicos do yt-dlp | O clone inicial não continha insumos locais de conformidade. Após fornecer 36 arquivos públicos e verificar sete arquivos por hash, os 43 testes do módulo passaram offline. |
| Motivos dos sete skips | Cinco dependem de suporte/permissão de symlink; um depende de comportamento POSIX; um requer um candidato congelado histórico da Community. |
| Tarefas na fonte | 11 contratos de fila, cancelamento, limites, erros, descarte de resultados antigos, uso de opções e coleta de processo passaram. |
| Qt na fonte atual | Os mesmos oito testes passaram com o backend offscreen e em janelas reais do Windows, incluindo quatro páginas, foco, navegação consecutiva, reabertura das preferências, seleção, recursos assíncronos e encerramento durante trabalho. |
| Amostras | Os dois PDFs têm uma página. A imagem incorporada de cada um corresponde à sua miniatura sintética, com diferença média de 2,61 e 3,04 níveis RGB de 255 após a codificação do PDF. |
| Ambiente e integridade | Ruff passou no lint e nos 294 arquivos verificados pelo formatador. `pip check` passou no ambiente comercial e no ambiente Qt. A verificação de licenciamento na fonte atual aprovou 227 arquivos. A integridade Git foi verificada. |

As verificações na janela nativa e as medidas instrumentadas complementam os testes offscreen. A revisão encontrou perda de foco ao sair pelo menu e ao retornar do seletor modal. A correção recupera o último controle da página e devolve o foco ao botão do seletor. A auditoria de desempenho também encontrou filtros comprimidos em Arquivos a 420×320 com texto de 125% e 150%. A biblioteca passou a usar o mesmo contêiner de formulário com rolagem vertical. No reteste do auditor, os três controles ficaram com 24, 28 e 32 px de altura a 100%, 125% e 150%, respectivamente. Todos os 24 passos de Tab mantiveram o centro do controle dentro da janela. Foi adicionado um teste para esse caso. O executor normal foi aberto pelo módulo, com quatro páginas e uma tarefa ativa, e encerrou seus workers ao sair diretamente do loop. Os 43 testes de navegação, fluidez e renderização da interface vigente passaram também na pasta de trabalho com um perfil isolado no Windows.

Os comandos para executar os testes recuperados na Community estão na seção [Abrir a demonstração](#abrir-a-demonstração).

## Comparação com o protótipo do GOAL 03

A auditoria executou dois processos novos de cada candidato na ordem protótipo, fundação, fundação e protótipo, com as mesmas entradas sintéticas. A carga externa de quatro workers era comum. O trabalho interno da fundação inclui cálculo PBKDF2 e supervisão do filho. A instrumentação está incluída no tempo até `show()`. A mediana das primeiras visitas foi de 0,53 ms no protótipo e 0,99 ms na fundação. A quantidade de primeiras visitas é insuficiente para estimar o p95.

| Medida | Protótipo Qt Widgets | Fundação Qt Widgets |
|---|---:|---:|
| Início do processo → retorno de show(), mediana | 363,40 ms | 403,38 ms |
| Trocas aquecidas verificadas | 2.000 | 2.000 |
| Navegação lógica aquecida, mediana / p95 / p99 | 0,33 / 0,50 / 0,63 ms | 0,75 / 1,32 / 1,58 ms |
| Navegação lógica sob carga, p95 | 0,52 ms | 4,92 ms |
| Atraso adicional do timer sob carga, p95 | 1,15 ms | 1,17 ms |
| Redimensionamento, p95 | 2,49 ms | 2,71 ms |
| Troca de tema, mediana | 0,55 ms | 0,26 ms |
| Navegação com / sem movimento local, p95 | 0,53 / 0,50 ms¹ | 1,28 / 1,33 ms |
| Filtragem de 100 / 1.000 / 10.000 registros, p95 | 0,64 / 3,13 / 23,14 ms | 0,90 / 3,42 / 24,70 ms |
| CPU navegando / sob carga, % de um núcleo | 21,76 / 62,23% | 29,55 / 157,72% |
| Memória privada inicial / ao final / pico amostral | 38,19 / 44,52 / 52,72 MiB | 39,88 / 46,29 / 53,55 MiB |
| Pico de memória residente da árvore | 97,63 MiB | 105,27 MiB |
| Fechamento sob carga até saída do loop, mediana | 9,73 ms | 50,03 ms |
| Estados preservados / processos sobreviventes após 2 s | 2 de 2 / zero | 2 de 2 / zero |

¹ O protótipo percorreu os mesmos blocos de ações. Só a fundação dispõe do interruptor local. A CPU pode passar de 100% com trabalho concorrente. O aumento de trabalho lógico é mensurável no shell que guarda foco, histórico, estados e filas. O uso de CPU sob carga também inclui algoritmos sintéticos diferentes dentro de cada candidato. O ensaio não isola o custo de cada recurso individual.

**Apresentação real.** A janela foi capturada pelo Windows Graphics Capture em primeiro plano, no mesmo monitor Full HD a 200 Hz, 96 DPI e DPR 1. A máquina de referência usava Windows 11 Pro build 26200, Ryzen 5 5500, Radeon RX 7600 e aproximadamente 16 GB de RAM. O intervalo medido vai do comando até a chegada do primeiro quadro com assinaturas exatas do corpo e do título da página. São 120 trocas por candidato. As referências foram obtidas após a estabilização de cada página, e as janelas ocultas, ocluídas ou com diálogo à frente foram excluídas pela instrumentação.

| Captura pareada | Protótipo | Fundação |
|---|---:|---:|
| Destinos com conteúdo e título esperados | 120/120 | 120/120 |
| Apresentação mediana / p95 / p99 | 11,48 / 22,26 / 32,42 ms | 12,77 / 20,98 / 27,18 ms |
| Quadros válidos / rejeitados na captura completa | 180 / 0 | 222 / 4 |
| Regiões de conteúdo quase uniformes nas 120 trocas de geometria fixa | 0 | 0 |

A inspeção dos quadros confirmou continuidade de lista, miniaturas, prévia e rolagem durante resize e depois de restaurar a janela. O Tab levou do nome à qualidade, e o PDF continuou em outra página até o cancelamento observado em 21%. A maximização deixou uma região vazia à direita da lista, explicando três amostras uniformes fora das 120 transições; as linhas e prévias permaneciam visíveis. O capturador rejeitou os quadros em que a caixa modal tinha o primeiro plano; abertura, escolha e retorno de foco foram verificados pelas ações e pelos testes Qt. Uma captura complementar do HWND da caixa ativa, no Windows, confirmou o nome do documento e os dois botões legíveis, Escolher e Cancelar. A escolha de Amostra.pdf retornou ao formulário. A primeira tentativa da fundação sofreu oclusão e não participa dos percentis. O p95 de apresentação ficou abaixo da meta de 100 ms no equipamento observado. A captura do compositor não mede a varredura física do painel nem garante ausência de um defeito entre quadros recebidos.

**Dimensões e escala.** Foram 140 observações de geometria, combinando quatro páginas, sete pedidos de tamanho (640×440, 1280×720, 1366×768, 1600×900, 1920×1080, 2560×1440 e 3840×2160) e cinco fatores de processo (100, 125, 150, 175 e 200%). Outras 15 leituras confirmaram o texto a 9, 11,25 e 13,5 pt, independente do DPR. O Windows limitou algumas dimensões e permitiu que outras ultrapassassem os limites físicos do monitor de 1920×1080. O ensaio offscreen adicional percorreu as quatro páginas a 420×320, 640×440 e 1280×720, com texto a 100% e 150%, sem cortes horizontais de controles comuns nas 24 combinações.

**Permanência e listas.** Em quatro minutos, a fundação executou outras 1.655 visitas, com p95 lógico de 1,38 ms e as mesmas quatro instâncias de página. A memória privada mediana a cada minuto foi 45,76, 47,70, 48,79 e 49,15 MiB, com pico amostral de 56,94 MiB. A inclinação estimada foi +0,68 MiB/min, abaixo do critério de triagem do laboratório de +1 MiB/min. O roteiro também armazena as próprias ações. Quatro minutos não determinam o comportamento ao longo de um turno escolar. A lista conservou cinco widgets descendentes nos três volumes; voltar a mostrar 10.000 linhas custou 18,33 ms na mediana. Ao retornar à biblioteca, `Documento 00026.png` continuava selecionado na linha 25 com a barra vertical na posição 19.

**Reteste após corrigir a altura dos filtros.** No tamanho mínimo de 420×320, a janela nativa passou pelas quatro páginas nas três escalas internas, totalizando 12 combinações. A foto de Arquivos a 150% mostra os valores e as linhas da lista legíveis. A repetição de WGC na fonte corrigida identificou conteúdo e título em **120/120** visitas, com **13,03 / 22,38 / 27,76 ms** de mediana/p95/p99 e máximo de 32,38 ms. Foram 215 quadros aceitos, três rejeitados e zero corpos quase uniformes nas transições. Em um novo processo, a fundação completou outras **1.000/1.000 trocas**, com p95 lógico de 1,11 ms; sob carga, 5,10 ms; resize, 2,71 ms; filtragem de 10.000 itens, 19,26 ms. Pico privado de 51,70 MiB, saída do loop sob carga em 59,20 ms e zero processos observados sobreviventes em dois segundos. Os estados foram preservados. Os cinco descendentes da lista mantiveram-se constantes nos três volumes. Um rastreamento separado de eventos de pintura offscreen não encontrou pintura de páginas ocultas no roteiro observado. A tabela pareada e o ensaio de quatro minutos são anteriores à correção da rolagem de Arquivos.

**Evidências de inspeção e reprodução.** O laboratório conserva os scripts, parâmetros, assinaturas de quadro, hashes da fonte, telemetria, imagens e logs. O ensaio WGC requer uma sessão Windows interativa e o capturador conferido por SHA-256 que já existia no laboratório do GOAL 03. A cópia inclui as tentativas ocluídas identificadas por nome e as medições anteriores à correção para permitir comparação. Auditoria de desempenho (`evidence/goal04-foundation/AUDITORIA.md`) · Método e comandos (`evidence/goal04-foundation/METODO.md`) · Quadros da fonte corrigida (`evidence/goal04-foundation/final-visual-foundation/contact.jpg`) · Arquivos a 150% na janela mínima (`evidence/goal04-foundation/minimum-qt-native/files-150.png`) · Seletor de PDF no Windows (`evidence/goal04-foundation/qa/picker-native.png`) · Logs da suíte e dos retestes (`evidence/goal04-foundation/qa/`)

## Roteiro para o proprietário e trabalho de design

1. Abra a demonstração. Use apenas o teclado para preencher um nome, escolher qualidade e adicionar três tarefas. Cancele uma pendente e volte depois de navegar para conferir os estados.
2. Em Arquivos, compare 100, 1.000 e 10.000 registros. Pesquise, filtre por PDF, selecione um item, role e volte. Confira o nome, a miniatura, a seleção e o ponto de rolagem nos dois temas.
3. Escolha cada um dos PDFs em sequência. Teste Cancelar no seletor, use as opções avançadas com e sem movimento, processe e mude de página. Confira cancelamento, resultado e retorno do foco pelo teclado.
4. Experimente Sistema, Claro, Escuro e as três escalas de texto. Arraste continuamente a borda, minimize, restaure, maximize e retorne ao mínimo durante uma tarefa. Confira a troca entre lateral e seletor, a legibilidade e a disponibilidade de cada ação.
5. Feche durante tarefas e reabra. Confira a preferência guardada. Registre frequência, DPI nativo, programa leitor de tela e driver ao relatar qualquer estágio vazio, corte, foco perdido ou travamento. Priorize o computador escolar de menor especificação, Windows 10 suportado e monitores a 125% e 150% reais.

O [GOAL 05](GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md) detalha tokens, estados e critérios para implementar o design. A demonstração mantém a linguagem visual provisória usada para testar a arquitetura.

## Resultado e pendências

**Parecer histórico: aprovado com ressalvas como fundação de desenvolvimento.** As quatro páginas preservaram estado e mantiveram a navegação operante durante trabalho. A fila entregou cancelamento e término. No equipamento testado, a apresentação atingiu a meta da campanha.

As próximas decisões de distribuição dependem de revisão jurídica da composição LGPL e da substituição das bibliotecas, verificação do pacote efetivo no Windows limpo e homologação em hardware escolar modesto. Para experiência de uso, permanecem Windows 10, painel 4K, troca física entre monitores, DPI nativo a 125%/150%, leitor de tela e alto contraste do Windows. O ensaio de permanência deve ser ampliado no hardware-alvo quando houver cargas representativas dos serviços reais.
