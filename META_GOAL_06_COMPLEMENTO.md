# GOAL 06 · Refinamento complementar e recuperação de desempenho

**14 de dezembro de 2026 · Refinamento aprovado pelo proprietário.** A maior mudança visível está nas oito ferramentas. Em 1280 × 720 com zoom ajustado, a página do PDF fica inteira ao lado das opções e continua visível quando chega o resultado. Na fila, a mediana até a primeira pintura ao mudar de página caiu de 62,33 para 11,86 ms contra a referência. O seletor da primeira ferramenta voltou a responder assim que as preferências estão disponíveis. A primeira imagem PDF e a prévia gráfica Office ainda têm custos altos.

Este relatório compara a referência, a primeira revisão do GOAL 06 e o complemento. O [relatório de resultados](META_GOAL_06_RESULTADOS.md) reúne a campanha inicial, a validação de encerramento e as pendências. As capturas, gravações e saídas de teste ficaram fora do repositório.

## O que mudou na janela

A avaliação dos 51 pares de imagens da primeira campanha encontrou nove pares idênticos e diferença média de 0,66% dos pixels. A revisão concentrou-se na área de trabalho das ferramentas e preservou cores, fontes, ícones e navegação.

- Em janela larga, origem e configurações ficam acima do destino, do comando principal e do resultado. A prévia ocupa uma coluna independente, com zoom e restauração acima da página. As orientações continuam disponíveis depois da prévia. O botão Voltar divide a linha com o título quando há largura.
- Em coluna estreita os campos voltam a se empilhar. A largura útil, já ajustada à escala do texto, define as quebras. Em 520 × 600 com texto a 150%, a extração usa rolagem vertical, sem rolagem horizontal. A ação fica abaixo da dobra. O percurso por teclado e a rolagem até o foco continuam necessários.
- O fundo do visor usa a paleta do tema para distinguir o papel da superfície. O visor só aplica uma transformação diferente da atual. Alterar o zoom do quadro de áudio ou da página Office reutiliza a imagem. Redimensionar ajusta a apresentação do raster existente. A grade de opções só muda de posição quando muda o número de colunas.
- Os cartões e controles mantêm o foco visível e a indicação de seleção. As mensagens de processamento, erro e conclusão ficam junto à ação. O estado da prévia usa texto e descrição acessível. As notificações existentes e o movimento reduzido foram preservados. A navegação continua imediata.

### Comparação visual

A comparação visual usa a revisão intermediária como ponto de partida. Foram usados os mesmos materiais sintéticos, perfil descartável e janela de produção nos dois percursos. As coordenadas são relativas à janela de 1280 × 720 a 100%. O visor passou de **316 × 226 para 412 × 352 px** nas três rotas prioritárias, um aumento de 103% da área. O raster inicial de uma folha vertical passou de 160 × 226 para 249 × 352 px. É uma medida da área e resolução disponível, sem inferência sobre legibilidade para cada pessoa.

| Estado | Topo do visor antes (px) | Topo do visor depois (px) |
| --- | ---: | ---: |
| PDF para Word | 606 | 227 |
| Juntar PDFs | 541 | 227 |
| Extrair páginas | 560 | 227 |
| Extração concluída | 713 | 227 |

Os 11 pares também cobriram a janela estreita, o tema escuro, PDF para imagens, Imagens para PDF, pôster, áudio e Documentos para PDF. Na última rota, a origem TXT exibe o aviso de que não há prévia visual. O pôster mantém o mosaico acima da folha.

O vídeo contínuo de 26,5 s foi gravado na janela real a 1280 × 720, com interações automatizadas e pausas. Mostra zoom, restauração, troca entre ferramentas, seleção de documentos, troca de página e tema, extração de 3 e 1 nessa ordem e conferência de um resultado com duas páginas. A gravação começou com os arquivos carregados. Ela não serve para cronometrar a primeira abertura.

## Desempenho observado

