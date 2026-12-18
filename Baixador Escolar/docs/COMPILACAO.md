# Compilação no Windows x64

Use CPython 3.14.11 x64 e os wheels Qt fixados no lock da composição. Execute os comandos de Python a partir de `Baixador Escolar`. O [guia do pip](https://pip.pypa.io/en/stable/topics/secure-installs/) explica a validação de hashes das dependências. O PyInstaller deve ser executado no Windows para gerar o pacote Windows.

## Qt da distribuição

A [compilação de produção](../../tools/PRODUCAO.md) acrescenta 27 arquivos verificados aos 53 insumos básicos. O conjunto de Qt 6.12.1 com a correção CVE-2026-124650 substitui as bibliotecas originais somente no ambiente de montagem. O PyInstaller coleta cinco DLLs de Qt e 20 plugins. Qt6Test e Qt6SvgWidgets são exclusivos da validação. O instalador reutiliza o produto conferido. As interfaces PySide6 e Shiboken originais permanecem na versão 6.12.1.

## Compilação verificável

Use o [ZIP oficial da PSF](https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.zip) com SHA-256 `3cc72b5a42e613a1927f9fcf8c595760164fb488ec86db37bda4d6c6f0e75d6e` conferido no [índice da PSF](https://www.python.org/ftp/python/3.14.11/windows-3.14.11.json). Confira a assinatura da Python Software Foundation antes de executar. O runtime anterior de laboratório 3.14.6 apresentou caminhos de depuração reprovados. Mantenha o validador ativo. Nenhum arquivo de terceiros deve ser editado para passar nele.

Para repetir a recuperação sem instalar globalmente, defina `$python` com o caminho do interpretador oficial em ambiente com o lock instalado. Defina `$trabalho` como pasta nova de homologação. A pasta filha `inputs` deve estar ausente. Use o portátil **original** da versão 3.0.0 arquivado com o hash fixado em `prepare_release_inputs.py` em `$arquivo`. Desse arquivo, use somente Deno e o conjunto OCR. Confira as origens na tabela abaixo. Defina em $ytDlp e $compartilhado os caminhos do executável de downloads e do ZIP BtbN. Aponte $binGit para usr/bin do Git for Windows 2.55.0.windows.5 e $chave para a [chave pública da versão](https://github.com/yt-dlp/yt-dlp/blob/2026.12.12/public.key) em formato original. Os scripts exigem os hashes aprovados antes do uso.

```powershell
$insumos = Join-Path $trabalho 'inputs'
& $python prepare_release_inputs.py $arquivo $insumos $ytDlp $compartilhado
if ($LASTEXITCODE) { throw 'Executáveis ou OCR recusados' }
& $python ../tools/stage_yt_vendor.py $binGit $chave (Join-Path $insumos 'yt-verifier')
if ($LASTEXITCODE) { throw 'Insumos recusados' }
$wheels = Join-Path $insumos 'build-compliance-wheels/wheelhouse'
New-Item -ItemType Directory -Path $wheels
& $python -m pip --isolated download --no-deps --no-cache-dir --index-url https://pypi.org/simple --only-binary=:all: --require-hashes -r requirements-build-hashes.lock -d $wheels
& $python validate_python_wheels.py --wheelhouse $wheels
& $python build_editions.py community --expected-version 3.1.0 --inputs $insumos --output-root (Join-Path $trabalho 'build')
```

Pare na primeira falha. A criação do ambiente interno usa os arquivos locais e hashes do lock. Preserve o diretório retornado em `$portatil`, a pasta irmã `evidence` do diretório `dist` e o ZIP. Não reordene nem modifique os bytes. Use o Inno Setup 7.1.1 portátil com licença aceita e assinatura do fornecedor válida. O script de [CI](../../tools/ci.ps1) fixa os hashes do instalador e do compilador. Defina `$saida` como caminho novo e rode a partir desta mesma pasta.

```powershell
& $python build_community_installer.py --iscc $iscc --portable $portatil --output $saida
if ($LASTEXITCODE) { throw 'Setup recusado' }
$setup = Join-Path $saida 'EduDownloader-3.1.0-Setup-Windows-x64.exe'
& $python ../tools/trust_inventory.py (Join-Path $trabalho 'relatorio') --portable $portatil --installer $setup
& $python -m unittest discover -s ../tools -v
```

O verificador confronta fontes, arquivos, ZIP, recibo do instalador e composição. A declaração local inclui o SHA Git e o indicador de árvore modificada. A identidade dos resultados depende de guardar as evidências dessa execução com segurança. Não foi demonstrada reprodução byte a byte. Os [workflows](../../.github/workflows/) separam testes, build e validação de artefatos. O build de QA não publica release. O setup solicita consentimento separado para atualizações após instalar e respeita `/OFFLINE`. A instalação de pré-requisitos e opcionais tem condições próprias. Ver [política de assinatura](../../CODE_SIGNING.md).

## Insumos separados

A composição de referência usa PySide6 Essentials e Shiboken6 6.12.1. A especificação inclui os inventários de execução do LibreOffice, o índice linguístico da prévia e os avisos da interface. O portátil de homologação foi exercitado no Windows com o identificador interno de compatibilidade e os quatro executáveis auxiliares verificados. A publicação exige o ambiente CPython de distribuição, as evidências de proveniência dos wheels e a aprovação dos validadores de privacidade e redistribuição. O ambiente de laboratório contém caminhos de depuração do fornecedor em binários do runtime. A reprodução e os artefatos históricos da versão pública 3.0.0 correspondem à composição anterior.

A partir de `Baixador Escolar`, escolha uma pasta de trabalho fora do repositório. O exemplo usa uma pasta nova ao lado dele.

```powershell
$insumos = New-Item -ItemType Directory -Path '..\..\edudownloader-insumos'
$wheels = Join-Path $insumos.FullName 'build-compliance-wheels\wheelhouse'
New-Item -ItemType Directory -Path $wheels
py -3.14 -m pip download --require-hashes --only-binary=:all: -r requirements-build-hashes.lock -d $wheels
```

Para compilar sem um portátil anterior, use os 53 arquivos verificados da montagem de avaliação em `--inputs`. Mantenha juntos os 17 wheels em `build-compliance-wheels/wheelhouse`, os 13 arquivos em `Componentes/OCR-Community`, o leitor em `yt-verifier` (11 binários e o chaveiro público), os nove arquivos de `Midia` e os dois executáveis da raiz. O instalador usa o diretório portátil recém-gerado e o recibo daquela compilação.

O [script de integração](../../tools/ci.ps1) ainda consulta o ZIP histórico para recuperar Deno e OCR. Preserve uma cópia autenticada das entradas antes de retirar qualquer origem. O arquivo diário de mídia pode expirar. Se isso ocorrer, utilize o ZIP já conferido ou os nove arquivos validados individualmente em `validate_frozen_candidate.py`. O acervo de fontes inclui as receitas e materiais de religação. Uma reconstrução não garante binários idênticos.

O atualizador do yt-dlp confere a publicação do fornecedor e a assinatura das somas com o leitor incluído. A aplicação depende da escolha do usuário. Confira a chave, os hashes e a compatibilidade ao mudar o leitor ou o executável distribuído.

| Arquivo | Origem |
| --- | --- |
| `yt-dlp.exe` | [yt-dlp 2026.12.12](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.12.12) |
| `deno.exe` | [Deno 2.9.5](https://github.com/denoland/deno/releases/tag/v2.9.5), arquivo `deno-x86_64-pc-windows-msvc.zip` |
| `Midia/ffmpeg.exe`, `Midia/ffprobe.exe` e sete DLLs | [FFmpeg 8.1.4 BtbN](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/tag/autobuild-2026-12-16-13-58), arquivo `ffmpeg-n8.1.4-41-gffe6cbcbb3-win64-lgpl-shared-8.1.zip`. Use somente os nove binários da lista de integridade. |
| `yt-verifier` | Prepare pelo script acima com GnuPG 2.4.9, MSYS2 e a chave do yt-dlp. As referências constam em `yt_vendor_proof.py`. |

```powershell
py -3.14 validate_frozen_candidate.py validate-externals --root $insumos.FullName
py -3.14 validate_python_wheels.py --lock requirements-build.lock --hashed-lock requirements-build-hashes.lock `
  --manifest docs/compliance/python/PYTHON_WHEEL_PROVENANCE.json --wheelhouse $wheels
```

Prepare o OCR em uma pasta nova. O script baixa somente os insumos discriminados no manifesto `ocr_community_sources.json`, confere tamanho e SHA-256 e compara a compilação com o hash do motor homologado. O empacotamento confirma também a presença e os hashes dos modelos e avisos de licença.

```powershell
py -3.14 prepare_ocr_component.py --download `
  --cache (Join-Path $insumos.FullName 'ocr-downloads') `
  --workspace (Join-Path $insumos.FullName 'ocr-build') `
  --destination (Join-Path $insumos.FullName 'Componentes\OCR-Community')
```

Para executar o aplicativo a partir do código com esses componentes, mantenha a mesma estrutura de executáveis, `Midia` e `yt-verifier` dentro de `Baixador Escolar` e o OCR em `Baixador Escolar/Componentes/OCR-Community`. A instalação do LibreOffice é separada e usa o catálogo e os perfis verificados na pasta `installer`.

## Validar e compilar

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python run_test_suite.py
& $python -m ruff check .
& $python -m ruff format --check .
& $python -m compileall -q -x '[/\\](\.venv|build-[^/\\]+|Componentes)[/\\]' .
& $python -m pip check
& $python notice_delivery.py validate
& $python build_editions.py community --expected-version 3.1.0 --inputs $insumos.FullName
```

O último comando imprime o caminho do portátil verificado e gera a evidência de composição e o ZIP local. A pasta e o ZIP dos próximos candidatos usam o nome `EduDownloader-3.1.0-Portable-Windows-x64`. O argumento `community` continua sendo o identificador aceito pela CLI de compilação e validação. Mantenha o caminho impresso para a etapa do instalador. Use o `ISCC.exe` do [Inno Setup](https://jrsoftware.org/isinfo.php) 7.1.1, obtido no canal do fornecedor.

```powershell
& $python build_community_installer.py --iscc $iscc --portable $portatil --output $saida
```

Defina `$iscc` com o caminho do compilador, `$portatil` com o diretório impresso pelo build e `$saida` com um diretório dedicado para a saída. A compilação gera o candidato local `EduDownloader-3.1.0-Setup-Windows-x64.exe`. A distribuição de binários requer verificação dos avisos e fontes correspondentes, além da homologação do pacote resultante.

O nome de entrega é independente da identificação interna de uma instalação. O `AppId`, o marcador `EduDownloader.Community.installed` e o perfil `%LOCALAPPDATA%\EduDownloader\Community2\Runtime` continuam sendo os mesmos das instalações publicadas. A identificação `community` nos manifestos e no catálogo de componentes também é preservada. O validador aceita o nome histórico do portátil da mesma versão e continua exigindo a validação do conteúdo, da composição e do ZIP correspondente.

O ZIP deve recriar as pastas vazias `Downloads` e `Logs` na extração. O inventário canônico conta apenas os arquivos. Confira o tamanho e o SHA-256 do ZIP em `evidence/composition.json`, extraia em uma pasta nova e valide antes de abrir o programa. Com o ambiente verificado ativo, defina `$extraido` como a pasta que contém o EXE e `$zip` como o arquivo original.

```powershell
python -B validate_distribution.py $extraido
if ($LASTEXITCODE) { throw 'Árvore extraída inválida' }
python -B validate_edition_distribution.py --edition community --dist $extraido --zip $zip
if ($LASTEXITCODE) { throw 'Distribuição ou ZIP inválido' }
```

### Evidência de código-fonte de terceiros

A compilação do aplicativo usa os insumos acima. A verificação aprofundada das fontes de Deno, do conjunto BtbN e do runtime embutido no yt-dlp é uma etapa adicional. Para esses testes, prepare uma pasta externa com os caminhos e hashes descritos nos manifestos de procedência em `docs/compliance` e `Licencas/yt-dlp`. Sem esses insumos, os casos diretamente dependentes dos dados de procedência ficam registrados como skips. As origens verificáveis estão listadas nos manifestos.

```powershell
$env:EDUDOWNLOADER_COMPLIANCE_INPUTS = $fontesTerceiros
& $python run_test_suite.py
Remove-Item Env:EDUDOWNLOADER_COMPLIANCE_INPUTS
```
