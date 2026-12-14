# META GOAL 08 — Expansão das ferramentas educacionais

**GOAL 08 concluído e aprovado pelo proprietário em 14 de dezembro de 2026.** O aceite abrange os quatro recursos, os recortes 08.1 a 08.8 e a [investigação complementar da compressão](META_GOAL_08_COMPRESSAO.md). O proprietário aprovou manter exclusivamente a compressão sem perdas no produto. O escopo de publicação é o código-fonte. A release 3.0.0 mantém seus sete ativos.

## 1. O que mudou para o professor

- **Criar pôster ou painel** recebe uma imagem ou uma página de PDF. O professor escolhe a grade ou informa medidas em centímetros, vê a montagem e ajusta o enquadramento antes de salvar.
- **Organizar PDF** reúne páginas de diferentes arquivos. É possível selecionar, mover, girar, duplicar, excluir, desfazer e refazer antes de produzir um novo PDF.
- **Comprimir PDF** faz uma tentativa automática sem perdas. Mostra os tamanhos e a economia. Se a redução for insuficiente, preserva o destino e não cria uma cópia.
- **Documentos para PDF** acrescenta RTF simples, PPTX, ODP, XLSX e ODS ao fluxo existente. TXT agora produz texto selecionável e pesquisável diretamente.

O catálogo tem **dez ferramentas**. PDF para Word continua em modo único, com OCR local quando necessário. Permanecem Juntar PDFs, Extrair páginas, Imagens para PDF, PDF para imagens e Extrair áudio de vídeo. O produto continua gratuito, com processamento local dos materiais e sem telemetria. O ensaio inicial usou exemplos sintéticos. O complemento incluiu também dois originais escolares, que permaneceram privados.

## 2. Pesquisa e diagnóstico

Na revisão inicial de `9950ef6f46ed201ae47267660314df0e8bce3e42`, os motores estavam em `Baixador Escolar/`. O levantamento identificou o planejador em `print_layout.py`, a exportação em `poster_tools.py`, os serviços em `pdf_tools.py` e `documents_tools.py`, a estimativa em `image_preparation.py`, as prévias em `file_preview.py` e `pdf_previews.py` e a publicação em `file_publication.py`. O catálogo, as fichas, a biblioteca e a publicação Qt ficam em `ui_qt/functional/`. As escolhas persistentes estão em `settings.py`.

