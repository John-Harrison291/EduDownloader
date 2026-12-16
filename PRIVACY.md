# Privacidade do EduDownloader

Atualizada em 14 de dezembro de 2026 para o código Qt em desenvolvimento. A versão 3.0.0 publicada usa a interface anterior e pode apresentar opções diferentes. [English below](#privacy-in-english).

## O que fica no computador

O EduDownloader processa PDFs, imagens, pôsteres, documentos de escritório, OCR e extração de áudio localmente. Não há envio dos materiais para um serviço de conversão. Na revisão do código do aplicativo, não identificamos telemetria, anúncios, criação de conta, identificador para rastreamento ou envio automático de diagnósticos. Arquivos salvos em pastas sincronizadas continuam sujeitos ao software de sincronização escolhido.

- **Meus arquivos** lê a pasta escolhida, nomes, datas, tamanhos e conteúdo para miniaturas e prévias. A fila e o progresso ficam na sessão. Não identificamos banco persistente com histórico de links. Os arquivos salvos e registros operacionais podem indicar atividades anteriores.
- **Preferências** incluem aparência, qualidade, formato, caminhos de pastas recentes e favoritas, parâmetros de ferramentas e localização do LibreOffice. Caminhos podem revelar o nome da conta ou da escola. Na distribuição congelada, procure `settings.json`, `JanelaQt.ini` e `Logs` em `%LOCALAPPDATA%\EduDownloader\Community2\Runtime`. Uma execução a partir das fontes ou com perfil explícito pode usar outra pasta.
- **Registros** podem conter horários, versão, estado, códigos de erro, duração e qualidade. O log principal `edudownloader.log` gira em torno de 1 MiB com até duas cópias. O código filtra caminhos e links sensíveis nos fluxos de download. Revise qualquer registro antes de compartilhá-lo. Diagnósticos copiados ficam na área de transferência do Windows. O instalador também gera log local, que pode incluir caminhos.
- **Temporários** podem conter cópias completas, imagens de páginas, texto, mídia parcial e perfil de conversão. Usamos pastas de trabalho e arquivos provisórios junto ao destino, no temporário do sistema ou em `%LOCALAPPDATA%\EduDownloader-documents-*`. A limpeza é tentada ao concluir, cancelar ou falhar. Travamentos, energia interrompida ou arquivos bloqueados podem deixar resíduos. Não há promessa de apagamento seguro.

## Quando há conexão

Adicionar um link à fila pode iniciar o download automaticamente. O site escolhido e seus provedores de mídia, redirecionamento, DNS ou CDN podem receber o endereço IP, o endereço solicitado, parâmetros do link e cabeçalhos técnicos. Evite links privados com dados de alunos ou credenciais. O aplicativo usa yt-dlp, Deno e FFmpeg para as tarefas solicitadas. A mídia não é executada automaticamente após o download.

Consultas de versão, instalação e atualização de componentes podem acessar GitHub, provedores de conteúdo do GitHub, FFmpeg, The Document Foundation e seus espelhos. A instalação pode buscar o Visual C++ da Microsoft quando necessário e obter o LibreOffice se selecionado. Nesta candidata, a consulta e aplicação de atualizações adicionais durante a instalação requer a opção específica. O parâmetro `/OFFLINE` impede essa consulta. O catálogo remoto de produção não está habilitado. As verificações de confiança do próprio Windows podem usar a rede.

Aplicam-se as políticas dos destinos escolhidos e dos provedores, incluindo [GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement), [Microsoft](https://privacy.microsoft.com/privacystatement) e [The Document Foundation](https://www.libreoffice.org/about-us/privacy/). Um relatório enviado voluntariamente pelo GitHub passa a ser processado por esse serviço.

## Limpeza

Remova favoritos nas configurações da biblioteca. Para reiniciar as preferências ou limpar os registros, feche o programa e remova somente os arquivos identificados acima. A desinstalação oferece a remoção das preferências e logs do perfil atual. Componentes gerenciados têm controle de propriedade, inclusive em `%LOCALAPPDATA%\EduDocuments`. Não apague pastas inteiras que possam conter materiais. O portátil pode ser removido após fechar o programa e separar os arquivos pessoais. Downloads, resultados e instalações independentes permanecem sob seu controle. Dúvidas gerais podem ser registradas no [repositório](https://github.com/John-Harrison291/EduDownloader/issues) sem dados pessoais. Para informações confidenciais, consulte [SECURITY.md](SECURITY.md).

## Privacy in English

This policy covers the Qt source candidate as reviewed on 14 December 2026. Public release 3.0.0 uses the previous interface. Documents, OCR, audio extraction, PDF and image processing run locally without uploading materials to a conversion service. We found no application telemetry, advertising, account enrolment or automatic diagnostic uploads in the reviewed paths. Cloud-synced folders are subject to their provider.

The library reads local names, dates, sizes and contents for previews. Queue state is session-based. We found no persistent URL history database. Saved files and logs may reveal past activity. Preferences may include folders, favourites, component locations, appearance, quality and tool settings. Frozen builds use `%LOCALAPPDATA%\EduDownloader\Community2\Runtime` for `settings.json`, `JanelaQt.ini` and logs. Development profiles may differ. The main log rotates at about 1 MiB with two backups. Logs can include times, versions, errors, duration and format. Review logs before sharing. Diagnostics copied to the clipboard and separate installer logs may remain on the computer.

Temporary files can contain whole documents, images, media or text. Cleanup runs on completion, failure or cancellation. Interruptions or locked files may leave copies near the output, in temporary folders or in local app data. Secure erasure is not guaranteed.

Queuing a link can immediately contact the chosen service, redirects and content providers. They may see IP addresses, URLs including query strings and technical headers. Version checks and component acquisition can contact GitHub, FFmpeg, Microsoft, LibreOffice providers and mirrors. Setup may fetch required Visual C++ files and the selected office engine. Additional updates during setup are opt-in in this candidate. Windows trust checks may use the network. See the provider privacy links above.

Close the app before deleting its settings and logs. Uninstall can remove those records for the current user and clean up owned components. Keep personal files separate when removing portable folders. Downloads and created documents remain yours. Use the [security reporting process](SECURITY.md) for sensitive concerns.