**A** é a árvore de referência `9e2882079e04a7304b640842b6da112938412d70`. **B** preserva o código Python local do GOAL 06 antes do complemento. **C** inclui as mudanças desta rodada. Os processos foram executados em série, primeiro A–B–B–A e depois A–C–C–A. A coluna A usa os controles da segunda série, que cercam C. A coluna B é contextual, de outro intervalo de carga. A medição antecede o ajuste final de quebra dos campos de saída e a serialização da validação da pasta de instalação do LibreOffice. As capturas finais incluem o ajuste dos campos.

Windows x64, Core i3-10110U, quatro processadores lógicos, 3,84 GiB físicos, 1366 × 768 a 96 DPI, Qt 6.12 e Python 3.14.6. Cada processo abre a janela real com perfil novo e verifica a coleta dos workers ao fechar. Os ensaios de conversão, Office, captura e suítes ocorreram separados dos comparativos. O sistema, a memória disponível e os caches de disco continuam variáveis.

| Medida em ms | A | B | C |
| --- | ---: | ---: | ---: |
| Processo até sinal de prontidão | 4.169 | 3.544 | 4.162 |
| Processo até primeira pintura Qt | 4.351 | 3.746 | 4.388 |
| Pronta, exposta e com pintura observada | 4.420 | 3.820 | 4.456 |
| Primeira ferramenta, retorno da navegação | 39,45 | 44,97 | 28,94 |
| Primeira ferramenta, seletor habilitado | 39,67 | 17.939,65 | 151,00 |
| Primeira ferramenta, serviços disponíveis | 17.247 | 17.942 | 1.095 |
| Redimensionamento contínuo | 21,89 / 118,01 | 17,49 / 37,17 | 18,47 / 28,95 |
| Alternância entre 900 e 1280 px | 42,09 / 111,72 | 24,81 / 34,96 | 22,54 / 49,05 |
| Rolagem | 0,76 / 7,79 | 1,14 / 1,77 | 0,74 / 1,65 |
| Navegação | 7,23 / 21,13 | 7,03 / 26,90 | 6,95 / 20,64 |
| Tema | 17,04 / 97,22 | 16,75 / 64,37 | 14,01 / 41,29 |
| Abrir diálogo de confirmação | 271,78 | 97,85 | 223,09 |
| Exibir a fila a partir do estado vazio | 120,96 | 83,72 | 85,69 |
| Trocar de página na fila | 62,33 / 339,31 | 72,04 / 195,67 | 11,86 / 28,36 |

Valores únicos são medianas. Os pares indicam mediana / percentil 95 por posto, com pelo menos 20 eventos. Nas interações, o relógio termina no primeiro evento de pintura observado no aplicativo, ou no próprio diálogo quando é ele o alvo. Esse evento pode incluir outra atualização e antecede a composição final do Windows. O relógio de abertura começa antes de criar o processo. A primeira ferramenta é PDF para Word, com tempo contado desde a navegação. A observação externa dos serviços foi ampliada de 15 para 90 s após o primeiro ensaio incompleto. Os prazos do produto foram mantidos.

Por processo, o roteiro faz 25 passos de 8 px a partir de 1240, 20 alternâncias de largura, 50 navegações em cinco rotas, 20 trocas de tema, 20 rolagens de ponta a ponta em Configurações a 520 × 600, sete diálogos, seis entradas em fila com 100 itens e 12 mudanças de página. Há dois processos por coluna. As repetições dentro de cada processo compartilham caches.

### Diagnóstico e decisões

