# GOAL 05.2 — Início e Downloads em homologação

Recorte 06.3 das [fichas 01 e 02](GOAL_05_SCREEN_MAPPING.md), sobre a baseline `8f1162bd99850a3cbed6c82909ea0bcb24ac1c8a`. A janela experimental usa a fila de downloads do EduDownloader. A publicação depende da homologação prática pelo proprietário.

## Abrir a janela no Windows

Execute a partir da raiz do repositório, com o ambiente local de Qt já preparado.

```powershell
Set-Location 'Baixador Escolar'
$env:QT_QPA_PLATFORM = 'windows'
& '..\.qt-lab\python.exe' -E -s -B -m ui_qt.main
```

O perfil de download fica em `%LOCALAPPDATA%\EduDownloader-Laboratorio\DownloadsQt`. O serviço procura ali os componentes segundo os contratos vigentes, inclusive os executáveis locais `yt-dlp.exe`, `ffmpeg.exe`, `ffprobe.exe` e `deno.exe`. A homologação de um download externo requer componentes já autorizados e provisionados **nesse perfil**. O serviço informa os componentes ausentes na linha do pedido. A pasta padrão é `Downloads` sob o perfil. Uma escolha em **Alterar** vale para os próximos pedidos da sessão. A aparência usa o INI de laboratório `JanelaQt`.

## Integração e comportamento

- Início conserva o campo de link. **Colar** lê a área de transferência no clique. **Continuar** e Enter aplicam a validação estrutural do produto e levam o link ao formulário de Downloads. Se já houver outro rascunho, a decisão padrão conserva a preparação. A admissão requer **Adicionar à fila**.
- Os quatro atalhos apresentam o nome, a finalidade e a indisponibilidade temporária de cada ferramenta na interface Qt. **Todas as ferramentas** e **Abrir meus arquivos** levam aos destinos existentes do shell. Os ensaios internos desses destinos estão identificados como exemplos.
- Downloads oferece MP4 em Melhor qualidade, 1080p, 720p, 480p e 360p. MP3 usa os perfis Econômica (128), Padrão (192) e Alta (320 kbps). Cada formato conserva sua seleção ao alternar. Cancelar o diálogo conserva o destino anterior. O botão de limpar do campo aparece com texto preenchido.
- A sessão monta um `DownloadRequest` imutável por admissão. Uma única `DownloadQueue` controla o `DownloadService`, o buffer de eventos, os workers e a ordem FIFO. A interface usa `items()`, `get()` e `blocked`. Cada linha pertence ao UUID admitido, apresenta a fase e oferece ações conforme o estado. A repetição move o mesmo UUID ao fim. Remoção, cancelamento e liberação seguem as decisões do coordenador.
- A página visível consulta snapshots a cada 100 ms enquanto há trabalho. Ela atualiza as linhas alteradas, conserva a seleção, suspende o timer quando fica oculta ou ociosa e consulta novamente ao voltar. Em andamento sem percentual, o estado textual acompanha a preferência de movimento. O botão **Retomar** recupera a fila bloqueada. A revisão de link conserva a confirmação de substituição. Abrir arquivo ou pasta usa o resultado do UUID escolhido e revalida o destino no momento da ação.
- A preparação do serviço e do log, a abertura pelo Windows e a espera pelos workers ficam fora da thread gráfica. Ao confirmar o fechamento, a sessão interrompe novos despachos e pede cancelamento imediato. A janela volta ao event loop até a fila confirmar a saída e os ensaios sintéticos terminarem. A saída direta do event loop também aguarda a liberação.
- A fronteira de produto fica em [functional/session.py](../ui_qt/functional/session.py). A especialização do serviço verifica o destino padrão do laboratório e delega a execução ao serviço existente. Os controles de componentes, rede, argumentos, Job Objects, validação de mídia, verificação pelo Windows e publicação continuam no núcleo. As entradas de demonstração e galeria usam composição própria. A suíte verifica o grafo de imports, o carregamento em processo novo e o staging por allowlist. A entrada oficial de fontes continua em `main.py` → `bootstrap.py` → `ApplicationFactory`.

