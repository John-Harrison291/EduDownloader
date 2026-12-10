# Investigação histórica da tecnologia gráfica do EduDownloader

**GOAL 03 · Commercial 2.5.0 · Windows x64 · 26 de novembro de 2026**

A investigação comparou CustomTkinter, Qt Widgets, Qt Quick e React/WebView2. As quatro tecnologias chegaram ao destino nas 120 trocas por candidato observadas pelo compositor. No protótipo CustomTkinter, 19 trocas passaram por um corpo quase vazio. No protótipo Qt Widgets, não se detectou esse estágio e o p95 foi 38,15 ms. O pico mediano de memória privada foi 80,76 MiB em Widgets, 141,45 MiB em Quick e 590,90 MiB em WebView2. O [GOAL 04](GOAL_04_QT_WIDGETS_ARCHITECTURAL_FOUNDATION.md) registra a escolha posterior do proprietário por Widgets, com Quick como contingência.

O relatório foi recuperado do commit `4e214c9f831dd178eafe809b1681f7f74c116c59` da Commercial. Os resultados abaixo pertencem à campanha de novembro de 2026. Os caminhos em código apontam para artefatos do laboratório histórico, externos à Community. Esta recuperação preserva as medições registradas e não as reproduziu.

## Auditoria do shell histórico

O ponto de partida foi o commit publicado `70b882b761584d9c92c91b6b795e124314d74726` do GOAL 02 na `main` privada. A auditoria observou o shell da Commercial com as fixtures isoladas da QA. Os protótipos têm quatro páginas reduzidas. Suas medições de navegação e seus defeitos visuais são identificados separadamente dos do aplicativo.

| Evidência da Commercial | Implicação |
|---|---|
| 330 trocas aquecidas do shell. Mediana 14,09 ms, p95 30,72 ms, p99 38,60 ms no caminho lógico. | Páginas persistentes e navegação normalmente atendem ao orçamento de 100 ms. O fim do callback antecede a apresentação. |
| Troca de tema na thread gráfica. Mediana 899,74 ms, máximo 1.126,57 ms. | A propagação percorre a árvore, incluindo descendentes de páginas ocultas. O thread que recebe entrada também executa esse trabalho. |
| Redimensionamento com 500 nomes longos em Arquivos. Em 22 callbacks mapeados, mediana 102,96 ms e p95 130,48 ms, com 4.505 a 5.005 medições de fonte por callback. | A abreviação dos nomes durante o ajuste das colunas explica um atraso reproduzível. Agrupar pedidos de layout ainda deixa muito trabalho no callback. |
| Quatro páginas legíveis na repetição WGC, 13 amostras aceitas, 17 recusadas. Uma amostra de pouca diversidade cromática ficou fora do vídeo de 30 FPS. | Na revisão atual, sua cor e seu conteúdo são indeterminados. A gravação não permite atribuir à Commercial o quadro preto reproduzido no protótipo CTk. |
| O histórico registrou alterações na apresentação ao isolar superfícies, preservar a lateral e preparar as páginas. | Mapeamento, ordem de pintura e arquitetura influem no resultado. A contribuição específica de Tk/Tcl, DWM, driver, abertura ou DPI fracionário continua sem isolamento causal. |

As filas existentes preservam gerações, terminais e cancelamento. Abertura e tema, ajuste de fontes na biblioteca e criação de imagens Tk na entrega dos resultados competem com a pintura na thread gráfica. A auditoria localiza os caminhos em `app`, `ui_pages`, `ui_events`, `ui_notifications`, `ui_design`, prévias, bootstrap, ciclo de vida e integração Windows. Inclui testes direcionados de fluidez e renderização com 32 aprovações e zero skips. Auditoria do cliente e scripts (`official-audit/AUDITORIA_TK.md`) · Verificação visual posterior (`visual-review/COMPLEMENTO_VISUAL.md`)

## O que foi comparado

Quatro programas executáveis compartilham o catálogo sintético, as miniaturas, documentos PDF, fila, workers e os mesmos comandos de medição. Cada interface mantém menu, cabeçalho, páginas, pesquisa, seleção, posição de rolagem, campos e progresso. Há temas, escala de texto, preferências, diálogos e notificações. A fila manual segue a ordem de entrada. O ensaio de saturação inicia quatro trabalhos concorrentes de propósito. Há I/O local, Pillow, cálculo e processo filho reais. Os downloads e a operação de documento são simulados. Fontes, ambientes e comandos (`README.md`)