- **Abertura e fluidez.** A diferença de 36 ms até a janela utilizável frente a A é pequena diante da variação da primeira pintura, de 2,06 a 6,71 s em C e de 2,88 a 5,82 s em A. A lentidão generalizada de abertura e redimensionamento da rodada anterior não se repetiu de forma consistente. O diálogo em C ainda custou 223 ms e o p95 de saltos de largura ficou acima de B. Não há amostra suficiente para atribuir esses desvios ao código.
- **Pintura e estilo.** Na troca de tema foram 711 eventos de paleta em A e 684 em C, com sete eventos de preparação de controles e 106 pinturas em ambos. Um passo de redimensionamento teve 64 eventos de tamanho nos dois, quatro a sete pedidos de layout na referência e sete em C. A contagem não mede CPU por método. A inspeção e os eventos não isolaram uma regressão repetível no QProxyStyle ou na pintura personalizada que justificasse retirar os indicadores de foco e seleção.
- **Paginação.** O problema reproduzível foi a reconstrução das linhas. Ao trocar páginas disjuntas do mesmo tamanho, sem menu aberto nem botão pressionado, o painel reaproveita as linhas e atualiza identidade, descrição acessível, seleção, ícone, ação e progresso. O menu captura o UUID. Em uma troca observada, 45 eventos de preparação e 172 de tamanho passaram a zero, 107 pinturas passaram a 26 e 19 pedidos de layout passaram a cinco ou sete. A mediana do retorno lógico caiu de 52,78 para 1,40 ms contra A. A montagem inicial continua custando mais que a paginação.
- **Primeira ferramenta.** Em B, o seletor aguardou 15,34 e 20,54 s. A importação de `pypdfium2_raw` consumiu 14,31 s em um rastreamento. Agora as preferências salvas liberam a escolha de origem e destino antes de terminar a criação dos serviços. O worker atende solicitações acumuladas após a inicialização, importa o PDFium ao renderizar e cria o conversor Word sob demanda. Os 151 ms ainda superam os 40 ms de A, que liberava o seletor antes de recuperar as opções salvas.

### Do clique à primeira página PDF

Uma contraprova em processos novos enviou o mesmo PDF sintético de duas páginas assim que a escolha foi habilitada, sem tempo humano de seleção. O ponto final é o primeiro pixmap não vazio com contagem válida no visor. A chamada a `platform.system()` de `pypdfium2_raw` foi cronometrada sem substituir seu retorno. A biblioteca padrão deste ambiente consulta o Windows nessa etapa. O ensaio não separa as chamadas internas ao sistema.

| Processo | Seletor (s) | Consulta da plataforma (s) | Imagem desde a navegação (s) | Página seguinte (ms) |
| --- | ---: | ---: | ---: | ---: |
| B | 15,37 | 14,20 | 15,52 | 215 |
| C | 0,12 | 19,46 | 23,97 | 200 |
| A | 0,12 | 14,23 | 16,18 | 165 |
| A, repetição | 0,04 | 15,83 | 18,56 | 166 |
| C, repetição | 0,14 | 14,31 | 16,64 | 196 |

A importação deixou de atrasar os fluxos que dispensam PDFium. A primeira leitura PDF ainda paga esse custo. C foi mais lenta até a imagem na primeira tentativa e mais rápida na repetição. Não há evidência de redução sustentada desse tempo. Foram preservados os módulos de terceiros, o bloqueio de acesso ao PDFium e os pontos de cancelamento. Uma chamada externa já iniciada pode demorar para devolver o controle ao worker.

## Prévia Office e custo total

A melhoria histórica de 53,07 para 23,58 s foi medida no ensaio específico de verificação integral da imagem gerenciada. O código que usa buffers reaproveitáveis com quatro trabalhadores foi preservado nesta rodada. O inventário de 15.551 arquivos, a leitura integral, os hashes, a identidade e a nova enumeração continuam obrigatórios. Não há cache de autorização baseado em data e tamanho.

O novo ensaio usou um ODT sintético de 527 caracteres, a imagem gerenciada configurada explicitamente em perfil isolado e o serviço real de prévia. O relógio inicia na solicitação ao serviço, inclui a preparação anterior à criação do processo e termina após a resposta e a coleta. O texto é medido no callback. O ciclo de entrega e pintura da interface pode adicionar latência. O hash do ODT foi conferido ao fim de cada execução.

