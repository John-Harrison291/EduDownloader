# GOAL 07 — Conversão local de PDF para Word

14 de dezembro de 2026 · Windows x64 · GOAL 07 concluído

**O proprietário aprovou o conversor e o refinamento complementar.** A avaliação abrangeu qualidade visual, precisão textual, preservação de figuras, reconstrução das tabelas e estabilidade durante a edição. O professor usa um único modo automático, gratuito e offline. Nenhum material é enviado a um serviço de conversão.

No simulado avaliado, o LibreOffice exibiu seis páginas com 22 questões em ordem, 88 alternativas, 89 células editáveis e três figuras. Depois do [refinamento](META_GOAL_07_REFINAMENTO.md), sete molduras e três faixas de título passaram a acompanhar os parágrafos e as três figuras entraram em linha. O DOCX das três artes caiu de 3.558.504 para 1.829.432 bytes com os pixels RGB originais. A aprovação se refere ao código-fonte e às amostras testadas. A versão distribuída continua sendo a 3.0.0.

## Validação de encerramento

A validação foi sequencial no Windows x64, com Python 3.14.6 e PySide6 6.12.0, sem modificar os prazos dos testes. A homologação visual e a campanha dos 18 documentos foram preservadas da etapa já aprovada. As medições históricas abaixo identificam a etapa em que foram obtidas.

| Execução a partir de `Baixador Escolar/` | Resultado |
| --- | --- |
| `python -B run_test_suite.py`, com `QT_QPA_PLATFORM=offscreen` | 78 módulos em processos separados, 1.328 testes, 1.282 aprovados, 47 registros de pulo, nenhuma falha em 737,98 s. Os 110 testes Qt e os 32 de regiões passaram. |
| `python -B -m unittest` com os 12 módulos `tests.test_qt_*` e `QT_QPA_PLATFORM=windows` | 110 aprovados, sem falhas ou pulos. O executor mediu 156,07 s e o processo completo levou 159,11 s. |
| Isolamento, contratos de tarefas e fundação Qt em rodada separada com `offscreen` | 24 aprovados, sem falhas ou pulos. |
| Mídia com FFmpeg e FFprobe locais conferidos por SHA-256 contra o manifesto | Os quatro testes de prévias e os dois de conversão pulados na suíte passaram em execução separada, em 18,24 s. |
| Ruff 0.15.21 e Git | `ruff check .` e `ruff format --check .` aprovados nos 207 arquivos. `git diff --check` sem erros. Os avisos de LF/CRLF correspondem à normalização do Git no Windows. |

A suíte registrou 46 pulos individuais e um de classe. Os individuais incluem 36 verificações de fontes e evidências de distribuição de BtbN (15), Deno (18), Python (1) e yt-dlp (2), três casos de links no sistema de arquivos, seis casos de mídia e um teste específico de POSIX. A falta das ferramentas de download nativo interrompeu `NativeDirectVideoTests.setUpClass`. Os cinco testes dessa classe ficaram fora dos 1.328 contados pelo `unittest`. Uma conferência detalhada de `tests.test_goal15_regressions` confirmou 20 aprovações e o pulo de classe. Só os 46 pulos individuais são subtraídos do total. As execuções adicionais não alteram as contagens da suíte.

A revisão identificou um risco em páginas mistas. A separação de vetores podia revelar pixels cobertos de uma imagem ao reconhecimento ou no PNG interno do DOCX. O serviço mantém a composição visível quando as camadas podem se sobrepor. A regressão sintética examina o conteúdo entregue à análise e a mídia efetivamente gravada, com imagem pequena e grande, preservando o título digital. Nos dois tamanhos, a contraprova com o código anterior à correção expôs o pixel vermelho coberto durante a análise. O código corrigido preservou a cobertura branca nas duas verificações e a área azul visível ao lado.

A composição Community inclui `pdf_word_regions.py` nas fontes compartilhadas de [edition_staging.py](Baixador%20Escolar/edition_staging.py). O serviço e o compositor importam o módulo diretamente. A [validação da distribuição](Baixador%20Escolar/validate_edition_distribution.py) verifica os módulos esperados no arquivo congelado. A preparação temporária das fontes Community reuniu 97 arquivos, sem testes, relatórios ou documentos privados. Os seis módulos do conversor e da prévia coincidiram por SHA-256 com as fontes de trabalho. Ao omitir deliberadamente o módulo novo da lista em memória, o validador retornou `missing-module:pdf_word_regions`. A verificação cobriu a composição das fontes e a regra de validação. Nenhum binário, instalador, tag ou release foi produzido para publicação.

## Base de comparação e diagnóstico

A referência foi o commit `6d8c49bfc8cbcd86c18e8d8599195f6fcfc1e8de` em `main`. A verificação SHA-256 confirmou a preservação dos seis arquivos de entrada após os ensaios. Os arquivos e seus identificadores permaneceram privados.

Comparei o PDF, o DOCX fornecido do EduDownloader, a reprodução do código anterior, a saída nova e o DOCX fornecido do iLovePDF. Nas duas amostras, todas as entradas descompactadas do DOCX anterior coincidem byte a byte com as da reprodução. A comparação lado a lado usa a renderização da reprodução para representar ambos. Para o concorrente, analisei somente o arquivo recebido. Nenhum dado foi enviado a um serviço de conversão.

