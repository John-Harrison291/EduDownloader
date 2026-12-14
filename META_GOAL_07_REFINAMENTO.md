# GOAL 07 — Refinamento da edição de PDF para Word

14 de dezembro de 2026 · Windows x64 · LibreOffice 26.8.3.1

O proprietário aprovou expressamente o conversor e este refinamento. A conversão continua gratuita, offline e automática, com uma única ação. O [relatório de encerramento](META_GOAL_07_RESULTADOS.md) contém o inventário, os testes finais e as pendências. Os resultados a seguir medem as amostras avaliadas. Não estabelecem superioridade geral sobre o iLovePDF ou outros conversores.

**A contraprova foi reproduzida e corrigida no LibreOffice.** Com a frase acrescentada à questão 1, o recipiente desceu 13,65 pt e as molduras das questões 2 e 3 desceram 13,60 pt. As expressões ficaram dentro dos quadros. O arquivo sem edições e a cópia ampliada mantiveram seis páginas.

## O que mudou

O DOCX inicial do GOAL 07 reunia os 20 desenhos do simulado em parágrafos de início de página. O texto deslocava-se ao crescer e os desenhos ancorados na página ficavam parados. Na cópia ampliada, a segunda linha encostava no recipiente e os dois quadros seguintes atravessavam os enunciados.

- Sete operações e três títulos passaram a usar bordas e preenchimentos nativos de parágrafo. A área útil e a folga do quadro vêm do retângulo e da linha original. O texto pode crescer e quebrar. As três tabelas mantêm células, sombreamentos e altura mínima próprios.
- As três figuras isoladas entram em linha, com recuo e vínculo aos parágrafos próximos. Cada uma inclui os rótulos originais uma só vez. Listas curtas de alternativas consecutivas podem acompanhar a pergunta. As sete âncoras restantes preservam o formulário composto de identificação e seis filetes fixos de rodapé.
- O reconhecimento exige geometria compatível. Campos afastados, lados tracejados, contornos recortados, texto adjacente e grades impedem a promoção automática de uma caixa. Uma régua de fração não pode tomar um número de uma moldura vizinha. As decisões independem do nome do documento e do conteúdo das questões.
- A altura mínima substitui a linha rígida no fluxo medido. A primeira linha leva em conta a margem, a linha de base e o parágrafo de ancoragem. Recuos corrigem a centralização. Espaçamento entre caracteres exige avanços repetidos e consistentes. Permanecem os 197 trechos em negrito do DOCX inicial.

## Oito edições em cópias independentes

Editei o OOXML, validei cada cópia e exportei cada DOCX para PDF no LibreOffice local, com perfil temporário protegido, conferência do componente e coleta do processo. Na contraprova, acrescentei ao primeiro enunciado o mesmo trecho usado na avaliação independente. A segunda linha provocou a falha na versão inicial e permitiu medir o deslocamento depois da correção.

| Caso | Alteração | Páginas | Resultado observado |
| --- | --- | ---: | --- |
| Enunciado ampliado | Acrescentar uma linha | 6 | A imagem mantém mais de 12 pt livres antes e depois. As operações acompanham o texto. |
| Enunciado reduzido | Encurtar o enunciado de duas linhas | 6 | Os itens seguintes sobem e a sequência continua dentro do quadro. |
| Questão adicional | Inserir uma questão com quatro alternativas | 7 | 23 questões e 92 alternativas. A questão 3 passa inteira à página seguinte. |
| Fonte | Aumentar o primeiro enunciado para 20 pt | 7 | As duas linhas ficam legíveis. A questão 3 mantém as quatro alternativas juntas. |
| Figura | Ampliar o recipiente em 45% nos dois eixos | 7 | A pergunta segue a imagem, sem encostar nela. A questão 3 muda de página com o quadro. |
| Célula | Alongar a descrição de um produto | 7 | A linha cresce, o preço fica centralizado na vertical e a operação da questão 18 acompanha seu enunciado. |
| Linha | Acrescentar uma linha ao gabarito | 6 | A terceira grade ganha três células e a cópia passa a 92. |
| Moldura | Alongar uma expressão até duas linhas | 6 | A altura do quadro passa de 25,5 para 41,5 pt. A pergunta seguinte desce. |

