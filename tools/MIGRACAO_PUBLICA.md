# Ensaios de compatibilidade no Windows

O roteiro abaixo documenta a comparação histórica entre revisões da versão 3.0.0. Os exemplos históricos não se aplicam diretamente aos pacotes atuais. O laboratório atual exige um recibo anterior de QA 3.0.0 na pasta old e outro de QA 3.1.0 na pasta new, com o nome do instalador correspondente a cada versão. Não use os binários publicados como se tivessem os recibos de uma compilação local. Um plano validado não demonstra instalação ou migração. Reserve a execução para uma máquina de teste descartável autorizada.

## Registro histórico

### Migração da pública 3.0.0 para a candidata Qt 3.0.0

Cenário manual privado, separado de `old/new`. Exige autorização específica da VM descartável Windows x64 e deste ensaio. Restaurar uma imagem limpa, offline, com VC x64 compatível, conta local padrão, pastas padrão, proteções ativas e sem compartilhamentos graváveis do host. Todos os arquivos devem ser sintéticos. Conferir o kit de migração antes de iniciar qualquer executável. Não rodar no computador do titular.

## Conferência independente

O índice arquivado da [release oficial v3.0.0](https://github.com/John-Harrison291/EduDownloader/releases/tag/v3.0.0) identifica o ativo 793138352. O setup público antigo tem 157.378.348 bytes e SHA-256 `6b4241d616fd0c7d65561cd60de677f9d88ecf4b32651d2755eb9b32fe9c4f5f`. O nome é o mesmo do novo. Conservar as subpastas `publica` e `qt`. Conferir o hash externo da lista de migração e o do setup Qt no relatório independente. Uma soma igual não estabelece confiança do Windows nem substitui assinatura. Diante de bloqueio, registrar e parar.

No PowerShell 7 x64 do convidado, dentro da cópia local do kit de migração, validar primeiro os bytes.

```powershell
$ErrorActionPreference = 'Stop'
$lista = Read-Host 'SHA-256 externo da lista de migração'
if ((Get-FileHash .\SHA256SUMS.txt).Hash -ne $lista) { throw 'Lista divergente' }
$linhas = @(Get-Content .\SHA256SUMS.txt -Encoding UTF8)
if (@(Get-ChildItem -Recurse -File -Force).Count -ne ($linhas.Count + 1)) { throw 'Kit divergente' }
foreach ($linha in $linhas) {
    $hash,$nome = $linha -split '  ',2
    if ((Get-FileHash -LiteralPath $nome).Hash -ne $hash) { throw "Divergência em $nome" }
}
$nome = 'EduDownloader-3.0.0-Setup-Windows-x64.exe'
$legado = Get-Item -LiteralPath ".\publica\$nome"
$qt = Get-Item -LiteralPath ".\qt\$nome"
$atual = Get-Content .\qt\instalador-qa.json -Raw | ConvertFrom-Json
$hashQt = Read-Host 'SHA-256 externo do setup Qt'
if ($legado.Length -ne 157378348 -or (Get-FileHash $legado).Hash -ne '6b4241d616fd0c7d65561cd60de677f9d88ecf4b32651d2755eb9b32fe9c4f5f') { throw 'Pública divergente' }
if ($qt.Length -ne $atual.installer_bytes -or (Get-FileHash $qt).Hash -ne $hashQt -or $hashQt -ne $atual.installer_sha256) { throw 'Qt divergente' }
if ((Get-FileHash .\qt\composition.json).Hash -ne $atual.composition_sha256) { throw 'Recibo divergente' }
```

## Sequência no convidado autorizado

1. Antes de instalar, exigir ausência do perfil e da chave abaixo em HKCU e HKLM, dos atalhos, de instalação anterior e de materiais reais. Registrar snapshot inicial. Instalar o arquivo de `publica` com `/CURRENTUSER /OFFLINE /TYPE=core /NORESTART`. Marcar o atalho da área de trabalho. Recusar rede e elevação. Confirmar interface anterior ao abrir pelos dois atalhos. Fechar antes de medir.
2. Criar em Downloads as pastas “Lições” e “Turma A” e um arquivo de texto curto em cada uma. Usar a aplicação antiga para selecionar tema escuro, escala 120%, vídeo MP4 e 720p. Adicionar as duas pastas aos favoritos, nessa ordem. Abrir diálogos de download e PDF e selecionar pastas. Escolher a grade 3 × 3 no pôster. Anotar os valores realmente suportados, sem fabricar histórico. Confirmar após fechar e reabrir.
3. Com o aplicativo fechado, registrar tamanho e SHA-256 de cada material, `settings.json`, eventuais `JanelaQt.ini`, `Logs\edudownloader.log` e rotações. Anotar a pasta registrada, desinstalador, destino e diretório de trabalho dos atalhos. Guardar cópia no convidado e tirar snapshot com a antiga instalada. A referência de EXE no ZIP público é `8809eaefae4a899413d7bac4a705d44bacbad7db4b7151985cdd433a9bf91cc8`. Medir o instalado separadamente e investigar divergências.
4. Executar a candidata em `qt` com os mesmos parâmetros, no mesmo diretório, sem solicitar um novo atalho de desktop. Não abrir ao concluir. Exigir um único registro em HKCU e nenhum em HKLM. Conferir que ambos os atalhos apontam para `Programa\<24 primeiros caracteres de payload_sha256>\EduDownloader.exe`, com diretório de trabalho dessa revisão. Conferir todos os arquivos da composição e o marcador. Com os programas fechados, exigir hashes inalterados para materiais, preferências e registros.
5. Abrir pelo menu e pelo desktop, sem parâmetros de perfil, um de cada vez. Conferir interface Qt e dez ferramentas. Comparar tema, escala, tipo, qualidade, favoritos em ordem, pastas recentes, grade, leitura de nomes acentuados e biblioteca. A aparência válida no INI pode prevalecer sobre o JSON. Conferir campos semanticamente após fechar. O log pode crescer ou girar. Verificar continuidade nos registros anteriores. A fila é de sessão e não há banco persistente de links identificado. Registrar ausência ou presença de outros itens históricos. Não inventar uma migração de URLs.
6. Confirmar que documentos e resultados sobrevivem à remoção padrão. Restaurar o snapshot da antiga e confirmar a abertura e os hashes originais. Repetir o salto com cancelamento e conferir a recuperação antes de descartar a VM. Identificar separadamente reversão automática e restauração do snapshot. Preservar apenas evidência sanitizada. Não usar uma instalação sobreposta da versão pública como mecanismo de recuperação sem validação própria.

## Observações locais para cada etapa

```powershell
$chave = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6F734F86-BF85-43D6-91DA-250B0F7D6F47}_is1'
$perfil = "$env:LOCALAPPDATA\EduDownloader\Community2\Runtime"
$alvos = @("$env:USERPROFILE\Downloads\Lições","$env:USERPROFILE\Downloads\Turma A",$perfil)
foreach ($raiz in $alvos) {
    if (Test-Path -LiteralPath $raiz) {
        Get-ChildItem -LiteralPath $raiz -File -Force -Recurse | Get-FileHash -Algorithm SHA256
    }
}
foreach ($raiz in 'HKCU:', 'HKLM:') {
    if (Test-Path "$raiz\$chave") { Get-ItemProperty "$raiz\$chave" | Select-Object 'Inno Setup: App Path',DisplayVersion,UninstallString }
}
$shell = New-Object -ComObject WScript.Shell
foreach ($atalho in "$([Environment]::GetFolderPath('Programs'))\EduDownloader\EduDownloader.lnk","$([Environment]::GetFolderPath('DesktopDirectory'))\EduDownloader.lnk") {
    if (Test-Path $atalho) { $shell.CreateShortcut($atalho) | Select-Object TargetPath,WorkingDirectory,Arguments }
}
```

Na fase Qt, antes de abrir, conferir os bytes instalados.

```powershell
$pasta = Get-ItemPropertyValue "HKCU:\$chave" 'Inno Setup: App Path'
$revisao = Join-Path $pasta ('Programa\' + $atual.payload_sha256.Substring(0,24))
if ((Get-FileHash "$revisao\EduDownloader.Community.installed").Hash -ne '4104c810318e46e1f531af32f6e116003df58f415b7bd60b2a3295c3bfc1bd66') { throw 'Marcador divergente' }
$composicao = Get-Content .\qt\composition.json -Raw | ConvertFrom-Json
foreach ($item in $composicao.distribution.files) {
    $arquivo = Get-Item -LiteralPath (Join-Path $revisao $item.path)
    if ($arquivo.Length -ne $item.size -or (Get-FileHash $arquivo).Hash -ne $item.sha256) { throw 'Revisão divergente' }
}
```