| Protótipo | Implementação e principal compromisso |
|---|---|
| CustomTkinter 5.2.2 | Frames persistentes e projeção da faixa visível. Menor memória e maior reuso da Commercial. A montagem do corpo e a troca de tema aparecem por etapas no compositor. |
| PySide6 6.12.0, Qt Widgets | Pilha de páginas, sinais Python e model/view. Boa navegação e rolagem, controles de desktop e menor custo de memória entre as opções de migração testadas. Design muito personalizado pode exigir delegates, estilos e trabalho de acessibilidade. |
| PySide6 6.12.0, Qt Quick/QML | Páginas persistentes, modelos Python e delegates QML. Oferece animação declarativa e renderização D3D11, com caminhos de software exercitados. Amplia o conjunto de plugins, estado de cena e drivers a homologar. |
| PyWebView 6.2.1, React 19.3.1 e TypeScript 7.0.2 | Recursos locais e virtualização da lista no WebView2. Corpo apresentado rapidamente e maior reaproveitamento de componentes React. Abertura branca observada, mais memória e fronteira adicional de confiança entre JavaScript e Python. |

Windows 11 Pro 10.0.26200 x64, Ryzen 5 5500 de 6 núcleos e 12 threads, 15,80 GiB de RAM, Radeon RX 7600 com driver 32.0.32029.2010, monitor 1920 × 1080 e janelas a 96 DPI. O inventário inicial registrou 60 Hz e uma leitura intermediária registrou 200 Hz. Na última série, as leituras antes e depois de cada janela voltaram a 60 Hz. A campanha repetiu as capturas medindo a frequência por candidato. O horário da mudança entre os inventários não foi determinado. A API Windows identificou a sessão 1 como local. Há um adaptador virtual Parsec instalado. Todos os protótipos rodaram com CPython 3.14.6 x64. As duas opções Qt compartilham um ambiente PySide6 Essentials; CTk e Web têm seus próprios ambientes. O Web utilizou o runtime WebView2 Evergreen 158.0.4370.33 instalado. Hardware (`evidence/hardware.json`) · Versões, origens e hashes (`evidence/inventory.json`)

Cada candidato teve quatro processos independentes, com 60 trocas de aquecimento, 1.000 destinos verificados por rodada, 120 alternâncias rápidas, 120 trocas sob carga, listas de 100, 1.000 e 10.000 registros, 100 redimensionamentos, seis dimensões, minimizar/maximizar/restaurar e fechamento em atividade. Os recursos incluem descendentes observados, inclusive WebView2. Percentis de ações agregadas descrevem uso nesta máquina. As aberturas normais, a execução sem observador de recursos e a captura do compositor ocorreram separadamente. O roteiro foi aperfeiçoado após a revisão independente; as exclusões e a repetição substituta do Web estão registradas. Protocolo e resultados por repetição (`RESULTADOS.md`) · Seleção e dados brutos (`evidence/summary.json`)

## Resultados comparáveis