| Etapa | Primeira | Segunda | Terceira |
| --- | ---: | ---: | ---: |
| Texto intermediário | 27,9 ms | 26,2 ms | 90,5 ms |
| Primeira identificação do componente | 262 ms | 341 ms | 285 ms |
| Cópia validada da origem | 3 ms | 8 ms | 5 ms |
| Preparação linguística e perfil restrito | 0,54 s | 0,43 s | 0,65 s |
| Autenticação integral | 128,22 s | 53,95 s | 36,91 s |
| Parcela de leitura e verificação do conteúdo | 112,41 s | 39,82 s | 14,09 s |
| Criação do processo Windows | 29 ms | 20 ms | 35 ms |
| Espera pelo motor incluindo coleta | 18,04 s | 18,09 s | 18,03 s |
| Solicitação até resposta final | 147,54 s | 73,23 s | 56,68 s |

O prazo original de 18 s abrange a espera pelo motor. A verificação e a preparação ocorrem antes e o encerramento pode estender a espera medida. O custo de iniciar o processo no Windows não representa o tempo até o LibreOffice estar pronto para interpretar o documento. A verificação de conteúdo está contida na integral e não deve ser somada a ela.

Nas três leituras a árvore de processos foi recolhida após esgotar o prazo. O resultado final foi o texto e nenhuma imagem foi entregue. A terceira leitura observou o perfil e a pasta temporária de saída a cada 50 ms. A primeira mudança no perfil ocorreu 782 ms após iniciar o processo. Não apareceu PDF durante a observação. Esse marco confirma atividade, mas não separa por completo a inicialização interna da diagramação e exportação. A rasterização da primeira página sequer foi alcançada. As três leituras não reproduziram os 23,58 s históricos, com forte variação tanto na leitura dos arquivos quanto nas demais etapas da autenticação.

O texto real antecipado passou a aparecer também em Documentos para PDF enquanto a imagem é preparada. A entrega intermediária tem uma posição limitada e é vinculada ao cancelamento do pedido. A biblioteca interrompe a prévia pendente ao encaminhar o documento com sucesso. Um novo PDF visível, inclusive encaminhado antes de exibir a ferramenta, ou o início da conversão de documentos interrompe a prévia Office anterior. O texto já disponível permanece. As respostas finais passam pelo filtro de geração. Nos dois primeiros ensaios, cancelar no callback de texto devolveu o controle em menos de 1 ms adicional. Isso mede cancelamento antes da execução, sem extrapolação para um processo em andamento.

## Verificações e limites

- Windows nativo passou nos 93 testes dos dez módulos Qt em 107,94 s.
- Offscreen executou os dez módulos e mais sete de serviços em 79,52 s. Dos 246 testes, 241 passaram e cinco foram pulados. Quatro precisavam das ferramentas de mídia no diretório da aplicação. O teste de ponto de nova análise exige criar um link simbólico, indisponível sem elevação neste host.
- Após a última correção de largura dos campos de destino, os 23 testes de ferramentas passaram em Windows e os mesmos 23 passaram sem tela. As repetições compartilham casos com a primeira rodada.
- Ruff aprovou a análise e a formatação dos 204 arquivos. `git diff --check` passou. A galeria verificou os 22 PNGs, dimensões e destinos dos links locais. O vídeo contém 686 quadros.
- Os quatro testes de vídeo passaram na repetição em 24,89 s. O ensaio apontou a variável de diretório do módulo de teste para os componentes verificados do laboratório, sem instalar arquivos na aplicação. Resta o caso de link simbólico.
- As contraprovas exercitam o atraso de preferências e serviços, o reaproveitamento de linhas por UUID, o texto intermediário, a troca de leitor, o foco, o tamanho do visor, a posição dos campos, os erros e as descrições acessíveis. As revisões independentes de interface, fila e Office foram por inspeção. O encaminhamento antes da exibição ganhou teste específico.
- A validação foi direcionada. Permanecem pendentes a observação com professores, Narrador e alto contraste do Windows, DPI físico acima de 100%, outro computador, primeira abertura após reiniciar o Windows e tempo de composição pelo DWM. O texto ampliado da captura usa a preferência do aplicativo.

Os testes deste complemento antecedem a [regressão integral de encerramento](META_GOAL_06_RESULTADOS.md#validação-de-encerramento). Os totais de diferentes rodadas se sobrepõem.
