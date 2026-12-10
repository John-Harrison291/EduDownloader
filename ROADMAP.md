# Roadmap do EduDownloader

O roadmap acompanha o produto único e gratuito para Windows x64. A interface oficial usa CustomTkinter. A fundação experimental Qt Widgets sustenta a preparação da futura interface.

| Etapa | Estado e escopo |
| --- | --- |
| GOAL 01 — Recuperação da fundação visual | Concluído e publicado em [`89ed010f177402f876642291a2ea9dfe01565891`](https://github.com/John-Harrison291/EduDownloader/commit/89ed010f177402f876642291a2ea9dfe01565891). Fundação experimental, testes e referência das 17 interfaces. |
| GOAL 02 — Unificação do EduDownloader | Concluído e publicado em [`191ed76e862b4437e6993f0eaae58fd7be84e347`](https://github.com/John-Harrison291/EduDownloader/commit/191ed76e862b4437e6993f0eaae58fd7be84e347). Identidade única com compatibilidade, seguida da adoção do endereço oficial do repositório. |
| GOAL 03 — Fundação de desenvolvimento especializado com IA | Concluído. Cinco skills reconhecidas, cinco agentes personalizados invocados com sucesso e herança de modelo e raciocínio validada. |
| GOAL 04 — Implementação do Design System Qt | Concluído. O proprietário homologou a galeria e aprovou o Design System e os refinamentos. [Galeria, decisões e resultados do recorte 06.1](Baixador%20Escolar/docs/GOAL_04_DESIGN_SYSTEM_QT.md). |
| GOAL 05 — Implementação incremental das novas telas e substituição da interface legada | 05.1 concluído, com arquitetura e navegação aprovadas pelo proprietário. Cada recorte seguinte depende de autorização. |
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
| 05.2 — Início e Downloads | Próximo objetivo. Início sujeito a autorização. |
| 05.3 — Meus arquivos | Planejado. |
| 05.4 — Catálogo e ferramentas PDF | Planejado. |
| 05.5 — Documentos, imagens e impressão | Planejado. |
| 05.6 — Ferramentas de mídia | Planejado. |
| 05.7 — Configurações e áreas internas | Planejado. |
| 05.8 — Abertura do aplicativo | Planejado. |
| 05.9 — Substituição definitiva do CustomTkinter | Planejado. |

O primeiro ensaio de leitura foi afetado por instabilidade no executor do Windows, cuja causa ficou indeterminada. O ensaio sequencial em uma nova sessão foi bem-sucedido e confirmou a leitura direta de arquivos do repositório por `qt-ux-reviewer` e `architecture-reviewer`.

A numeração dos documentos históricos registra o ciclo em que o trabalho foi produzido. O [mapa de telas](Baixador%20Escolar/docs/GOAL_05_SCREEN_MAPPING.md) e a [especificação mestre](Baixador%20Escolar/docs/GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md) orientam o trabalho futuro. Resultados da edição de origem continuam sendo evidência histórica.

Permanecem pendentes a homologação em hardware escolar, DPI nativo, leitor de tela e alto contraste, a composição Qt, as condições de redistribuição dos gráficos, fontes e componentes Qt, e a instalação, atualização e desinstalação reais. A versão da futura distribuição será definida na etapa apropriada. Subdivisões, mudanças de escopo e início de novos GOALs dependem de aprovação.
