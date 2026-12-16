# Somente em VM Windows descartável, restaurada e sem rede. Não habilita isolamento.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Lab,
    [Parameter(Mandatory)][ValidatePattern('^[a-fA-F0-9]{64}$')][string]$PlanSha256,
    [switch]$DisposableGuest
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
function Assert-Condition($Condition, [string]$Message) {
    if (-not $Condition) { throw $Message }
}
function Assert-PhysicalFile([string]$Path, [string]$Digest) {
    $file = Get-Item -LiteralPath $Path -Force
    Assert-Condition (-not $file.PSIsContainer -and ($file.Attributes -band 1024) -eq 0) 'Arquivo redirecionado'
    for ($dir = $file.Directory; $null -ne $dir; $dir = $dir.Parent) {
        Assert-Condition (($dir.Attributes -band 1024) -eq 0) 'Pasta redirecionada'
    }
    Assert-Condition ((Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash -eq $Digest) 'SHA-256 divergente'
}
function Invoke-LabProcess([string]$File, [string]$Arguments, [int]$Expected) {
    $proc = Start-Process -FilePath $File -ArgumentList $Arguments -WindowStyle Hidden -PassThru
    Assert-Condition ($proc.WaitForExit(600000)) 'Tempo excedido. Descarte a VM'
    Assert-Condition ($proc.ExitCode -eq $Expected) "Código obtido $($proc.ExitCode), esperado $Expected"
}
function Install-LabPackage($Entry, [string]$Step, [string]$Destination, [int]$Expected) {
    $version = if ($Entry.stage -ceq 'old') { '3.0.0' } elseif ($Entry.stage -ceq 'new') { '3.1.0' } else { throw 'Etapa desconhecida' }
    $exe = Join-Path (Join-Path $Lab $Entry.stage) "EduDownloader-$version-Setup-Windows-x64.exe"
    Assert-PhysicalFile $exe $Entry.setup
    $desktopTask = if ($Entry.stage -eq 'old') { 'desktopicon' } else { '!desktopicon' }
    $options = '/CURRENTUSER /OFFLINE /TYPE=core /MERGETASKS="!componentupdates,' + $desktopTask + '" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /NOCLOSEAPPLICATIONS /NORESTARTAPPLICATIONS /RESTARTEXITCODE=3010'
    Invoke-LabProcess $exe "$options /DIR=""$Destination"" /LOG=""$logs\$Step.log""" $Expected
}
function Assert-LabInstall($Entry) {
    $revision = Join-Path $app ('Programa\' + $Entry.id)
    $installed = Get-ItemPropertyValue -LiteralPath $key -Name 'Inno Setup: App Path'
    Assert-Condition ($installed.TrimEnd('\') -eq $app) 'Registro incorreto'
    Assert-Condition (-not (Test-Path -LiteralPath $machine)) 'Escopo de instalação incorreto'
    foreach ($shortcut in $menu,$desktop) {
        Assert-Condition (Test-Path -LiteralPath $shortcut -PathType Leaf) 'Atalho ausente'
        $link = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcut)
        Assert-Condition ($link.TargetPath -eq "$revision\EduDownloader.exe" -and
            $link.WorkingDirectory.TrimEnd('\') -eq $revision -and -not $link.Arguments) 'Atalho incorreto'
    }
    Assert-PhysicalFile "$revision\EduDownloader.Community.installed" '4104c810318e46e1f531af32f6e116003df58f415b7bd60b2a3295c3bfc1bd66'
    foreach ($item in $Entry.files) {
        Assert-Condition ($item.path -notmatch '(^[\\/]|:|(^|[\\/])\.\.?([\\/]|$))') 'Caminho inesperado'
        $file = Join-Path $revision $item.path
        Assert-PhysicalFile $file $item.sha256
        Assert-Condition ((Get-Item -LiteralPath $file).Length -eq $item.size) 'Tamanho divergente'
    }
    Assert-Condition (@(Get-ChildItem -LiteralPath $revision -File -Force -Recurse).Count -eq ($Entry.files.Count + 1)) 'Arquivo adicional'
    Assert-Sentinels
    foreach ($path in $owned) { Assert-PhysicalFile $path $ownedHashes[$path] }
    $unins = @(Get-ChildItem -LiteralPath $app -File | Where-Object { $_.Name -match '^unins[0-9]{3}\.exe$' })
    Assert-Condition ($unins.Count -eq 1) 'Registro de remoção ambíguo'
    $registered = Get-ItemPropertyValue -LiteralPath $key -Name 'UninstallString'
    Assert-Condition ($registered.Trim('"') -eq $unins[0].FullName) 'Registro do desinstalador incorreto'
    $script:uninstallerSHA = (Get-FileHash -LiteralPath $unins[0].FullName).Hash
    Assert-PhysicalFile $unins[0].FullName $script:uninstallerSHA
    $script:observations += $script:uninstallerSHA
}
function Assert-Sentinels {
    foreach ($path in $sentinels.Keys) { Assert-PhysicalFile $path $sentinels[$path] }
}

# Atestação explícita, modelo virtual, usuário padrão e rede desconectada são cumulativos.
Assert-Condition ($DisposableGuest.IsPresent) 'Somente em convidado descartável autorizado'
Assert-Condition ([Environment]::Is64BitProcess -and [Environment]::OSVersion.Platform -eq 'Win32NT') 'Requer Windows x64'
Assert-Condition ([Runtime.InteropServices.RuntimeInformation]::OSArchitecture -eq 'X64') 'Requer sistema x64'
$model = (Get-CimInstance Win32_ComputerSystem).Model
Assert-Condition ($model -match 'Virtual Machine|VirtualBox|VMware Virtual Platform|KVM|QEMU') 'Modelo de VM não reconhecido'
Assert-Condition (-not [Net.NetworkInformation.NetworkInterface]::GetIsNetworkAvailable()) 'Requer VM sem rede'
$user = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
Assert-Condition (-not $user.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'Execute como usuário padrão'
Assert-Condition ('S-1-5-32-544' -notin $user.Identity.Groups.Value) 'A conta pertence aos administradores'
# Com UAC, o SID de administrador pode estar presente apenas para negação.
$groups = & "$env:SystemRoot\System32\whoami.exe" /groups /fo csv /nh
Assert-Condition ($LASTEXITCODE -eq 0 -and $groups -and -not ($groups -match '"S-1-5-32-544"')) 'Exige conta padrão, inclusive com UAC'
Assert-Condition ($env:USERDOMAIN -eq $env:COMPUTERNAME) 'Use uma conta local sintética'
Assert-Condition (-not ([IO.DriveInfo]::GetDrives() | Where-Object DriveType -eq Network)) 'Unidade de rede presente'
$vc = Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64'
Assert-Condition ($vc.Installed -eq 1 -and [version]$vc.Version.TrimStart('v') -ge [version]'14.51.0.0') 'VC x64 ausente ou antigo'
$Lab = (Resolve-Path -LiteralPath $Lab).Path
$planFile = Join-Path $Lab 'installation-plan.json'
Assert-PhysicalFile $planFile $PlanSha256
$plan = Get-Content -LiteralPath $planFile -Encoding UTF8 -Raw | ConvertFrom-Json
Assert-PhysicalFile "$PSScriptRoot\Confirm-InstallationPlan.ps1" $plan.validator
& "$PSScriptRoot\Confirm-InstallationPlan.ps1" -Lab $Lab -PlanSha256 $PlanSha256
Assert-Condition ($plan.old.stage -ceq 'old' -and $plan.new.stage -ceq 'new' -and $plan.new.id -ne $plan.old.id) 'Plano inválido'
foreach ($entry in @($plan.old, $plan.new)) {
    Assert-Condition ($entry.id -cmatch '^[a-f0-9]{24}$' -and $entry.files.Count -gt 1) 'Revisão inválida'
}
$token = [guid]::NewGuid().ToString('N')
$tempRoot = Join-Path $env:LOCALAPPDATA "EduLab-$token"
$app = Join-Path $tempRoot 'App'
$logs = Join-Path $tempRoot 'Logs'
$uninstall = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6F734F86-BF85-43D6-91DA-250B0F7D6F47}_is1'
$key = "HKCU:\$uninstall"
$machine = "HKLM:\$uninstall"
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'EduDownloader\EduDownloader.lnk'
$desktop = Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'EduDownloader.lnk'
$state = Join-Path $env:LOCALAPPDATA 'EduDownloader\Community2\Runtime'
$folder = (New-Object -ComObject Shell.Application).NameSpace('shell:Downloads').Self.Path
Assert-Condition ($folder -eq "$env:USERPROFILE\Downloads") 'Downloads redirecionados'
$downloads = Join-Path $folder 'EduDownloader'
foreach ($parent in $env:LOCALAPPDATA,$folder,([Environment]::GetFolderPath('Programs')),([Environment]::GetFolderPath('DesktopDirectory'))) {
    Assert-Condition ($parent.StartsWith("$env:USERPROFILE\", [StringComparison]::OrdinalIgnoreCase)) 'Pasta fora do perfil'
    for ($dir = Get-Item -LiteralPath $parent -Force; $null -ne $dir; $dir = $dir.Parent) {
        Assert-Condition (($dir.Attributes -band 1024) -eq 0) 'Pasta redirecionada no perfil'
    }
}
foreach ($name in @($tempRoot,$key,$machine,$menu,$desktop,$state,$downloads,"$env:LOCALAPPDATA\EduDocuments",
        "$env:LOCALAPPDATA\EduDownloader",(Split-Path -Parent $menu))) {
    Assert-Condition (-not (Test-Path -LiteralPath $name)) 'Perfil de teste não está limpo'
}
New-Item -ItemType Directory -Path $logs,$state,$downloads | Out-Null
$managed = "$state\Componentes\yt-dlp\2026.11.23"
New-Item -ItemType Directory -Path $managed | Out-Null
$fixture = "$managed\yt-dlp.exe"
[IO.File]::WriteAllText($fixture,'synthetic test fixture')
$meta = @{component='yt-dlp'; version='2026.11.23'; relative_path='2026.11.23/yt-dlp.exe'; sha256=(Get-FileHash -LiteralPath $fixture).Hash.ToLowerInvariant()} | ConvertTo-Json
$owned = @($fixture,"$managed\metadata.json","$state\Componentes\yt-dlp\active.json")
foreach ($path in $owned[1..2]) { [IO.File]::WriteAllText($path,$meta) }
$ownedHashes = @{}
foreach ($path in $owned) { $ownedHashes[$path] = (Get-FileHash -LiteralPath $path).Hash }
$observations = @()
New-Item -ItemType Directory -Path "$state\Logs","$downloads\Lições" | Out-Null
$settings = @{tema='escuro'; text_scale=120; favorite_folders=@("$downloads\Lições",$downloads)
    dialog_folders=@{'downloads.output'=$downloads}; ultimo_tipo='Vídeo MP4'; ultima_qualidade='720p'} | ConvertTo-Json
[IO.File]::WriteAllText("$state\settings.json",$settings)
[IO.File]::WriteAllLines("$state\JanelaQt.ini",@('[General]','theme=Escuro','scale=120%'))
$sentinels = @{}
foreach ($path in "$downloads\aula.txt","$managed\aula.txt","$state\Logs\edudownloader.log","$downloads\Lições\revisão.txt") {
    [IO.File]::WriteAllText($path,$token)
    $sentinels[$path] = (Get-FileHash -LiteralPath $path).Hash
}
foreach ($path in "$state\settings.json","$state\JanelaQt.ini") {
    $sentinels[$path] = (Get-FileHash -LiteralPath $path).Hash
}
Assert-Sentinels
Install-LabPackage $plan.old 'install' $app 0
Assert-LabInstall $plan.old
$notice = 'Licencas/CPYTHON_RUNTIME_NOTICES.txt'
$record = @($plan.old.files | Where-Object path -ceq $notice)
Assert-Condition ($record.Count -eq 1) 'Aviso de teste ausente'
$source = Join-Path "$app\Programa\$($plan.old.id)" $notice
Assert-PhysicalFile $source $record[0].sha256
Move-Item -LiteralPath $source -Destination "$logs\aviso-original.txt"
Assert-Condition (-not (Test-Path -LiteralPath $source)) 'Falha ao simular arquivo ausente'
Install-LabPackage $plan.old 'repair' $app 0
Assert-LabInstall $plan.old
Assert-PhysicalFile "$logs\aviso-original.txt" $record[0].sha256
Assert-Condition ($observations[0] -eq $observations[1]) 'Desinstalador alterado no reparo'
Install-LabPackage $plan.new 'reject' "$tempRoot\Outra" 7
Assert-LabInstall $plan.old
Assert-Condition (-not (Test-Path -LiteralPath "$tempRoot\Outra")) 'Destino recusado foi criado'
Assert-Condition ($observations[1] -eq $observations[2]) 'Desinstalador alterado na recusa'
Install-LabPackage $plan.new 'upgrade' $app 0
Assert-LabInstall $plan.new
Install-LabPackage $plan.old 'restore' $app 0
Assert-LabInstall $plan.old
Install-LabPackage $plan.new 'upgrade-again' $app 0
Assert-LabInstall $plan.new
$uninstallers = @(Get-ChildItem -LiteralPath $app -File | Where-Object { $_.Name -match '^unins[0-9]{3}\.exe$' })
Assert-Condition ($uninstallers.Count -eq 1) 'Desinstalador ausente ou ambíguo'
$exe = $uninstallers[0].FullName
$registered = Get-ItemPropertyValue -LiteralPath $key -Name 'UninstallString'
Assert-Condition ($registered.Trim('"') -eq $exe) 'Desinstalador não corresponde ao registro'
foreach ($path in $owned) { Assert-Condition (Test-Path -LiteralPath $path) "Componente removido antes da desinstalação" }
Assert-PhysicalFile $exe $uninstallerSHA
Invoke-LabProcess $exe "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=""$logs\uninstall.log""" 0
$deadline = [datetime]::UtcNow.AddSeconds(60)
while ((Test-Path -LiteralPath $exe) -and [datetime]::UtcNow -lt $deadline) { Start-Sleep -Milliseconds 400 }
foreach ($path in @($key,$machine,$menu,$desktop,$exe,"$app\Programa")) {
    Assert-Condition (-not (Test-Path -LiteralPath $path)) 'Remoção incompleta'
}
Assert-Sentinels
foreach ($path in $owned) { Assert-Condition (-not (Test-Path -LiteralPath $path)) 'Limpeza de componente incompleta' }
$report = Get-Content -LiteralPath "$logs\uninstall.log" -Raw
Assert-Condition ($report -and $report -notmatch 'limpeza restrita') 'Erro registrado na limpeza'
[ordered]@{model=$model; observations=$observations; plan=$PlanSha256; uninstaller=$uninstallerSHA; success=$true} |
    ConvertTo-Json | Set-Content -LiteralPath "$logs\result.json" -Encoding UTF8
Write-Output $logs