## Homologação visual

A composição foi conferida com `src/App.tsx`, `src/index.css` e os recursos de `EduDownloader-UI-Lab`, usando a [paleta aprovada](GOAL_05_DESIGN_TOKENS.json) e a Nunito Sans local. No cliente de 1280 × 720, a lateral tem 224 px, a barra superior tem 64 px e o conteúdo começa a aproximadamente 47 px da lateral. O Início organiza quatro atalhos em uma linha. Downloads alinha formato, qualidade, destino e admissão, com dicas em uma coluna de 255 px. Em janela estreita, os grupos passam a ocupar linhas próprias. A seleção e os contornos essenciais seguem os requisitos de contraste do Design System.

O conjunto privado entregue na homologação inclui os dois temas, a fila vazia, quatro estados controlados, a fila inteira em cliente ampliado e recortes a 150% e em largura reduzida. As capturas usam o backend Windows, DPR 1, cliente Qt e o PNG local verificado pelo hash normativo. Os dados ilustrativos são admitidos em uma fila real ligada ao serviço de teste. O comparativo HTML dispõe os clientes lado a lado, com escala comum e opção 1:1. A referência usa uma renderização estática do JSX com o CSS do export e fonte local. A rasterização dessa coluna ocorre ao abrir o comparativo no navegador. As restrições do navegador desta sessão impediram obter um PNG direto do Figma Make.

Para repetir as capturas privadas, execute de `Baixador Escolar` e indique uma pasta de homologação fora do repositório.

```powershell
$env:QT_QPA_PLATFORM = 'windows'
& '..\.qt-lab\python.exe' -E -s -B -m tests.capture_qt_downloads "$env:TEMP\EduDownloader-05-2-capturas"
```

## Revisões independentes

| Especialista | Achado e correção |
| --- | --- |
| UX Qt | Reposicionamento da marca e da trilha, alternância sol/lua com a paleta resolvida, cores semânticas de conclusão e espera e faixa de materiais com altura mínima de 79 px. A revisão acompanhou as capturas e a geometria a 150%. |
| Arquitetura | Fila da sessão como única consumidora de eventos, caminho de fechamento também após saída direta do loop, limpeza em falha parcial da composição e perfis temporários nos ensaios da janela. |
| Segurança | Perfil separado para logs, componentes e locks, verificação dos caminhos fixos de log e destino, revalidação do arquivo antes de abrir e confirmação de encerramento efetivo da fila. |
| Desempenho | Linhas persistentes por UUID, atualização do progresso por snapshot, timer suspenso fora de Downloads. A materialização simultânea de uma fila cheia concentra o custo. |
| Regressões | Corrigidos a corrida na prontidão, o despacho durante uma abertura de arquivo pendente no fechamento, o nome longo sem espaços, a localização das confirmações e o movimento indeterminado. O cancelamento imediato do seletor nativo falhou no Windows. A janela passou a usar o seletor assíncrono de Qt Widgets e a tradução brasileira já fornecida pelo ambiente Qt. |

## Desempenho observado

Medição local em 10/12/2026, Windows x64, Python 3.14.6 e Qt 6.12.0. O ensaio offscreen alternou os cinco destinos no mesmo cliente 1280 × 720, Claro, texto a 100%, 96 DPI e DPR 1. Cada revisão teve 20 trocas de aquecimento e 1.000 medidas. O segundo intervalo termina no primeiro evento de pintura de um widget da página.

| Revisão | Navegação p95 | Até a primeira pintura p95 | Memória privada inicial → final |
| --- | ---: | ---: | ---: |
| 05.1, páginas provisórias | 9,658 ms | 18,347 ms | 37,58 → 37,71 MiB |
| 05.2, páginas funcionais | 3,196 ms | 5,372 ms | 43,16 → 43,29 MiB |

