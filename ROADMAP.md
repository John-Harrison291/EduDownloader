# Roadmap do EduDownloader

O roadmap acompanha o produto único e gratuito para Windows x64. O proprietário aprovou PySide6 e Qt Widgets como única interface oficial do código-fonte. A versão 3.0.0 publicada corresponde à composição anterior.

| Etapa | Estado e escopo |
| --- | --- |
| GOAL 01 — Recuperação da fundação visual | Concluído e publicado em [`89ed010f177402f876642291a2ea9dfe01565891`](https://github.com/John-Harrison291/EduDownloader/commit/89ed010f177402f876642291a2ea9dfe01565891). Fundação experimental, testes e referência das 17 interfaces. |
| GOAL 02 — Unificação do EduDownloader | Concluído e publicado em [`191ed76e862b4437e6993f0eaae58fd7be84e347`](https://github.com/John-Harrison291/EduDownloader/commit/191ed76e862b4437e6993f0eaae58fd7be84e347). Identidade única com compatibilidade, seguida da adoção do endereço oficial do repositório. |
| GOAL 03 — Fundação de desenvolvimento especializado com IA | Concluído. Cinco skills reconhecidas, cinco agentes personalizados invocados com sucesso e herança de modelo e raciocínio validada. |
| GOAL 04 — Implementação do Design System Qt | Concluído. O proprietário homologou a galeria e aprovou o Design System e os refinamentos. [Galeria, decisões e resultados do recorte 06.1](Baixador%20Escolar/docs/GOAL_04_DESIGN_SYSTEM_QT.md). |
| GOAL 05 — Implementação incremental das novas telas e substituição da interface legada | Conclusão aprovada pelo proprietário. As 17 interfaces usam Qt Widgets. DOCX, ODT, prévia Office e OCR em português passaram pela homologação com os componentes reais. [Campanha da candidata](Baixador%20Escolar/docs/GOAL_05_CANDIDATA_QT.md) · [Composição definitiva](Baixador%20Escolar/docs/GOAL_05_9_CONCLUSAO.md). |
| GOAL 06 — Homologação visual, acessibilidade e desempenho | Planejado. Verificar a interface em Windows, com tecnologia assistiva, DPI nativo e computadores escolares modestos. |
| GOAL 07 — Conversor avançado de PDF para Word | Planejado. Definir recorte e critérios a partir da cobertura efetiva do conversor existente. |
| GOAL 08 — Investigação de novas funcionalidades | Planejado. Investigar utilidade, custo, privacidade e viabilidade. |
| GOAL 09 — Segurança e conformidade | Planejado. Revisar as fronteiras de segurança, dependências, integridade e redistribuição. |
| GOAL 10 — Instalador e distribuição | Planejado. Validar a composição Qt, o pacote portátil e a compatibilidade da instalação. |
| GOAL 11 — Homologação final | Planejado. Reunir evidências de uso, regressão, distribuição e compatibilidade para aceite. |
| GOAL 12 — Publicação da nova geração | Planejado. Publicação condicionada ao aceite do proprietário e à verificação dos artefatos. |

## Recortes do GOAL 05

| Recorte | Estado |
| --- | --- |
| 05.1 — Janela principal e navegação | [Concluído após os testes práticos do proprietário](Baixador%20Escolar/docs/GOAL_05_1_JANELA_QT.md). A homologação visual definitiva permanece pendente. |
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

Permanecem pendentes o desempenho da verificação de integridade do LibreOffice e das prévias Office, a inicialização fria, os caminhos de depuração dos binários de laboratório, a comprovação offline dos wheels, a atualização online dos componentes, a homologação em hardware escolar, DPI nativo, leitor de tela e alto contraste, as licenças e os direitos de redistribuição dos gráficos, fontes e componentes Qt e o ciclo de instalação, atualização e desinstalação reais. A geração de PDF pesquisável e selecionável a partir de TXT é uma melhoria funcional própria. A versão da futura distribuição será definida na etapa apropriada. Subdivisões, mudanças de escopo e início de novos GOALs dependem de aprovação.
