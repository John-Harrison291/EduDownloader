# GOAL 08 | Compressão de PDFs com imagens já comprimidas

**14 de dezembro de 2026 · Investigação aprovada pelo proprietário · GOAL 08 encerrado**

**O proprietário aprovou manter a compressão exclusivamente sem perdas.** Em uma apostila com três fotos diferentes, o serviço atual não obteve economia suficiente. Quando o mesmo JPEG estava armazenado duas vezes, eliminou a redundância e economizou **49,91%** sem mudar a imagem. Se o PDF já compartilhava esse recurso, manteve apenas o original. As reduções próximas de 99% da primeira campanha não representam esses arquivos.

As duas alternativas de laboratório aceitaram fotos com números e linhas finas embutidos. Uma delas economizou 73% em um material misto, mas também reduziu o contraste de um traço em outro exemplo. A outra conservou melhor esse traço, com benefício menor, e tampouco distinguiu uma paisagem de uma figura anotada. A evidência não sustenta uma decisão automática segura para materiais escolares variados.

## O que acontece no aplicativo

Permanece uma única ação. O serviço comprime fluxos adequados com Flate e compartilha recursos idênticos preservando os bytes JPEG. Só publica uma saída quando a economia chega a **1% e a pelo menos 64 bytes**. Sem ganho suficiente, preserva inclusive um destino anterior. Permanecem a validação, os limites, o cancelamento, a conferência da origem e a publicação transacional. A investigação complementar não alterou código de produção, descrição, cartões ou dependências. Os experimentos permanecem em testes e ficam fora da composição de distribuição.

## Resultados

Foram gerados **14 materiais com 25 páginas** de 595 × 842 pt. Cada ensaio começa pelo serviço real e só tenta alterar imagens quando ele não gera saída. A tabela mostra o tamanho final em bytes e a economia sobre a entrada. **—** significa 0% e nenhuma cópia, com o tamanho original mantido. Nas duas primeiras linhas, o caminho sem perdas já resolveu o caso.

| Material | Pág. | Entrada (B) | Atual | Reduzir e recodificar | Só recodificar |
|---|---:|---:|---:|---:|---:|
| Fichas com gráfico, tabela e frações | 4 | 6.968 | 3.901 · 44,02% | Igual ao atual | Igual ao atual |
| Mesmo JPEG gravado duas vezes | 2 | 1.258.402 | 630.296 · 49,91% | Igual ao atual | Igual ao atual |
| Apostila com café, folhas e pedras | 3 | 345.029 | — | 223.906 · 35,11% | — |
| Texto digital e paisagens diferentes | 3 | 2.085.944 | — | 563.189 · 73,00% | 1.662.701 · 20,29% |
| Foto compartilhada, segundo uso girado | 2 | 630.318 | — | 160.092 · 74,60% | 498.738 · 20,88% |
| Foto com legenda e casas decimais | 1 | 638.067 | — | 164.808 · 74,17% | 506.082 · 20,69% |
| Foto com rótulo de baixo contraste | 1 | 632.486 | — | 160.389 · 74,64% | 500.420 · 20,88% |
| Foto com duas escalas coloridas | 1 | 635.907 | — | 162.269 · 74,48% | 503.265 · 20,86% |
| Foto compartilhada a 560 e 300 ppi | 2 | 629.891 | — | — | — |
| Folhas digitalizadas em JPEG a 220 ppi | 2 | 399.203 | — | — | — |
| Detalhe digitalizado a 642 ppi efetivos | 1 | 81.563 | — | — | — |
| Foto já otimizada a 240 ppi | 1 | 45.030 | — | — | — |
| Foto com recorte explícito | 1 | 629.368 | — | — | — |
| Atividade vetorial já comprimida | 1 | 1.198 | — | — | — |

As fichas são sintéticas. As digitalizações simulam folhas impressas, rasterizadas e salvas em JPEG, sem ruído de scanner físico. As fotos de café, folhas e pedras vieram da galeria local do LibreOffice. As paisagens vieram de fundos locais do Windows. Os dois conjuntos têm três imagens distintas, verificadas pelos bytes dos JPEGs. As entradas fotográficas usam JPEG de qualidade alta, condição favorável à recodificação. A amostra testa situações específicas e não estima a economia média das escolas.