| Medida | CTk | Qt Widgets | Qt Quick | React/WebView2 |
|---|---:|---:|---:|---:|
| Primeira janela visível, ms | 553 | 396 | 495 | 948 |
| Reabertura da janela, mediana de três, ms | 492 | 385 | 501 | 904 |
| Troca lógica aquecida p95 / p99, ms | 3,99 / 4,62 | 0,50 / 0,63 | 0,60 / 0,70 | 2,60 / 3,64 |
| Troca lógica sob carga p95, ms | 5,32 | 0,53 | 0,65 | 2,94 |
| Corpo apresentado em WGC mediana / p95 / p99, ms | 43,45 / 77,38 / 83,26 | 25,67 / 38,15 / 39,68 | 30,12 / 50,05 / 52,45 | 16,12 / 37,73 / 39,37 |
| Trocas com corpo intermediário quase uniforme, em 120 | 19 | 0 | 0 | 0 |
| Solicitar tamanho, p95 do caminho da ação, ms | 0,06 | 2,33 | 19,51 | 4,83 |
| Rolar durante ajuste de tamanho, p95, ms | 50,01 | 0,27 | 2,63 | 2,31 |
| Pesquisa em 10.000 itens, p95, ms | 6,27 | 18,48 | 10,45 | 4,99 |
| Rolagem em 10.000 itens, p95, ms | 4,87 | 0,31 | 11,10 | 2,72 |
| CPU média do grupo, % de um núcleo | 52,12 | 22,70 | 16,76 | 46,53 |
| Pico mediano de memória privada / working set, MiB | 36,69 / 64,67 | 80,76 / 122,91 | 141,45 / 143,95 | 590,90 / 541,68 |
| Memória privada no fim da ociosidade, MiB | 31,89 | 51,67 | 141,45 | 590,39 |
| Maior motor de GPU atribuível, mediana dos picos | N/D | N/D | 0,42% | 1,27% |
| Limite superior mediano até saída, ms | 218 | 169 | 221 | 1.044 |
| Descendentes amostrados vivos dois segundos após sair | 0 | 0 | 0 | 0 |

O corpo foi avaliado por um revisor que comparou os 616 valores de luminância de uma região da janela com a referência da página de destino. As quatro referências eram distintas em cada tecnologia. A chegada da primeira igualdade exata inclui a entrega da captura. **480 de 480 trocas apresentaram o corpo esperado.** O teste diferencia corpo vazio, página anterior e conteúdo montado, com cobertura limitada à região. Abertura realmente fria após reinício, latência física até o monitor e número exato de frames descartados permaneceram indisponíveis. A coleta de GPU exclui o DWM. A soma dos working sets pode incluir páginas compartilhadas mais de uma vez. Dados por visita e método (`visual-review/COMPLEMENTO_VISUAL.md`)

Na inspeção normal, o CTk exibiu cliente preto e depois cinza durante a mudança de tema. As séries de Widgets e Quick mostraram os controles nas amostras inspecionadas. Na primeira versão React, a seleção e a prévia sobreviveram à navegação, mas a lista sumiu ao voltar do tema escuro. A sincronização da área visível foi corrigida no protótipo e o reteste confirmou miniaturas e linhas nos dois tamanhos. O branco inicial persistiu em 1,056 s e 1,270 s do reteste, antes do formulário visível em 1,352 s. Esses tempos identificam amostras; a exposição contínua entre elas é desconhecida. Gravações e revisão dos quatro candidatos (`visual-review/REVISAO_VISUAL.md`) · Reteste do Web e folhas de contato (`visual-review/COMPLEMENTO_VISUAL.md`)

## Resistência, animação e escala

Cada interface teve um ensaio de quatro minutos e outro independente de dez. No segundo, cada etapa dos workers acrescentou 120.000 iterações de cálculo Python para disputar a thread de execução com o processamento de eventos. As janelas foram abertas uma por vez. O período cobre ciclos repetidos de trabalho, cancelamento e alocação. Um vazamento que demore horas continua possível.

| Dez minutos, por candidato | Trocas adicionais | p95 da ação, ms | CPU do grupo, % de um núcleo | Memória privada mediana no primeiro → último minuto, MiB | Inclinação de todas as amostras, MiB/min |
|---|---:|---:|---:|---:|---:|
| CustomTkinter | 3.342 | 4,25 | 68,79 | 33,95 → 37,39 | +0,21 |
| Qt Widgets | 3.371 | 0,53 | 54,77 | 51,82 → 47,44 | −0,25 |
| Qt Quick | 3.533 | 7,24 | 59,56 | 113,85 → 117,12 | +0,20 |
| React/WebView2 | 3.341 | 29,19 | 65,39 | 309,83 → 322,38 | −0,13 |

As quatro rodadas encerraram com terminais corretos e zero descendentes amostrados vivos. Todas atenderam à tolerância de variação da memória definida para esta campanha. No Web, as primeiras amostras do trecho estavam perto de 590 MiB antes de uma queda. A reta ajustada às dez medianas por minuto cresceu 1,34 MiB/min. Esse crescimento depois da queda merece acompanhamento em uso mais longo. Medianas dos dez minutos, validações e séries de quatro minutos (`RESULTADOS.md`)

