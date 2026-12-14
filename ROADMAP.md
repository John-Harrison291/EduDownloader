# Roadmap do EduDownloader

O roadmap acompanha o produto único e gratuito para Windows x64. O proprietário aprovou PySide6 e Qt Widgets como única interface oficial do código-fonte. A versão 3.0.0 publicada corresponde à composição anterior.

| Etapa | Estado e escopo |
| --- | --- |
| GOAL 01 — Recuperação da fundação visual | Concluído e publicado em [`89ed010f177402f876642291a2ea9dfe01565891`](https://github.com/John-Harrison291/EduDownloader/commit/89ed010f177402f876642291a2ea9dfe01565891). Fundação experimental, testes e referência das 17 interfaces. |
| GOAL 02 — Unificação do EduDownloader | Concluído e publicado em [`191ed76e862b4437e6993f0eaae58fd7be84e347`](https://github.com/John-Harrison291/EduDownloader/commit/191ed76e862b4437e6993f0eaae58fd7be84e347). Identidade única com compatibilidade, seguida da adoção do endereço oficial do repositório. |
| GOAL 03 — Fundação de desenvolvimento especializado com IA | Concluído. Cinco skills reconhecidas, cinco agentes personalizados invocados com sucesso e herança de modelo e raciocínio validada. |
| GOAL 04 — Implementação do Design System Qt | Concluído. O proprietário homologou a galeria e aprovou o Design System e os refinamentos. [Galeria, decisões e resultados do recorte 06.1](Baixador%20Escolar/docs/GOAL_04_DESIGN_SYSTEM_QT.md). |
| GOAL 05 — Implementação incremental das novas telas e substituição da interface legada | Conclusão aprovada pelo proprietário. As 17 interfaces usam Qt Widgets. DOCX, ODT, prévia Office e OCR em português passaram pela homologação com os componentes reais. [Campanha da candidata](Baixador%20Escolar/docs/GOAL_05_CANDIDATA_QT.md) · [Composição definitiva](Baixador%20Escolar/docs/GOAL_05_9_CONCLUSAO.md). |
| GOAL 06 — Homologação visual, acessibilidade e desempenho | Concluído com aprovação do proprietário. Prévias maiores nas ferramentas, seletores liberados após carregar as preferências, paginação mais rápida e texto Office antecipado. [Resultados e validação final](META_GOAL_06_RESULTADOS.md) · [Comparação sequencial e limites](META_GOAL_06_COMPLEMENTO.md). |
| GOAL 07 — Conversor avançado de PDF para Word | Concluído com aprovação do proprietário, inclusive o refinamento de edição. Modo único, automático, gratuito e offline. [Resultados e validação final](META_GOAL_07_RESULTADOS.md) · [Refinamento e limites](META_GOAL_07_REFINAMENTO.md). |
| GOAL 08 — Expansão das ferramentas educacionais | Concluído com aprovação do proprietário. Dez ferramentas, com pôster por medidas, organização visual, compressão sem perdas e mais formatos de documentos. [Resultados e validação final](META_GOAL_08_RESULTADOS.md) · [Investigação de compressão](META_GOAL_08_COMPRESSAO.md). |
| GOAL 09 — Segurança e conformidade | Planejado. Revisar as fronteiras de segurança, dependências, integridade e redistribuição. |
| GOAL 10 — Instalador e distribuição | Planejado. Validar a composição Qt, o pacote portátil e a compatibilidade da instalação. |
| GOAL 11 — Homologação final | Planejado. Reunir evidências de uso, regressão, distribuição e compatibilidade para aceite. |
| GOAL 12 — Publicação da nova geração | Planejado. Publicação condicionada ao aceite do proprietário e à verificação dos artefatos. |

## Recortes do GOAL 05

| Recorte | Estado |
| --- | --- |
| 05.1 — Janela principal e navegação | [Concluído após os testes práticos do proprietário](Baixador%20Escolar/docs/GOAL_05_1_JANELA_QT.md). A avaliação visual foi consolidada no GOAL 06. |
| 05.2 — Início e Downloads | O proprietário confirmou o funcionamento dos downloads. Cabeçalho atualizado e porcentagens em pt-BR. [Registro do recorte](Baixador%20Escolar/docs/GOAL_05_2_INICIO_DOWNLOADS_QT.md). |
| 05.3 — Meus arquivos | Implementado. Biblioteca, encaminhamento e prévias testados, com projeções de até 10.000 registros. |
| 05.4 — Catálogo e ferramentas PDF | Implementado. PDF escaneado convertido em Word editável com Tesseract 5.5.4 do release 3.0.0. Acentos e números conferidos, modelos fast e best e orientação exercitados. Cancelamento e fechamento durante OCR real liberaram a trava e preservaram o destino. |
| 05.5 — Documentos, imagens e impressão | Homologado. TXT, montagem, rasterização e pôster produziram arquivos validados. Duas extrações administrativas do MSI 26.8.3.1 autenticado confirmaram os inventários de execução do LibreOffice. DOCX, ODT e prévia foram conferidos com o componente real. |
| 05.6 — Ferramentas de mídia | Implementado. Extração integral e por trecho exercitadas com o par FFmpeg e FFprobe validado em perfil isolado. |
| 05.7 — Configurações e áreas internas | Quatro páginas implementadas e testadas. Em layout instalado descartável, os auxiliares verificaram um anexo e removeram seletivamente componentes e preferências, preservando materiais. O setup reconheceu o OCR distribuído. A atualização online segue pendente. |
| 05.8 — Abertura do aplicativo | Implementado. Prontidão imediata e tardia, falha recuperável e fechamento antecipado exercitados. |
| 05.9 — Substituição definitiva do CustomTkinter | [Concluída e aprovada](Baixador%20Escolar/docs/GOAL_05_9_CONCLUSAO.md). A entrada de fontes e o portátil de teste usam a janela Qt, as preferências de produção e o despacho histórico de manutenção. O fechamento e os componentes Office e OCR foram exercitados no Windows. A atualização online e a distribuição pública aguardam homologação própria. |

O primeiro ensaio de leitura foi afetado por instabilidade no executor do Windows, cuja causa ficou indeterminada. O ensaio sequencial em uma nova sessão foi bem-sucedido e confirmou a leitura direta de arquivos do repositório por `qt-ux-reviewer` e `architecture-reviewer`.

A numeração dos documentos históricos registra o ciclo em que o trabalho foi produzido. O [mapa de telas](Baixador%20Escolar/docs/GOAL_05_SCREEN_MAPPING.md) e a [especificação mestre](Baixador%20Escolar/docs/GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md) orientam o trabalho futuro. Resultados da edição de origem continuam sendo evidência histórica.

## GOAL 06 concluído em 14 de dezembro de 2026

O proprietário aprovou a identidade visual, o uso do espaço nas ferramentas e as interações. Em 1280 × 720, a área da prévia dobrou nas três ferramentas PDF prioritárias. Na comparação sequencial, a mediana até a primeira pintura Qt ao paginar a fila caiu de 62,33 para 11,86 ms frente à referência. A espera pelo seletor da primeira ferramenta passou de 17,94 s na revisão intermediária para 151 ms. O tempo até a janela utilizável ficou próximo ao da referência no computador testado.

### Pendências preservadas

- **PDF e Office.** A inicialização do PDFium ainda pesa na primeira renderização PDF. A verificação integral do LibreOffice gerenciado passou de 53,07 para 23,58 s na primeira série. Em prévias posteriores variou de 36,91 a 128,22 s. O motor esgotou o prazo de 18 s nas três tentativas de prévia gráfica. O texto permaneceu disponível. A autenticação integral continua obrigatória.
- **Desempenho e homologação.** Medir a inicialização após boot frio, a apresentação efetiva pelo compositor do Windows e a resposta sob carga prolongada. Validar com professores em outros computadores escolares, com Narrador, alto contraste e DPI físico acima de 100%.
- **Build, segurança e conformidade.** Resolver a ausência de `setuptools==84.0.0` no ambiente de build avaliado, comprovar os wheels offline e tratar caminhos de depuração dos binários de laboratório. O GOAL 09 mantém a revisão de segurança, proveniência, licenças e direitos de redistribuição de gráficos, fontes, Qt e demais componentes.
- **Distribuição.** Os GOALs 10 a 12 mantêm a validação da atualização online, do portátil, do instalador, do ciclo de instalação, atualização e desinstalação e da homologação final antes de uma nova publicação. A release 3.0.0 permanece a versão publicada.

A versão da futura distribuição será definida na etapa apropriada. Subdivisões, mudanças de escopo e início de novos GOALs dependem de aprovação.

## GOAL 07 concluído em 14 de dezembro de 2026

O proprietário aprovou a qualidade visual, a precisão textual, as figuras, as tabelas e a estabilidade durante a edição. O professor continua com uma única ação de conversão. O aplicativo analisa cada região localmente, usa reconhecimento de texto quando apropriado e preserva a composição de artes e figuras.

Na amostra de seis páginas, o LibreOffice manteve 22 questões, 88 alternativas, 89 células editáveis e três figuras. Oito edições confirmaram o deslocamento das molduras e figuras com o texto. As três artes mantiveram os pixels originais em um DOCX 48,59% menor que o da primeira implementação do GOAL 07. A [campanha reproduzível](Baixador%20Escolar/tests/pdf_word_campaign.py) usa documentos sintéticos. O material de avaliação permanece privado.

### Limites após a aprovação

- A homologação específica no Microsoft Word permanece pendente. A edição pode alterar a paginação e exigir ajuste dos rodapés que reproduzem números impressos no PDF.
- Rótulos incorporados a figuras e textos de artes podem permanecer como imagem. Equações complexas, documentos com mais camadas, tabelas irregulares e digitalizações degradadas ainda exigem revisão.
- Continuam abertas a inicialização fria do PDFium e as [pendências anteriores](#pendências-preservadas) de desempenho, acessibilidade, segurança, conformidade e distribuição. A publicação do código-fonte preserva a release 3.0.0, a versão e a licença.

## GOAL 08 concluído em 14 de dezembro de 2026

O proprietário aprovou os quatro recursos e a investigação complementar. O catálogo passou de oito para dez ferramentas. O processamento dos materiais continua gratuito, local e sem telemetria. PDF para Word conserva o modo único.

- **Criar pôster ou painel 2.0** recebe imagens ou páginas de PDF, admite grades personalizadas e medidas físicas e compartilha recursos entre as folhas.
- **Organizar PDF** permite combinar páginas visualmente, reordenar, girar, duplicar e excluir. Juntar PDFs e Extrair páginas continuam disponíveis.
- **Comprimir PDF** executa uma única tentativa sem perdas e evita publicar cópias com economia insuficiente. A [avaliação de PDFs já comprimidos](META_GOAL_08_COMPRESSAO.md) sustentou a decisão de manter os ensaios com perdas fora da aplicação.
- **Documentos para PDF** converte TXT em PDF com texto selecionável e pesquisável. O suporte homologado com LibreOffice 26.8.3.1 abrange DOCX, ODT, RTF simples, PPTX, ODP, XLSX e ODS. DOC, PPT e XLS continuam indisponíveis.

Os [resultados do GOAL 08](META_GOAL_08_RESULTADOS.md) registram a validação, os limites e o inventário. As campanhas de [materiais](Baixador%20Escolar/tests/goal08_campaign.py) e [compressão](Baixador%20Escolar/tests/goal08_compression_campaign.py) permitem repetir os ensaios locais. As evidências e os documentos escolares permanecem privados.

### Pendências após o GOAL 08

- Conferir pôsteres impressos, uso com professores, edição no Microsoft Word, Narrador, alto contraste e DPI físico elevado.
- Acompanhar a inicialização fria do PDFium e o custo da verificação integral do LibreOffice. Permanecem os limites estruturais dos PDFs e documentos Office e a baixa economia em alguns PDFs otimizados.
- Preservar as [pendências de compilação e distribuição](#pendências-preservadas), incluindo proveniência, direitos de redistribuição, assinatura digital, portátil, instalador e atualização online. A versão, a licença e os sete ativos da release 3.0.0 permanecem inalterados.