**Originais privados do GOAL 07**

O serviço sem perdas recusou um documento de três páginas devido ao arquivo associado no catálogo (`/AF`). O outro, de seis páginas com texto digital e vetores, ficou sem economia suficiente. Ambos permaneceram íntegros por SHA-256. Nenhum foi submetido aos protótipos. Os arquivos, nomes, hashes, textos, recortes, caminhos e registros individuais ficaram fora do pacote. Não se calculou redução para a recusa.

## O que a comparação revelou

- **Serviço atual.** Nas seis páginas dos dois pares gerados, coincidiram o texto extraível, o conteúdo de página descomprimido, as caixas de mídia e corte, a rotação, a unidade e todos os pixels RGB a 150 e 300 DPI. Na foto duplicada, dois objetos passaram a um único recurso com bytes JPEG idênticos.
- **Ensaios.** Houve seis saídas adicionais com redução de resolução e cinco só com recodificação. Para cada par, conferi o número de páginas, a geometria, o texto e as instruções de desenho. As renderizações do PDFium mostraram diferenças apenas dentro das áreas das imagens alteradas. O gráfico, a tabela com linhas de 0,35 pt, a fórmula de 8 pt, os números e as frações digitais ficaram intactos. Uma digitalização sem camada de texto continuou sem saída. Não houve OCR.
- **Leitura em tela.** Nos recortes a 300 DPI, ainda se distinguem “0,25 / 0,75”, “8,6 °C”, “38,6 / 36,8” e as sete marcas de cada escala. A redução suavizou contornos e vírgulas. O pico de diferença na legenda atingiu 79 níveis de canal RGB, ante 6 na simples recodificação. Não constatei troca de algarismo. Não houve teste de impressão física, fotocópia ou leitura por professores.
- **Contraste local.** Em 78 colunas centrais da linha do rótulo, medi a diferença entre o fundo médio acima e abaixo e o ponto mais escuro de cada coluna. A mediana em 0–255 passou de **66,5 para 61,0** com redução (−8,27%) e para **67,0** só com recodificação. A linha continuou visível. O teste mede um detalhe local e não define um limiar universal de leitura.
- **Por que a média engana.** Na primeira paisagem sem rótulo e na mesma paisagem com rótulo, a redução teve o mesmo pico de 33 por canal a 300 DPI e erro absoluto médio de página de 0,0777 e 0,0781 em 255. Só recodificando, o pico foi 13 nos dois casos. Texto extraído idêntico também não diz se uma vírgula dentro do JPEG foi preservada.

## Como foram avaliadas as alternativas

