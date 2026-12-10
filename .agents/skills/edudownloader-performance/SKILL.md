---
name: edudownloader-performance
description: "Investigar fluidez, latência, consumo de recursos e encerramento no EduDownloader, em CustomTkinter e Qt Widgets."
---

# Desempenho do EduDownloader

Leia o [AGENTS.md](../../../AGENTS.md). Localize o caminho que reproduz o problema e registre revisão, ambiente, cenário, volume, tema, tamanho lógico, DPI e hardware relevantes. Use dados sintéticos e instrumentação temporária autorizada. Relacione cada hipótese a uma medição ou a um caminho de execução verificável.

## Pontos de investigação

- Em Tk, acompanhe `app.py`, `ui_pages.py`, `after` e `after_idle`. Conte callbacks duplicados, lotes, widgets criados, operações de Canvas e pintura de páginas ocultas. Verifique chamadas a Tk e `PhotoImage` fora da thread gráfica.
- Em Qt, acompanhe signals e slots, afinidade de thread, backlog e propriedade dos workers. Em Model/View, meça alterações do modelo, atualização de linhas e trabalho em `data()` e delegates. Confira se um reset descarta seleção ou rolagem sem necessidade.
- Em prévias, separe leitura, decodificação, cache e apresentação. Verifique identidade da entrada, parâmetros, tema e DPR quando aplicáveis à chave, descarte de gerações obsoletas, custo de conversão e limite de memória.
- Em filas e subprocessos, meça latência de I/O, vazão, quantidade de eventos, terminais por trabalho e atraso de cancelamento. Verifique liberação dos workers, handles e processos filhos após cancelamento ou fechamento. Diferencie CPU da interface e CPU da árvore de processos.

## Comparação

Meça antes de otimizar. Separe primeira abertura, latência lógica e apresentação efetiva, custo de lote, CPU, memória e tempo de saída. Quando comparar antes e depois, use as mesmas cargas e condições e declare o método, as repetições e as limitações. Benchmarks históricos da [investigação gráfica](../../../Baixador%20Escolar/docs/GOAL_03_GRAPHICAL_TECHNOLOGY_INVESTIGATION.md) foram obtidos em outras condições. Compare métricas diretamente apenas quando cenário e método forem equivalentes.

Cortinas, atrasos artificiais e processamento forçado de eventos, como `update()` ou `processEvents()` para forçar pintura, mascaram sintomas. Preserve navegação imediata, estados e terminais. Se houver autorização para corrigir, faça a menor mudança sustentada pela evidência e valide regressões com a [skill de QA](../edudownloader-qa/SKILL.md). Diferencie causa confirmada, hipótese e teste pendente. Uma captura pontual ou a ausência de falhas automatizadas deixa a continuidade visual em aberto.
