# Somente leitura. Nunca inicia executáveis, nem prepara o perfil do convidado.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Lab,
    [Parameter(Mandatory)][ValidatePattern('^[a-fA-F0-9]{64}$')][string]$PlanSha256
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Confirm-LabFile([string]$Path, [string]$Digest) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.PSIsContainer -or $Digest -notmatch '^[0-9a-f]{64}$') { throw 'Arquivo ou hash inválido' }
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Arquivo redirecionado' }
    for ($p = $item.Directory; $null -ne $p; $p = $p.Parent) {
        if ($p.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Redirecionamento no kit' }
    }
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Digest) { throw "SHA-256 divergente em $($item.Name)" }
}
function Read-LabRecord([string]$Path, [string]$Digest) {
    Confirm-LabFile $Path $Digest
    Get-Content -LiteralPath $Path -Encoding UTF8 -Raw | ConvertFrom-Json
}

$Lab = (Resolve-Path -LiteralPath $Lab).ProviderPath
$plan = Read-LabRecord (Join-Path $Lab 'installation-plan.json') $PlanSha256
if ($plan.old.stage -cne 'old' -or $plan.new.stage -cne 'new' -or $plan.new.id -eq $plan.old.id) {
    throw 'As etapas devem identificar duas revisões diferentes'
}
foreach ($stage in 'old','new') {
    $entry = $plan.$stage
    $dir = Join-Path $Lab $stage
    $receipt = Read-LabRecord (Join-Path $dir 'instalador-qa.json') $entry.receipt
    $composition = Read-LabRecord (Join-Path $dir 'composition.json') $entry.composition
    $version = if ($stage -ceq 'old') { '3.0.0' } else { '3.1.0' }
    $exe = Join-Path $dir "EduDownloader-$version-Setup-Windows-x64.exe"
    Confirm-LabFile $exe $entry.setup
    if ($entry.sha256 -cnotmatch '^[0-9a-f]{64}$' -or $entry.id -cne $entry.sha256.Substring(0,24) -or
        $receipt.edition -cne 'community' -or $receipt.version -cne $version -or $receipt.compiler -cne '7.1.1' -or
        $receipt.classification -cne 'QA_LOCAL' -or $receipt.payload_sha256 -ne $entry.sha256 -or
        $receipt.installer_sha256 -ne $entry.setup -or $receipt.installer_bytes -ne (Get-Item -LiteralPath $exe).Length -or
        $entry.files.Count -lt 2 -or $entry.files.Count -ne $composition.distribution.files.Count -or
        $entry.files.Count -ne $composition.distribution.file_count) { throw "Recibos divergentes em $stage" }
    if ($stage -eq 'new' -and ($receipt.composition_sha256 -ne $entry.composition -or
        $receipt.script_sha256 -ne $composition.source_inputs.'installer/community.iss' -or
        $receipt.compiler_sha256 -ne 'e0f9f1dc32032650c6629f6dee41eb6d20ba140e4e3c07c25d8a24f9ba781644')) {
        throw 'Origem da nova compilação divergente'
    }

    $known = @{}
    $identity = [Text.StringBuilder]::new()
    [long]$size = 0
    for ($i = 0; $i -lt $entry.files.Count; $i++) {
        $item = $entry.files[$i]
        $source = $composition.distribution.files[$i]
        $name = $item.path
        if ($name -isnot [string] -or $name -match '[\\:*?"<>|\x00-\x1f]|(^|/)(/|$)|[. ](/|$)' -or
            $name -match '(^|/)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|/|$)' -or $known.ContainsKey($name) -or
            $item.sha256 -notmatch '^[0-9a-f]{64}$' -or $item.size -lt 0 -or $name -cne $source.path -or
            $item.size -ne $source.size -or $item.sha256 -ne $source.sha256) { throw "Inventário inválido em $stage" }
        $known[$name] = $true
        $size += $item.size
        [void]$identity.Append(("{0}{1}{2}{1}{3}{4}" -f $name,[char]0,$item.size,$item.sha256.ToLowerInvariant(),[char]10))
    }
    $hash = [Security.Cryptography.SHA256]::Create()
    try {
        $digest = [BitConverter]::ToString($hash.ComputeHash([Text.Encoding]::UTF8.GetBytes($identity.ToString()))).Replace('-','')
    } finally { $hash.Dispose() }
    if ($digest -ne $entry.sha256 -or $size -ne $receipt.payload_bytes -or $size -ne $composition.distribution.total_bytes -or
        -not $known.ContainsKey('EduDownloader.exe')) { throw "Conteúdo divergente em $stage" }
}
Write-Output "Plano e composições conferidos. SHA-256 $PlanSha256"