O protótipo fica em `Baixador Escolar/tests/goal08_compression_campaign.py`. Trabalha apenas com as fichas geradas e seu manifesto local. Não é um leitor geral de PDFs nem um fluxo de publicação. Avalia o tamanho de exibição em ambos os eixos de cada uso e conserva o menor valor de ppi por recurso. Assim, mostrar a mesma foto com 270 e 504 pt impede a redução por causa do uso a 300 ppi. Com 270 e 142 pt e rotação ortogonal, o recurso é alterado uma única vez. Transformações aninhadas e usos ambíguos ficaram fora do ensaio. A [documentação do pypdf sobre transformações](https://pypdf.readthedocs.io/en/stable/user/extract-text.html) descreve as dificuldades desse cálculo em páginas complexas.

Só foram candidatos JPEGs RGB de 8 bits, até 6 megapixels e 8 MiB, com no mínimo 500 ppi nos usos conhecidos. A seleção exclui máscaras, transparência, recortes, perfis e filtros especiais, formulários gráficos e matrizes incompatíveis. Um teste separado cobre máscaras de opacidade diferentes sobre JPEGs idênticos. Saturação, proporção de branco, entropia e textura foram avaliadas em amostras de 256 × 256. A textura direcionou o ensaio a 420 ppi e qualidade 95 ou 360 ppi e qualidade 91, com amostragem 4:4:4. A alternativa de só recodificar usou o mesmo critério de qualidade e conservou as dimensões. Exigiu-se economia superior a 10% na imagem e a 8% no documento. Esses valores são hipóteses experimentais. Consulte os [parâmetros JPEG do Pillow](https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#jpeg) e as [estratégias de redução do pypdf](https://pypdf.readthedocs.io/en/stable/user/file-size.html).

Esses filtros globais preservaram os dois exemplos de digitalização e falharam em distinguir os três exemplos com anotações sobre a paisagem. Adotar o ensaio no aplicativo exigiria ainda cobrir todos os usos indiretos após deduplicação, limitar a interpretação das páginas e a memória de decodificação, integrar cancelamento e progresso e validar uma maneira de o professor conferir perdas antes de publicar.

## Custo e reprodutibilidade

Realizei duas execuções sequenciais por material e estratégia, cada uma em um novo processo. São 84 medições dos arquivos gerados e quatro dos privados. Os números abaixo são máximos independentes entre os materiais gerados. A coluna de tempo inclui o serviço sem perdas e a eventual tentativa adicional. A leitura inicial para SHA-256 aquece o cache. Inicialização do Python, verificação externa dos hashes e avaliação renderizada ficam fora do tempo. O pico de memória física residente inclui o processo, as importações e a leitura inicial. Na recusa privada, a medição ainda inclui a confirmação do catálogo.

| Estratégia | Maior tempo | Maior pico de memória | Tempo máximo no material misto |
|---|---:|---:|---:|
| Atual | 75,8 ms | 47,18 MiB | 41,2 ms |
| Reduzir e recodificar | 400,4 ms | 72,38 MiB | 400,4 ms |
| Só recodificar | 326,3 ms | 92,72 MiB | 326,3 ms |

Ambiente Windows x64, CPython 3.14.6, Pillow 13.0.0, pypdf 7.1.1, pypdfium2 5.12.1 e PySide6 6.12.0. Os valores descrevem estas entradas e esta máquina. Não há estimativa de pior caso para PDFs arbitrários. Cada repetição produziu o mesmo estado e, quando aplicável, os mesmos bytes. O corpus foi regenerado e os 14 hashes coincidiram.

Em `Baixador Escolar/`, usei `../.qt-lab/python.exe -B -m tests.goal08_compression_campaign` com as etapas `preparar`, `campanha` e `comparar`. Os parâmetros de laboratório são `--trial reduzir` e `--trial recodificar`. O ZIP privado contém instruções e as medições individuais dos casos gerados, inclusive tempo de CPU, texto, dimensões e diferenças de imagem. Não há dados pessoais necessários para repetir os exemplos.

## Regressões e revisões

- **Serviço.** Executei `python -B -m unittest` com `tests.test_pdf_tools`, `tests.test_goal08_compression` e os três testes de compressão de `tests.test_goal08_materials.MaterialTests`. Em 55 testes, 54 passaram e um foi pulado por falta de permissão para criar um vínculo físico no sandbox. A repetição isolada autorizada desse teste passou. A cobertura inclui destino anterior, falha de escrita, mudança da origem, cancelamento, máscaras distintas e JPEGs repetidos ou compartilhados.
- **Qt.** Executei `tests.test_qt_educational_tools.EducationalTools.test_compression_and_no_saving`, `tests.test_qt_isolation`, `tests.test_qt_task_contracts` e `tests.test_qt_foundation` com `QT_QPA_PLATFORM=offscreen` e `windows`. Passaram 25 em cada ambiente. Não repeti a homologação completa das outras ferramentas.
- **Inspeções.** Revisores independentes de funcionalidade, segurança e desempenho examinaram o código, sem acesso aos originais privados. Corrigi o gerador para manter o conteúdo das páginas e remover objetos órfãos, a clonagem no protótipo, a leitura em blocos, a separação dos originais, a conferência da geometria dos recortes e a comparação por página. Descartei as medições preliminares afetadas. As revisões foram estáticas. Os testes e as inspeções visuais foram executados separadamente.
- **Qualidade do código.** Ruff passou em `check .` e `format --check .` nos 216 arquivos. `git diff --check` passou. A [validação final do GOAL 08](META_GOAL_08_RESULTADOS.md#17-validação-final-e-publicação-do-código-fonte) incluiu os novos testes na suíte integral. Os resultados detalhados e os materiais de avaliação permanecem privados.