**Animação a 60 Hz.** A leitura inicial do monitor foi 60 Hz, uma leitura posterior foi 200 Hz e a última campanha confirmou 60 Hz imediatamente antes e depois de cada janela. O laboratório apenas consultou o modo do Windows. Na tentativa a 200 Hz, os filtros de primeiro plano e visibilidade recusaram a maioria das amostras; os quatro resultados de apresentação dessa tentativa ficaram indisponíveis. Os eventos internos da animação e a leitura WGC medem momentos diferentes.

| Última série com frequência verificada | CTk | Qt Widgets | Qt Quick | React/WebView2 |
|---|---:|---:|---:|---:|
| Posições distintas recebidas por segundo, animação de 2 s | 32,5 | 45,5 | 47,0 | 59,5 |
| Intervalo observado p95, ms | 50,65 | 33,69 | 33,49 | 19,80 |
| Intervalos observados acima de 50 ms | 8 | 1 | 0 | 0 |
| Ciclos com cabeçalho e corpo identificados nesta série, em 120 | 97 | 120 | 120 | 120 |
| p95 até corpo identificado, ms | 77,04 | 38,30 | 49,04 | 28,76 |

Nesta repetição, apenas Web atingiu a referência de pelo menos 54 posições visíveis por segundo na captura a 60 Hz. A medida inclui o custo e a amostragem do gravador. Um intervalo longo pode conter vários frames produzidos pela interface. No CTk, 120 amostras do roteiro inteiro ficaram fora do filtro, e a cobertura conjunta de 97/120 ficou abaixo dos 95% exigidos para pontuar o tempo de apresentação nessa série. A conferência independente por igualdade exata do corpo, em uma série anterior, permanece em 120/120. Medições e vídeos (`RESULTADOS.md`) · Leituras de frequência de uma das janelas (`evidence/compositor4-widgets/display.json`)

**Renderização alternativa de Quick.** A repetição confirmou o renderizador por software do Qt, com p95 lógico de navegação de 0,55 ms e pico privado de 75,25 MiB. O caminho D3D11/WARP selecionou o Microsoft Basic Render Driver, com 0,60 ms e 116,44 MiB. O aviso de ciclo da paleta QML observado na primeira tentativa desapareceu após a correção no protótipo. Essas execuções verificam os caminhos de fallback no Ryzen usado. Log WARP (`evidence/fallback2-warp/stderr.log`) · Log do renderizador por software (`evidence/fallback2-software/stderr.log`)

**Escala e dimensões.** Houve 20 execuções, uma por tecnologia e por fator de 100%, 125%, 150%, 175% e 200%. O campo preenchido persistiu nas sete dimensões de cada execução, inclusive a mínima. A janela permaneceu a 96 DPI nativos. Os pedidos de 2560 × 1440 e 3840 × 2160 frequentemente foram limitados à área disponível. A capacidade de uma API de aceitar uma dimensão maior não comprova uso em monitor 4K.

- No mínimo de Downloads, CTk, Widgets e Quick mostraram campo, menu e ações nas cinco capturas. Ao pedir o equivalente a 640 × 440 a 200%, os três ocuparam 1280 × 880 pixels Win32. Os dois Qt relataram 640 × 440 unidades lógicas e fator 2,0.
- No Web, o cliente Win32 do mínimo ficou em 624 × 401 pixels. O conteúdo passou de 624 × 401 para 312 × 201 pixels CSS quando o fator foi de 1,0 a 2,0. Em 175% e 200%, parte das ações de Downloads exigiu rolagem horizontal e vertical. Isso identifica um problema de layout nesse mínimo experimental; os mecanismos de simulação produziram dimensões físicas diferentes entre os toolkits.
- No teste de foco a 100%, Widgets manteve um campo visível após a troca dirigida para Arquivos. CTk e Quick conservaram foco em um campo que estava oculto até o retorno. O Web passou o foco do campo para o corpo da página e manteve esse estado ao voltar. A travessia real por teclado e leitor de tela continua na homologação manual. Capturas lado a lado (`evidence/escalas-minimo.jpg`) · Todas as leituras de escala e foco (`evidence/scale-all.json`)

