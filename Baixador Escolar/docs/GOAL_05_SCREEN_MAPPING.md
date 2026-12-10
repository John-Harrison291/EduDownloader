# Mapa das 17 interfaces do EduDownloader

Parte normativa da [especificação mestre](GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md). Os IDs históricos 01–15, 17 e 19 identificam as interfaces para implementação e testes. As fichas 16 (Minha licença) e 18 (Ativação comercial) foram retiradas do escopo. As linhas citadas correspondem à referência Figma Make. **Exportado** descreve a demonstração visual. **Contrato Qt** define a implementação futura. Os testes citados são referências de regressão.

## Contratos comuns às fichas

- **Navegar e voltar.** Toda página interna registra rota, origem e último controle útil. Voltar respeita a origem, inclusive Meus arquivos. Preservar rascunho, seleção por identificador, rolagem e resultados durante a sessão. Restaurar foco em controle visível. Um encaminhamento novo enquanto há trabalho em curso deve conservar o trabalho e pedir uma decisão antes de substituir uma preparação já preenchida.
- **Arquivos e resultados.** Selecionar e soltar passam pela mesma validação real. Cancelar um diálogo conserva o estado anterior. Exibir nome, tipo e destino compreensíveis. Validar existência, conteúdo aceito, caminho seguro e conflito com as fontes. Confirmar sobrescrita antes da publicação. Abrir resultado/pasta somente quando o serviço terminar e o destino ainda existir. Falha ou cancelamento preserva originais e limpa somente os temporários próprios.
- **Operações.** O controlador conserva pedido imutável, identidade da execução, progresso, cancelamento e terminal. A UI pode entrar em vazia, pronta, processando, cancelando, concluída, cancelada ou falhou conforme o serviço. Mostrar etapa e texto além de cor. Permitir nova tentativa quando seguro. Ciclo de vida, resultados e workers independem da página visível. A barra indeterminada representa uma etapa sem total conhecido.
- **Layout e teclado.** A navegação compacta permite expandir e recolher por teclado, mostra dicas de ferramenta (tooltips) e oferece nomes acessíveis aos destinos. Ao recolher, o foco retorna ao acionador. Usar o seletor compacto da fundação quando necessário. Todos os formulários aceitam teclado, rótulo associado, Tab em ordem de leitura, foco que acompanhe a rolagem, retorno de foco de diálogo e texto ampliado. Em largura reduzida, empilhar configuração e prévia; as ações continuam alcançáveis por rolagem vertical. Cada ficha acrescenta o caso de acessibilidade e o teste mais sensível daquela interface.

## Navegação principal

### 01 · Início

**Exportado (462–551).** Recepção com saudação, campo de link, Colar, Continuar, quatro atalhos (Word, junção, imagens para PDF e pôster), catálogo completo e cartão de materiais. Colar escreve uma URL fixa. Continuar, inclusive por Enter, produz feedback local. O texto digitado se perde ao desmontar a página.

**Contrato Qt.** Facilitar a primeira ação do professor. Usar o tratamento de links, a preparação de Downloads e os destinos de `app.py` e `ui_pages.py`. Colar somente por solicitação expressa. Link vazio/inválido recebe instrução junto ao campo. Encaminhar o valor válido a Downloads uma única vez; o usuário confere tipo e destino. Conservar o rascunho ao voltar. Os cartões navegam para ferramentas registradas. Em largura estreita, reduzir colunas e empilhar as ações de colar/continuar.

**Aceite.** Testar Enter e Tab, área de transferência vazia, encaminhamento único, retorno sem perda e acesso ao catálogo pelo teclado. Referências: `test_navigation`, `test_app`.

### 02 · Downloads

**Exportado (552–807).** Campo de URL, Colar, MP4/MP3, qualidade, destino, adicionar, fila e dicas. Quatro registros iniciais ilustram andamento, espera, conclusão e falha. Adicionar muda a mensagem; cancelar/remover altera o vetor local; abrir pasta informa o que aconteceria. A fila e os campos locais reiniciam ao voltar.

**Contrato Qt.** Na admissão, validar a estrutura do pedido e montar `DownloadRequest`. A fila entrega ao worker a preparação efetiva, incluindo verificações de pasta e componentes. Somente `DownloadQueue` consome os eventos de `DownloadEventBuffer`. A interface lê as cópias de estado de `items()` e o indicador `blocked`. Usar as ações da fila para adicionar, cancelar, remover, retomar a fila bloqueada (`retry`) ou repetir um item (`retry_item`). Permitir revisar a URL de um item com erro, limpar o campo e abrir Downloads, o arquivo concluído ou sua pasta. Manter andamento, posição FIFO, opções e resultado ao navegar. Em janela estreita, mover destino/ação para linhas próprias e identificar cada ação pelo nome do material.

