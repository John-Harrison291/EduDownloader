# PowerShell 7 x64. Somente leitura, antes do primeiro uso do portátil.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Archive,
    [Parameter(Mandatory)][string]$Composition,
    [Parameter(Mandatory)][ValidatePattern('^[a-fA-F0-9]{64}$')][string]$CompositionSha256,
    [string]$Extracted
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-PhysicalItem([string]$Path, [bool]$Folder) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.PSProvider.Name -ne 'FileSystem' -or $item.PSIsContainer -ne $Folder) {
        throw 'Tipo de arquivo ou pasta inesperado'
    }
    $p = $item
    while ($null -ne $p) {
        if ($p.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Caminho redirecionado' }
        $p = if ($p -is [IO.DirectoryInfo]) { $p.Parent } else { $p.Directory }
    }
    $item
}

function Confirm-PortableFile([string]$Path, [string]$Digest, [long]$Size) {
    $item = Get-PhysicalItem $Path $false
    if (($Size -ge 0 -and $item.Length -ne $Size) -or
        (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash -ne $Digest) {
        throw "Tamanho ou SHA-256 divergente em $($item.Name)"
    }
}

Confirm-PortableFile $Composition $CompositionSha256 -1
$proof = Get-Content -LiteralPath $Composition -Raw -Encoding UTF8 | ConvertFrom-Json
Confirm-PortableFile $Archive $proof.zip_sha256 $proof.zip_size
Write-Output 'Composição e ZIP conferidos.'
if (-not $PSBoundParameters.ContainsKey('Extracted')) { return }

$root = Get-PhysicalItem $Extracted $true
if ($root.Name -cne [IO.Path]::GetFileNameWithoutExtension($Archive)) {
    throw 'Indique a pasta extraída que contém o executável'
}
$files = @{}
$folders = @{ 'Downloads' = $true; 'Logs' = $true }
foreach ($entry in $proof.distribution.files) {
    $files.Add($entry.path, $entry)
    $parent = [IO.Path]::GetDirectoryName($entry.path)
    while ($parent) {
        $folders[$parent.Replace('\', '/')] = $true
        $parent = [IO.Path]::GetDirectoryName($parent)
    }
}
if ($files.Count -ne $proof.distribution.file_count -or -not $files.ContainsKey('EduDownloader.exe')) {
    throw 'Inventário incompleto'
}
# Percorrer apenas pastas conferidas, sem seguir junções ou links.
$pending = [Collections.Generic.Stack[string]]::new()
$pending.Push($root.FullName)
while ($pending.Count) {
    foreach ($item in Get-ChildItem -LiteralPath $pending.Pop() -Force) {
        $name = [IO.Path]::GetRelativePath($root.FullName, $item.FullName).Replace('\', '/')
        if ($item.PSIsContainer) {
            if (-not $folders.ContainsKey($name)) { throw "Pasta inesperada em $name" }
            $pending.Push((Get-PhysicalItem $item.FullName $true).FullName)
            $folders.Remove($name)
        } else {
            if (-not $files.ContainsKey($name)) { throw "Arquivo inesperado em $name" }
            $entry = $files[$name]
            Confirm-PortableFile $item.FullName $entry.sha256 $entry.size
            $files.Remove($name)
        }
    }
}
if ($files.Count -or $folders.Count) { throw 'Faltam arquivos ou pastas obrigatórias na extração' }
Write-Output "Extração conferida. $($proof.distribution.file_count) arquivos e pastas obrigatórias presentes."