No fluxo manual das quatro interfaces, a primeira tarefa iniciou e as duas seguintes ficaram na fila. O cancelamento da segunda preservou a terceira, que concluiu depois da primeira. A primeira leitura após nove segundos ainda encontrou a terceira em atividade em CTk, Widgets e Web. A confirmação cooperativa aguardou o estado terminal das três filas. O seletor de cada tecnologia abriu o segundo documento sintético, Caderno.pdf. Evidências de fila e seleção (`RESULTADOS.md`)

## Núcleo, design e custo de migração

Dos 64 módulos de nível superior do cliente e suas entradas, 19 importam Tk, CTk ou ImageTk diretamente, um alcança Tk por outro módulo e um prepara Tcl nativo via ctypes. Nos 43 restantes, o censo não identificou vínculo. A análise está limitada ao conjunto distribuído e às dependências observáveis. O maior esforço recai sobre páginas, controladores, foco, timers, criação de imagens, temas e coordenação de fechamento. Mapa de dependências (`official-audit/dependency-map.json`)

Na Community, a futura apresentação deve manter os limites dos serviços existentes. O controlador de sessão recebe intenções específicas, valida entradas e entrega snapshots ao adaptador. Downloader e fila mantêm progresso, terminais, cancelamento e supervisão de filhos. PDF, OCR, Word, mídia, documentos, preferências e componentes preservam os contratos dos serviços. A biblioteca entrega dados e pixels, e a thread gráfica cria os recursos de imagem do toolkit. A [matriz de migração](GOAL_04_MATRIZ_DE_MIGRACAO.md) aplica esse recorte à Community.

O esforço relativo é menor no CTk, intermediário em Widgets, intermediário a alto em QML e alto no Web. Widgets exige adaptar sinais/modelos e reimplementar as páginas. QML acrescenta contratos de papéis, vida dos delegates e configuração dos backends. O Web acrescenta protocolo entre processos, foco/navegação do host e política de atualização do runtime. Tokens, fontes e ativos do futuro design podem atender às quatro opções. Widgets requer tradução para paleta, estilos e controles. QML favorece componentes e animações declarativas. React permite reaproveitar código compatível do Figma Make, sujeito à revisão de acessibilidade, licenças e dependências. Nenhum design privado foi enviado a serviços externos. Tauri e Electron foram comparados documentalmente. Pesquisa tecnológica e fontes datadas (`PESQUISA.md`)

## Compatibilidade, licenças e segurança