O [Poster Creator da ByteDo](https://poster-creator.bytedo.com.br/) orientou a investigação de eixos independentes, ajuste manual, encaixe, preenchimento, deformação explícita e medidas. A [organização de páginas](https://www.ilovepdf.com/pt/organizar-pdf) e a [compressão do iLovePDF](https://www.ilovepdf.com/pt/comprimir_pdf) serviram de referência para a combinação de materiais e para a comunicação do resultado. A referência oferece níveis de compressão. Aqui há uma única tentativa conservadora. A comparação externa foi de propostas de interação. Nenhum documento foi enviado, nenhuma saída remota foi medida e não há alegação de superioridade global. Não foram copiados ativos, identidade ou código.

- A documentação do pypdf sobre [transformações e recortes](https://pypdf.readthedocs.io/en/stable/user/cropping-and-transforming.html) e [tamanho de arquivos](https://pypdf.readthedocs.io/en/stable/user/file-size.html) orientou a preservação de recursos e a redução sem perdas. Foram conferidas as APIs da instalação local. Recorte visual pode preservar conteúdo fora da parte exibida.
- O [Pillow](https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html) fornece leitura, orientação e redução de imagens. O [PDFium via pypdfium2](https://pypdfium2.readthedocs.io/en/stable/python_api.html) serve à prévia e à validação de pixels, com exclusão mútua.
- O [QListView do Qt](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QListView.html) permite layout em lotes sobre um modelo único. A avaliação do [QPdfWriter](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QPdfWriter.html) favoreceu manter o gerador TXT no serviço independente de Qt, com os pacotes já distribuídos e mapeamento de caracteres verificável.
- A lista de [filtros do LibreOffice](https://help.libreoffice.org/latest/en-US/text/shared/guide/convertfilters.html) orientou os ensaios de formatos. A admissão exigiu inspeção local e verificação do conteúdo produzido. As políticas de atualização de vínculos consideram as enumerações diferentes de [Writer](https://github.com/LibreOffice/core/blob/master/sw/inc/linkenum.hxx) e [Calc](https://github.com/LibreOffice/core/blob/master/sc/inc/global.hxx#L406-L412).

## 3. Arquitetura

A entrada oficial, a fábrica e a manutenção do portátil permanecem inalteradas. As fichas persistentes entregam pedidos ao coordenador. A thread gráfica mantém os widgets e os pixmaps. Os workers fazem leitura, validação, planejamento, renderização e escrita. O executor da área de ferramentas mantém duas threads para as operações, incluindo as novas rotas. A capacidade de proprietários de prévias acompanha o catálogo. Gerações e cancelamento invalidam entregas antigas.

A geometria física é compartilhada pela prévia e pela exportação. Juntar, extrair e organizar usam a mesma rotina de cópia de página. A compressão trabalha sobre um clone para preservar o catálogo compatível. As conversões Office usam o serviço existente e a mesma verificação de componente. O encaminhamento a partir de Meus arquivos usa os sufixos do próprio catálogo e revalida o arquivo.

## 4. Comparação do pôster

| Critério | Revisão de origem | Candidata |
| --- | --- | --- |
| Entrada | JPEG ou PNG | Também página individual de PDF compatível |
| Montagem | Grades quadradas de 2, 3 e 4 | Atalhos mantidos, eixos independentes e medidas físicas |
| Enquadramento | Imagem inteira | Encaixar, preencher com recorte, esticar, mover e redimensionar |
| Exportação | Folha rasterizada a 150 DPI | Recurso compartilhado e transformações por folha |
| Caso A4 2 × 2 | 383.699 bytes | 118.942 bytes, redução de 69,0% |

A imagem de controle de 2.400 × 1.600 pixels é a mesma nos dois PDFs. O registro da execução anterior foi de 0,725 s e 0,484 s de CPU. O novo motor levou 0,302 s e 0,172 s de CPU no ensaio de referência. São medições individuais, sujeitas ao cache do sistema. O conteúdo original tem cerca de 115 pixels por polegada nessa montagem. O antigo número de DPI da folha indicava resolução de rasterização. Não acrescentava detalhes à imagem original. As quatro folhas foram reabertas. A caixa de página passou de 841,92 × 595,20 pontos para 841,889764 × 595,275591 pontos, mantendo diferença inferior a 0,08 ponto por eixo. As quatro referências apontam para uma mesma imagem de 2.400 × 1.600 pixels. A referência anterior não recebia PDF como entrada.

## 5. Geometria, montagem e qualidade

Para uma dimensão, o mosaico mede `n × área útil − (n − 1) × sobreposição`. A área útil desconta duas margens. No modo físico o motor calcula o menor número inteiro de folhas que cobre a medida em cada direção. A orientação automática considera soluções válidas e o número de folhas. A moldura pedida fica centralizada. A ficha distingue folha, área útil, mosaico, arte visível e sobreposição. No exemplo de 60 × 40 cm com A4, margem de 15 mm e sobreposição de 5 mm, o mosaico de 4 × 2 mede 70,5 × 52,9 cm. Em A3 o mesmo alvo usa quatro folhas.

Os testes cobrem 1 × 3, 3 × 1, 2 × 5, 5 × 3, 4 × 6, os atalhos quadrados e 20 × 10, com A3, A4, A5, Carta e Ofício de 216 × 330 mm. Há orientação automática, retrato e paisagem. Os controles aceitam 0 a 50 mm de margem e de sobreposição quando a geometria permite. Numeração e marcas ficam na margem e exigem pelo menos 5 mm. A impressão deve usar tamanho real, 100%. Uma margem de zero no arquivo depende de a impressora suportar impressão sem bordas.

A escala e os deslocamentos referem-se ao painel. O padrão preserva a proporção. Só o modo de deformação explícita permite esticar nos dois eixos. O mosaico usa uma prévia reduzida, mostra divisões e identifica em amarelo a área comum. A folha individual mostra a margem e as marcas. O alerta de resolução usa a dimensão final da imagem, inclusive após o zoom. Uma página PDF pode combinar vetores e várias imagens, por isso não recebe uma estimativa única de resolução.

JPEG simples compatível reaproveita o fluxo DCT. Outros casos são normalizados com orientação e fundo branco e comprimidos por faixas com Flate. O painel não precisa de um bitmap no tamanho total de impressão. PDF compatível vira um único Form XObject com caixa, matriz de rotação, recursos e recorte por folha. O teste de página girada verificou o texto de origem, o tipo do recurso, a numeração e a renderização. **O recorte não apaga informação.** O arquivo pode conter a arte completa. Não usar para ocultar dados.

O PDFium renderizou as seis folhas A4 da montagem 3 × 2 a 2 pixels/mm, com margem de 10 mm e sobreposição de 8 mm. O ensaio inicial revelou que o arredondamento para cima da tela de renderização podia acrescentar um pixel à largura. A repetição exigiu a grade exata de 594 × 420 pixels por folha antes da comparação. Retiradas as margens, as sete faixas comuns tiveram erro absoluto médio RGB zero, tanto ao encaixar como ao preencher. Os dois PNGs reconstruídos estão no pacote. No modo de preenchimento o exemplo mostra a perda de parte dos títulos nas bordas. É um efeito visível do recorte escolhido.

## 6. Organização de PDFs

O modelo guarda identidade da origem, página original, identidade de cada ocorrência e rotação. O histórico retém até 20 operações. Ctrl e Shift selecionam grupos. O arraste tem indicação de inserção. Anterior e Posterior permitem a alternativa por teclado. A seleção descontínua é movida por grupos, sem inverter a ordem. Desfazer uma importação restaura a própria lista de origens.

A campanha combinou as páginas 3, 1 e 3 de dois PDFs, com rotações de 90°, 0° e 180°. Os testes verificaram também a sequência textual de quatro páginas com repetição e a movimentação de outra origem para o início. A janela exportou cinco páginas. A leitura confirmou as fichas 3, 1, 2 e 4 seguidas do texto vindo de outro PDF, com rotações de 90°, 0°, 90°, 0° e 0°. Foram testados recusa de origem alterada, cancelamento e conservação de destino existente. As verificações leem conteúdo e rotação, além da contagem.

Formulários, indicadores de assinatura, ações, anexos, links e anotações incompatíveis levam à recusa. A organização também recusa camadas e cadeias de artigos que poderiam carregar páginas excluídas. A ficha informa que marcadores, estrutura de leitura e metadados globais não são transferidos. Recursos das páginas podem conservar dados privados. A ferramenta não é um sanitizador de PDFs e não certifica assinaturas.

## 7. Compressão sem perdas

O serviço examina fluxos de conteúdo e recursos de imagem ou formulário, reutiliza objetos equivalentes após comparar atributos e bytes e aplica Flate quando há ganho. Limita o trabalho de descompressão a 24 MiB por fluxo e 256 MiB acumulados. Evita recodificação JPEG, redução de resolução e rasterização integral. A publicação requer economia de pelo menos 64 bytes e 1%. Em caso de recusa, o tamanho final informado é o do original mantido. O resultado publicado oferece Abrir resultado e Mostrar na pasta.

| Amostra | Páginas | Origem em bytes | Resultado em bytes | Economia | Tempo |
| --- | ---: | ---: | ---: | ---: | ---: |
| Texto | 6 | 6.524 | 4.147 | 2.377 B (36,4%) | 0,018 s |
| Digitalização simulada | 6 | 522.196 | 3.797 | 518.399 B (99,3%) | 0,023 s |
| Imagem em JPEG | 1 | 283.437 | Sem nova saída | 0 B (0,0%) | 0,007 s |
| Apostila ilustrada | 6 | 526.318 | 5.441 | 520.877 B (99,0%) | 0,024 s |
| Já otimizado | 6 | 4.147 | Sem nova saída | 0 B (0,0%) | 0,008 s |
| Fichas com números, tabela e gráfico | 4 | 6.968 | 3.901 | 3.067 B (44,0%) | 0,049 s |

Os valores muito altos nas amostras de digitalização e apostila refletem uma figura simples repetida, originalmente sem compressão. A fotografia é uma simulação JPEG com gradiente e ruído. Os números não são uma previsão para acervos reais. Para cada resultado publicado foram comparados quantidade e dimensões das páginas, texto extraído e todos os pixels RGB renderizados a 150 DPI. Também foi conferido o hash da origem. Falha simulada, mudança durante processamento, cancelamento e resultado sem economia preservaram o arquivo anterior.

**Complemento aprovado.** A [segunda campanha](META_GOAL_08_COMPRESSAO.md) abrangeu 14 materiais gerados e dois PDFs escolares privados. Nos exemplos gerados, a eliminação de um JPEG duplicado economizou 49,91% com os mesmos bytes de imagem. A apostila com fotografias distintas já comprimidas ficou sem cópia. Nas seis páginas das duas saídas do serviço, textos e pixels coincidiram a 150 e 300 DPI. Reduzir ou recodificar fotos permitiu ganhos adicionais, porém os filtros também aceitaram números e linhas finas embutidos. Esses protótipos ficam restritos aos testes.

## 8. Documentos para PDF

O componente local aprovado foi o LibreOffice 26.8.3.1. O ensaio reabre os PDFs e busca “Ciências 18” e “Turma 25”, inspeciona imagens e mede a presença de verde na primeira página renderizada. Os exemplos de planilha conferem duas folhas em ordem, orientação paisagem, valor 42 e ausência do marcador OMITIR fora da área impressa. A escala e a configuração de página são delegadas ao Calc. A conferência não garante equivalência para todas as planilhas do Excel.

| Entrada | Páginas | Imagens | Pixels verdes na primeira página | Tempo decorrido | CPU Python |
| --- | ---: | ---: | ---: | ---: | ---: |
| DOCX | 2 | 0 | 339 | 131,89 s | 35,73 s |
| ODT | 1 | 1 | 23.427 | 55,21 s | 29,81 s |
| ODP | 2 | 2 | 101.687 | 43,39 s | 27,98 s |
| PPTX | 2 | 2 | 11.799 | 50,37 s | 25,88 s |
| RTF | 2 | 0 | 1.640 | 43,06 s | 26,91 s |
| ODS | 2 | 0 | 5.818 | 40,52 s | 27,45 s |
| XLSX | 2 | 0 | 717 | 43,48 s | 25,94 s |

DOC, PPT e XLS permanecem indisponíveis. A inspeção de pacotes XML e o conjunto limitado de controles de RTF não permitem inspecionar com a mesma confiança os contêineres binários legados. O risco inclui macros, objetos e vínculos. Não foi usado um filtro genérico para aceitar esses arquivos. RTF cobre texto e formatação básica. Os formatos adicionais não têm prévia visual Office na ficha. O professor recebe orientação para conferir o PDF pronto.

## 9. TXT pesquisável

A entrada continua em UTF-8 estrito com ou sem BOM. A leitura preserva quebras de linha, linhas vazias, acentos, números e paginação. Há normalização Unicode NFC, divisão por largura de glifo e operadores de texto com mapa ToUnicode. O PDF usa a Nunito Sans local com licença OFL. Símbolos fora da cobertura usam glifos de reserva em Type 3 com mapeamento próprio. O arquivo das fontes do Windows não é incorporado.

A extração recuperou “Ação 123 · ½ + ⅓ · 你好”, uma linha de 8.000 caracteres e 600 ocorrências de “Ciências 2,5” em mais de doze páginas. A amostra privada contém também “½ + ⅓ = ⅚”. A cobertura visual de caracteres raros depende das fontes disponíveis. Extração correta não garante formação tipográfica complexa para todas as escritas. O conversor aceita até 8 MiB, 100.000 caracteres por linha, 1.000 páginas e 2.048 símbolos distintos de reserva. Não há OCR ou ferramenta independente adicional.

## 10. Usabilidade e acessibilidade

São seis ferramentas em PDF e documentos, três em Imagens e impressão e uma em Áudio e vídeo. A ordem solicitada é comum ao catálogo e às rotas. O foco e o retorno contextual usam a navegação existente. As preferências anteriores continuam válidas. Os valores numéricos de edição e o histórico de páginas são rascunhos da sessão.

O enquadramento funciona por arraste, setas, teclas + e −, Ctrl com roda e campos numéricos. Início ou Restaurar enquadramento centraliza, volta à escala original e ao encaixe. Marcas, numeração e deslocamentos ficam em Posição e montagem. A lista de páginas tem identificação visual, origem e rotação acessíveis. Durante a primeira inspeção do Windows, o tamanho calculado antes da miniatura cortou imagens e legendas. O delegado agora reserva a célula inteira desde o início. Na janela de 1.360 × 740 a ficha padrão mostra origem, papel, grade, enquadramento, prévia e comando de criação. A amostra a 1.280 × 720 complementa a inspeção. A 520 × 600 com texto em 150%, no tema escuro, as quatro páginas medidas tiveram rolagem horizontal máxima zero. A navegação vertical é necessária para alcançar a prévia e os demais controles. A captura foi feita no backend Windows, a 96 DPI e escala de dispositivo 1, com movimento reduzido. O catálogo e as fichas continuam usando Nunito Sans, a paleta EduDownloader e as opções de tema Sistema, Claro e Escuro. As seis escalas foram preservadas. Não houve inspeção humana de cada combinação.

## 11. Desempenho

As campanhas pesadas foram sequenciais. Os tempos são observações locais em Windows x64. A CPU é a do processo Python. O pico é o maior conjunto de trabalho residente do processo até a medição, em MiB. Não representa memória incremental de uma operação nem inclui a memória e a CPU dos subprocessos do LibreOffice. O tempo decorrido de conversão inclui a validação integral e a execução do componente. A inicialização medida parte da construção da janela até a área funcional pronta, sem o tempo de iniciar o interpretador.

| Ensaio | Tempo decorrido | CPU Python | Pico acumulado |
| --- | ---: | ---: | ---: |
| Janela funcional, perfil novo, sem gravação | 1.384 ms | 1.063 ms | 84,93 MiB |
| Primeira abertura do catálogo | 170 ms | 47 ms | 95,62 MiB |
| Primeira abertura do pôster | 239 ms | 109 ms | 100,36 MiB |
| Primeira abertura de Comprimir PDF | 19 ms | 31 ms | 100,50 MiB |
| Primeira abertura de Organizar PDF | 39 ms | 31 ms | 102,55 MiB |
| Leitura de 5.000 páginas de dimensões alternadas | 1.091 ms | 1.078 ms | 134,82 MiB |
| Primeiro lote de miniaturas, PDFium frio | 15.330 ms | 1.344 ms | 143,54 MiB |
| Salto ao último lote | 670 ms | 547 ms | 149,82 MiB |
| Selecionar as 5.000 páginas | 107 ms | 94 ms | 149,82 MiB |
| Girar a seleção completa | 286 ms | 266 ms | 149,82 MiB |
| Desfazer e refazer | 220 e 199 ms | 203 e 172 ms | 149,82 MiB |
| Fechar durante exportação ativa | 791 ms | 766 ms | 149,92 MiB |
| Pôster A4 20 × 10 em outro processo | 169 ms | 156 ms | 73,83 MiB |
| TXT curto no processo da campanha | 77 ms | 47 ms | 96,14 MiB |

Na navegação já inicializada, a mediana de 20 trocas foi 3,8 ms e o máximo foi 22,18 ms. As medições de abertura e navegação cobrem a chamada de troca até o retorno ao solicitante, sem medir a composição final no monitor. O ensaio de 5.000 folhas em branco de dois tamanhos gerou somente 12 miniaturas para as duas extremidades. A seleção em massa ainda pode causar uma pausa perceptível. A verificação de encerramento solicitou a saída com o worker em execução, aguardou sua coleta, conferiu o estado encerrado e verificou ausência de arquivo final.

O pôster de 200 folhas gerou 217.024 bytes. O aviso de 15,5 pixels por polegada desaconselha imprimir essa imagem de teste nesse tamanho. O pico do processo da campanha com Office foi 133,82 MiB. Tempos de compressão e de conversão estão nas seções 7 e 8. Os relatórios JSON guardam as leituras individuais.

Em outra execução nativa com captura periódica, as primeiras aberturas do pôster, organizador, compressor e conversor de documentos levaram respectivamente 29,67, 30,05, 19,38 e 14,05 ms. Esse perfil já tinha passado pela preparação dos serviços. Estes números não são uma média nem uma medição de primeira inicialização do Windows.

A grade aceita até 32 folhas por eixo, 200 folhas no total e 6 m em cada dimensão do mosaico. A partir da 37ª folha há confirmação. São limites de produto para restringir custo de montagem, geração e impressão acidental, sem alegação de que o equipamento comporte qualquer documento nesse teto. Uma origem de pôster pode chegar a 128 MiB e uma imagem a 80 milhões de pixels. A prévia limita a decodificação a 16 milhões de pixels após redução do decodificador. Se o bitmap exceder o orçamento, ficam disponíveis o cálculo das medidas e a exportação. O conteúdo de página para a forma PDF tem orçamento acumulado de 32 MiB, conferido por fluxo após a respectiva decodificação.

A organização aceita até 64 PDFs, 128 MiB somados e 5.000 páginas, inclusive cópias. As páginas visíveis pedem miniaturas em lotes de até seis. Há até 64 resultados gráficos no organizador e 96 entradas ou 48 MiB no cache de rasters do worker. A composição por página não equivale a memória constante. O pypdf ainda retém objetos e referências e algumas chamadas nativas não podem ser interrompidas no meio.

## 12. Segurança, privacidade e licenças

- Entradas e destinos locais continuam sujeitos à validação de caminhos e identidades, confirmação para sobrescrita, escrita temporária, validação da saída e publicação transacional. Resultados antigos são descartados por geração. O acesso ao PDFium continua serializado.
- O serviço Office usa a cópia controlada, o perfil temporário, os inventários e a verificação integral da imagem aprovada. Mantém as travas e a coleta da árvore pelo Job Object. O fluxo Qt usa teto de 1 GiB no job de conversão. A saída é limitada a 256 MiB e 5.000 páginas. Nenhum componente ou inventário foi substituído.
- A política bloqueia macros e conteúdo ativo e desativa atualização de vínculos. A verificação de pacotes recusa scripts, referências externas, objetos incompatíveis e fórmulas fora do conjunto suportado. A inspeção limita a 512 entradas, 64 MiB expandidos, 4 MiB por XML e 8 MiB de XML acumulados. A restrição pode recusar documentos legítimos complexos, inclusive DOCX e ODT. RTF simples tem limite de 4 MiB e profundidade de 64 grupos.
- Não se acrescentaram bibliotecas, telemetria, uploads, serviços pagos ou redistribuíveis. Foram usados recursos locais do projeto, inclusive a fonte OFL, e o FFmpeg já verificado do laboratório somente para a evidência. O vídeo não inclui conteúdo do monitor fora da janela. Nenhuma licença, versão ou permissão foi alterada.

## 13. Testes e revisões da candidata antes do complemento

Execução a partir de `Baixador Escolar/`, com CPython do ambiente `.qt-lab`, bibliotecas dessa composição e o diretório de teste preexistente `community-site` para as ferramentas de build, incluindo packaging. Nas execuções Qt o backend foi selecionado por `QT_QPA_PLATFORM`. O diretório de saída da campanha deve ser privado e novo.

```powershell
../.qt-lab/python.exe -B run_test_suite.py
../.qt-lab/python.exe -B -m unittest tests.test_goal08_materials tests.test_qt_educational_tools -v
../.qt-lab/python.exe -B -m tests.goal08_campaign DIRETORIO_PRIVADO --office RAIZ_DO_COMPONENTE
ruff check .
ruff format --check .
git diff --check
```

Os 80 módulos da suíte integral rodaram em processos separados. A primeira passagem contabilizou 1.348 testes, com 47 pulados e nenhum módulo com falha. O recorte de fichas e ferramentas passou em 22 testes após as mudanças. Antes da investigação complementar, a suíte integral em offscreen contabilizou **1.351 testes, com 1.304 aprovados, 47 pulados e nenhum módulo com falha**. Nos 13 módulos Qt foram **120 testes aprovados em Windows e 120 em offscreen**, sem pulos. O total offscreen está incluído na suíte integral. A regressão do PDF para Word inclui os módulos de conversão, estilos, reconstrução avançada e regiões, com 18, 11, 18 e 32 testes respectivamente.

A suíte integral registrou **47 testes pulados**. Os testes de conformidade dependentes de arquivos locais somam 36, distribuídos entre BtbN (15), Deno (18), runtime Python (1) e yt-dlp (2). Três dependem da criação de links no host, nos módulos de documentos, arquivos locais e PDF. Outros quatro são prévias de vídeo que esperam os executáveis junto à aplicação. Um grupo de regressão exige os quatro executáveis de download nessa pasta. Em mídia, um cenário é específico de POSIX e dois procuram FFmpeg e FFprobe no aplicativo ou no PATH. Esses dois testes de mídia passaram em repetição separada usando apenas o PATH do processo de teste com o par verificado do laboratório. A repetição não altera os totais da suíte integral. Nenhum teste Qt ou do novo módulo de materiais foi pulado.

Ruff 0.15.21 passou em análise e formatação de 214 arquivos Python. `git diff --check` finalizou com código zero. A verificação de espaços dos arquivos novos foi feita separadamente. Não houve extensão de prazos de teste nem desligamento das verificações do componente.

**Ocorrências e retestes.** A primeira execução isolada sem o caminho de dependências não encontrou packaging. Foi usado o ambiente local de testes. As verificações de classificação de RTF e das colunas do catálogo apontaram incompatibilidades. A expectativa de RTF foi atualizada e o comportamento de quatro, duas ou uma colunas foi preservado. Houve correção da rotação de página PDF, de uma colisão com o método virtual de edição do Qt e da geração de amostras de escritório. A primeira ODP usava o namespace incorreto de desenho e saiu em branco. A primeira XLSX sem índice explícito de estilo não exibiu verde. Esses ensaios foram rejeitados. O gerador de ODP foi corrigido e o XLSX passou a indicar o estilo na célula e a área de impressão com nomes de abas entre aspas. As sete conversões reais passaram na repetição, incluindo o verde. Na primeira gravação, a conversão da apresentação retornou erro genérico. A repetição usou LOCALAPPDATA isolado na área gravável da campanha, definido só no processo de avaliação, e concluiu os dois slides. A falha inicial não forneceu diagnóstico suficiente para atribuir a causa com certeza. O serviço agora informa quando a pasta temporária não pode ser criada. Há teste de falha de permissão antes de iniciar o componente.

**Revisões finais independentes por inspeção.** Os apontamentos foram confrontados com o código e tratados pelo agente principal. Referências por rotina para evitar linhas obsoletas após formatação.

| Especialista | Evidência, risco e tratamento |
| --- | --- |
| Correção funcional | Alto em `pdf_tools._check_editable`. Cadeias de artigos podiam manter páginas excluídas. A organização recusa /B e esclarece os limites de metadados. Também foram revistos a orientação viável e os glifos de reserva. |
| Arquitetura | Alto em `Organizer.change` e `ToolPage.submit`. Desfazer podia manter origens removidas e uma exportação podia usar medidas anteriores. O histórico sincroniza origens e o comando aguarda planejamento válido. Uma primeira página incompatível não bloqueia a escolha da seguinte. |
| Desempenho | Reprocessar recursos compartilhados e selecionar milhares de itens individualmente aumentava trabalho e memória. Há controle por referência, seleção por intervalos e atualização local durante o arraste. Falha de uma miniatura não deve invalidar as demais. |
| Experiência Qt | O arraste em lacunas podia mover a página para o fim. Há indicador de inserção e recusa fora das células válidas. Foram revistos seleção descontínua, legendas, ordem de Tab, origem e mensagens após edição. |
| Segurança | A inspeção de fórmulas extensas, metadados JPEG e limites do conversor exigiu ajustes. Fórmulas têm limite de 8.192 caracteres. Só JPEG simples compatível segue pelo caminho direto. A conversão Office da interface recebeu limite de memória. |

As revisões foram estáticas. Os ensaios integrados e as medições foram centralizados para evitar campanhas pesadas concorrentes.

## 14. Evidências privadas

A campanha inicial foi entregue em `EduDownloader-GOAL-08.zip` e o complemento em `EduDownloader-GOAL-08-Compressao.zip`, ambos privados, com manifestos SHA-256. O Git contém o código, os testes, os geradores e os relatórios. Os documentos escolares, fotos de galeria e do sistema, comparações, capturas, vídeo e registros individuais não fazem parte da publicação.

**Vídeo de 58,8 s, 1.360 × 740, H.264.** O roteiro exercita a MainWindow funcional e seus serviços em perfil isolado no backend Windows. A captura periódica de quadros da área cliente usa `QWidget.grab()` durante o uso dos controles, com entradas automatizadas de teclado, mouse, seleção, botões e escolha programática de arquivos sintéticos. Não é captura do compositor do Windows. Não mostra cursor externo, seletor nativo ou áudio. Foram registrados 805 quadros com temporizador de 150 ms. Duas esperas de processamento foram abreviadas. O vídeo mantém 392 quadros a 20/3 fps. O FFprobe conferiu o fluxo e o FFmpeg decodificou o vídeo completo sem erro.

O roteiro passa por grade, recorte, arraste, dimensões, montagem e exportação, depois seleção múltipla, giro, duplicação, desfazer e movimento por botões. Inclui compressão, conversão de PPTX e TXT e troca de tema. O teste automatizado do arraste no organizador verificou o cálculo de inserção e a entrega do evento simulado. Não houve ensaio manual do arraste nativo com professor. A comparação anterior usa os módulos da revisão inicial lidos diretamente pelo Git em processo separado, sem troca de branch. A gravação precede o último ajuste da largura das células para números longos e o novo diagnóstico de pasta temporária. As capturas do organizador foram repetidas com a largura final.

## 15. Limitações e pendências

- A avaliação prática com professores e a homologação específica do DOCX no Microsoft Word continuam pendentes. A reconstrução do pôster é digital. Faltam impressão física a 100%, medição dos cortes e validação das margens de impressoras.
- Permanecem pendentes Narrador, alto contraste do Windows e conferência física em monitores com outras densidades. A validação gráfica cobre o backend nativo e ensaios controlados.
- Há restrições deliberadas de estrutura PDF, formatos binários, documentos com vínculos e tipografia. A compressão pode não produzir economia. A prévia de uma página PDF não mede a resolução efetiva de cada objeto incorporado.
- A inicialização fria do PDFium e o custo de validação do LibreOffice permanecem observáveis. A campanha é uma amostra de desempenho e não uma garantia de tempo ou memória em todo computador com 4 GB.
- Permanecem abertas a proveniência dos componentes, as evidências dos wheels, os caminhos de depuração do laboratório e os direitos de redistribuição das dependências e recursos. A validação da composição de fontes não homologa a compilação final. O portátil, a assinatura digital, o instalador e a atualização online exigem validação própria. As [pendências anteriores](ROADMAP.md#pendências-preservadas) seguem registradas.

## 16. Inventário da publicação

Caminhos de código relativos a `Baixador Escolar/`.

| Grupo | Arquivos |
| --- | --- |
| Planejamento, prévias e serviços | `print_layout.py`, `poster_tools.py`, `pdf_tools.py`, `pdf_previews.py`, `documents_tools.py`, `word_preview.py`, novo `text_pdf.py` |
| Integração e composição | `local_files.py`, `settings.py`, `edition_staging.py` |
| Interface em `ui_qt/functional/` | `library_services.py`, `tools.py`, `tools_config.py`, `tools_page.py`, `tools_service.py`, novos `organizer.py` e `poster_editor.py` |
| Testes ajustados em `tests/` | `test_document_extensions.py`, `test_local_files.py`, `test_poster_tools.py`, `test_print_layout.py`, `test_qt_tool_forms.py` |
| Novos testes e amostras em `tests/` | `test_goal08_materials.py`, `test_qt_educational_tools.py`, `test_goal08_compression.py`, `goal08_office_samples.py`, `goal08_campaign.py` e `goal08_compression_campaign.py` |
| Raiz | `README.md`, `ROADMAP.md`, `META_GOAL_08_COMPRESSAO.md` e este relatório |

## 17. Validação final e publicação do código-fonte

A revisão local e a referência oficial `main` partiram de [`9950ef6`](https://github.com/John-Harrison291/EduDownloader/commit/9950ef6f46ed201ae47267660314df0e8bce3e42). O conjunto contém 32 arquivos, 21 modificados e 11 novos. São 17 módulos da aplicação e de composição, 11 arquivos de testes e geradores e quatro documentos. A versão e a licença MIT permanecem inalteradas.

Na revisão funcional, um PDF com a primeira página de 14.401 pt de largura deixava o seletor do pôster limitado à página 1. O novo teste reproduziu a falha. O tratamento da prévia agora conserva a contagem e permite escolher a segunda página válida. O limite de 14.400 pt continua em vigor. Passaram os testes dirigidos de primeira página excessiva e de primeira página anotada.

As revisões funcional e de segurança abrangeram o diff, os arquivos novos, os formatos homologados, as fronteiras de publicação e a separação dos testes. A validação manteve os limites originais de execução e de integridade, sem repetir as campanhas visuais e conversões já aprovadas.

A composição temporária com `stage_sources` reuniu 100 arquivos, incluindo 82 fontes Python. A conferência comparou os três novos módulos com os originais e importou `text_pdf`, `ui_qt.functional.organizer` e `ui_qt.functional.poster_editor` a partir da pasta preparada. O catálogo confirmou dez rotas, uma única saída DOCX e as oito extensões de Documentos para PDF (TXT e sete formatos via LibreOffice). Nenhum teste ou protótipo de compressão com perdas entrou nessa composição. Não foi criado instalador nem pacote oficial.

### Execuções de encerramento

- **Primeira passagem integral.** O runner público em `offscreen` contabilizou 1.355 testes nos 81 módulos, com 47 pulos e um módulo com erro. Em `test_cancelling_job_terminates_child_tree`, o Windows ainda sinalizava o arquivo temporário de erro como em uso durante a limpeza (`WinError 32`). Não se reproduziu a falha na repetição isolada. A causa exata não foi demonstrada.
- **Windows nativo.** Executei os 13 módulos `tests.test_qt_*` em processos separados com `QT_QPA_PLATFORM=windows`. Passaram 121 testes, sem pulos, inclusive os 11 de ferramentas educacionais.
- **Retestes dirigidos.** Na execução autorizada fora do sandbox, passaram os três testes de Job Object e a proteção contra sobrescrita por vínculo físico. Dois testes de links simbólicos continuaram pulados pelas permissões do Windows. Os quatro testes de prévias de vídeo e os dois de mídia passaram em uma execução isolada com FFmpeg e FFprobe verificados. Para as prévias, usei uma cópia temporária idêntica do módulo de teste junto dos executáveis. Não adicionei binários à aplicação.
- **Regressão integral final.** Repeti `../.qt-lab/python.exe -B run_test_suite.py` com `QT_QPA_PLATFORM=offscreen`, FFmpeg e FFprobe verificados no PATH do processo e cada módulo em um processo novo. Os **81 módulos terminaram sem falhas**, com **1.355 testes contabilizados, 1.310 aprovados e 45 pulos**. Os 121 testes Qt estão incluídos nesta contagem, assim como os três de `tests.test_goal08_compression`. A passagem em Windows nativo foi separada. As campanhas pesadas foram sequenciais.
- **Pulos na passagem final.** Foram 36 por ausência dos insumos locais de proveniência (15 BtbN, 18 Deno, um runtime Python e dois yt-dlp), três por restrições de vínculos, quatro de prévia de vídeo, um grupo que requer os quatro executáveis de download junto à aplicação e um caso específico de POSIX. Entre esses pulos, o vínculo físico e as quatro prévias passaram nos retestes dirigidos. Os resultados isolados não alteram a contagem do runner.
- **Conferência do código.** Ruff 0.15.21 aprovou a análise e a formatação dos 216 arquivos Python. A verificação `git diff --check` abrangeu também o conteúdo preparado para publicação. O inventário explícito contém somente arquivos Python e Markdown. O escopo exclui dados privados, credenciais, ambientes, binários de laboratório, temporários e evidências volumosas.

O encerramento aprovado diz respeito ao código-fonte em `main`. A publicação não cria tag, release ou instalador, nem inicia o GOAL 09.