| Hipótese inicial | Verificação no material | Consequência |
| --- | --- | --- |
| O limite de 512 caminhos suprimiu as figuras | A prova tem 28, 4, 9, 35, 45 e 215 caminhos por página, frente a 636, 1.065, 1.103, 925, 974 e 1.647 objetos de texto. As fontes Type 3 têm mapeamento Unicode. | A prova não atingiu 512. O grande retângulo de fundo, o agrupamento e os filtros de área e interseção com letras descartavam as figuras. O DOCX anterior tem zero imagens. Um caso independente com 620 caminhos expôs o problema de escala. |
| Os espaços são conteúdo do autor | A parte visível de um glifo terminava em 85,94 pt, a seguinte começava em 88,30 pt e o avanço da primeira terminava na origem seguinte, 87,86 pt. A lacuna aparente ultrapassava 0,22 em para uma fonte de 10,5 pt. Nos milhares agrupados havia avanço livre de cerca de 2,92 pt. | Medir só a tinta fabricava separações. A distinção entre espaço explícito, inferência do PDFium e avanço preservou os agrupamentos legítimos. |
| O motor juntava alternativas | Os 88 marcadores existiam, mas só 22 parágrafos começavam por um marcador entre parênteses. | A gramática de início de lista e os limites de continuação passaram a separar as alternativas. |
| O reconhecimento melhorava as plaquinhas | Uma imagem por página, sem letras digitais. A origem tem 758 × 529, 733 × 518 e 896 × 497 pixels. A versão anterior recriou 25 palavras incertas, mudou fontes e cores e introduziu um fragmento numérico espúrio. | Apagar caixas com branco e sobrepor texto era destrutivo. A detecção de arte agora precede orientação, OCR e qualquer máscara. |

## Pesquisa e decisão tecnológica

Consulta à documentação e aos artefatos disponíveis em 14 de dezembro. A verificação de versão e licença de um projeto não comprova a redistribuição do conjunto. Apenas o caminho já disponível no laboratório foi executado. Nenhuma biblioteca, fonte, rede de inferência ou serviço foi acrescentado à distribuição.