**Aceite.** Dois pedidos válidos e um inválido; cancelar pendente e ativo; desbloquear a fila, repetir um item e revisar o link com erro. Limpar o campo e abrir o resultado correto entre dois itens concluídos. Navegar e fechar sob carga; contar um terminal por pedido e nenhum filho órfão. Referências: `test_download_queue`, `test_downloader_job_lifecycle`, `test_downloader`.

### 03 · Meus arquivos

**Exportado (808–1206).** Pasta e favoritos, atualizar, busca, filtro por tipo, ordenação, lista/tabela, seleção, prévia e ações contextuais. Sete registros de exemplo. Busca, filtro, ordenação e seleção pertencem ao App; favoritos, pasta e feedback são locais. Atualizar espera um timer. Sete encaminhamentos navegam de fato, passando nome, extensão e tamanho exibidos. Juntar PDFs fica disponível no catálogo.

**Contrato Qt.** Usar a raiz realmente selecionada, favoritos de `settings.py`, `local_files.list_local_files`, projeção e revalidação antes de abrir. Resolver a seleção contra a pasta atual; evitar reutilizar caminho antigo após renomeação ou troca da pasta. Prévias por `file_preview.py` e serviços de conteúdo, em worker com geração e cache limitado. Adaptar linhas no modelo Qt do GOAL 04; itens sem prévia continuam acionáveis. Reduzir colunas secundárias e empilhar a prévia. Conservar seleção por identidade e rolagem quando possível; identificar a linha ativa para leitor de tela.

**Aceite.** Pasta vazia, erro de acesso, arquivo removido após seleção, nomes longos, 100/1.000/10.000 itens, filtro sem resultados e retorno de ferramenta com seleção correta. Referências: `test_local_files`, `test_files_ui`, `test_file_content_previews`.

### 04 · Ferramentas

**Exportado (298–380, 1207–1290).** Catálogo por PDF e documentos, imagens e impressão, áudio e vídeo. Cada cartão tem ícone, título e finalidade. As oito ferramentas têm páginas específicas. O componente genérico de detalhe é um fallback.

**Contrato Qt.** Registrar ID estável e destino para cada ação, reutilizando os contratos de preparação de `ui_pages.py` e navegação de `ui_qt/navigation.py`. Cartão, atalho do Início e encaminhamento compatível abrem a mesma página persistente. Componente opcional ausente deve explicar o próximo passo sem esconder a ferramenta. Reduzir a grade até uma coluna; Enter/Espaço ativam o cartão com nome acessível.

**Aceite.** Abrir cada destino, testar Voltar e acesso rápido, verificar que nenhum cartão leva ao fallback nem duplica a instância. Referências: `test_navigation`, `test_qt_foundation`.

### 05 · Configurações

**Exportado (4510–4730).** Tema Sistema/Claro/Escuro, texto 100/125/150%, movimento, restaurar aparência, pasta de downloads e acessos a manutenção, suporte e Sobre. A pasta alterna entre textos fictícios. Preferências sobrevivem à troca de página, mas se perdem ao reiniciar o processo.

**Contrato Qt.** Aplicar a aparência centralmente e persistir no armazenamento do EduDownloader via `settings.py` e `paths.py`. A demonstração usa um INI isolado. Oferecer 90%, 100%, 110%, 120%, 125% e 150%. Usar 100% em perfil novo ou ao restaurar a aparência. Ao carregar um perfil anterior, aplicar a escala válida já gravada e preservar tema, favoritos, pastas e preferências de ferramentas. A interface vigente aceita 90%, 100%, 110% e 120%; incorporar 125% e 150% à normalização caberá à integração futura. A restauração atua somente sobre a aparência. Pasta escolhida via diálogo real, com tratamento de cancelamento e erro de gravação. Em tamanho mínimo, empilhar os grupos. Manter foco e tarefa ativa durante troca de tema.

**Aceite.** Reabrir com perfil antigo, perfil novo e preferências ilegíveis; conferir o padrão de 100%, a leitura de cada escala histórica e a persistência das seis opções após reiniciar. Testar tema Sistema, texto em DPI real, restauração e destino inacessível. Referências: `test_settings`, `test_tool_preferences`, `test_settings_ui`.

## Ferramentas de preparação de aula

