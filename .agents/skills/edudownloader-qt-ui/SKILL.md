---
name: edudownloader-qt-ui
description: "Implementar ou avaliar telas e componentes Qt Widgets do EduDownloader contra o Design System e as 17 interfaces planejadas."
---

# Interface Qt do EduDownloader

Leia o [AGENTS.md](../../../AGENTS.md), a [especificação mestre](../../../Baixador%20Escolar/docs/GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md), os [tokens normativos](../../../Baixador%20Escolar/docs/GOAL_05_DESIGN_TOKENS.json) e as fichas afetadas no [mapa de interfaces](../../../Baixador%20Escolar/docs/GOAL_05_SCREEN_MAPPING.md). A [fundação](../../../Baixador%20Escolar/docs/GOAL_04_QT_WIDGETS_ARCHITECTURAL_FOUNDATION.md) descreve os contratos experimentais. Preserve as 17 interfaces planejadas e seus critérios de aceite.

## Design e implementação

- Use a identidade EduDownloader Blue, a Nunito Sans local com procedência e licença verificadas, os temas Sistema, Claro e Escuro e as seis escalas normativas de texto. A aparência provisória da demonstração tem alcance próprio. Consulte o JSON para os valores aprovados.
- Use o Figma Make como referência visual para hierarquia, composição e estados. Confirme os ativos pela especificação e preserve os limites de redistribuição. Comportamento e dados vêm dos serviços e controladores do projeto. A interface definitiva usa PySide6 e Qt Widgets, com dependências nativas desse recorte.
- Centralize papéis reutilizáveis na `QPalette` e métricas em `QStyle`. Use QSS localizado para particularidades de um componente. Componha layouts com espaço suficiente para texto ampliado, prévias, janela mínima e navegação compacta. Separe escala de texto de DPI e DPR.
- Preserve foco visível, ordem de Tab, nomes acessíveis, atalhos e retorno após diálogos. Exiba estados de vazio, erro, progresso, cancelamento e conclusão em texto além de sinais visuais. Respeite contraste e movimento reduzido. Vincule prévias à seleção atual e descarte resultados antigos.
- Preserve o isolamento da demonstração enquanto o recorte usar dados sintéticos. Mantenha React, Node.js, Vite, Tailwind e WebView fora das dependências definitivas.

Para aceite, compare a ficha aplicável com a referência disponível e registre tamanho, DPI, tema, escala, estados e interação observados. Use a [skill de QA](../edudownloader-qa/SKILL.md) para testes de estado e acessibilidade. Informe limitações quando faltar janela real, tecnologia assistiva, fonte aprovada ou referência visual verificável.
