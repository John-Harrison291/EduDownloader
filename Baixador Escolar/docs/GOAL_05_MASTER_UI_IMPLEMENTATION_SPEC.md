# EduDownloader · Especificação mestre da futura interface

O proprietário aprovou a referência Figma Make em 30 de novembro de 2026 com as ressalvas documentadas no GOAL 05. Esta adaptação do material recuperado em `4e214c9f831dd178eafe809b1681f7f74c116c59` especifica a futura edição única e gratuita, voltada prioritariamente a professores. O destino é PySide6 + Qt Widgets em Windows x64, com processamento local e desempenho medido em computadores escolares modestos. A Community 3.0.0 continua iniciando pelo CustomTkinter.

Para implementar uma das 17 interfaces, consultar a [ficha funcional e de aceite](GOAL_05_SCREEN_MAPPING.md), os [tokens e identificadores dos ativos](GOAL_05_DESIGN_TOKENS.json) e os critérios transversais. A [matriz da Community](GOAL_04_MATRIZ_DE_MIGRACAO.md) aponta para os contratos Python e a cobertura existente.

## 1. Autoridade e escopo

1. Segurança de caminhos e processos, preservação das fontes e formatos persistentes seguem o código vigente da Community. A interface apresenta decisões tomadas pelos serviços.
2. A fundação experimental define navegação persistente, foco, threads e encerramento. A demonstração usa dados sintéticos. A integração de serviços reais e eventual troca da entrada requerem autorização própria.
3. O pedido do proprietário define identidade, público, cores e destinos. O export define a aparência de referência, textos, agrupamento e intenção dos controles. Quando o CSS diverge da paleta aprovada, prevalecem os valores aprovados identificados na seção 3. Comportamento novo ou perda de funcionalidade exige decisão registrada.
4. Priorizar estabilidade, usabilidade, fluidez e qualidade funcional antes de efeitos visuais. Escrever em português brasileiro, privilegiar verbos concretos e mostrar opções avançadas sob demanda. Ações comuns devem ser compreensíveis para quem prepara uma aula e conhece pouco a ferramenta.

A auditoria histórica do GOAL 05 partiu de `a5cdcef75ae426cb93d53ae06c6df6fb84f88918`. O [GOAL 03](GOAL_03_GRAPHICAL_TECHNOLOGY_INVESTIGATION.md) registra a comparação das tecnologias e o [GOAL 04](GOAL_04_QT_WIDGETS_ARCHITECTURAL_FOUNDATION.md) documenta a fundação. A edição única preserva os IDs 01–15, 17 e 19. Os IDs 16 e 18 constam apenas como referências históricas no mapa.

## 2. Referência reproduzível

| Item | Identificação verificada |
|---|---|
| Origem | Export do Figma Make revisado pelo proprietário, de nome `EduDownloader para Professores.zip`, originalmente no laboratório de interface. |
| Fixação histórica | SHA-256 `6c8831d61525cf2c5eb18c126b3552e15d10bd51eff2f69090d41080abfc33de`. O GOAL 05 registrou 922.295 bytes, 33 entradas (28 arquivos e cinco diretórios), 1.359.635 bytes descomprimidos e conferência de CRC. |
| UI | `src/App.tsx` (209.404 bytes) contém páginas, dados, estados, ícones e roteamento. `src/index.css` (117.486 bytes) contém os estilos. `src/main.tsx` monta o React; `src/vite-env.d.ts` declara tipos de desenvolvimento. |
| Recursos | `src/assets/edudownloader-logo.png`, RGBA, 1448×1086, 964.793 bytes; `public/favicon.png`, RGBA, 96×96, 2.410 bytes. Hashes individuais no JSON. O arquivo não traz fontes, SVG de logotipo, ICO ou licença específica dos ativos gráficos. Há desenhos SVG de ícones dentro do TSX. |
| Ambiente web | `package.json`, `pnpm-lock.yaml`, `vite.config.ts`, `tsconfig.json`, `.mise.toml`, `index.html`. O lock resolve React/React DOM 19.2.4, Vite 8.1.7, Tailwind e seu plugin 4.2.2, plugin React 6.0.1, TypeScript 5.9.3 e oxfmt 0.76.0. Também declara tipos de Node e React. A configuração de ferramentas indica Node 22 e pnpm 10.34.3. São dependências da referência exportada. |
| Ferramentas do export | As instruções e mecanismos de desenvolvimento, análise e publicação do Figma Make pertencem à referência externa. |

