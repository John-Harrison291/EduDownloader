# GOAL 05.1 — Janela principal e navegação Qt

**GOAL 05.1 concluído.** Após os testes práticos da janela experimental, o proprietário aprovou a estrutura arquitetural e a navegação para continuidade do desenvolvimento. O aceite visual definitivo do aplicativo permanece pendente. Recorte 06.2 da [especificação mestre](GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md), a partir de `b0abc771f42ecaec17e85fffbc20d9da30e25fc2`. A entrada oficial continua sendo `main.py` em CustomTkinter.

## Abrir no Windows

No PowerShell, a partir da raiz deste repositório, use o laboratório já instalado.

```powershell
Set-Location 'Baixador Escolar'
$env:QT_QPA_PLATFORM = 'windows'
& '..\.qt-lab\pythonw.exe' -E -s -B -m ui_qt.main
```

A janela abre em **Início**. Em **Downloads → Abrir fila de exemplo**, adicione uma amostra e navegue para **Meus arquivos**. Use **Voltar** ou **Alt+←** para retomar a fila. **Ctrl+Tab** e **Ctrl+Shift+Tab** percorrem os cinco destinos. Em uma janela compacta, use o primeiro botão do menu para expandir e **Esc** para recolher. O botão no canto superior direito oferece os três temas. Em **Configurações → Ajustar a janela** ficam as seis escalas, o movimento e os avisos do laboratório.

## Composição e referência visual

A extração de `LaboratoryWindow` permite que a nova `MainWindow` e a `FoundationWindow` de quatro páginas compartilhem o dono das tarefas, o ciclo de vida e as preferências. Cada execução usa uma `QApplication`, uma janela nativa, um `Navigator` e uma pilha persistente. A demonstração anterior continua disponível em `python -m ui_qt.demo` e a galeria em `python -m ui_qt.gallery`.

A janela registra cinco páginas provisórias e quatro ensaios internos que reutilizam os widgets da fundação. Cada rota interna identifica seu destino lateral, título e controle de foco inicial. Assim, uma ferramenta pode ser aberta a partir da biblioteca e voltar à seleção de origem. O histórico guarda até 64 entradas. Os workers pertencem à janela e os resultados das páginas ocultas são entregues ao voltar. Fechar recusa novas admissões, cancela a fila, coleta o filho e aguarda o leitor. Uma saída direta do loop também passa pela coleta.

A composição segue a exportação irmã do Figma Make. O menu usa o azul aprovado, a marca no topo, quatro destinos agrupados e Configurações no rodapé. A 100%, a lateral mede 224 ou 82 unidades lógicas, os itens têm 46 e o cabeçalho tem mínimo de 64. Com texto ampliado, a largura considera as métricas da Nunito Sans. Com pouca largura **ou altura**, o seletor mantém os cinco destinos acessíveis. A faixa de seleção e o contorno de foco são distintos. A moldura e as ações de janela pertencem ao Windows.

O menu de tema implementa Sistema, Claro e Escuro. A janela usa as fontes, paletas e controles aprovados e guarda preferências em `EduDownloader-Laboratorio/JanelaQt`. A marca opcional vem da exportação irmã. O leitor limita os bytes, confere tamanho e SHA-256 e decodifica o mesmo buffer em `QImage`. A thread gráfica recebe o ícone. Na ausência da marca, o nome EduDownloader identifica a janela desde a primeira exibição.

## Evidência visual

Capturas pontuais da área cliente no backend Windows a 96 DPI, DPR 1, em tela de 1366×768. As capturas do repositório usam a identidade textual. As capturas privadas de homologação também exercitaram o PNG local verificado.

| Estado | Captura |
| --- | --- |
| Claro, menu expandido, 1280×720 | [Início](janela-qt/claro-expandido.png) |
| Escuro, menu expandido, 1280×720 | [Meus arquivos](janela-qt/escuro-expandido.png) |
| Compacto, 950×640 | [Ferramentas](janela-qt/compacto.png) |
| Menu expandido e texto a 150%, 950×640 | [Ferramentas com texto ampliado](janela-qt/texto-150.png) |
| Janela mínima, 420×320 a 150% | [Seletor e ação visível](janela-qt/janela-minima.png) |
| Seleção e foco no mesmo destino | [Downloads](janela-qt/selecao-e-foco.png) |

Para repetir as capturas a partir de `Baixador Escolar`, use o backend `windows` e execute `..\.qt-lab\python.exe -E -s -B -m tests.capture_qt_shell docs/janela-qt`. O parâmetro opcional `--com-marca-local` destina-se às evidências privadas fora do repositório.

## Revisões e regressões

| Especialista | Evidência e ação |
| --- | --- |
| Arquitetura | Validou uma rota interna aberta de quatro origens e a coleta de um filho ativo na saída direta do loop. A barra de avisos alterava a altura útil sem redimensionar a janela. O menu passou a observar a área central. |
| UX Qt | Inspecionou as seis capturas. Contraste de texto na seleção de 5,37:1 no claro e 7,40:1 no escuro. Na ausência do logo, a versão compacta passou a manter o espaço da marca e a exibir o nome no cabeçalho. Tab passa do controle de tema para uma ação da página. |
| Correção | Reproduziu o foco fora da área visível a 420×320 e o menu calculado com a escala anterior. A página revela o controle focado e a largura usa a fonte da escala solicitada. Após as correções, verificou 126 transições por backend. |
| Desempenho | A criação de um pixmap por navegação elevava a memória privada em cerca de 2 MiB por mil trocas. O ícone passou a ser pintado diretamente. A contagem de páginas e widgets foi verificada durante as medições. |
| Segurança | Conferiu a origem dos bytes, três rejeições antes da decodificação, preferências isoladas, guarda da entrada congelada, staging oficial e coleta do processo sintético. |