As oito páginas exportadas usam dados de exemplo. Nos oito alvos de arrastar, o manipulador ignora os arquivos soltos e aciona a seleção de exemplo. Há formulários guardados em `App`, mas o timer de processamento pertence à página montada. As ações de abrir arquivo ou pasta no resultado podem apenas mostrar uma mensagem. Aplicam-se os três primeiros contratos comuns a cada ferramenta.

### 06 · PDF para Word

**Exportado (1291–1661).** Área de PDF com selecionar/substituir/remover, nome DOCX, destino, painel “Antes de converter”, progresso, cancelamento e resultado. Timer cria percentuais e conclusão fictícia. O professor precisa saber quando o documento escaneado exigirá reconhecimento.

**Contrato Qt.** Preparar fonte e destino e chamar `PdfToDocxService.convert` de `pdf_to_docx.py`. Preservar texto digital, OCR local, erros específicos, cancelamento e validação do DOCX da implementação vigente. Não prometer reprodução exata da diagramação. Mostrar requisitos de OCR só quando pertinentes. Manter escolha, nome e resultado ao voltar; em layout estreito, colocar a ajuda após a ação. Anunciar etapa e conclusão, sem vocalizar cada percentual.

**Aceite.** PDF com texto, escaneado, ilegível/protegido, indisponibilidade de OCR, saída existente, cancelamento oculto e DOCX que abre e contém texto. Referências: `test_pdf_to_docx`, `test_pdf_ocr`, `test_pdf_word_ui`.

### 07 · Juntar PDFs

**Exportado (1662–2071).** Lista ordenada com nomes, tamanhos, páginas, mover, remover e juntar; destino e nome do novo PDF. Seleção insere amostras; a operação simula o resultado.

**Contrato Qt.** Exigir pelo menos dois documentos válidos. A ordem exibida é a ordem entregue a `PdfToolsService.merge_pdfs`. Revalidar fontes e destino antes de gravar. Na admissão da interface, ignorar o mesmo caminho absoluto normalizado, sem distinguir maiúsculas e minúsculas. O serviço recebe a sequência já ordenada. Manter a prévia real do documento selecionado (`pdf_previews.py`), a posição, a lista e o progresso. Descartar respostas de prévias anteriores após trocar a seleção. Fornecer mover acima/abaixo por teclado com posição verbalizável. Em largura estreita, separar metadados das ações.

**Aceite.** Reordenar e remover sem perder seleção, rejeitar uma só entrada, cancelar durante união, tentar readicionar o mesmo arquivo e conferir a ordem das páginas resultantes. Trocar rapidamente o documento e conferir a prévia final. Referências: `test_pdf_tools`, `test_pdf_preparation`, `test_pdf_ui`, `test_pdf_preview_ui`.

### 08 · Extrair páginas

**Exportado (2072–2441).** PDF e contagem de exemplo, campo de páginas, exemplos de intervalos, nome, destino e ajuda. O parser local trata números e intervalos; o total encaminhado pode ser fictício.

**Contrato Qt.** Obter total real com `PdfToolsService.page_count`; validar no parser de `pdf_tools.py` e executar `extract_pages`. Respeitar ordem e repetições admitidas pela extração. A prévia real permite marcar ou desmarcar páginas e mantém as marcas sincronizadas com o campo de expressão. Conservar a posição ao navegar e descartar prévias antigas ao trocar a fonte. Preservar expressão, nome, erro e resultado ao sair; associar erro ao campo e focá-lo quando o envio for recusado. Empilhar ajuda em janelas pequenas.

**Aceite.** Conferir limites, zero, intervalo invertido, página inexistente e `2,2,1` produzindo três páginas nessa ordem. Alternar a seleção na prévia e no campo, trocar a fonte e conferir as marcas. Referências: `test_pdf_tools`, `test_pdf_preparation_ui`, `test_pdf_preview_ui`.

### 09 · Documentos para PDF

**Exportado (2442–2800).** Documento DOCX, ODT ou TXT, indicação de disponibilidade do conversor, verificar/configurar, nome/destino e resultado. Fonte, componentes, consulta e progresso são simulados. Há navegação para Componentes e atualizações.

**Contrato Qt.** Despachar pelo formato validado em `DocumentsConversionService.convert(DocumentConversionRequest)`. TXT segue a rota existente que dispensa LibreOffice; DOCX/ODT dependem da capacidade real e de validação do documento. Preservar isolamento do processo de conversão. Ao voltar da configuração, reavaliar capacidade mantendo fonte e destino. Usar texto para “precisa de configuração”; manter aviso e ação juntos na coluna estreita.