**Conferência na recuperação.** O laboratório irmão contém a exportação extraída. O [JSON](GOAL_05_DESIGN_TOKENS.json) registra os quatro hashes calculados nela. Os hashes do logotipo e do favicon coincidem com os valores históricos. Os tamanhos do TSX e do CSS coincidem e o código contém as estruturas, os papéis cromáticos e os temas descritos. O histórico não registra hashes individuais desses dois arquivos. O ZIP original não foi localizado na recuperação. Assim, o SHA-256 do ZIP acima segue sendo identificação histórica, e a equivalência integral da exportação extraída fica em aberto.

Manter o original fora do repositório público e registrar o hash quando ele estiver disponível. Para o futuro aceite visual, capturar por ID a situação normal, vazia, erro, atividade e resultado, nos dois temas e nos tamanhos de referência. Registrar revisão da fonte, DPI, tamanho lógico, revisão do design, aprovação e hash de cada captura. Usar dados sintéticos.

## 3. Identidade, tipografia e cor

**Marca.** EduDownloader com a identidade EduDownloader Blue. Usar o PNG aprovado com livro aberto azul, capelo azul-marinho com detalhe dourado e seta verde, proporções originais e transparência. A inspeção do GOAL 05 confirmou a composição. O PNG do Figma Make é distinto do [recurso que acompanha a interface vigente](../branding/README.md). Para PNGs menores e ICO multirresolução (por exemplo 16/24/32/48/256), derivar do recurso autorizado, testar na barra de tarefas, janela e Explorer, inclusive em fundo escuro. Um futuro SVG só poderá vir de uma matriz vetorial aprovada pelo proprietário. Restringir recursos SVG locais a formas estáticas verificadas e registrar direitos de redistribuição do logo, favicon e ícones. A presença no ZIP identifica os bytes da referência; a liberação para distribuição requer prova de origem.

**Paleta normativa e comparação.** Os nomes abaixo correspondem a papéis da aplicação. Valores em maiúsculas e minúsculas representam o mesmo RGB. O JSON conserva lado a lado a decisão e a declaração CSS original.

| Papel | Claro aprovado | Escuro aprovado | O que o export faz |
|---|---|---|---|
| Fundo | #F5F8FC | #0C1826 | Coincide, `--background` |
| Superfície principal | #FFFFFF | #17283B | Coincide, `--card` |
| Superfície secundária | #E4EFF9 | #24394D | Coincide, `--surface` |
| Menu lateral | #153651 | #0B2234 | Coincide, `--sidebar` |
| Primária | #246FA8 | #65ADE7 | Coincide, `--primary` |
| Texto sobre primária | #FFFFFF | #0C1826 | Coincide no botão principal por declaração literal; criar papel explícito em Qt |
| Texto principal | #152A40 | #F1F7FF | Coincide, `--text` |
| Texto secundário | #536B82 | #A9BECE | Coincide, `--muted` |
| Borda decorativa | #DCE5EE | #30465B | Coincide, `--border`; delimitação essencial exige contraste próprio |
| Sucesso | #187347 | #70D5A1 | Export usa #2D7B5B / #70C99F |
| Atenção | #9A5B13 | #F5CA77 | Export usa #A66A12 / #EFBD66 |
| Erro | #B83247 | #FFA1AD | Export usa #B14949 / #EE8C8C |