Conferi o documento refinado e as oito cópias em 58 páginas renderizadas. Comparei a sequência de caracteres de cada corpo com o próprio XML, descontando espaços e rodapés, tratando o hífen de quebra e ordenando glifos da mesma linha por posição quando uma fonte substituta pintou a estrela fora de ordem. Verifiquei as 90 caixas e faixas, as 27 figuras, os parágrafos vizinhos e as interseções da tinta com réguas de tabelas, quadros e rodapés. A menor distância entre a tinta e o limite de uma caixa foi 4,88 pt. Nessas verificações não detectei perda de texto, régua cruzando caracteres nem separação entre as três figuras e suas perguntas. Conferi visualmente as alterações e os deslocamentos.

**Limite de paginação.** O DOCX preserva as seções e o texto dos rodapés do PDF. Uma seção que se expande pode deixar espaço em branco e repetir o número de página impresso na origem. Esse texto exige revisão após repaginar. A questão 18 já tinha alternativas na página seguinte no original. O formulário fixo pode exigir ajuste se o próprio cabeçalho for refeito.

## Conteúdo e fidelidade

O simulado refinado conserva os parágrafos textuais do GOAL 07 inicial, as 22 questões em ordem, 88 alternativas em parágrafos separados, 22 de cada letra, e os seis rodapés. Conferência posicional das grades 5 × 2, 5 × 2 e 23 × 3 confirmou 89 de 89 células corretas e editáveis. Os 218 grupos numéricos e 47 símbolos conferem. Nenhum dos cinco erros de separação de dígitos reapareceu nas nove exportações. As três figuras são imagens redimensionáveis, com inscrições gráficas integradas.

A diferença literal no corpo frente ao PDF corresponde a quatro espaços em volta de duas estrelas. A taxa de erro de caracteres foi 0,0647% e a de palavras, 0,517%. Com a normalização do [estudo inicial](META_GOAL_07_RESULTADOS.md), ambas são zero. Os textos das células foram conferidos sem eliminar espaços entre dígitos.

| Documento | Base publicada | GOAL 07 inicial | Refinado | iLovePDF |
| --- | ---: | ---: | ---: | ---: |
| Simulado em bytes | 10.134 | 49.737 | 45.707 | 33.689 |
| Plaquinhas em bytes | 2.695.068 | 3.558.504 | 1.829.432 | 459.063 |
| Diferença visual média do simulado | 12,306 | 8,185 | 4,878 | 7,082 |
| Diferença visual média das plaquinhas | 33,651 | 7,327 | 4,073 | 12,841 |

Cada comparação lado a lado inclui o PDF original e as quatro versões. A diferença é a média dos erros absolutos RGB por página, na escala de 0 a 255, a 72 dpi, com dimensões alinhadas ao original. A referência tem erro zero. A métrica depende do renderizador e não mede editabilidade. Reutilizei as referências locais anteriores, sem transmitir documentos.

As diferenças de largura da primeira decomposição e da sequência numérica caíram de 17,4 para 0,2 pt. O início do título do gabarito ficou a 0,5 pt do original, frente a 10,8 pt antes. Entre linhas de texto identificáveis de forma única, o desvio vertical absoluto médio por página passou da faixa de 1,13 a 3,38 pt para 0,30 a 0,66 pt. O preço de um produto e sua descrição passaram de 2,8 para 0,6 pt de desvio vertical. Preservei os alinhamentos e os pesos em vez de alterar a tipografia de todas as células.

## Artes, integridade e desempenho