- **Qt Widgets.** Há wheel x64 compatível com o CPython usado e execução real nesta máquina. Qt 6.12 documenta Windows 10 1809+ e Windows 11, com 6.12 como última série para Windows 10. A soma estática dos binários encontrados a partir dos módulos Python/Qt e do plugin de plataforma Windows foi de 41.748.040 bytes para Widgets e 53.639.624 para Quick. Dados, plugins adicionais, runtime Python e serviços do produto ampliariam o pacote. A licença deve ser conferida por módulo e terceiro. A rota LGPL exige avaliar avisos, textos, fontes correspondentes, condições de modificação e substituição das bibliotecas. O formato onedir facilita a substituição; a substituição e a compatibilidade com verificações de integridade ainda precisam ser demonstradas no pacote final. A licença paga é uma alternativa condicionada aos termos do fornecedor. [Plataformas Qt](https://doc.qt.io/qt-6/windows.html) · [Obrigações LGPL](https://www.qt.io/development/open-source-lgpl-obligations) · Estimativa de payload (`evidence/qt-pe-estimate.json`)
- **Qt Quick.** O hook de QtQml da instalação PyInstaller avaliada retornou 57 entradas binárias e 685 de dados, entre elas seis referências a Timeline e 53 a VirtualKeyboard. Esses módulos têm condições GPL ou comerciais. O inventário de coleta demonstra risco concreto de incluir na distribuição módulos com obrigações adicionais, mesmo sem importá-los nas páginas. Uma lista final de arquivos permitidos, verificação de substituição e exame jurídico do pacote são pré-condições para entrega. Inventário da coleta (`evidence/hook-qml.json`) · [Licenças de módulos Qt](https://doc.qt.io/qt-6/licensing.html)
- **Web.** PyWebView usa BSD-3-Clause, Python.NET e React usam MIT e TypeScript usa Apache-2.0. O Chromium embutido usa o runtime Microsoft WebView2. Evergreen requer runtime pré-instalado ou preparação offline. Fixed acrescenta mais de 250 MB e transfere a atualização do motor para o distribuidor. O protótipo usa recursos locais, política de conteúdo restrita, comandos específicos e IDs sintéticos. Na versão examinada, o encaminhamento das mensagens no host não comprova a origem antes do despacho. Conectar serviços privilegiados exige verificar origem, frame, capacidade e parâmetros no host. [Distribuição do WebView2](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) · Licenciamento, bridge e verificações (`LICENCAS_E_SEGURANCA.md`)
- **CTk e núcleo.** A licença da wheel e da tag de CTk é MIT, apesar de divergência no campo livre do METADATA. Preservar o aviso e os termos dos ativos. Em qualquer interface, o núcleo deve revalidar caminhos e entradas, restringir plugins e executáveis e controlar resultados obsoletos. A avaliação jurídica e testes de substituição se aplicam ao pacote que vier a ser distribuído. Análise técnica de licenças e segurança (`LICENCAS_E_SEGURANCA.md`)

## Matriz e decisão

Cada critério contém cinco observações de dois pontos. S indica evidência favorável, F indica resultado desfavorável e ? mantém a parcela entre zero e dois. A faixa ponderada incorpora o trabalho em aberto. A nota comparável considera apenas os itens com evidência nas quatro opções, equivalentes a 71% do peso total. A rubrica foi registrada durante a investigação, antes da resistência de dez minutos e da conclusão da comparação visual. Definições, metas e tolerâncias (`CRITERIOS.md`)

| Critério | Peso | CustomTkinter | Qt Widgets | Qt Quick | React/WebView2 |
| --- | --- | --- | --- | --- | --- |
| Fluidez visual | 25% | 0–4 (?FFF?) | 6–8 (SFSS?) | 6–8 (SFSS?) | 6–8 (SSFS?) |
| Responsividade, resolução e DPI | 15% | 8–10 (SSSS?) | 8–10 (SSSS?) | 8–10 (SSSS?) | 6–8 (SSSF?) |
| Estabilidade sob carga | 15% | 10 (SSSSS) | 10 (SSSSS) | 10 (SSSSS) | 10 (SSSSS) |
| Hardware modesto | 10% | N/D (?????) | N/D (?????) | N/D (?????) | N/D (?????) |
| Integração Python | 10% | 10 (SSSSS) | 6 (SSSFF) | 6 (SSSFF) | 4 (SSFFF) |
| Flexibilidade visual | 5% | 8 (SSSSF) | 8 (SSSSF) | 8 (SSSSF) | 10 (SSSSS) |
| Manutenção | 5% | 6–10 (SSS??) | 6–10 (SSS??) | 6–10 (SSS??) | 4–8 (SFS??) |
| Licenças de software e redistribuição¹ | 5% | 8–10 (SSSS?) | 6–10 (SSS??) | 6–8 (SSSF?) | 6–10 (SSS??) |
| Empacotamento | 5% | 8–10 (SSSS?) | 8–10 (SSSS?) | 8–10 (SSSS?) | 4–6 (FSSF?) |
| Segurança | 5% | 8–10 (SSSS?) | 8–10 (SSSS?) | 8–10 (SSSS?) | 6–8 (SSSF?) |

| Resultado | CustomTkinter | Qt Widgets | Qt Quick | React/WebView2 |
| --- | --- | --- | --- | --- |
| Intervalo ponderado, em 10 | 5,60–8,40 | 6,60–9,00 | 6,60–8,90 | 5,80–8,20 |
| Nota sobre observações comparáveis, em 10 | 7,75 | 8,59 | 8,59 | 7,46 |
| Peso comum observado | 71,00% | 71,00% | 71,00% | 71,00% |

¹ A linha usa a rubrica de distribuição da edição de origem. As notas permanecem históricas.

As notas de fluidez combinam chegada do corpo e cabeçalho, cadência observada, flash, conteúdo após tema e percepção do proprietário. CTk teve defeitos de desenho reproduzíveis; Web atingiu a meta de animação, mas abriu branco. As duas opções Qt apresentaram o conteúdo e ficaram abaixo da meta de animação observada na captura a 60 Hz. O corte de controles no mínimo do Web pesa na responsividade. A estabilidade usa os terminais, o estado, a saída e a tolerância de variação de memória nos dez minutos. A regra aplica o limite de 1 MiB/min à regressão de todas as amostras individuais. Aplicar esse limite às medianas por minuto reduziria a nota comparável do Web de 7,46 para 7,04 e manteria o empate das opções Qt. O resultado 10 nesse recorte não certifica uso contínuo por horas.

Em integração e manutenção, CTk tem a vantagem do código existente, Qt dispõe de adaptadores Python diretos e Web exige bridge e preparação do bundle. A flexibilidade favorece o reaproveitamento potencial de componentes React. Em licenciamento e distribuição, os módulos adicionais do hook QML e a dependência do runtime Microsoft foram considerados separadamente. A avaliação de segurança leva em conta a fronteira das mensagens do host. O hardware modesto, a aceitação jurídica do pacote final e parte da homologação de DPI e acessibilidade ficam em aberto. Fundamentação de cada célula e sensibilidade (`DECISAO.md`)

**Widgets e Quick empataram no primeiro lugar nas quatro transferências de cinco pontos percentuais** entre fluidez e integração ou entre fluidez e hardware modesto. A ordem entre CTk e Web variou. Os intervalos integrais se sobrepõem. A preferência de engenharia por Widgets usa a menor memória, abertura e rolagem rápidas, foco visível no fluxo testado e menor complexidade de distribuição. Quick consumiu menos CPU na série regular e filtrou 10.000 itens mais rapidamente. A diferença de 11,90 ms entre os p95 do corpo na primeira série corresponde a uma captura por candidato; ela é insuficiente, por si só, para decidir entre as opções Qt.

**Recomendação condicional e contingência.** Homologar Widgets primeiro. Levar Quick como alternativa quando o design exigir animação ou desenho sob medida e o proprietário preferir a experiência no equipamento-alvo. A possibilidade de falha gráfica grave, distribuição insegura ou licença incompatível pode eliminar um candidato mesmo com boa nota. A homologação do protótipo na máquina escolar, DPI real e verificação do futuro pacote onedir e dos direitos de redistribuição precedem a adoção.

## Reproduzir e homologar

O laboratório histórico continha os quatro protótipos, scripts, inventários, amostras, medições e gravações. Os índices `README.md`, `RESULTADOS.md`, `HOMOLOGACAO.md` e `REVISAO.md` identificam o material original. A Community recuperou os resultados documentados e a [demonstração do GOAL 04](GOAL_04_QT_WIDGETS_ARCHITECTURAL_FOUNDATION.md#abrir-a-demonstração).

Em homologação futura, observar a abertura, as trocas de página, o redimensionamento, tema, foco, contraste, cancelamento e saída durante trabalho. Repetir no hardware escolar de referência, nos DPIs nativos de interesse e ao mover a janela entre monitores.

## Encerramento

**Investigação APROVADA COM RESSALVAS.** As medições e gravações sustentam a ordem de homologação. Ficam pendentes a percepção do proprietário, Windows 10 em instalação limpa, hardware modesto, DPI fracionário nativo em monitores físicos, acessibilidade com tecnologia assistiva, inicialização após reinício e validação do futuro pacote Qt. Nenhuma dessas lacunas recebeu uma pontuação favorável por suposição.

O laboratório ocupou **450.746.429 bytes lógicos (429,9 MiB)** no inventário final, incluindo ambientes, dependências, perfis exclusivos, dados brutos, fontes e gravações. O bundle React reproduzido manteve o mesmo SHA-256 usado na campanha. A verificação TypeScript, o build do bundle experimental, as verificações das dependências dos três ambientes, a compilação dos módulos Python do laboratório, o Ruff nos 31 scripts e os testes sintéticos da fila passaram. Na Commercial, a auditoria executou os 32 testes direcionados e as três sondagens reais de navegação citadas acima. A suíte integral do produto e o empacotamento comercial ficaram fora desta investigação de interface. Inventário final (`evidence/inventory.json`) · Testes da fila (`evidence/contracts.json`) · Resultado dos testes da Commercial (`official-audit/contracts.json`)