Usar os valores aprovados de estado, inclusive onde o CSS contém cores literais em chips e caixas. Avaliar o texto contra a superfície em que realmente será pintado. As superfícies de estado, cores de hover e sombras constam no JSON como observações do export. No claro o chip de atenção observado usa #A66A12 sobre #FBF2DF (aprox. 4,02:1). Para texto pequeno, verificar pelo menos 4,5:1 com a combinação de produção; para informação visual essencial de controle ou foco, 3:1 contra adjacências. Aplicar as orientações de acessibilidade para software e validar com o Windows. [WCAG2ICT](https://www.w3.org/TR/wcag2ict-22/) · [Contraste não textual](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)

**Tipografia observada.** O CSS solicita Nunito Sans em 400/500/600/700/800 via Google Fonts, com fallback system-ui/sans-serif. Designa 500 para regular, 700 para ênfase e 800 para cabeçalhos; há controles e navegação a 600. Escala nominal de 11, 12, 12,5, 13,5, 14, 15, 16 e 26 px CSS para microtexto, legenda, rótulo, corpo pequeno, corpo, corpo grande, seção e título. Há exceções como título fluido de 25–34 px. Na aplicação usar papéis de fonte centralizados em pontos e métricas de `QFontMetricsF`. Medir largura/ascendentes, acentos e altura de linha no Windows. Texto a 150% deve reorganizar o layout preservando os rótulos.

