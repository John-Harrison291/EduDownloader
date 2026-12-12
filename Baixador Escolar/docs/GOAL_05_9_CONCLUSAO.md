# GOAL 05.9 — Composição oficial do EduDownloader

Registro de encerramento de 12 de dezembro de 2026. O proprietário aprovou a conclusão do GOAL 05. PySide6 e Qt Widgets compõem as 17 interfaces do aplicativo Windows x64. A [campanha da candidata](GOAL_05_CANDIDATA_QT.md) registra o estado anterior à troca de entrada. A release 3.0.0 corresponde à geração anterior.

## Entradas e manutenção

A partir de `Baixador Escolar/`, `python main.py` abre a janela pelo `bootstrap` e pela `ApplicationFactory`. `python main.py --perfil <pasta>` permite usar dados separados. A janela oficial usa os identificadores e o perfil de produção, compartilhados com a manutenção. No portátil, `frozen_community.py` despacha os comandos auxiliares antes de carregar Qt. A demonstração e a galeria conservam entradas próprias.

A composição de produção exclui Tk, CustomTkinter, o hook de inicialização antigo e as pontes Tk do Pillow. A licença e os registros de proveniência da composição histórica continuam disponíveis para auditoria. Os contratos de composição estão descritos na [documentação de compilação](COMPILACAO.md).

## Homologação no Windows

| Recorte | Evidência |
| --- | --- |
| Origem do Office | MSI x64 do LibreOffice 26.8.3.1 com 376.311.808 bytes, SHA-256 `0e6918c273eabbdbbd800ee0dacbbf130a14c13c2e4cec861b06dd59e015bf94` e assinatura Authenticode válida de The Document Foundation, conforme o catálogo. Duas extrações administrativas independentes encerraram com código 0. |
| Integridade | As imagens coincidiram em 19.423 arquivos de execução. A exclusão das 3.872 traduções previstas resultou em 15.551 arquivos gerenciados. O verificador recusou uma biblioteca adicional e uma alteração de um byte que preservava tamanho e data. [Inventário completo](../installer/libreoffice-execution-26.8.3.1-complete.json) · [Inventário gerenciado](../installer/libreoffice-execution-26.8.3.1-managed.json) |
| DOCX, ODT e prévia | Os dois formatos produziram PDFs de duas páginas com texto acentuado, números e cores conferidos. A prévia de um ODT hifenizado coincidiu pixel a pixel com a primeira página de referência em 210 × 512. Em outras seleções de DOCX e ODT, o prazo de 18 s expirou e a biblioteca apresentou o texto de reserva. A verificação integral da imagem precede esse prazo. Cancelamento e fechamento preservaram os arquivos e liberaram as travas. |
| OCR | PDF escaneado convertido em Word com Tesseract 5.5.4 e português. Foram exercitados os modelos fast e best, a orientação, o cancelamento e o fechamento durante o reconhecimento. |
| Entrada e manutenção | A entrada oficial abriu e encerrou com código 0. No layout instalado de teste, a verificação de anexo e a remoção seletiva de componentes e preferências preservaram os materiais. Os 41 testes dirigidos da troca passaram. A comparação do portátil de laboratório com as 93 fontes e recursos selecionados terminou sem divergências. |

## Verificação do encerramento

**Resultado final em Windows x64, com CPython 3.14.6 e PySide6 6.12.0.** O comando `python -B run_test_suite.py` executou os 77 módulos em processos separados e encerrou com código 0. O runner informou `tests=1288 skips=46 failed_modules=0`. Ruff 0.15.21 aprovou a análise e a formatação dos 204 arquivos. A verificação de espaços do Git também passou.

A baseline publicada antes da consolidação foi `8f1162bd99850a3cbed6c82909ea0bcb24ac1c8a`. A revisão independente dos imports em 206 arquivos Python e specs encontrou zero referências executáveis aos módulos retirados e às dependências gráficas legadas. Foram examinados os 167 caminhos previstos na entrega e sete caminhos de consolidação relativos a este registro, à documentação operacional e histórica e às fixtures de regressão.

O Ruff identificou dois imports Qt sem uso e a reexportação de `settings_readable`. O painel interno usa essa função para verificar as preferências. A reexportação ficou explícita e os dois imports foram removidos. A formatação de 49 fontes preservou suas árvores sintáticas.

Na primeira execução integral, o runner contabilizou 1.288 casos, 47 skips e oito módulos com falha. Quatro fixtures de clone Git falharam no ambiente restrito. Outra verificação distinguiu duas grafias do mesmo diretório temporário do Windows. Os três módulos restantes precisaram de ajustes na preparação do catálogo, na pasta de trabalho da conversão ODT cancelada e na aprovação dos bytes inertes do par FFmpeg/FFprobe nos testes de prazo e cancelamento. O teste de ODT também passou a exigir uma chamada ao processo simulado.

Na segunda execução, no Windows, houve 46 skips e dois módulos com falha. O teste dos wheels interpretou os diagnósticos UTF-8 com a página de código local. Com UTF-8 explícito nas duas pontas do subprocesso, os 15 testes do módulo passaram. O teste da janela de Downloads excedeu o prazo ao aguardar o processo filho, durante os ensaios concorrentes.

Onze casos de vídeo e mídia também foram exercitados com os quatro binários verificados, em cópia temporária das fontes e com servidor HTTP local. Nove passaram de início. Nos outros dois, a verificação de anexos falhou no ambiente restrito. Com o auxiliar nativo do Windows, o caso de melhor qualidade passou e o de 360p excedeu o prazo durante a execução concorrente. O caso de 360p passou isoladamente com o prazo original.

A terceira passagem integral reproduziu apenas a falha no módulo de Downloads. O diagnóstico isolado encontrou a fila em preparação e o worker na enumeração de threads do Windows para retomar o processo filho. O teste passou a aguardar com `QEventLoop` e temporizador, como em uma sessão Qt, mantendo os seis segundos, o processo real e as verificações de encerramento. Os 13 casos do módulo passaram na nova execução.

Os skips abrangem insumos externos de proveniência, permissões para links no Windows, um caso específico de POSIX e ferramentas nativas ausentes do checkout de fontes. A descoberta identifica 1.293 métodos. O `unittest` contabiliza cinco métodos de download nativo como um único skip na preparação da classe, antes da execução desses métodos. O ensaio complementar de mídia cobre os cinco métodos com os componentes reais.

## Pendências de homologação

- Medir o custo da verificação integral do LibreOffice, a latência das prévias Office e a inicialização fria.
- Homologar acessibilidade e desempenho em hardware escolar, incluindo teclado, leitor de tela, alto contraste e DPI nativo.
- Gerar PDF com texto pesquisável e selecionável a partir de TXT.
- Resolver os caminhos de depuração identificados nos binários de laboratório e comprovar os wheels em ambiente offline.
- Concluir a avaliação das licenças e dos direitos de redistribuição dos componentes, das fontes e dos recursos gráficos.
- Homologar a atualização online dos componentes e o ciclo do instalador em Windows.