O recorte reúne isolamento, contratos de tarefas, fundação, Design System e janela principal. Os ensaios cobrem 1.000 trocas, teclado, histórico, campos e filtros, seleção, rolagem e foco, menus, temas, seis escalas, feedback, redimensionamento, minimizar, maximizar e restaurar. A matriz de geometria inclui 420×320, 1280×720, 1366×768, 1920×1080 e 2560×1440 lógicos. As duas maiores geometrias excedem a tela física da sessão. No teste de encerramento, o processo filho foi observado ativo antes de fechar e coletado após a saída.

```powershell
foreach ($backendQt in 'offscreen', 'windows') {
    $env:QT_QPA_PLATFORM = $backendQt
    & '..\.qt-lab\python.exe' -E -s -B -m unittest tests.test_qt_isolation tests.test_qt_task_contracts tests.test_qt_foundation tests.test_qt_design tests.test_qt_main_window -q
}
```

Passaram **44/44 testes por backend, com zero skips**. Os seis testes de `tests.test_bootstrap` passaram no ambiente próprio do produto. Uma tentativa inicial desse módulo em `.qt-lab` identificou a ausência esperada de CustomTkinter. O timeout histórico de navegação Tk ficou fora do recorte. Na preparação da suíte, a coleta explícita das janelas de teste e a parada dos timers de espera resolveram falhas de exposição entre casos consecutivos no Windows. A entrada `ui_qt.main` também abriu uma janela em Início com nove páginas, marca local verificada e perfil temporário JanelaQt.

O smoke de `main.py` percorreu bootstrap e fábrica, abriu uma janela CustomTkinter visível em Início e terminou pelo fechamento coordenado. O ensaio usou serviço em diretório temporário, preferências de teste e bloqueio de conexões. O processo terminou sem importar PySide6. O runtime Tk reportou o fallback conhecido para `circle_shapes`.

## Desempenho

Medições locais de 10/12/2026. Intel Core i3-10110U, quatro processadores lógicos, 3.930 MiB de RAM, Windows 11 build 26300, Python 3.14.6 x64, PySide6/Qt 6.12.0. Cada linha usa processo novo, 20 navegações de aquecimento, 1.000 transições medidas, cliente de 1280×720, tema Claro, Nunito Sans a 100%, DPR 1 e marca textual. A baseline foi extraída localmente da revisão informada. A comparação direta usa as mesmas três páginas sintéticas de biblioteca, preferências e fila. O cenário dos cinco destinos exercita as páginas provisórias.

| Backend | Cenário | p95 lógico | p95 até o início da pintura | Memória privada antes → depois |
| --- | --- | ---: | ---: | ---: |
| Windows | Baseline, três ensaios | 4,328 ms | 5,566 ms | 41,94 → 42,10 MiB |
| Windows | Candidata, mesmos ensaios | 3,679 ms | 5,356 ms | 44,16 → 44,16 MiB |
| Windows | Candidata, cinco destinos | 3,754 ms | 5,931 ms | 44,29 → 44,36 MiB |
| Offscreen | Baseline, três ensaios | 2,078 ms | 3,723 ms | 33,80 → 33,99 MiB |
| Offscreen | Candidata, mesmos ensaios | 2,470 ms | 3,881 ms | 36,21 → 36,21 MiB |
| Offscreen | Candidata, cinco destinos | 4,166 ms | 8,544 ms | 36,45 → 36,45 MiB |

O primeiro intervalo termina no retorno da chamada de navegação. O segundo termina no primeiro evento Paint de um widget da página de destino. A ação seguinte é agendada pelo loop Qt após esse evento. A candidata manteve as nove instâncias, 260 widgets e histórico de 64 entradas. Cada série observou 1.000 pinturas de destino e zero pinturas nos widgets invisíveis instrumentados. Houve uma execução final por cenário, sob carga variável do computador. O ensaio de tarefas em andamento foi funcional e separado da medição de latência.

**A meta de apresentação visual aquecida p95 inferior a 100 ms continua pendente.** Windows Graphics Capture e DXGI Desktop Duplication devolveram `0x80070005` na sessão. A verificação de quadros vazios entre duas apresentações requer captura temporal apropriada do compositor. As seis imagens registram estados estáveis.

## Homologação prática

A fidelidade ao Figma Make e o acabamento do menu lateral, da marca, do cabeçalho, dos ícones e dos espaçamentos deverão continuar sendo refinados durante a implementação das telas reais e a homologação visual posterior. As evidências registradas seguem limitadas a um único DPI físico. A avaliação com leitor de tela, alto contraste do Windows e uso em computador escolar permanece pendente, assim como a autorização de redistribuição da marca. O [roadmap](../../ROADMAP.md) identifica 05.2 como próximo objetivo.