**Nunito Sans como recurso local licenciado.** A distribuição oficial de Nunito Sans identifica licença SIL Open Font License 1.1 e fonte variável com eixo de peso. Fixar antes da incorporação a revisão, nome original, SHA-256, aviso de copyright e texto integral OFL junto aos avisos da composição. Preservar os termos de eventual modificação e nomes reservados aplicáveis à revisão escolhida. Registrar a família com `QFontDatabase.addApplicationFont`, verificar o ID e o nome da família carregada. Se faltar o ativo, usar fonte de sistema legível e registrar diagnóstico local; o aceite de fidelidade exige a fonte correta. Testar pesos, caracteres PT-BR e carregamento sem rede na fonte e no pacote. [Metadados oficiais](https://github.com/google/fonts/blob/main/ofl/nunitosans/METADATA.pb) · [Licença da família](https://github.com/google/fonts/blob/main/ofl/nunitosans/OFL.txt)

## 4. Layout e componentes

As medidas deste quadro são **observações em px CSS**. A adaptação Qt usa unidades lógicas, métricas da fonte, layouts e espaço útil. Uma dimensão do CSS não é uma medida física no monitor.

| Elemento exportado | Regra visual observada | Contrato para Qt Widgets |
|---|---|---|
| Shell e destinos | Barra simulada de 32 px; lateral de 224 px, padding 22/14/16, itens de 46 px; Configurações separada dos quatro destinos principais. Topo de 64 px com trilha e troca de tema. Conteúdo central até 1320 px, padding 30 / 24–58 / 34. | Moldura nativa do Windows, `QMainWindow`, widgets persistentes, navegação por IDs e `QStackedWidget`. Título e controles do sistema funcionais. Manter posição dos destinos e indicador selecionado também identificável sem cor. |
| Seções e cartões | Grade comum de quatro colunas; gaps de 12 px nos atalhos e 11 px no catálogo. Cartão de atalho com mínimo de 114 px, interior 16 px, raio 14 px. | Layout em grade adaptável, tamanho mínimo derivado do texto. Cartão acionável com foco, nome e uma ação primária. |
| Comandos, campos e seletores | Alturas de referência 36 e 44 px, raio de controle 9 px, raio pequeno 6 px e espaço entre elementos do controle de 8 px. Botão primário sólido; secundário com borda; ícones de ação e indicadores de ocupado/desabilitado. | `QPushButton/QToolButton`, `QLineEdit`, `QComboBox`, opções exclusivas e `QCheckBox`. Rotular campos com buddies, ação padrão explícita, tooltip complementar. Erro com orientação local; conservar texto digitado. |
| Biblioteca e fila | Linhas de no mínimo 44 px, grade com nome flexível, tipo/tamanho/data; busca, seleção, chips, ação por linha e painel de prévia. | `QAbstractItemModel`, `QListView/QTableView`, delegates, elisão e IDs estáveis. Atualizar somente o intervalo alterado. Fornecer descrição textual para prévias e estados. |
| Ferramentas | Entrada por arraste ou botão, lista ordenável, nome/destino, configurações básicas e avançadas, informação/ajuda, porcentagem, erro e resultado com ações. | `QFileDialog` com proprietário, filtro e diretório apropriados; mesma validação para drop e seletor. Layout de formulário em `QScrollArea`, área de prévia e botões de ordem/rotação acessíveis. |
| Progresso e feedback | Textos inline, regiões de feedback, chips e painel de resultado; grupo de manutenção pede confirmação dentro da página. | `QProgressBar` determinado/indeterminado; estado textual também na página de origem. Aviso global conciso para terminal, falha persistente acessível. Avisos comuns não roubam foco. Usar `QDialog`/confirmação nativa para escolha de arquivo, operação destrutiva ou sobrescrita; Escape cancela, restaura foco e não modifica a seleção. |
| Ícones e relevos | 41 nomes em `IconName`, desenhos SVG inline no viewBox 24×24, tamanho padrão de 20 px. Sombras leve e de cartão têm parâmetros por tema no JSON. | Usar ícones oficiais Qt quando comunicam a mesma ação; para ícones próprios assegurar origem, contraste, proporção e nome acessível. Preferir borda/superfície em listas longas; medir antes de aplicar um efeito de sombra a vários widgets. |

**Breakpoints observados.** Até 1100 px, a lateral recolhe para 82 px e pode expandir para 224, atalhos e catálogo passam a duas colunas. Até 950, lista/prévia, conversões, pôster e configurações passam a coluna única onde previsto. Até 760, a lateral expandida sobrepõe o conteúdo, a trilha perde espaço, campos e ações quebram linha, catálogo passa a uma coluna e a tabela esconde metadados secundários. Até 620, lateral de 68 px, margem horizontal de conteúdo de 12 px e atalhos em coluna única. O body tem mínimo de 480 px. O CSS aplica zoom global a 125%/150%, altera a largura de viewport compensatória e regras específicas para a lateral e grades. Em Qt, redimensionar fonte separadamente do DPI; medir o espaço efetivo e dar acesso aos metadados ocultos na seleção. A navegação compacta é expansível. Cada destino conserva um nome acessível e exibe uma dica de ferramenta (tooltip). Permitir expandir e recolher por teclado. Ao fechar a expansão, devolver o foco ao controle que a abriu. Reutilizar o seletor compacto da fundação quando faltar espaço para apresentar os destinos de forma legível.

**Estados e movimento.** Há hover, pressionado (escala 0,98), foco, selecionado, desabilitado, ocupado, sucesso e erro. O anel de foco CSS usa primária a 42%, contorno 3 px e afastamento 2 px. A mistura resulta em cerca de 1,85:1 sobre branco no claro e 2,25:1 sobre o cartão escuro. Em Qt, definir foco forte por tema e testá-lo em cartão, menu, campo e alto contraste. Bordas decorativas exigem um indicador independente de foco e, quando o limite do controle for essencial, um contorno funcional ou contraste de superfície suficiente para distingui-lo. O CSS anima hover em torno de 150–170 ms, tema em 180 e largura da lateral em 220; há giro e pulsação do logo. A preferência do export e a media query de movimento reduzido encurtam as durações. Aplicar em Qt a política homologada: navegação e tema imediatos, nenhum atraso de abertura, microanimações opcionais de 100–180 ms que se interrompem ou são substituídas, com estado final imediato quando desativadas. Respeitar a preferência Windows e o controle local; recorrer a `QPropertyAnimation` só se a ação continuar utilizável.

## 5. Contratos de integração

| Responsabilidade | Implementação planejada e critério de fronteira |
|---|---|
| Composição e inicialização | Na fonte, `main.py` delega a `bootstrap.run_application`, que usa uma fábrica, executa o loop e trata falhas. No portátil, `frozen_community.py` despacha `installed_maintenance.command_exit`, incluindo a verificação de anexo, antes de abrir o shell. Preservar esses contratos numa futura troca da apresentação. Usar um único loop gráfico. |
| Apresentação persistente | Uma `QApplication`, recursos centralizados, páginas registradas, histórico limitado, foco por rota e tratamento de navegação consecutiva. Manter campos e modelo do trabalho ao voltar, inclusive se outro arquivo for encaminhado da biblioteca. Reutilizar `ui_qt/navigation.py` e os mecanismos da fundação. |
| Aparência | `QPalette` para superfícies/texto/seleção e grupos ativo/inativo/desabilitado; tokens adicionais para sucesso, atenção, erro e foco. `QStyle` para métricas e estados nativos, QSS restrito a componentes que precisam dele. Alterar aparência sem reconstruir páginas ou forçar repintura integral. |
| Intenção e execução | O controlador traduz intenção da tela em pedidos tipados para serviços existentes. Workers e processos supervisionados conservam identidade, ordem, cancelamento, limites de fila e um terminal por execução. Signals/slots enfileirados entregam lotes à thread gráfica; descartar retorno de geração obsoleta. Guardar resultado mesmo com a página oculta. |
| Prévia e publicação | Ler/decodificar em worker, entregar pixels ou `QImage`; criar `QPixmap/QIcon` e atualizar widgets na thread gráfica. Cache limitado por arquivo, revisão, parâmetros e DPR. Originais preservados; resultado só é exposto após validação e publicação real. Confirmação explícita de sobrescrita e limpeza de temporários seguem os serviços. |
| Persistência e saída | Estado de sessão por rota é distinto de preferências duráveis. Usar persistência validada da Community, gravação segura e escolha explícita de pastas. No fechamento recusar novas admissões, cancelar/coletar workers e filhos, invalidar callbacks, liberar recursos e encerrar. Não iniciar I/O longo na thread gráfica. |

A execução local das ferramentas é o padrão. Downloads de conteúdo e obtenção/atualização de componente podem usar rede quando o fluxo vigente e a ação do usuário autorizarem. Renderização, fonte e abertura da UI funcionam offline. Não introduzir contas, CDN, telemetria ou exportação automática de informações. Não levar React, Tailwind, Vite, Node.js, WebView2, os timers falsos ou as configurações de deploy para o cliente.

## 6. Verificação do export e diferenças funcionais

**Ensaio histórico do GOAL 05.** O App do ZIP foi exercitado em Edge headless com perfil temporário, servido em loopback. O TSX foi traduzido em memória; usaram-se o React 19.3.1 e as dependências já disponíveis no laboratório. O lock do export registra React 19.2.4. O ensaio omitiu os imports CSS externos e o processamento de Tailwind, bloqueou rede do documento e não acionou deploy. O resultado comprova o comportamento DOM observado. Fidelidade de pixels, fonte final e suíte integral do ambiente Figma não foram homologadas por esse ensaio.

| Fluxo exercitado | Resultado observado e consequência |
|---|---|
| Início → Colar → Continuar | Inseriu `https://exemplo.com/material-de-aula` e mostrou aviso de disponibilidade futura. Implementar leitura explícita do clipboard e encaminhamento real. |
| Downloads → Colar → Adicionar | A fila permaneceu com quatro itens. Ir a Meus arquivos e voltar deixou o campo URL vazio. Vincular formulário e fila ao controlador persistente. |
| PDF para Word → sair → retornar | Com 12% visível, saí para Início por 1,4 s virtuais. O retorno mostrou os mesmos 12%; na página ativa passou a 20%. O timer local para ao desmontar. No cliente, navegar deve conservar a execução e reexibir o progresso real ou o terminal. |
| Configurações → Sobre | A apresentação inicial e seus controles de revisão apareceram. Na implementação aprovada, o atalho abre a tela própria descrita na ficha 17. |

**Verificação estática complementar.** A biblioteca guarda filtro, ordenação, busca e seleção no App. Os oito formulários de ferramentas guardam dados no App, enquanto os efeitos temporizados pertencem às páginas. Há memória de rolagem por rota e foco dirigido ao conteúdo principal; isso não restaura individualmente o último controle. O encaminhamento da biblioteca navega para sete ferramentas, mas só carrega metadados ilustrativos e pode sobrescrever uma preparação. Arquivos soltos, destinos, prévias, abertura de resultado, versões dos componentes, manutenção e diagnósticos utilizam dados fixos, timers ou mensagens. Preferências vivem em memória. A moldura HTML contém símbolos de janela decorativos. Os controles de revisão da abertura não pertencem ao cliente. O template permite analytics opcional, ausente da configuração exportada. O CSS solicita a fonte em servidor externo. O HTML depende do preenchimento de metadados pelo Make e a configuração não fixa idioma pt-BR. Definir idioma, nomes e ações acessíveis no desktop.

**Decisões do proprietário.** Sobre terá tela própria com logotipo, versão efetiva, créditos autorizados e licenças de terceiros. As escalas de texto são 90%, 100%, 110%, 120%, 125% e 150%, com padrão de 100% e preservação dos valores já gravados. Os tokens cromáticos aprovados, o logotipo original, a Nunito Sans local licenciada, a moldura nativa do Windows e a navegação compacta expansível regem a implementação conforme as seções 3 e 4. Nas ferramentas, opções já entregues continuam acessíveis mesmo que tenham ficado fora da maquete. Novos fluxos, como um diagnóstico mais abrangente ou uma operação de manutenção ausente do catálogo real, só entram com contrato e escopo aprovados.

## 7. Referência de implementação futura

As referências 06.1–06.10 preservam a rastreabilidade do planejamento original. Os primeiros incrementos podem ser verificados na demonstração sintética. Integração dos serviços, mudança da entrada e distribuição dependem das respectivas autorizações.

| Etapa e dependências | Escopo e entregável | Critério específico de aprovação |
|---|---|---|
| **06.1 · Sistema visual e recursos** | Tokens Qt, fonte local licenciada, ativos aprovados, ícones, primitivas e estados. | Comparar com o manifesto nos dois temas, medir contraste e foco, confirmar direitos, escala e funcionamento offline. Nenhum asset sem proveniência na composição. |
| **06.2 · Janela e navegação** — 06.1 + GOAL 04 | Moldura Windows, menu, cabeçalho, pilha persistente, histórico e responsividade. | Exercitar teclado, 1.000 trocas, mínimo e maximização, retorno ao foco, rolagem e atividade de fundo. Medir p95 visual com captura válida. |
| **06.3 · Início e Downloads** — 06.2 | Ligar entradas rápidas, clipboard, destino e fila às ações existentes. | Link inválido, pedido único, FIFO, repetição, cancelamento e resultado real após navegar; fechar com processo ativo. |
| **06.4 · Meus arquivos** — 06.2 e destinos disponíveis de 06.3 | Modelo, busca, favoritos, miniaturas assíncronas e contrato de encaminhamento. | Testar 100/1.000/10.000, prévia obsoleta, mudança de raiz e seleção persistente. Rotas pendentes só ficam habilitadas após integração. |
| **06.5 · Catálogo e PDF** — 06.2/06.4 | Catálogo e páginas PDF para Word, Juntar e Extrair; reusar serviços vigentes e OCR existente. | Verificar saídas reais, ordem, repetição em extração, validação, cancelamento/terminais e retorno à biblioteca. |
| **06.6 · Documentos, imagens e impressão** — 06.4/06.5 | Documentos para PDF, Imagens para PDF, PDF para imagens e Pôster; prévias e pré-requisitos por formato. | Testar DOCX/ODT/TXT, conversor ausente, saídas múltiplas, rotação, grade, escala física e correspondência prévia/resultado. |
| **06.7 · Mídia** — 06.3/06.4 | Extração MP3 inteira e por trecho, duração real, qualidade e resultados. | FFprobe/FFmpeg com fixture local, tempos longos, trecho inválido, cancelamento e fechamento sem órfãos. |
| **06.8 · Configurações e áreas internas** — 06.1–06.7 | Preferências, componentes, diagnóstico, Sobre; integrar atalhos das ferramentas. | Perfil antigo e novo, tema Sistema, restauração seletiva, manutenção transacional, privacidade, teclado e persistência após reinício. |
| **06.9 · Abertura** — 06.2/06.8 | Tratar a prontidão real do shell e as falhas de inicialização. | Testar início imediato e lento, fechamento antecipado, falha segura, uma única janela e fluxo auxiliar independente. |
| **06.10 · Troca de toolkit** — etapas anteriores e aceite do proprietário | Planejar a comutação da entrada fonte/congelada, o aviso de falha e a retirada de Tk apenas depois do último consumidor. | Verificar comandos auxiliares, falhas, paridade funcional, composição e avisos Qt, rollback e homologação no equipamento-alvo. |

## 8. Homologação e conclusão

- **Continuidade de uso.** Para cada ficha, executar por teclado com foco visível, verificar estados vazio/erro/resultado e repetir após mudar de tema, aumentar texto, voltar de diálogo e navegar durante tarefa. Usar leitor de tela, alto contraste e movimento reduzido reais. Notificações anunciam o essencial e preservam o contexto de digitação.
- **Responsividade.** Exercitar de 1280×720 a 3840×2160, tamanho mínimo da janela e texto até 150%. Registrar tamanho lógico, escala interna e DPR separadamente. Exercitar as seis escalas internas e, separadamente, as escalas de exibição do Windows de 100/125/150/175/200% e a troca real de monitor. Medir no equipamento escolar modesto. Simulação de escala e captura interna não homologam painel 4K, DPI fracionário nativo ou apresentação no compositor.
- **Fluidez.** Usar a metodologia do GOAL 04: latência lógica separada da apresentação; 1.000 trocas consecutivas e meta inicial de p95 de apresentação aquecida inferior a 100 ms, sem estágio vazio observado nas transições válidas. O GOAL 04 mediu 22,38 ms de p95 visual na fonte corrigida. Repetir com listas extensas, tema, resize, CPU/memória durante uso prolongado, fechamento sob carga e recursos órfãos. Relatar falhas e limitações por equipamento.
- **Paridade funcional.** Cobrir a fonte e uma futura distribuição em Windows limpo, abertura offline, comandos auxiliares, falha segura e leitura de preferências existentes. Verificar integridade da composição, licenças Qt e Nunito Sans, avisos dos gráficos e possibilidade de substituição das bibliotecas onde aplicável.
- **Evidência e aprovação.** Associar cada resultado à ficha, revisão Git, hash do design, perfil sintético e configuração de tela. Separar resultado observado, hipótese e pendência. Condições ainda abertas: comprovação dos direitos de redistribuição dos gráficos, inclusão da fonte e dos avisos de licença no pacote, validação da distribuição Qt e homologação visual e de acessibilidade com professores, Windows 10 e hardware-alvo. A aprovação documental libera a discussão da próxima etapa; sua execução requer autorização expressa.

A aprovação histórica da referência visual e as evidências documentadas sustentam esta adaptação. A implementação e a homologação na Community permanecem pendentes.