A janela passou de 260 a 343 widgets. O aumento inicial foi de 5,58 MiB. Houve uma série por revisão, sob carga variável do host, com conteúdo diferente nas duas páginas.

Em um painel de 704 × 480 com 100 itens sintéticos, alterar uma linha custou 3,248 ms no p95 e reaplicar o mesmo snapshot custou 0,191 ms. Em 520 ciclos, os 910 widgets mantiveram sua identidade e exatamente 520 atualizações de linha ocorreram. Com um item, os intervalos foram 3,272 ms e 0,022 ms. Montar 100 linhas simultaneamente custou 333,33 ms em uma medição. Esse pico importa se vários itens forem admitidos antes da primeira exibição. A apresentação pelo compositor e a percepção de fluidez em hardware escolar seguem em homologação.

## Verificações

A suíte da janela usa perfis temporários e serviços injetados. Exercita rascunhos, confirmação, Enter, clipboard, opções, seleção de destino, admissão concorrente com a execução, FIFO, cancelamento, repetição, recuperação da fila, revisão, abertura do resultado correto e remoção. O teste de fechamento opera um processo Python próprio, iniciado pelo `DownloadService` no Windows, e observa sua saída, o fechamento do pipe, a liberação do worker e o estado terminal.

```powershell
foreach ($backendQt in 'offscreen', 'windows') {
    $env:QT_QPA_PLATFORM = $backendQt
    & '..\.qt-lab\python.exe' -E -s -B -m unittest tests.test_qt_isolation tests.test_qt_task_contracts tests.test_qt_foundation tests.test_qt_design tests.test_qt_main_window tests.test_qt_downloads -q
}
```

Os ensaios de serviço são `tests.test_downloader`, `tests.test_download_queue` e `tests.test_downloader_job_lifecycle`. Os de preferências e caminhos são `tests.test_paths`, `tests.test_settings` e `tests.test_mp3_quality`. No ambiente do produto foram exercitados `tests.test_download_queue_ui`, `tests.test_bootstrap` e os casos de staging estático e despacho congelado de manutenção de `tests.test_edition_builds`.

| Verificação | Aprovados | Skips |
| --- | ---: | ---: |
| Qt offscreen | 52 | 0 |
| Qt Windows | 52 | 0 |
| Serviço, fila e Job Objects | 120 | 0 |
| Caminhos, preferências e perfis MP3 | 38 | 0 |
| Composição oficial e fila no shell Tk | 16 | 0 |
| Staging em pasta temporária e entrada de manutenção | 2 | 0 |

Foram 280 execuções aprovadas, contando os mesmos 52 casos nos dois backends. O ensaio adicional de clipboard real usou o backend offscreen isolado. A entrada `ui_qt.main` abriu em Windows com perfil temporário, exibiu a marca verificada, navegou de Início para Downloads com fila vazia e encerrou com a fila liberada. A regressão Tk emitiu o aviso conhecido de fallback para `circle_shapes`. Ruff 0.15.21 verificou o lint e a formatação dos arquivos Python do recorte.

O revisor visual inspecionou os dez PNGs finais. A captura do cliente Qt de 1366 × 1000 mostra a fila inteira com seus quatro estados. O ensaio ampliou a janela além da altura disponível no monitor e capturou sua superfície com `QWidget.grab()`. Os arquivos e seus hashes foram entregues junto ao comparativo privado.

Ficaram para avaliação prática posterior o DPI físico adicional, o leitor de tela, o alto contraste do Windows e o uso pelo professor. A marca e o comparativo ficam restritos à homologação local.

## Refinamento local da candidata

O proprietário confirmou o funcionamento dos downloads externos. Os formatos e cenários exercitados não foram discriminados. O cabeçalho agora alterna diretamente entre claro e escuro, tomando o tema aplicado como origem quando a preferência é Sistema. O botão mede 44 × 44 unidades lógicas. O histórico e Alt+Left continuam ativos. O progresso da fila usa vírgula decimal.