**Aceite.** Um caso por formato; TXT sem Office, DOCX/ODT sem componente e após configuração, entrada divergente, erro no conversor e fechamento durante trabalho. Referências: `test_documents_tools`, `test_documents_component`, `test_documents_ui`.

### 10 · Imagens para PDF

**Exportado (2801–3283).** Lista de imagens, ordem e rotação, papel A4/Carta, orientação, margem, 1/2/4 imagens por folha, destino e ilustração da folha. As imagens e proporções vêm de fixtures. O protótipo inicia com margem pequena.

**Contrato Qt.** `PdfToolsService.images_to_pdf` recebe entradas ordenadas, rotações e `ImagePageLayout`. Aplicar geometria real de `print_layout.py`, dimensões e orientação das imagens, sem distorção. Conciliar padrão do formulário com preferência persistida; o default do tipo Python é margem normal. Usar a projeção real para prévia e exportação. Manter seleção, ordem e página de prévia. Rotação/reordenação têm botões textualmente identificáveis; mover prévia abaixo em janela estreita.

**Aceite.** Fotos retrato/paisagem, rotação e pedido subsequente, 1/2/4 por folha, última página parcial, limite de pixels e contagem/geometria do PDF. Referências: `test_print_layout`, `test_pdf_tools`, `test_pdf_preview_ui`.

### 11 · PDF para imagens

**Exportado (3284–3674).** Um PDF, todas as páginas ou intervalos, PNG/JPG, qualidade padrão/alta, destino, resumo e resultado. Usa a mesma função de leitura de intervalos do protótipo de extração.

**Contrato Qt.** Usar `PdfToolsService.pdf_to_image_output_paths` para antever os destinos e `pdf_to_images` para exportar. Padrão/alta representam 150/300 DPI em `PdfImageQuality`. Identificar conflitos do conjunto antes da confirmação. Nesta ferramenta páginas repetidas são inválidas. Mostrar a prévia real da fonte, manter sua posição ao navegar e descartar respostas pendentes de uma fonte substituída. Preservar formato, seleção e resultado real; ao reduzir largura, apresentar contagem e pasta sem depender das miniaturas. Nome acessível para cada escolha de formato.

**Aceite.** Todas ou parte, PNG/JPG, DPI real, duplicata `2,2,1` recusada, arquivo existente, cancelamento e rollback conforme o serviço. Trocar o PDF durante a geração das miniaturas e verificar a prévia da nova fonte. Referências: `test_pdf_tools`, `test_pdf_preparation`, `test_pdf_preview_ui`.

### 12 · Criar pôster ou painel

**Exportado (3675–4077).** Imagem, grade 2×2/3×3/4×4, papel, orientação, sobreposição, marcas de corte, destino e prévia ilustrada com “Feira de Ciências”. A imagem e suas dimensões são fixadas pelo exemplo.

**Contrato Qt.** Usar `PosterService.create(PosterRequest)` e a geometria de `print_layout.py` para gerar PDF e mosaico coerentes. Preservar recursos vigentes de margem, recorte e orientação. Distinguir sobreposição de margem. Indicar número de folhas e impressão a 100%. Conservar enquadramento e opções ao voltar; suporte de teclado para configurações e descrição textual da grade. Em coluna única, prévia acessível após os controles.

**Aceite.** Conferir 4/9/16 páginas, recorte, orientação, marcas, sobreposição, escala de impressão e limites da imagem. Referências: `test_poster_tools`, `test_print_layout`.

### 13 · Extrair áudio de vídeo

**Exportado (4078–4509).** Vídeo de amostra, duração, áudio inteiro ou trecho, início/fim, qualidade econômica/padrão/alta, nome MP3 e destino. Duração e conversão são fictícias. O parser da tela só aceita minutos e segundos.

**Contrato Qt.** Obter duração por FFprobe. Usar `parse_media_time/parse_media_segment` e `MediaToolsService.video_to_mp3/video_segment_to_mp3` com os valores de `mp3_quality.py`. Preservar MM:SS e HH:MM:SS, início menor que fim e duração válida. FFmpeg publica a saída conforme contrato do serviço. Guardar modo e intervalo na sessão. No mínimo, empilhar início/fim e associar a mensagem ao valor inválido.

**Aceite.** Vídeo sem faixa de áudio, caminho Unicode, trecho fora do limite, ambos os formatos de horário, cancelamento com filho ativo e MP3 verificável. Referências: `test_media_time`, `test_media_tools`, `test_media_ui`.

## Áreas internas e janelas

### 14 · Componentes e atualizações

