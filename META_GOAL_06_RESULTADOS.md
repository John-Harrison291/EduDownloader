# GOAL 06 · Refinamento visual, acessibilidade e desempenho

**Etapa concluída em 14 de dezembro de 2026 com aprovação do proprietário.** As oito ferramentas aproveitam melhor o espaço, a fila reaproveita suas linhas ao paginar e os seletores aguardam apenas as preferências. A biblioteca e a ferramenta de documentos apresentam texto real enquanto preparam a prévia Office. A identidade visual e os refinamentos de interação foram aprovados.

A campanha inicial de 12 de dezembro avaliou as 17 interfaces. Houve concorrência de outras tarefas durante parte das medições. A [comparação sequencial de 14 de dezembro](META_GOAL_06_COMPLEMENTO.md) documenta a recuperação observada, as mudanças nas ferramentas e os custos restantes de PDFium e LibreOffice. Os indicadores abaixo descrevem a primeira campanha, salvo na [validação de encerramento](#validação-de-encerramento).

## Resultados da campanha inicial por recorte

| Recorte | Resultado local |
| --- | --- |
| 06.1 · Referência | Árvore limpa em `main`, commit `9e2882079e04a7304b640842b6da112938412d70`. Campanha nativa de 51 capturas, oito saídas conferidas e cópia das fontes pelo Git para as repetições intercaladas. |
| 06.2 · Design System | Profundidade leve no tema claro, borda tonal no escuro, raio centralizado e barra de rolagem com indicador arredondado. Comparação das 17 telas em cada tema. |
| 06.3 · Movimento | Uma animação curta no menu. Alternância de rota, execução, geometria, foco e navegação continuam imediatas. Movimento reduzido encerra o efeito. |
| 06.4 · Fluidez | Serviços de manutenção e cabeçalhos de ferramentas passam a ser criados sob demanda. A navegação típica levou 7 ms. O p95 lógico ficou em 30,4 ms. |
| 06.5 · Prévias e Office | Leitura com buffer reutilizável por trabalhador, autenticação integral, identidade de arquivo por handle no Windows, texto progressivo e descarte de resultados antigos. OCR e as duas variantes Office exercitados. |
| 06.6 · Uso por professores | Seleções encaminhadas preservam a origem. Os controles dependentes das preferências aguardam o destino salvo. Mensagens e prévias acompanham o estado real da operação. |
| 06.7 · Acessibilidade | Anúncios para resultados fora da página, descrição da prévia atualizada e foco exercitado. Matriz automatizada com 17 telas, seis tamanhos, seis escalas de texto e cinco fatores de DPI simulados. |
| 06.8 · Arquitetura | Serviços de manutenção criados no trabalhador serial, notificações da biblioteca por sinal Qt enfileirado, verificação de atualidade pela seleção ativa e encerramento coordenado. |
| 06.9 · Integração | Regressão integral offscreen de 1.292 testes, com 47 skips e zero falhas. Todos os 106 testes Qt passaram na rodada Windows. Oito saídas de ferramenta, ODT, DOCX, OCR, transferência e cancelamento conferidos. |

## Aspecto, movimento e uso das telas

A janela conserva EduDownloader Blue, Nunito Sans, os símbolos aprovados e os temas Sistema, Claro e Escuro. O painel funcional desenha uma borda e, no tema claro, uma base tonal de dois pixels. Isso delimita agrupamentos de campos sem criar uma superfície gráfica adicional por widget. No escuro, a diferença entre fundo e borda delimita o cartão. Os controles compartilham o estilo, os espaçamentos e a sinalização de foco. O polegar da barra de rolagem usa a paleta ativa. Trilho, setas, arraste e repetição usam a geometria e os controles do estilo Fusion. O botão de tema continua direto e a seta de retorno continua contextual. [Controles complexos e geometria no QStyle](https://doc.qt.io/qt-6/qstyle.html)

O menu usa uma `QVariantAnimation`, com a duração de 140 ms do token visual e curva `OutCubic`. Apenas a posição de pintura dos ícones e rótulos dos seis controles muda durante o efeito. Uma nova alternância retoma o valor desenhado. Animar a largura da coluna prejudicou um teste de foco e teclado durante a transição. Essa implementação foi retirada. A opção do aplicativo e a preferência de movimento do Windows controlam o efeito. Abertura, troca de página, notificações e listas extensas dispensam transições adicionais. QPainter e QProxyStyle cobrem o acabamento com as dependências existentes. Grupos de animação, QGraphicsEffect por cartão, QML e um segundo framework não ofereceram benefício demonstrado neste percurso. [QVariantAnimation no Qt for Python](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QVariantAnimation.html)

Na biblioteca, ordenar ou filtrar preservando a mesma entrada mantém a prévia. Uma nova varredura volta a conferir o arquivo. A seleção inicial automática existente foi conservada para apresentar o primeiro material sem clique extra. A leitura acontece fora da thread gráfica. Na ferramenta, encaminhar um arquivo evita reabrir o seletor. É possível voltar enquanto a página carrega as opções e o destino salvo. No fluxo de origem manual, escolher o material e acionar a conversão continuam sendo ações separadas. Os resultados oferecem acesso à saída produzida. Falha ou troca de seleção limpa imagem, ampliação e descrição acessível da prévia anterior. São percursos técnicos exercitados com material escolar sintético. A compreensão por professores aguarda observação de uso.

Um resultado concluído com a página oculta gera um anúncio acessível em português e conserva o foco onde a pessoa está trabalhando. A página de origem mantém o estado para consulta no retorno. O diagnóstico de movimento considera a preferência efetiva do Windows. Botões, seletores e listas continuam expondo sua semântica Qt. O percurso e os testes exercitaram teclado, foco, abertura e saída de menus, seleção, processamento, cancelamento, erros e resultado. O teste de consulta de interface acessível e as capturas cobrem aspectos diferentes da leitura por voz. Narrador, alto contraste do sistema e experiência com professores aguardam avaliação prática. [Anúncios acessíveis do Qt](https://doc.qt.io/qt-6/qaccessibleannouncementevent.html)

## Desempenho da janela na campanha inicial

Intel Core i3-10110U a 2,10 GHz, quatro processadores lógicos, 3,84 GiB físicos, Windows x64 build 26300, tela informada de 1366 × 768 a 96 DPI, DPR 1. CPython 3.14.6, PySide6 Essentials e Qt 6.12.0. Foram usados perfis temporários e a mesma janela de produção em ambas as versões. Houve concorrência de CPU, memória e disco com outras verificações do laboratório. Durante os ensaios Office simultâneos, a memória atingiu 97–99% de uso, com mínimo observado de 8,91 MiB disponíveis. Os contadores físicos de disco não forneceram série válida.

O relógio da abertura começa no processo pai antes de iniciar o Python. A série Windows intercalou oito processos novos na ordem ABBAABBA, quatro por versão. Dois por versão também fizeram o percurso inteiro. O cache físico de arquivos ficou sob controle do Windows. A primeira abertura observada da referência sob carga levou cerca de 8,4 s. A comparação abaixo mede processos frios com cache de sistema previamente usado. Boot limpo, cache físico frio e apresentação efetiva pelo compositor ou monitor aguardam ensaio instrumentado.

| Tempo desde o lançamento · mediana em s | Antes | Depois |
| --- | ---: | ---: |
| Retorno de show | 4,397 | 4,959 |
| Sinal real de prontidão | 4,384 | 4,916 |
| Primeiro evento de pintura Qt | 4,740 | 5,426 |
| Amostra com janela exposta e pintura observada | 4,901 | 5,608 |
| Fechamento coordenado da janela | 0,045 | 0,027 |

A tabela seguinte dá medianas e p95 em milissegundos. A primeira coluna de cada versão mede o retorno da ação. A segunda mede o primeiro evento de pintura Qt observado depois da ação, incluindo a espera pelo loop. A amostragem de pintura de uma janela com vários controles pode captar outro widget dessa janela. Os percentis usam a posição de ordem superior para séries de pelo menos 20 observações. Para amostras menores consta somente a mediana.

| Ação · n por versão | Antes lógico / pintura | Depois lógico / pintura | p95 antes lógico / pintura | p95 depois lógico / pintura |
| --- | ---: | ---: | ---: | ---: |
| Navegar · 100 | 6,3 / 11,5 | 7,0 / 12,2 | 23,1 / 34,9 | 30,4 / 49,5 |
| Tema · 40 | 3,1 / 21,6 | 3,3 / 23,7 | 17,2 / 48,4 | 15,7 / 58,2 |
| Redimensionar · 40 | 20,8 / 40,9 | 28,7 / 60,7 | 51,9 / 96,0 | 83,8 / 133,9 |
| Rolar · 40 | 0,25 / 0,84 | 0,27 / 1,16 | 1,09 / 4,22 | 1,17 / 30,68 |
| Abrir diálogo · 14 | 33,7 / 37,9 | 62,7 / 66,1 | — | — |
| Menu com movimento habilitado · 24 | 3,2 / 8,1 | 3,8 / 8,8 | 10,4 / 14,4 | 9,9 / 18,0 |
| Menu com movimento desabilitado · 24 | 3,9 / 8,9 | 4,2 / 8,3 | 11,9 / 15,8 | 15,3 / 18,2 |
| Exibir 100 itens na fila · 12 | 72,9 / 103,5 | 91,1 / 122,5 | — | — |
| Mudar página da fila · 24 | 69,7 / 82,9 | 75,1 / 90,3 | 104,4 / 123,8 | 157,5 / 187,4 |

A paginação limita cada página a cinco linhas e preserva as ações individuais de cancelamento e recuperação. Na primeira revisão, a pintura variou de 85 a 299 ms com 100 registros. O histórico de 4.832 ms precede a paginação e pertence a outra campanha. O complemento conservou a paginação e reduziu o custo de trocar as linhas. Na biblioteca já existe projeção de dados separada da apresentação. As capturas incluem mil registros e os testes cobrem projeções maiores.

A mediana de CPU ociosa foi 0,39% de um núcleo nas duas versões. No percurso ativo, passou de 54,3% para 47,1%. Para doze alternâncias do menu, a CPU com movimento habilitado foi de 0,281 a 0,367 s, e com movimento desabilitado foi de 0,383 a 0,438 s, comparando antes e depois. São duas séries por configuração, com carga variável e repinturas da própria alternância. Elas sustentam o uso de um efeito curto e interrompível, mas não isolam o custo de um quadro. Os números não demonstram uma melhoria geral de fluidez. A meta de p95 lógico de navegação inferior a 30 ms ficou por 0,4 ms. Redimensionamento e fila ultrapassaram a meta preferencial de 100 ms de pintura.

Em cinco voltas pelas rotas, cada execução final estabilizou em 1.306 widgets, 21 threads e zero filhos nas últimas amostras. As duas últimas voltas de cada execução mantiveram 94,62 ou 92,59 MiB privados, respectivamente. O working set final foi 121,99 ou 111,54 MiB. Na referência, os finais foram 95,25 ou 94,79 MiB privados e 116,51 ou 116,33 MiB de working set. Houve um filho transitório em uma volta das duas versões. A janela esperou o encerramento dos workers. A amostra cobre apenas cinco voltas.

## LibreOffice, prévias e OCR

As imagens de execução 26.8.3.1 usam inventários vinculados ao MSI aprovado. Cada um dos quatro leitores reutiliza até 256 KiB. Cada arquivo inicia um SHA-256 novo. O leitor confere caminho final, tipo, tamanho e identidade do handle, lê todos os bytes, compara o digest e confere o estado novamente. A segunda enumeração detecta inclusões, remoções ou alterações durante a operação. Identidade da raiz, validação do catálogo, recusa de redirecionamentos, exclusão durante o uso e coleta dos processos continuam nos serviços existentes.

| Imagem | Cobertura | Parede antes / depois | CPU Python antes / depois |
| --- | --- | --- | --- |
| Gerenciada · ABBA | 15.551 arquivos, 1.312.750.202 bytes por chamada | 56,63 e 49,50 s / 24,61 e 22,56 s | 46,36 e 45,78 s / 24,83 e 25,02 s |
| Completa · uma chamada por revisão | 19.423 arquivos, 1.584.132.037 bytes | 401,63 / 339,98 s | 61,48 / 36,33 s |

Na primeira conversão gerenciada de referência, identificar o componente levou 76 ms. A identificação da variante descartada consumiu 3,18 s e as duas enumerações da variante correta, 4,10 e 4,87 s. O caminho de abertura, leitura, digest e fechamento ocupou 149,36 s dos 162,02 s da verificação. Em uma DLL de 151,9 MB, a mediana foi 247 ms para ler e 959 ms para ler e calcular o digest (n=3). A preparação do perfil e a cópia do DOCX levaram 14 e 2 ms. A trava usa tentativa imediata. Os tempos por estágio podem se sobrepor. O Job Object do Windows mede inicialização, conversão e encerramento do motor em conjunto.

**Fronteira de confiança.** Tamanho e data podem ser preservados após uma substituição. Um cache baseado nesses atributos permitiria reutilizar uma decisão de execução obsoleta. A solução adotada otimiza a leitura integral. O cache de prévia é separado da autorização dos componentes. Para o arquivo do professor, usa identidade e ChangeTime consultados no handle Windows e confere o arquivo antes de publicar texto intermediário ou resultado final. Sem identidade adequada, responde com indisponibilidade. O ensaio com PNG reescrito no mesmo arquivo, mesmo tamanho e mtime restaurado reproduziu pixels antigos na referência e novos na revisão. O parser textual de Office impõe limites de entrada e de membros da coleção. O limite de membros do ODT passou a ser exercitado diretamente.

A biblioteca apresenta texto extraído do DOCX ou ODT enquanto o renderizador tenta obter a primeira página. Somente o pedido da seleção ativa pode publicar atualizações. Ler outra seleção cancela o pedido anterior e resultados atrasados são descartados. A prévia conserva as dimensões e os limites de cache da implementação homologada. Na referência, uma tentativa gerenciada entregou texto apenas após 54,73 s. Na revisão, o primeiro texto válido chegou em 216,5 ms e os seguintes em 23,8 e 50,1 ms. As duas leituras canceladas retornaram em mais 8,6 e 1,2 ms. Uma leitura mantida até o fim sob sobrecarga devolveu o texto em 565,74 s, após tentar a imagem e recolher o motor. O prazo de 18 s se aplica ao processo de prévia Office, após a autenticação. Essa distinção explica por que o tempo total pode ser muito maior.

| Prévia sem reutilização de serviço anterior | Mediana antes / depois · ms | Acerto imediato de cache antes / depois · ms |
| --- | ---: | ---: |
| PNG sintético 1920 × 1080 | 67 / 116 | 1 / 3 |
| PDF sintético com quatro páginas | 55 / 143 | 1 / 2 |
| Vídeo MP4 de dois segundos | 812 / 996 | 1 / 2 |
| DOCX textual com componente ausente | 4 / 4 | 1 / 2 |

Três serviços novos por formato, cada um seguido de uma consulta ao próprio cache, sob cargas diferentes. A recuperação aquecida continua na faixa de milissegundos. A série não demonstrou ganho adicional nesse indicador. A edição concorrente e o conteúdo real são parte do critério de sucesso.

O DOCX gerenciado produziu PDF real de uma página. As conversões de referência levaram 294,91 e 208,18 s e a final levou 356,29 s sob carga. Na primeira referência, o motor ocupou 132,25 s. No ensaio final, o Job contabilizou quatro processos, zero ativos no retorno, 35,13 s de CPU e 261,49 MiB de pico de commit. Na imagem completa, a referência produziu o PDF em 929,63 s e uma repetição final concorrente foi interrompida para liberar memória. A diminuição de custo comprovada está no verificador e no tempo até o primeiro conteúdo útil. O resultado final de conversão depende também da carga e do motor.

**O ODT gerou um PDF válido pelo caminho normal de produção.** Com perfil local descartável e o diretório de operação escolhido pelo próprio serviço, a imagem gerenciada converteu a amostra escolar em 180,68 s. A releitura independente confirmou duas páginas. A primeira contém “Ciências e educação 2026” e 526 pixels vermelhos. A segunda contém “Revisão da página 38” e 449 pixels verdes.

Em ensaios com diretório temporário injetado, houve tentativas em que a imagem foi recusada antes do processo por conteúdo extra. Nas tentativas que chegaram ao motor, o launcher devolveu zero com a árvore recolhida, stdout e stderr vazios e nenhum PDF. Isso ocorreu na gerenciada em 235,24 s, na cópia completa autenticada em 298,41 s e também na árvore de referência em 578,69 s sob as condições desse ensaio. A conversão rejeitou a saída com `documents_unexpected_engine_output`. Uma amostra ODT mínima havia apresentado o mesmo diagnóstico em 184,25 s. Dois minidumps do motor registraram exceção C++ `0xe06d7363`. A origem da exceção permanece indeterminada. A diferença entre diretórios faz parte das condições observadas. O teste não isola um limite exato de comprimento de caminho.

Nas prévias dessa mesma amostra escolar, o ODT apresentou as duas frases corretas em 110 ms e o DOCX em 8 ms. Os resultados terminais foram textuais em 390,93 e 258,59 s. Com diretório curto, o texto veio em 118 e 9 ms e os terminais textuais em 56,57 e 51,25 s para ODT e DOCX, respectivamente. Os dois originais conservaram seus hashes. As prévias reais de PNG, PDF e vídeo entregaram imagem, e o texto da prévia Office foi legível durante a espera. Na repetição final sem a suíte concorrente, o ODT com hifenização apresentou 527 caracteres em 88 ms e fechou em 61,88 s com texto. A rasterização Office sob o prazo de 18 s ficou sem confirmação nesta campanha.

O OCR usou Tesseract 5.5.4 e o modelo português fast autenticado. A mesma frase com texto e números foi reconhecida nas três repetições de cada revisão. A mediana do reconhecimento foi de 4,31 para 7,33 s sob cargas distintas. O Job atingiu pico de 15,75 MiB nas duas versões. Cancelar e coletar o filho levou 0,336 e 1,298 s. O motor PDF para Word e os modelos aprovados continuam sendo os já homologados.

## Geometria, arquivos e evidência visual

A matriz combina 520 × 600, 1024 × 768, 1280 × 720, 1366 × 768, 1920 × 1080 e 2560 × 1440 com texto a 90, 100, 110, 120, 125 e 150%. Cada fator de DPI offscreen (100, 125, 150, 175 e 200%) produziu 612 observações, totalizando 3.060. A consulta de acessibilidade retornou uma interface para todas as páginas. Não houve intervalo de rolagem horizontal de página. Em 1280 × 720 e texto a 100%, as oito ações principais ficaram dentro da altura útil em todos os fatores. A rolagem vertical atende janelas pequenas e texto ampliado. A comparação mostra a coordenada inferior de cada ação e a altura disponível. O backend Windows repetiu as 612 combinações no DPR físico 1, com o mesmo resultado de rolagem, acesso e ação visível. Os testes de estilo exercitam contraste mínimo de 4,5:1 para avisos e 3:1 para o foco no botão verificado, nos dois temas. Esses contadores não detectam sozinhos todos os truncamentos de texto. DPI nativo físico foi observado somente a 100%.

Cada versão tem 51 capturas pela campanha das 17 telas em claro e escuro, oito resultados e nove estados adicionais. O percurso de interação da primeira campanha acrescenta 13 pares, inclusive foco, hover, pressionado, prévia, notificação e cancelamento. Na imagem de Início há uma diferença de hover decorrente da posição do ponteiro. A campanha padronizada usa a marca de laboratório da fixture e a janela funcional. O percurso de interação usa a marca de produção. Oito produtos por versão foram reabertos e têm SHA-256 nos manifestos. As saídas incluem PDFs de 4, 2, 1, 1 e 4 páginas, DOCX cujo texto foi verificado, PNG 1240 × 1755 e MP3 de 2 s inspecionado com FFprobe.

O vídeo foi gravado diretamente do handle da janela com gdigrab em 1080 × 680, 196 quadros em aproximadamente 8 s (24,5 quadros/s efetivos, captura configurada a 30). O roteiro usa fila e transporte sintéticos para reproduzir a fila ativa e o cancelamento. A produção do pôster é real. A sequência acompanha abertura da janela, alternância de menu e tema, navegação, prévia, preparo, resultado, rolagem, mudança de tamanho e cancelamento. A tela gravada conserva as dimensões iniciais quando a janela muda de tamanho. O capturador perdeu o handle no fechamento e saiu com código zero. A coleta dos workers foi verificada pelo roteiro. O vídeo documenta esse percurso e sua cadência observada.

## Revisões independentes e histórico de regressão

| Área | Evidência e decisão |
| --- | --- |
| Desempenho | Alto impacto no primeiro conteúdo Office. Comparou A/B do SHA-256, desfecho do motor, prévias, CPU, OCR e encerramento. A medição sustenta o buffer por leitor e a publicação de texto. O motor e a inicialização permanecem caros. |
| Segurança | Reviu catálogo, abertura e identidade de cada handle, cancelamento, concorrência e segunda enumeração. Indicou falhar quando a identidade do arquivo de prévia é desconhecida e limitar o parser ODT. Ambas as condições têm correção e regressão. |
| Arquitetura | Reproduziu abertura do primeiro seletor antes da carga do destino salvo. A primeira ação dependente das preferências agora aguarda o trabalhador. Reviu criação tardia do instalador, estado pendente, sinais e encerramento. |
| Interface e acessibilidade | Conferiu capturas, hierarquia, foco e ações em 1280 × 720. Identificou descrição e imagem antigas durante a troca de documento e falta de anúncio fora da página ativa. As correções foram integradas. Narrador e alto contraste permanecem pendentes. |
| Regressão | Reviu o diff, exercitou Qt nos dois backends, PDF, FFmpeg, transferência local e cancelamento. Diferenciou falha da mídia sintética sem áudio de falha do serviço, repetiu com vídeo e áudio válidos e verificou bytes e encerramento. |

O download independente usou serviço de produção, componentes validados e HTTP de loopback controlado. O arquivo com áudio e vídeo de um segundo tinha 13.338 bytes na origem e no destino, com SHA-256 `5a88b0a715765beb7b67c1b36fa4e6dd5de215469488ec2718eebacd524cb76c`. A operação ativa separada aceitou cancelamento, chegou a CANCELLED e recolheu os auxiliares. A primeira tentativa sob saturação e outra com vídeo sem áudio não produziram sucesso. A fila de 100 pedidos deu mediana de 0,005 ms na leitura do snapshot em memória em ambas as versões. Em três repetições por versão, todos os 100 terminaram cancelados, com pipe fechado e trabalhadores recolhidos. A mediana do fechamento passou de 1,756 para 1,194 s. Conversão Office cancelada em paralelo com leitura PDF preservou o destino. A recuperação persistente é coberta separadamente pelos testes da fila, e a pintura está na série da janela.

Os grupos dirigidos se sobrepõem à suíte integral. A revisão independente registrou 32/32 em Windows, 24/24 offscreen, 48 aprovados e um skip em 49 testes PDF e dois testes nativos de mídia aprovados. Na primeira suíte completa houve 1.292 testes, 47 skips e seis módulos com falha. Três módulos usavam clones locais que dependiam de um auxiliar do Git restrito nesta sessão. A fixture passou a criar um bundle e dele fazer um clone real com checkout e política de fim de linha. Um teste de PATH comparava a grafia da pasta temporária com a grafia canônica devolvida pelo Windows. Agora compara um componente inteiro do PATH com o caminho esperado segundo a semântica do sistema. Os outros dois casos envolveram a trava entre processos sob carga e uma ação antes de as preferências ficarem prontas. O teste sincroniza a liberação com um sinal do próprio processo filho, mantendo os prazos das verificações de saída e encerramento. A primeira captura final também excedeu o prazo sob saturação e foi repetida integralmente. Na primeira rodada conjunta de cinco DPIs, o processo terminou depois do primeiro fator. Os demais passaram em execuções sequenciais com os mesmos critérios.

Na segunda regressão conjunta, foram contabilizados 1.292 testes e 47 skips, com três módulos afetados. A asserção de PATH ainda usava a grafia anterior. O encerramento de um trabalho sintético da janela de laboratório e a conversão real de áudio excederam os prazos durante o uso simultâneo de Office. Na campanha nativa por módulos, o carregamento de serviços ao abrir a primeira ferramenta excedeu o prazo de uma espera que repetia `QTest.qWait`. O teste passou a executar o loop Qt com o mesmo prazo de 12 s. O reteste nativo desse caso passou e o carregamento medido levou 8,65 s. A primeira execução nativa conjunta também teve uma expiração no trabalho sintético em página oculta. Os testes continuam verificando resultado e liberação dos processos.

A terceira regressão integral, com temporário privado e atividade concorrente, teve 1.292 testes, 47 skips e um módulo com erro. O processo filho já estava encerrado, mas o Windows recusou apagar `tree.stderr` durante a limpeza da fixture do Job Object. O erro de compartilhamento ficou registrado. Na campanha Qt com Windows, o teste de áudio aguardou a prévia além do prazo quando outras operações estavam ativas. O reteste individual passou em 15,65 s. Na repetição dos **106 testes Qt com backend Windows**, todos passaram em 95,07 s.

**Regressão integral de 12 de dezembro, sem conversões concorrentes.** O executor oficial terminou com código 0 e contabilizou **1.292 testes, 47 registros de skip e zero módulos com falha** no backend offscreen. Cada módulo executou em um processo Python novo. Os 47 skips se distribuem por BtbN (15), Deno (18), conversão de documentos (1), prévias de conteúdo (4), regressões históricas (1), arquivos locais (1), mídia (3), PDF (1), runtime Python (1) e yt-dlp (2). Os motivos incluem insumos de proveniência externos ao checkout, componentes de mídia opcionais no caminho padrão da suíte, permissões para links no Windows e um cenário próprio de POSIX. Os ensaios de mídia no perfil com FFmpeg/FFprobe 8.1.2 aprovados constam à parte.

Ruff 0.15.21 aprovou a análise e a formatação de 204 fontes. A importação da cadeia oficial e os testes de isolamento do Qt foram exercitados. O `pip check` do ambiente de execução respondeu sem dependências quebradas. O verificador do perfil **de build** e o `pip check` com PyInstaller apontaram a ausência de `setuptools==84.0.0`. Os demais wheels usados no ensaio foram conferidos contra o lock e instalados em diretório privado. O wheel de setuptools não foi localizado entre os insumos locais e a obtenção normal falhou. Não houve build de publicação.

## Validação de encerramento

A revisão comparou as alterações com `9e2882079e04a7304b640842b6da112938412d70`. O conjunto aprovado continha 31 arquivos Python. A revisão final identificou um risco adicional no primeiro uso do instalador. A validação do destino e a instalação podiam construir instâncias distintas do serviço em dois executores e perder o acompanhamento de uma instalação pendente. Ambas as operações agora passam pelo executor serial de manutenção. A consulta do estado pela interface continua sem criar o serviço.

O teste adicional em [test_qt_internal.py](Baixador%20Escolar/tests/test_qt_internal.py) mantém a validação em andamento, verifica que a confirmação de instalação não é solicitada e confere a pasta aplicada ao término. Esse é o 32º arquivo Python do conjunto. Os demais arquivos são o [roadmap](ROADMAP.md) e os dois relatórios. As esperas de teste sincronizam a ação com a prontidão dos serviços sem ampliar os prazos de cada espera. O tempo total de um caso pode incluir mais de uma espera.

As campanhas de encerramento usam processos sequenciais e perfis descartáveis. A regressão integral executa cada módulo em um processo novo. A campanha Windows usa todos os módulos Qt. Os casos Qt se sobrepõem aos da suíte integral.

**Regressão integral da composição oficial.** O executor terminou com código 0 em 77 módulos. A soma dos totais do executor foi de 1.295 testes e 47 registros de skip, sem falhas. Esse total usa o campo `Ran` do unittest. Há skips de classe antes de iniciar os métodos, por isso a subtração simples não determina o número exato de aprovações. Os 109 testes dos 12 módulos Qt passaram no backend `offscreen`, inclusive a nova verificação do destino. A correção de manutenção foi incorporada durante a execução, antes de os módulos Qt serem carregados. A validação visual e os ensaios extensos de desempenho foram preservados das campanhas anteriores.

Os 47 registros mantiveram a distribuição da campanha inicial. Houve 36 em módulos de proveniência (15 de BtbN, 18 de Deno, um do runtime Python e dois de yt-dlp), quatro em prévias de conteúdo, três em mídia e um em cada módulo de documentos, regressões históricas, arquivos locais e PDF. Entre os motivos estão a ausência de insumos externos e executáveis no caminho padrão, as permissões de links e um caso de POSIX. Em `test_goal15_regressions`, a classe de vídeo nativo registrou um único skip em `setUpClass` para cinco métodos. Os testes separados com ferramentas de mídia verificadas estão descritos no [complemento](META_GOAL_06_COMPLEMENTO.md#verificações-e-limites).

**Windows e verificações estáticas.** Todos os 109 testes Qt passaram no backend `windows` em 136,54 s, sem skips. Ruff 0.15.21 aprovou a análise e a formatação dos 204 arquivos. A verificação de espaços com `git diff --check` passou. O conjunto de publicação contém somente fontes Python, testes e documentação Markdown. Capturas, vídeos, ambientes, componentes e registros de laboratório ficaram fora do commit.

**Limite da entrega.** A conferência separada com `python -B validate_build_environment.py` retornou código 1. A única divergência apontada em relação ao lock foi a falta de `setuptools==84.0.0`. A validação de código-fonte não homologa o ambiente de build para gerar uma nova distribuição.

### Como repetir a validação

Use o ambiente de execução da composição Qt com as versões do [lock](Baixador%20Escolar/requirements-build-hashes.lock) e as dependências de teste. A partir de `Baixador Escolar/`, execute uma etapa por vez em PowerShell.

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:QT_QPA_PLATFORM = 'offscreen'
python -B run_test_suite.py
$env:QT_QPA_PLATFORM = 'windows'
$qtTests = Get-ChildItem -File tests\test_qt_*.py | Sort-Object Name | ForEach-Object { "tests." + $_.BaseName }
python -B -m unittest -v $qtTests
ruff check .
ruff format --check .
git diff --check
```

As fixtures de proveniência e empacotamento criam repositórios temporários independentes com identidade sintética. O clone local a partir de um bundle mantém o checkout real, a aplicação de atributos e a conferência dos bytes.

## Pendências preservadas

- **PDF.** A inicialização do PDFium continua cara. A primeira imagem levou 16,64 e 23,97 s nas duas leituras da revisão complementar. A escolha do arquivo já responde antes dessa etapa.
- **LibreOffice.** A mediana histórica da verificação integral da imagem gerenciada caiu de 53,07 para 23,58 s. A autenticação nas prévias posteriores variou de 36,91 a 128,22 s. O motor atingiu o limite de 18 s nas três tentativas gráficas e o texto foi mantido. O tempo total inclui a autenticação anterior à execução. A imagem completa também requer acompanhamento.
- **Experiência e acessibilidade.** Faltam observação com professores e homologação em outros computadores escolares, Narrador, alto contraste do Windows e DPI físico acima de 100%. Medir a abertura após boot frio, a resposta sob carga prolongada e a apresentação efetiva pelo compositor do Windows.
- **Build e distribuição.** A falta de `setuptools==84.0.0` no ambiente de build avaliado permanece em aberto. Seguem pendentes a comprovação offline dos wheels, os caminhos de depuração dos binários, a atualização online dos componentes e o ciclo real de instalação e remoção. Segurança, conformidade, licenças, proveniência, redistribuição, empacotamento e homologação final permanecem nas etapas previstas no roadmap. A [release 3.0.0](https://github.com/John-Harrison291/EduDownloader/releases/tag/v3.0.0) corresponde à composição anterior.

O encerramento abrange o código-fonte e a documentação. A versão e a licença foram preservadas. O GOAL 07 não foi iniciado.
