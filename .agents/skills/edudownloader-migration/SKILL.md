---
name: edudownloader-migration
description: "Planejar e revisar migrações no EduDownloader, preservando os contratos dos serviços, a persistência e a paridade entre interfaces."
---

# Arquitetura e migração do EduDownloader

Leia o [AGENTS.md](../../../AGENTS.md) e as linhas pertinentes da [matriz de migração](../../../Baixador%20Escolar/docs/GOAL_04_MATRIZ_DE_MIGRACAO.md). Valide a descrição contra as entradas oficiais, os chamadores reais, os testes e a configuração de distribuição. A [especificação mestre](../../../Baixador%20Escolar/docs/GOAL_05_MASTER_UI_IMPLEMENTATION_SPEC.md) e a ficha da tela orientam a transição.

- Mapeie quem possui o estado, fornece entradas, cria workers, publica resultados, cancela e encerra. Identifique configurações, caminhos, formatos, IDs persistentes e comportamentos de erro antes de editar.
- Reutilize serviços e contratos existentes. Adapte controladores e apresentação mantendo Tk/Qt fora da lógica de negócio. Revise a direção dos imports, as fronteiras entre interface e núcleo e a vida útil de objetos e processos.
- Use recortes pequenos e verificáveis. Valide primeiro com amostras sintéticas na fundação. Integre serviços reais só no recorte autorizado, preservando a entrada oficial PySide6 e Qt Widgets e o despacho de manutenção. Evite duplicar conversões, regras de validação e estado persistente.
- Compare em paridade resultados, foco, seleção, trabalho em andamento, cancelamento, falha e fechamento. Confirme leitura de perfis anteriores e mantenha caminhos e preferências existentes. Se uma mudança exigir migração persistente, apresente consumidores, compatibilidade, falhas parciais e rollback antes da implementação.
- Para trocar a entrada, defina evidência de paridade na fonte e na composição congelada, retorno seguro ao fluxo anterior e preservação da manutenção. Remova tecnologia legada por último, após confirmar consumidores, dependências, hooks, empacotamento e autorização.

Relate contratos observados, diferenças, riscos e condição de verificação. A migração da interface dá escopo para a substituição autorizada da apresentação.
