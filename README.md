# EduDownloader 3.0.0

O EduDownloader é gratuito e reúne downloads, organização de arquivos e ferramentas locais para PDF, documentos e mídia. Foi pensado para professores, estudantes e pessoas que preparam materiais educacionais.

## Funcionalidades do código-fonte

A interface Qt em `main` reúne **dez ferramentas**. O [portátil e o instalador da versão 3.0.0](https://github.com/John-Harrison291/EduDownloader/releases/tag/v3.0.0) correspondem à interface anterior e não incluem as novidades do [GOAL 08](META_GOAL_08_RESULTADOS.md).

- **Downloads.** Vídeo MP4 e áudio MP3, fila, seleção de qualidade e destino, progresso e cancelamento.
- **Arquivos.** Pesquisa, filtros, favoritos e prévias, com encaminhamento para a ferramenta compatível.
- **PDF e documentos.** Juntar PDFs, Extrair páginas e Organizar PDF permitem reunir materiais e escolher páginas. No organizador, use as miniaturas para reordenar, girar, duplicar ou excluir antes de salvar um novo PDF.
- **Comprimir PDF.** Uma única ação automática sem perdas conserva o original. Em arquivos já otimizados, a economia pode ser insuficiente para gerar uma cópia.
- **PDF para Word.** O modo único combina análise da página e OCR local quando necessário para produzir um DOCX editável.
- **Documentos para PDF.** TXT gera texto selecionável e pesquisável. DOCX, ODT, RTF simples, PPTX, ODP, XLSX e ODS usam o LibreOffice local verificado.
- **Imagens e impressão.** Imagens para PDF, PDF para imagens e Criar pôster ou painel. Divida uma imagem ou página de PDF em uma grade personalizada ou informe medidas físicas. Para montar o painel, imprima em tamanho real, a 100%.
- **Áudio e vídeo.** Extrair áudio de vídeo permite salvar todo o áudio ou um trecho em MP3.
- **Configurações.** Temas claro e escuro, tamanho de texto, diagnóstico e gerenciamento de componentes.

Use conteúdos próprios ou autorizados e respeite os direitos dos autores e os termos das plataformas. Os materiais são processados no computador, sem telemetria. A rede é usada para downloads e para consultas ou aquisição de componentes solicitadas na interface.

## Windows e dependências

O candidato homologado foi compilado para **Windows x64**. A validação de referência usou Windows 11. O ambiente de compilação usa CPython 3.14.6 x64, Microsoft Visual C++ Redistributable x64 e, para o instalador, Inno Setup 7.1.1. O usuário do portátil precisa manter os arquivos do pacote juntos e pode executá-lo sem instalar Python. O LibreOffice é um componente separado para as conversões de documentos de escritório.

A interface oficial do código-fonte usa PySide6 e Qt Widgets. Os serviços em Python usam pypdf, PDFium via pypdfium2 e Pillow para documentos PDF, imagens e prévias. yt-dlp, Deno e FFmpeg/FFprobe atendem aos fluxos de download e mídia. A detecção, a validação e a atualização autorizada de componentes estão separadas da interface. O PyInstaller gera o portátil e o Inno Setup compila o instalador Windows.

## Executar pelo código-fonte

No PowerShell, a partir da raiz do repositório:

```powershell
Set-Location 'Baixador Escolar'
py -3.14 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r requirements-build-hashes.lock
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe main.py
```

Para usar downloads, mídia e o OCR portátil também na execução pelo código, siga as instruções de aquisição e validação na [documentação de compilação](Baixador%20Escolar/docs/COMPILACAO.md).

## Compilar e contribuir

A [documentação de compilação](Baixador%20Escolar/docs/COMPILACAO.md) descreve os insumos verificados, a validação, a geração do portátil e do instalador. Use a versão e a arquitetura exatas do ambiente ao reproduzir os pacotes.

Contribuições podem incluir reproduções de erros, correções, testes ou documentação. Antes de propor uma mudança, execute os testes da área afetada e as verificações de estilo. Para mudanças na interface, descreva os cenários verificados no Windows.

## Limitações conhecidas

- A versão 3.0.0 publicada apresentou falhas na inicialização nas escalas nativas de 125% e 150% do Windows no ambiente homologado. A validação em outros ambientes Windows está pendente.
- O aplicativo e o instalador aguardam assinatura digital confiável. Mantenha as proteções do Windows habilitadas.
- A conversão PDF para Word é aproximada. Layouts complexos, tabelas, fontes e páginas digitalizadas podem exigir correções no DOCX.
- DOC, PPT e XLS não são aceitos. Arquivos de escritório com macros, vínculos externos ou estruturas incompatíveis podem ser recusados. Confira a área de impressão das planilhas.
- Há restrições para editar PDFs com assinaturas, formulários, ações ou anotações. O recorte do pôster é visual e pode conservar a arte completa no PDF. Evite usá-lo para ocultar dados.
- Caminhos temporários extensos no Windows podem afetar a conversão pelo LibreOffice. A instalação para todos os usuários, a reutilização de instalações independentes do LibreOffice e o cenário sem Visual C++ prévio ainda precisam de homologação externa.
- O gerenciamento usa o catálogo local distribuído com o aplicativo. A autoridade de assinatura e o catálogo remoto de produção aguardam provisionamento.