| Candidato | Evidência, licenças e decisão |
| --- | --- |
| PDFium e pypdfium2 5.12.1 | Usei [objetos e pintura](https://pdfium.googlesource.com/pdfium/+/refs/heads/main/public/fpdf_edit.h), [texto e glifos](https://pdfium.googlesource.com/pdfium/+/refs/heads/main/public/fpdf_text.h) e o [contrato de concorrência](https://pypdfium2.readthedocs.io/en/stable/python_api.html). O [wrapper](https://github.com/pypdfium2-team/pypdfium2) oferece Apache-2.0 ou BSD-3-Clause. O [PDFium](https://pdfium.googlesource.com/pdfium/+/refs/heads/main/LICENSE) usa licença BSD e a DLL exige os avisos das bibliotecas nela incorporadas. O motor usa a composição existente, com trava. |
| pypdf 7.1.1 e Pillow 13.0.0 | [pypdf](https://github.com/py-pdf/pypdf/blob/main/LICENSE) é BSD-3-Clause. Usei sua [extração](https://pypdf.readthedocs.io/en/stable/user/extract-text.html) como contraprova e sua escrita nas provas sintéticas. [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) usa MIT-CMU e mantém avisos próprios para codecs. Amostragem, composição e PNG foram exercitados no ambiente real. |
| pdfplumber e pdfminer.six | [pdfplumber](https://github.com/jsvine/pdfplumber) e [pdfminer.six](https://github.com/pdfminer/pdfminer.six) usam MIT. A cadeia inclui Pillow, pypdfium2, charset-normalizer (MIT) e [cryptography](https://github.com/pyca/cryptography) (Apache-2.0 ou BSD, com componentes nativos próprios). A disponibilidade de código Python não comprova todos os wheels e DLLs. A comparação entre pypdf e as métricas nativas já explicou a divergência. Evitei um segundo interpretador permanente. |
| OCR | O [Tesseract 5.5.4](https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.4) e os dados [fast](https://github.com/tesseract-ocr/tessdata_fast) e [best](https://github.com/tesseract-ocr/tessdata_best) têm avisos Apache-2.0 separados. A composição local também contém Leptonica BSD, licenças do runtime LLVM-MinGW, MinGW-w64 e winpthreads. Preservei o manifesto, os hashes, a verificação dos modelos e a opção interna de OCR do Windows quando disponível no sistema. Testei [segmentação e preparação da imagem](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html). |
| Word e matemática | Usei o subconjunto de [ECMA-376](https://ecma-international.org/publications-and-standards/standards/ecma-376/) para WordprocessingML, DrawingML, Office Math e compatibilidade entre leitores. As figuras são imagens ancoradas ou em linha. Uma série editável de gráfico exigiria dados e relações que a aparência sozinha não garante. Não embuti planilhas nem fontes. A família Arial é uma aproximação nas fontes anônimas, com tamanho e peso estimados por métricas. |
| PaddleOCR e PP-StructureV3 | [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR/blob/main/pyproject.toml), [PaddleX](https://github.com/PaddlePaddle/PaddleX) e [PaddlePaddle](https://github.com/PaddlePaddle/Paddle) usam Apache-2.0. O [suporte Windows](https://www.paddlepaddle.org.cn/documentation/docs/en/install/pip/windows-pip_en.html) consultado lista Python até 3.13. A [publicação 3.3.1](https://pypi.org/project/paddlepaddle/3.3.1/#files) não oferecia cp314 para Windows x64. A [análise estrutural](https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PP-StructureV3.html) requer modelos locais e dependências adicionais. As fichas [DocLayout-S](https://huggingface.co/PaddlePaddle/PP-DocLayout-S), [DocLayout plus-L](https://huggingface.co/PaddlePaddle/PP-DocLayout_plus-L), [FormulaNet plus-S](https://huggingface.co/PaddlePaddle/PP-FormulaNet_plus-S) e [OCRv5 mobile](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec) são separadas do código. Pesos de layout e fórmula sob Apache-2.0 variam de poucos MB a centenas de MB. Isso não mede a RAM. |
| Docling | O [pacote](https://github.com/docling-project/docling/blob/main/pyproject.toml) MIT declara Python 3.14 e há [parser para Windows x64](https://pypi.org/project/docling-parse/7.29.1/#files). A [operação offline](https://docling-project.github.io/docling/usage/advanced_options/) requer artefatos preparados. [Heron](https://huggingface.co/docling-project/docling-layout-heron/tree/main) é Apache-2.0 e tem 172 MB. A [coleção que contém TableFormer](https://huggingface.co/docling-project/docling-models) identifica CDLA-Permissive-2.0 e Apache-2.0. A cadeia com PyTorch, Transformers e processamento científico não foi empacotada nem medida em 4 GB. |
| ONNX Runtime CPU | O [wheel 1.32.0](https://pypi.org/project/onnxruntime/1.32.0/#files) para cp314 Windows x64 tem 17,1 MB. A [licença MIT](https://github.com/microsoft/onnxruntime/blob/v1.32.0/LICENSE) não substitui os [avisos de terceiros](https://github.com/microsoft/onnxruntime/blob/v1.32.0/ThirdPartyNotices.txt). A [documentação de privacidade](https://github.com/microsoft/onnxruntime/blob/v1.32.0/docs/Privacy.md) descreve telemetria ativa por padrão nas compilações oficiais. Não adotei o binário. Uma compilação própria precisaria de prova de ausência de telemetria, proveniência e ganho medido. |

Nas cadeias opcionais, NumPy, SciPy, PyTorch e protobuf têm licenças de família BSD, Transformers e FlatBuffers usam Apache-2.0 e packaging oferece Apache-2.0 ou BSD. Os extras que envolvem OpenCV, codecs, BLAS, runtime C++, python-docx e lxml exigiriam inventário dos binários exatos. As licenças dos pesos não cobrem automaticamente dados de treinamento ou fontes. A triagem descartou essas cadeias antes de instalação. Não houve homologação de distribuição ou auditoria transitiva fechada dos candidatos descartados. O aplicativo permanece MIT, com os avisos anteriores.

## Arquitetura e decisões automáticas

O serviço lê e valida o PDF, processa uma página por vez e conserva apenas valores independentes do PDFium no trabalho de reconstrução. A representação é incremental. Um bloco descreve a origem, a transformação e as métricas. Um glifo guarda posição, linha de base, estilo, avanço e origem de espaço. A cena reúne pintura, ordem relativa dos caminhos, limites, preenchimento, opacidade disponível, grade, figuras e associações de rótulos. A composição produz parágrafos, linhas, títulos, listas, colunas, tabelas, figuras, frações e histórias de cabeçalho e rodapé. O escritor cuida do pacote.

1. **Texto e tipografia.** O motor privilegia a camada visível e os avanços nativos. Mantém pesos declarados, itálico, sublinhado, cor e alinhamento. Em fontes anônimas com glifos isolados, utiliza evidências de espessura de hastes. Diferencia caracteres levantados ou rebaixados da linha principal. A quebra marcada pelo PDFium como hifenização pode conter hífen lexical. A junção ficou conservadora nos casos ambíguos. O motor não consulta um dicionário de respostas.
2. **Layout.** Seções guardam dimensões e orientação. Há recuos, tabulações reais para campos, colunas, listas, blocos com entrelinhas medidas, margens e rodapés independentes. As linhas de identificação ficam visíveis. Não são campos interativos. O motor combina fluxo com âncoras, evitando uma caixa por palavra. Uma primeira renderização produziu sete páginas e deslocou uma operação. A correção de altura mínima das linhas, bordas e recuo de tabela devolveu seis páginas.
3. **Tabelas.** Interseções de segmentos identificam grades. Ausência de divisória interna permite mesclas retangulares. Alinhamento repetido dá suporte a tabelas sem borda. O conteúdo é associado por posição a células nativas. A pintura que coincide com células inteiras fornece preenchimentos opacos. As bordas usam a cor e a espessura predominantes quando identificáveis. Outros desenhos permanecem disponíveis para a camada gráfica.
4. **Figuras.** Duas varreduras espaciais agrupam caminhos. O fundo branco dominante não absorve as demais formas. Diagramas compactos podem incluir seus rótulos, que saem do fluxo uma única vez. Molduras simples reconhecidas usam bordas nativas. As demais formas podem permanecer como camada gráfica. Para obter camadas sem apagar letras com branco, o serviço desativa temporariamente objetos apenas em memória sob a trava e os restaura em `finally`. Quando o número de grupos é excessivo, agrega a pintura e pede revisão. Uma grade truncada não é tomada como completa.
5. **OCR.** Na arte multicolorida dominante, uma amostra reduzida verifica saturação, variedade e distribuição espacial antes de decidir pela preservação. A página composta respeita recortes e orientação. No caso misto, o reconhecimento usa regiões da camada raster e exclui texto digital. Uma camada pesquisável invisível só é candidata em digitalizações dominantes e com evidência de tinta alinhada em papel claro. A geometria não autentica a transcrição, portanto há aviso de revisão. As máscaras de palavras verificam a borda do fundo e estimam a cor do papel. Se falha essa condição, conservam os pixels e retiram a palavra da reconstrução. As regiões protegidas mantêm as inscrições integradas à imagem.
6. **Matemática.** Mantive operações e símbolos como conteúdo do autor, com sobrescritos e subscritos editáveis. Para uma barra curta isolada com duas linhas numéricas centradas, o motor escreve uma fração Office Math e uma alternativa textual exclusiva para o leitor que precisar dela. Uma fração algébrica ambígua isolada junto a outros exercícios fica em um recorte com aviso. Raízes, matrizes, sistemas alinhados, contornos de glifos e expressões complexas não têm reconhecimento semântico geral.
7. **Interface.** O professor seleciona o PDF e o destino, converte e abre o resultado. Há uma só ação de conversão. A contagem avança por página analisada, a etapa de OCR aparece quando há reconhecimento e a geração é indeterminada enquanto o pacote é escrito e validado. A indicação de atividade respeita movimento reduzido. As mensagens distinguem páginas preservadas, texto reconhecido, revisão visual e falta do componente.

`PageAnalysis` registra tipo, mecanismo, regiões e palavras OCR, tempo, pico do filho, figuras agrupadas, caracteres gráficos, células e pedido de revisão. São evidências de cobertura por página. A contagem de figuras não inclui cada linha de formulário ou imagem em linha. O registro não é uma prova de cobertura de cada pixel nem um classificador universal de formulários e gráficos.

## Comparação inicial das amostras reais

As tabelas desta seção registram a implementação **antes do refinamento de edição**. “Anterior” corresponde à referência anterior ao GOAL 07 e “novo” à primeira implementação. O [relatório complementar](META_GOAL_07_REFINAMENTO.md#conteúdo-e-fidelidade) compara as duas etapas com o PDF original e o arquivo fornecido do iLovePDF. Duas amostras e um renderizador não demonstram superioridade universal.

### Simulado

| Verificação | PDF | EduDownloader anterior | EduDownloader novo | iLovePDF fornecido |
| --- | ---: | ---: | ---: | ---: |
| Páginas | 6 | 6 | 6 | 6 |
| Alternativas visíveis na renderização | 88 | 88 | 88 | 88 |
| Tabelas de dados | 3 | 3 | 3 | 3 |
| Células exatas nas tabelas de dados | 89 | 81 | **89** | 81 |
| CER nas células | referência | 0,639% | **0%** | 0,702% |
| WER nas células | referência | 6,711% | **0%** | 7,383% |
| Elementos de sombreamento de célula | — | 0 | 40 | 40 |
| Parágrafos XML, incluindo estrutura | — | 175 | 240 | 354 |
| Seções | — | 6 | 6 | 6 |
| Âncoras / arquivos de mídia | — | 0 / 0 | 20 / 17 | 15 / 1 |
| Elementos de caixa de texto, contagem bruta | — | 0 | 0 | 48 |
| Marcas de negrito no corpo XML | — | 0 | 197 | 841 |
| Bytes do DOCX | — | 10.134 | 49.737 | 33.689 |
| Erro visual médio RGB por página, escala de 0 a 255 | 0 | 12,306 | **8,185** | **7,082** |

O arquivo do iLovePDF tem uma quarta tabela de layout, 93 referências de numeração e formas com representações de compatibilidade. Os 48 elementos XML não significam 48 caixas independentes. Os números de parágrafos, negritos e arquivos de mídia descrevem a estrutura e não medem qualidade. Nenhuma das três saídas contém equações Office Math na prova real. As operações ali são lineares.

**Texto e ordem.** Comparei o corpo do documento com a extração do original conferida visualmente, mantendo as três tabelas no fluxo. Separei os seis rodapés e os rótulos do recipiente, reta e gráfico nas duas versões do EduDownloader para não penalizar nem premiar uma figura pela quantidade de texto que ela contém. Considerei a ordem dos parágrafos, quebras e tabulações, normalizando espaços consecutivos. Foram 6.184 caracteres e 1.161 palavras. A distância de edição caiu de 43 para 4 caracteres, CER de 0,695% para 0,065% e WER de 7,063% para 0,517%. Os quatro caracteres são espaços internos junto a duas estrelas entre parênteses. Ao normalizar também esses espaços e a quebra depois do hífen, o texto novo coincide com a referência reduzida de 6.179 caracteres. Esta medida exclui as inscrições nas figuras. Para o concorrente, a numeração automática e a ordem XML dos objetos flutuantes inviabilizam a mesma leitura linear. Comparei células, valores visíveis e regiões renderizadas.

**Números e símbolos.** A sequência nova reproduziu os 218 grupos numéricos e as 47 ocorrências dos símbolos selecionados, incluindo operações, estrela, círculo e ordinais. Os 22 números das questões estão em ordem. Cada letra de alternativa aparece 22 vezes. Os seis rodapés coincidem com o original. Na renderização, os cinco padrões indevidos investigados ocorreram respectivamente 1, 3, 2, 4 e 2 vezes tanto na versão anterior quanto no concorrente. Nenhum apareceu no novo arquivo. As buscas verificaram a centena na alternativa de volume, a dezena na multiplicação, o resultado de três dígitos, o preço e o horário. Mantiveram-se os dois milhares com separador intencional. O teste de células mede cada posição das grades 5 × 2, 5 × 2 e 23 × 3, inclusive títulos e respostas, sem retirar espaços entre dígitos. Somei as distâncias por célula e dividi pelos totais de caracteres e de palavras de referência.

**Figuras.** Conferi visualmente todas as páginas novas. Estão presentes as graduações, as caixas das operações, os traços e símbolos da reta, os nomes, valores e as quatro barras do gráfico. As três figuras compostas incluem respectivamente 51, 10 e 61 caracteres gráficos identificados pelo motor. Esses rótulos ficam no recorte. O texto ao redor continua editável. Nesta etapa, o fundo fixo de cada quadro e o texto editável ainda eram independentes. Uma contraprova com mais uma linha revelou o deslocamento corrigido no refinamento.

| Erro RGB na região do original | Anterior | Novo | iLovePDF |
| --- | ---: | ---: | ---: |
| Recipiente na página 1 | 45,733 | 10,799 | 19,671 |
| Reta na página 5 | 20,991 | 5,758 | 21,312 |
| Gráfico na página 6 | 48,957 | 10,481 | 11,939 |

Como contraprova, medi o comprimento mediano dos trechos escuros horizontais, com ao menos 76 pixels em cinco linhas contíguas, na área das barras a 72 dpi. O PDF tem larguras de 259, 191, 335 e 104 pixels. O novo arquivo deu 261, 193, 337 e 105, e o iLovePDF deu 260, 192, 336 e 104. Na posição correspondente do anterior não havia barras. A medida avalia a geometria. Os valores vêm dos rótulos preservados.

### Plaquinhas

| Verificação | Anterior | Novo | iLovePDF |
| --- | ---: | ---: | ---: |
| Páginas / imagens | 3 / 3 | 3 / 3 | 3 / 3 |
| Palavras recriadas pelo OCR do motor local | 25 | 0 | sem texto Word |
| Bytes do DOCX | 2.695.068 | 3.558.504 | 459.063 |
| Erro RGB na página 1 | 36,249 | 6,661 | 14,033 |
| Erro RGB na página 2 | 30,542 | 8,323 | 17,380 |
| Erro RGB na página 3 | 34,163 | 6,997 | 7,110 |
| Média | 33,651 | **7,327** | 12,841 |

A nova saída tem três imagens PNG compostas, sem texto sobreposto, nenhum retângulo branco acrescentado e nenhum termo de OCR espúrio. O título da segunda página está na arte. A pequena mancha clara dentro de uma palavra dessa página já aparece no PDF original. As ilustrações e a tipografia colorida ficaram preservadas. A contrapartida é o tamanho maior do pacote e a ausência de palavras editáveis, também observada no concorrente com três JPEG.

### Método de renderização e edição

Usei o serviço real de documentos com o LibreOffice gerenciado 26.8.3.1. Mantive a autenticação integral do componente, o perfil temporário e o controle de subprocessos. Renderizei o PDF de origem e as exportações com o mesmo PDFium a 72 dpi. O erro é a média das diferenças absolutas por canal, após ajustar a imagem à dimensão da página original. A média das páginas tem pesos iguais. Menor é melhor nessa medida. Ela também reage a fontes substituídas, antialiasing e deslocamentos de poucos pontos. Um pixel diferente não é necessariamente perda de informação.

Em cópia privada do simulado novo, alterei uma palavra, substituí um parágrafo inteiro e editei uma célula. Regravei o pacote por código, validei os demais textos e reabri o DOCX no LibreOffice. As três substituições apareceram no PDF exportado, os valores antigos saíram e permaneceram seis páginas. É um ensaio de edição real do arquivo por OOXML e de reabertura por outro programa. Não mede a experiência de digitação em Microsoft Word. A homologação específica no Word permanece pendente.

## Custo e limites de execução na primeira implementação

Medições sequenciais no Windows x64 com CPython 3.14.6 e PySide6 6.12.0, sem GPU exigida. Cada versão começou em processo novo, com o simulado primeiro, repetindo cada arquivo no mesmo processo. A primeira passagem de arte já aproveita a biblioteca carregada. Estes valores não representam um boot frio do computador. São duas observações, sem inferência estatística.

| Entrada e versão | Conversão 1 / 2 em s | Máximo privado amostrado 1 / 2 em MiB | Pico residente acumulado 1 / 2 em MiB | Maior pico de filho registrado em MiB |
| --- | ---: | ---: | ---: | ---: |
| Prova anterior | 3,048 / 2,354 | 47,9 / 49,3 | 174,9 / 189,9 | 0 |
| Prova nova | 2,445 / 1,759 | 49,7 / 51,0 | 175,9 / 192,8 | 0 |
| Arte anterior | 18,739 / 12,420 | 145,5 / 149,3 | 219,1 / 219,1 | 132,4 |
| Arte nova | 0,762 / 0,848 | 56,7 / 60,5 | 193,8 / 196,1 | 0 |

Medi memória privada nos eventos e nas extremidades com `GetProcessMemoryInfo`. O pico residente e o pico de compromisso do processo não zeram entre arquivos. O pico dos filhos vem dos lotes de OCR, sem somá-lo aos máximos do processo principal. Zero nessa coluna significa ausência de lote de OCR registrado. Não medi a RAM do servidor do iLovePDF e não há cronômetro do concorrente. As exportações do LibreOffice são contraprovas externas ao cronômetro da conversão.

| Primeira passagem, segundos por página até o evento de conclusão | 1 | 2 | 3 | 4 | 5 | 6 | Escrita, validação e publicação |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Prova anterior | 0,194 | 0,394 | 0,455 | 0,418 | 0,501 | 0,920 | 0,101 |
| Prova nova | 0,300 | 0,361 | 0,376 | 0,299 | 0,326 | 0,426 | 0,238 |
| Arte anterior | 10,661 | 4,889 | 2,965 | — | — | — | 0,179 |
| Arte nova | 0,169 | 0,175 | 0,156 | — | — | — | 0,193 |

Há tempo adicional antes do primeiro evento. A importação isolada do PDFium consumiu 14,379 s antes e 14,419 s depois. No rastreio de importação, `pypdfium2_raw` consumiu 14,236 s próprios. Em processo independente, `platform.system()` levou 14,269 s na primeira chamada e cerca de seis microssegundos na segunda. A importação seguinte do PDFium custou 0,309 s. A consulta da plataforma explica a maior parte da espera observada. Não isolei o custo do WMI. Não alterei o Python, os pacotes instalados nem a abertura compartilhada das prévias. A espera inicial permanece uma limitação.

### Segurança e integridade

- Permanecem os limites de 128 MiB de entrada, 500 páginas, 1.440 pontos por dimensão, 10 mil objetos por página, dois milhões de caracteres, 50 mil unidades de texto, 25 milhões de pixels por imagem, 256 MiB de imagens decodificadas por página e 256 MiB de saída. Há limites independentes de visão, dados temporários, extração de grade e pacote. A trava do PDFium é liberada antes das esperas do OCR.
- O limite de 1.500 segmentos continua protegendo a inferência. A cena retém evidência de pintura até o limite de objetos. A quantidade de grupos é orçada pela extensão do documento e limitada a 96 por página. O limite global de 2.000 desenhos continua em vigor. Arquivos que excedem limites absolutos podem falhar com aviso e sem publicação.
- O destino é validado antes e depois da escrita temporária adjacente. A publicação exclusiva ou a substituição autorizada ocorre depois da validação e do último ponto de cancelamento. Mantive os controles de caminhos, PDF protegido, entradas malformadas, expansão de ZIP e PNG, cancelamento e coleta dos processos.
- O validador confere o subconjunto permitido de partes, referências, atributos e âncoras, as faixas de tabulação, preenchimento e índices e a gramática exata da fração. Os operandos da alternativa textual devem coincidir com o Office Math. Os hashes das partes geradas vinculam conteúdo, ordem e referências antes da publicação. A exceção para documento totalmente gráfico exige uma âncora por seção, mídia resolvida e o conjunto de hashes esperado. Um pacote vazio continua inválido.
- Não há macros, execução de conteúdo do DOCX, objetos OLE, planilhas incorporadas, relações externas, novos downloads ou telemetria. O OCR continua local, opcional e verificado. Os dados do proprietário não saíram do computador. Não alterei a versão, a licença nem a composição global da máquina.

## Revisões independentes

Os cinco especialistas trabalharam por leitura. A integração e os ensaios foram executados pelo agente principal, em série para conter o uso de memória.

| Revisor | Evidência e gravidade | Tratamento |
| --- | --- | --- |
| Correção funcional, `reviewer` | Alta. Restaurar blocos depois de consumir rótulos poderia duplicar conteúdo. Achou ainda o risco de fundir um expoente aos dígitos do numerador e de consumir todo o texto em duas frações ambíguas. | Removi a restauração bruta em `pdf_word_layout.compose_page`. A análise em `pdf_word_regions._fraction` recusa linearizar índices. A página composta só por expressões incertas usa uma única imagem validada. Há casos de regressão específicos. |
| Arquitetura, `architecture-reviewer` | Alta. Imagem, glifos e OCR poderiam reconstruir duas vezes a mesma área ou eliminar uma camada pesquisável aproveitável. | A cena separa evidência, atribuição e composição. `hide_paint` separa camadas. `recover_layer` exige tinta alinhada em papel claro. Como uma caixa com tinta não prova o valor de um dígito, material numérico oculto fica sujeito à leitura da imagem visível. Um termo protegido afeta a própria grade e não descarta todas as grades da página. |
| Desempenho, `performance-auditor` | Alta para recompressão de arte e esgotamento de desenhos, média para processamento repetido de tabelas e retenção de gráficos mistos. | A amostra de cor é obtida durante a decodificação. A imagem dominante isolada evita criar um PNG intermediário. Limitei grupos por documento, reaproveitei a seleção de glifos e mantive gráficos quando a página também passa por OCR. |
| Interface, `qt-ux-reviewer` | Média. O fluxo continuava único, mas arredondar 499 de 500 páginas podia indicar 100%, com anúncios redundantes. | `ToolsWorkspace._show_progress` usa a contagem real e anuncia mudanças de etapa. Há teste de movimento reduzido, progresso e mensagens no formulário. |
| Segurança, `security-reviewer` | Alta para alterações de mídia ou operandos com a mesma concatenação de caracteres. A revisão adicional não encontrou impedimento no ramo de compatibilidade. | `docx_writer.validate` compara cada parte com o conjunto esperado e restringe a estrutura dos dois formatos da fração. Testei troca de imagens, alteração da divisão entre operandos, alternativa divergente e marcação inesperada. |

O conjunto de distribuição preserva os [avisos do PDFium](Baixador%20Escolar/Licencas/PYPDFIUM2_LICENSES/), a [composição e os codecs do Pillow](Baixador%20Escolar/Licencas/PILLOW_COMPOSITION.md), os [avisos do Qt, PySide6 e Shiboken sob LGPL-3.0 e de Nunito Sans sob OFL](Baixador%20Escolar/Licencas/Qt/AVISOS.txt) e o [manifesto de componentes](Baixador%20Escolar/installer/community-components-v1.json). O FFmpeg usado para o vídeo pertence ao laboratório e não é dependência da conversão. Não redistribuí a fotografia de teste, as fontes do sistema ou os materiais escolares.

## Inventário do código publicado

| Arquivos em `Baixador Escolar/` | Mudança |
| --- | --- |
| `pdf_to_docx.py` | Orquestração por página, separação de camadas, proteção de arte, reconhecimento seletivo, análise e publicação. |
| `pdf_word_regions.py`, novo | Cena de pintura, atribuição de formas e rótulos, grades, regiões densas e frações. |
| `pdf_word_layout.py` | Avanços, estilos, índices, alternativas, reconstrução de parágrafos e tabelas, posicionamento e fluxo. |
| `pdf_word_ocr.py` | Seleção de arte e papel, controle das máscaras e das grades, regiões protegidas e camada pesquisável. |
| `docx_writer.py` e `word_preview.py` | Elementos Word, fração e sua alternativa compatível, pacote e validação, prévia de índices e tabulações. |
| `edition_staging.py` | Inclusão do módulo de regiões na lista de arquivos do produto. |
| `ui_qt/functional/home.py`, `tools_config.py`, `tools.py` e `tools_service.py` | Texto de orientação, etapas acessíveis, avisos de revisão e resultado. |
| `tests/test_pdf_word_regions.py` e `tests/pdf_word_campaign.py`, novos, e `tests/test_qt_tool_forms.py` | Regressões de integridade, segurança e interface, gerador de documentos e métricas locais. |

Na raiz, o [roadmap](ROADMAP.md) registra o encerramento. Este relatório documenta os resultados e a validação. O [relatório de refinamento](META_GOAL_07_REFINAMENTO.md) detalha as oito edições, a composição das artes, os resultados finais das amostras e os limites práticos.

## Regressão da primeira implementação e reprodução

A regressão inicial usou o ambiente Qt isolado com as dependências de teste verificadas contra o lock. A tabela registra os resultados daquela etapa, antes do refinamento.

| Verificação | Resultado |
| --- | --- |
| `run_test_suite.py` com Qt offscreen | 78 módulos em processos separados, 1.314 testes, 47 registros de pulo e nenhum módulo com falha. Tempo de 641,71 s. |
| Recorte PDF para Word, escritor, OCR, prévias e formulário Qt dentro da suíte | 131 testes, 127 aprovados e quatro pulados. Inclui os 18 testes novos de regiões. |
| Doze módulos Qt dentro da suíte | 110 testes sem falhas ou pulos. |
| Os mesmos módulos no backend nativo `windows` | 110 testes aprovados, sem pulos, em 162,27 s. |
| Ruff 0.15.21 e Git | `ruff check .` e `ruff format --check .` aprovados nos 207 arquivos do recorte. `git diff --check` aprovado, com avisos de normalização LF/CRLF do checkout Windows. |
| Fundação, isolamento e contratos de tarefas Qt em rodada isolada offscreen | 24 testes aprovados. |

Os 47 registros de pulo se distribuem em BtbN (15), Deno (18), Python (1) e yt-dlp (2) nos módulos de fontes e evidências de distribuição, documentos (1), arquivos locais (1) e ferramentas PDF (1) nos testes de links, prévias de mídia (4), ferramentas de mídia (3, incluindo caso específico de POSIX) e regressão nativa de download (1). Os testes condicionados à presença de binários e artefatos locais não comprovam a distribuição final.

### Como reproduzir

No PowerShell, a partir de `Baixador Escolar/`, use o ambiente de teste com as dependências fixadas e os componentes previamente verificados. `$ocr` deve apontar para a raiz OCR-Community. `$foto` é o caminho de uma imagem de teste local autorizada. Use uma pasta nova fora do repositório em `$saida`. Os argumentos opcionais pertencem ao gerador de testes.

```powershell
$py = (Get-Command python -CommandType Application | Select-Object -First 1).Source
$env:QT_QPA_PLATFORM = 'offscreen'
$env:PYTHONDONTWRITEBYTECODE = '1'
& $py -B -m tests.pdf_word_campaign $saida --ocr $ocr --photo $foto
& $py -B -m unittest tests.test_pdf_word_regions tests.test_pdf_word_advanced tests.test_pdf_ocr tests.test_docx_writer tests.test_qt_tool_forms -v
& $py -B run_test_suite.py
& $py -B -m unittest tests.test_qt_isolation tests.test_qt_task_contracts tests.test_qt_foundation -v
$env:QT_QPA_PLATFORM = 'windows'
$qtModules = Get-ChildItem -Path tests/test_qt_*.py | ForEach-Object { 'tests.' + $_.BaseName }
& $py -B -m unittest @qtModules -v
ruff check .
ruff format --check .
git diff --check
```

A campanha guarda um PDF e, quando a conversão tem sucesso, um DOCX por caso. `metrics.json` é atualizado depois de cada arquivo. Inclui hashes, tempos, análise de cada página, contagem de elementos XML, texto e verificações de referência. É necessário conferir o campo de erro e os indicadores de qualidade. A simples criação de um DOCX não atesta que seu conteúdo esteja correto.

## Campanha independente de 18 documentos

Executei a campanha completa contra os quatro módulos preservados da baseline e contra a primeira implementação do GOAL 07. O SHA-256 de cada um dos 18 PDFs coincidiu entre as duas rodadas e permaneceu inalterado depois da conversão. A baseline gerou 17 DOCX e o novo motor gerou 18. A tabela resume as verificações concretas. Estes testes não descrevem a distribuição de erros em material escolar real.

| Casos | Observação |
| --- | --- |
| Texto, estilo, alternativas e duas colunas | Acentuação e fonte com cor, quatro respostas em ordem com agrupamento, moeda e horário, e todas as seis linhas da esquerda antes das seis da direita. A prova real complementa a tipografia sintética com subconjuntos Type 3. |
| Grade simples, sem bordas e com mesclas | 6/6, 12/12 e 5/5 posições físicas corretas, incluindo a continuação vertical vazia na última. |
| Reserva | Página em paisagem seguida de retrato com grade sem bordas. As 24 células conferem nas duas versões. A combinação ficou fora das regras de ajuste. |
| Orientação e extensão | Três títulos nas três páginas de orientação alternada. O documento de cem páginas manteve cem títulos. O tempo foi de 4,246 s antes e 3,711 s na primeira implementação do GOAL 07. |
| Fotografia, gráfico e desenho denso | A folha com fotografia manteve a imagem e o texto digital. O gráfico ficou junto aos rótulos. O desenho de 620 caminhos saiu do erro de limite para uma figura com a legenda editável fora dela. Há ainda um teste separado de 1.560 caminhos com pedido de revisão. |
| Fundo colorido | A versão anterior sobrepôs quatro palavras de OCR à arte sintética. A nova preservou a arte uma vez sem palavras acrescentadas. |
| Matemática | Fração 2/7, expoente, índice, divisão, soma, multiplicação e lacuna aberta. A primeira tentativa continha Office Math válido no subconjunto do escritor, mas a fração desapareceu na exportação. Das sete variantes comparadas em um único documento, a alternativa de compatibilidade mostrou os dois operandos no leitor gerenciado. A nova exportação confirma a fração linear uma vez. |
| Digitalização | Em 54 caracteres e dez palavras, uma inicial divergente na baseline deu CER de 1,852% e WER de 10%. A nova saída coincidiu com a transcrição de referência. O resultado é limitado a três linhas conhecidas. |
| Misto | O título digital permanece e o trecho da imagem aparece uma vez. A etapa completa levou 5,603 s, contra 3,104 s na baseline. A melhora de tempo não é uniforme. |
| Grade digitalizada | A entrada distorce fortemente a proporção original do bitmap. O motor anterior não gerou células nativas. A correção seletiva da proporção usada no reconhecimento recuperou seis de seis. A primeira exportação nova ainda tinha um segundo contorno da grade. Após corrigir a associação e a espessura das divisórias reconhecidas, o DOCX conserva uma tabela e zero desenhos residuais. |

O tempo de reconhecimento da grade foi de 1,716 s e o pico do filho foi de aproximadamente 111,3 MiB, com OCR do Windows e Tesseract. Em contraprova com o Tesseract portátil isolado, a digitalização simples manteve dez palavras, levou 0,536 s em reconhecimento e 3,125 s no total, com pico de 16,3 MiB no filho. Os modos internos de segmentação 6, 7 e 11 reconheceram os mesmos seis tokens em uma linha limpa. Apenas a evidência de faixa estreita justifica o uso de linha única. Blocos, orientação, inclinação, contraste, inversão, múltiplas colunas e grades dependem da imagem e da confiança. O teste com proporção restaurada encontrou sete segmentos de grade, frente a dois na versão deformada. Não há garantia para ruído forte, manuscritos, símbolos semelhantes ou escaneamentos degradados.

**Repetição antes do refinamento.** Comparei todas as entradas ZIP dos dois arquivos reais da última rodada com as saídas medidas e renderizadas. Nenhuma parte mudou. Em outra sequência, a importação custou 14,681 s, a prova levou 3,350 e 3,183 s e as plaquinhas levaram 1,538 e 1,077 s. A variação na mesma máquina desaconselha prometer aumento de velocidade na prova. O caso decorativo evitou reconhecimento desnecessário nas duas séries.

## Limites e pendências preservados

- **Microsoft Word.** A criação da instância de automação do Word 2016 falhou com `0x80070005 E_ACCESSDENIED` antes da abertura de qualquer arquivo. Não foram alteradas permissões ou políticas. As exportações e as oito edições foram verificadas no LibreOffice. O roteiro entregue ao proprietário mantém explícita a necessidade de validar abertura, paginação, edição e Office Math no Word.
- **Conteúdo editável.** Equações complexas, matrizes e sistemas continuam sem reconstrução semântica geral. Textos de artes e rótulos de diagramas preservados como imagem não são editáveis individualmente. A numeração estática dos rodapés pode exigir correção após mudanças de paginação.
- **Generalização.** A precisão medida depende dos documentos, fontes e leitores utilizados. Páginas com camadas sobrepostas, imagens em células, grades irregulares, tabelas entre páginas, texto vetorizado, documentos degradados e OCR divergente exigem revisão humana. Esta conversão não é um mecanismo de remoção segura de dados.
- **Desempenho e distribuição.** A inicialização fria do PDFium continua lenta no ambiente avaliado. Permanecem as [pendências anteriores](ROADMAP.md#pendências-preservadas) de desempenho, segurança, conformidade, acessibilidade e distribuição. A homologação de novos binários depende da verificação dos insumos, avisos, licenças e do ciclo de instalação e atualização.

As amostras, documentos convertidos, imagens, vídeos, ambientes, componentes e registros privados não integram a publicação. A versão e a licença permanecem inalteradas. O GOAL 08 não foi iniciado.