**Exportado (4731–4987).** Cartões por finalidade, versões e chips, detalhes, verificar, instalar/atualizar, confirmar, cancelar e concluir. Textos e versões são fixos. A confirmação é um painel na página; o andamento depende de timer.

**Contrato Qt.** A partir de Configurações ou da ferramenta que precisa do componente, consultar `ComponentManager`, usar os catálogos e as transações permitidas em `component_transactions.py` e `component_updates.py`. Distinguir disponibilidade, integridade, necessidade de configuração e atualização realmente suportada por componente. Instalação/aquisição exige ação explícita e origem verificada; preservar assinaturas/hashes, locks, rollback e restrições de componente em uso. Oferecer a seleção de componente existente e o reparo do yt-dlp. O reparo bem-sucedido desativa o ponteiro inválido e volta a disponibilizar a cópia original. Se o próprio reparo falhar ou o componente estiver em uso, apresentar o estado efetivo. No fluxo LibreOffice, distinguir aquisição, instalador pronto, cópia do caminho escolhido, abertura explícita da janela oficial, instalação pendente e verificação após seu fechamento. Enquanto o instalador estiver aberto, orientar a concluir ou cancelar na própria janela. Guardar estado na transação. Ao retornar, atualizar a ferramenta que solicitou configuração. Empilhar cartões; identificar chip por texto e confirmar ação com o nome do componente.

**Aceite.** Ausente, pronto, em uso, pacote inválido, falha/rollback e cancelamento; selecionar uma instalação existente, reparar um ponteiro inválido e conferir o original, depois simular falha ou ocupação e conferir a mensagem. No LibreOffice, copiar o caminho, abrir uma única vez, voltar durante a instalação, aguardar o fechamento e verificar o componente antes de habilitar a ferramenta. Referências: `test_component_manager`, `test_component_transactions`, `test_component_updates`.

### 15 · Diagnóstico e suporte

**Exportado (4988–5089).** Executar diagnóstico, progresso e resultados para pastas, downloads, áudio/vídeo e documentos. Um timer altera resultados predeterminados.

**Contrato Qt.** Compor projeção permitida de verificações locais existentes (`component_manager.py`, sondagens de `windows_diagnostics.py`). Coletar sob demanda em worker e expor só o resumo necessário. Registros técnicos sanitizados, sem caminhos pessoais, URLs de trabalho ou identificadores de dispositivo. Nenhum envio automático. Manter última execução e horário na sessão; progresso indeterminado quando apropriado. Resultados empilháveis com nome, estado e próxima ação.

**Aceite.** Falha parcial numa checagem, navegação e retorno, ausência de rede iniciada pelo diagnóstico sem autorização, revisão da saída com valores sintéticos. Referências: `test_windows_diagnostics`, `test_components_ui`.

### 17 · Sobre o EduDownloader

**Exportado (4513–4730, 5712–5726).** A entrada “Sobre” em Configurações chama a apresentação de abertura. O ZIP não contém uma ficha Sobre autônoma.

**Contrato Qt aprovado.** Abrir em Configurações uma tela própria e simples com o logotipo aprovado, nome e versão efetiva de `constants.py`, créditos autorizados e acesso local às licenças de terceiros distribuídas com o aplicativo. Voltar a Configurações restaura o foco na entrada Sobre. Conteúdo rolável com texto ampliado. Abrir Sobre preserva a sessão e dispensa iniciar tarefas de produção.

**Aceite.** Abrir Sobre a partir de Configurações e conferir logotipo, versão efetiva, créditos autorizados e licenças de terceiros disponíveis offline na fonte e no pacote. Verificar Escape/Voltar e restauração do foco. Referências: `test_branding`, `test_distribution`.

### 19 · Abertura do aplicativo

**Exportado (5099–5144, 5604–5615).** Marca, versão ilustrativa e indicador de carregamento. A referência abre essa apresentação pelo atalho Sobre.

**Contrato Qt.** Coordenar a apresentação com a prontidão real da fábrica e uma única janela principal. Respeitar movimento reduzido e permitir fechar durante o carregamento. Prosseguir assim que a aplicação estiver pronta, sem duração mínima. Mostrar a versão efetiva, uma mensagem de erro segura em falha e a etapa legível para tecnologias assistivas, inclusive com animações desativadas. Preservar a execução dos comandos auxiliares do portátil sem abrir a janela.

**Aceite.** Prontidão imediata e lenta, cancelamento, erro de inicialização, limpeza de recursos e uma única janela principal no sucesso. Exercitar o modo auxiliar em separado. Referências: `test_startup_presentation`, `test_bootstrap`, `test_installed_maintenance`.
