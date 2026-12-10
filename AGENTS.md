# EduDownloader

EduDownloader é um aplicativo gratuito para Windows x64, voltado prioritariamente a professores. Priorize simplicidade, acessibilidade, privacidade, desempenho em computadores modestos e preservação das funções existentes. Use processamento local para materiais do usuário e mantenha o produto sem telemetria. Rede serve aos downloads solicitados e aos fluxos autorizados de componentes.

## Trabalho no repositório

- Confira `git status` antes e após a tarefa e preserve as alterações preexistentes. Commit, push, merge, rebase, troca de branch, tags, releases, mudanças no Trello, alteração de versão e início de outro GOAL exigem autorização específica na tarefa atual.
- Preserve os contratos funcionais, formatos persistentes e verificações de segurança. Reutilize serviços e testes existentes. Justifique refatorações pelo benefício e dependências por uma necessidade concreta. A autorização para revisar ou testar dá escopo de inspeção e validação.
- Execute Python a partir de `Baixador Escolar/` no ambiente adequado ao recorte. Use a skill [QA](.agents/skills/edudownloader-qa/SKILL.md) para escolher verificações. Separe testes executados, resultados, skips e homologação prática pendente.
- A entrada oficial de fontes é `main.py` → `bootstrap.py` → `ApplicationFactory`. O portátil usa `frozen_community.py`, com despacho de manutenção antes de abrir a janela. O nome interno e os identificadores persistentes históricos dão compatibilidade. A [compilação](Baixador%20Escolar/docs/COMPILACAO.md) documenta os contratos do pacote.

## Interface e serviços

A interface oficial permanece em CustomTkinter. A fundação em [ui_qt](Baixador%20Escolar/ui_qt/) é uma demonstração Qt Widgets de dados sintéticos com ambiente próprio. Preserve a separação de entradas, dependências, preferências e empacotamento até autorização específica para integração ou substituição.

- Mantenha navegação imediata e páginas persistentes, com campos, seleção, ordenação, rolagem e restauração do foco em controle visível. Preserve o trabalho durante a troca de página ou tema.
- Widgets e recursos gráficos pertencem à thread gráfica. Mantenha I/O e processamento pesado em workers. Entregue resultados por filas ou sinais controlados, com gerações, descarte de resultados obsoletos, limites e ordem dos eventos terminais.
- Preserve cancelamento e encerramento coordenados, incluindo coleta de subprocessos e invalidação de callbacks. Use prontidão real para abertura. Evite cortinas, atrasos artificiais e processamento forçado de eventos para disfarçar problemas de renderização.
- Use rótulos explícitos em português, foco visível, teclado, feedback acessível, contraste e respeito ao movimento reduzido. Verifique a janela mínima, texto ampliado e DPI nativo conforme o recorte.

## Especialistas

Use as skills aplicáveis à tarefa. A tabela orienta a delegação proporcional quando solicitada ou pertinente a uma revisão independente complexa.

| Tarefa | Skills | Agentes |
| --- | --- | --- |
| Interface visual | `edudownloader-qt-ui`, `edudownloader-qa` | `qt-ux-reviewer`, `reviewer` |
| Arquitetura e migração | `edudownloader-migration` | `architecture-reviewer` |
| Desempenho | `edudownloader-performance` | `performance-auditor` |
| Segurança e distribuição | `edudownloader-security` | `security-reviewer` |
| Alterações funcionais | `edudownloader-qa` | `reviewer` |
| Alterações críticas | Skills dos riscos identificados | Revisões multidisciplinares proporcionais |

O agente principal implementa, integra e valida as correções. Em mudanças complexas, delegue recortes independentes em paralelo quando trouxerem evidência complementar. Evite edições concorrentes e delegação em tarefas triviais. Consolide os achados, confronte divergências e aceite recomendações com evidência.

Cada revisão apresenta gravidade, arquivo e linha quando aplicáveis, evidência, impacto, cenário de reprodução quando possível, recomendação e limitações. Registre a cobertura se não houver achados. Os especialistas atuam por inspeção e diagnóstico. Essa regra é comportamental e as permissões efetivas vêm da sessão principal.

A partir do GOAL 04, prefira Astra para tarefas relevantes de maior complexidade quando disponível. Por padrão, os agentes herdam modelo e raciocínio efetivos da sessão. Verifique escolhas explícitas e padrões de delegação que possam prevalecer. Use somente opções oferecidas pela sessão, sem impor modelo em configuração global.

## Referências

O [roadmap atual](ROADMAP.md) usa numeração própria. Os nomes históricos abaixo preservam a rastreabilidade das decisões e medições na origem.

- [Investigação gráfica](Baixador%20Escolar/docs/GOAL_03_GRAPHICAL_TECHNOLOGY_INVESTIGATION.md), [fundação Qt Widgets](Baixador%20Escolar/docs/GOAL_04_QT_WIDGETS_ARCHITECTURAL_FOUNDATION.md) e [matriz de migração](Baixador%20Escolar/docs/GOAL_04_MATRIZ_DE_MIGRACAO.md).
- [Especificação mestre](Baixador%20Escolar/docs/GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md), [mapa das 17 interfaces](Baixador%20Escolar/docs/GOAL_05_SCREEN_MAPPING.md) e [tokens normativos](Baixador%20Escolar/docs/GOAL_05_DESIGN_TOKENS.json).