As três páginas têm um recurso RGB dominante cada. O DOCX ficou **48,59% menor**. A grade nativa de 758 × 529, 733 × 518 e 896 × 497 substitui três imagens de 1.263 × 893. As dimensões físicas e margens seguem o PDF. O SHA-256 dos pixels RGB de cada PNG coincide com o do respectivo recurso decodificado. Não houve OCR nas artes. O arquivo continua maior que o iLovePDF com a opção por PNG sem perdas.

O motor aplica a composição visível do PDF na grade do recurso elegível. Assim, uma máscara externa continua valendo mesmo se o bitmap bruto parecer opaco. O teste de máscara compara todos os pixels com uma página renderizada. Há testes de recorte, espelhamento, rotação, deformação, anotação, formulário e sobreposição. Casos incompatíveis continuam usando a composição da página. Não se incorporam streams brutos ao pacote.

O fluxo único, a interface, o processamento offline, os limites de recursos e a publicação transacional foram preservados. Nenhum modelo ou dependência foi adicionado. A validação restringe as propriedades novas ao contexto OOXML correspondente e mantém os hashes das partes. Duas conversões na mesma execução levaram 2,29 e 2,31 s para o simulado e 1,80 e 0,60 s para as artes, além de 14,45 s de importação inicial do PDFium. Pico do conjunto de trabalho do processo de 195,6 MiB. Medições locais, sem garantia de tempo em outro computador. Os hashes dos seis arquivos fornecidos permanecem iguais.

## Verificações do refinamento e limites

- 144 testes direcionados em oito módulos, 140 aprovados e quatro pulados pela ausência das ferramentas de vídeo no caminho padrão. Os quatro casos foram executados separadamente com FFmpeg e FFprobe verificados, junto de dois testes de conversão de mídia. Os seis passaram. O recorte incluiu cancelamento, limpeza, integridade, publicação, estilos, OCR, prévia, formulário Qt e os 31 testes de regiões. A regressão integral posterior aparece no relatório de encerramento.
- A [campanha de 18 documentos](Baixador%20Escolar/tests/pdf_word_campaign.py) usou entradas com os mesmos hashes da rodada anterior. Todos converteram. As contagens estruturais, os textos não vazios e os indicadores de qualidade coincidiram. O parágrafo de desenho do gráfico agora vem após a introdução. A grade digitalizada manteve 6 de 6 células, e a digitalização simples manteve taxas de erro nulas. Fração numérica, alternativa linear, sobrescrito e subscrito continuam presentes.
- Ruff aprovou a análise e a formatação dos 207 arquivos. A verificação de espaços do diff passou. Os avisos do Git se referem à conversão de finais de linha no Windows.
- A revisão de arquitetura apontou o risco de dupla atribuição de dígitos e a ambiguidade de caixas. A revisão de segurança examinou máscara, consumo de memória, contexto dos atributos e cálculo repetido de mediana. A revisão funcional identificou o caso de gráfico largo e o de uma página contendo apenas moldura e rodapé. Incorporei as correções e contraprovas aplicáveis.

**Microsoft Word 2016 ainda não homologado.** A criação da instância COM falhou com `0x80070005 E_ACCESSDENIED` antes de abrir documentos. Não alterei permissões, políticas ou sandbox. O roteiro manual entregue ao proprietário inclui abertura sem reparo, conferência das três figuras e das tabelas, paginação, edição das molduras, salvamento e reabertura. O caso sintético de matemática permite verificar se a fração Office Math é editável ou se o leitor mostra a alternativa linear 2/7. Esses pontos continuam pendentes no Word. O reconhecimento semântico de equações complexas continua fora da cobertura demonstrada.

## Escopo de publicação

O código e os testes sintéticos integram o repositório. Os materiais de avaliação, os documentos gerados e as imagens comparativas ficam fora dele. A aprovação mantém as [pendências do roadmap](ROADMAP.md#pendências-preservadas), inclusive validações de desempenho, segurança, conformidade e distribuição em outros ambientes.
