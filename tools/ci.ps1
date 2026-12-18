# Local no runner Windows. Não inclui nem publica o portátil em ações de QA.
param([Parameter(Mandatory)][ValidateSet('prepare','test','build','sdk')] [string]$Stage)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$ProgressPreference = 'SilentlyContinue'
if (!$env:GITHUB_ACTIONS -or (git rev-parse HEAD) -ne $env:GITHUB_SHA) { throw 'Checkout divergente' }
if ((git status --porcelain --untracked-files=no)) { throw 'Árvore alterada' }
# O diretório compartilhado do SDK inclui outras ferramentas e bibliotecas.
# Validar o original sem executá-lo e preparar uma pasta só para o verificador.
if ($Stage -in 'sdk','build') {
    $source = "${env:ProgramFiles(x86)}\Windows Kits\10\bin\10.0.26100.0\x64\signtool.exe"
    $hashSdk = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
    $ms = Get-AuthenticodeSignature -LiteralPath $source
    if ($ms.Status -ne 'Valid' -or $ms.SignerCertificate.GetNameInfo('SimpleName',$false) -ne 'Microsoft Corporation') {
        throw 'Assinatura do SignTool inválida'
    }
    $dir = New-Item -ItemType Directory -Path (Join-Path $env:RUNNER_TEMP ('sdk-' + [guid]::NewGuid().ToString('N')))
    $signTool = Join-Path $dir.FullName 'signtool.exe'
    Copy-Item -LiteralPath $source -Destination $signTool
    if ((Get-FileHash -LiteralPath $signTool).Hash -ne $hashSdk -or
        @(Get-ChildItem -LiteralPath $dir.FullName -Force).Count -ne 1) { throw 'Pasta do verificador divergente' }
    # windows_signing valida de novo o publicador, a descrição e as DLLs antes de usar a cópia.
    if ($Stage -eq 'sdk') {
        Write-Output $signTool
        return
    }
    Write-Output "$hashSdk  signtool.exe"
}
$env:PIP_CONFIG_FILE = 'nul'
$env:PIP_DISABLE_PIP_VERSION_CHECK = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:QT_QPA_PLATFORM = 'offscreen'
$base = Join-Path $env:RUNNER_TEMP 'edu'
$inputs = Join-Path $base 'inputs'
$wheels = Join-Path $inputs 'build-compliance-wheels/wheelhouse'
$venv = Join-Path $base 'bootstrap'
$py = Join-Path $venv 'Scripts/python.exe'
$env:EDUDOWNLOADER_WHEELHOUSE = $wheels
# O TEMP padrão pode usar alias 8.3. Os testes exigem a identidade do caminho físico.
$isolatedTemp = Join-Path $base 'temp'
if ($Stage -eq 'prepare') {
    New-Item -ItemType Directory -Path $base | Out-Null
    New-Item -ItemType Directory -Path $isolatedTemp | Out-Null
}
$env:TEMP = $env:TMP = $env:TMPDIR = $isolatedTemp

function Get-VerifiedFile([string]$Uri, [string]$File, [string]$Sha) {
    Invoke-WebRequest -Uri $Uri -OutFile $File
    if ((Get-FileHash -LiteralPath $File).Hash -ne $Sha) { throw 'Download não corresponde à fonte aprovada' }
}

if ($Stage -eq 'prepare') {
    $archive = Join-Path $base 'v3.zip'
    Get-VerifiedFile 'https://github.com/John-Harrison291/EduDownloader/releases/download/v3.0.0/EduDownloader-3.0.0-Community.zip' $archive 'f912e4d067d3e4c0beb0385b67c8ff03177eff44c377fa3dfce8e292085b6a81'
    $runtime = Join-Path $base 'python.zip'
    Get-VerifiedFile 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.zip' $runtime '3cc72b5a42e613a1927f9fcf8c595760164fb488ec86db37bda4d6c6f0e75d6e'
    $psf = Join-Path $base 'psf'
    [System.IO.Compression.ZipFile]::ExtractToDirectory($runtime, $psf)
    foreach ($name in 'python.exe','python314.dll','python3.dll','pythonw.exe') {
        $signature = Get-AuthenticodeSignature -LiteralPath (Join-Path $psf $name)
        if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.GetNameInfo('SimpleName',$false) -ne 'Python Software Foundation') { throw 'Assinatura inválida do CPython' }
    }
    & (Join-Path $psf 'python.exe') -I -m venv $venv
    $download = Join-Path $base 'wheels'
    & $py -I -m pip --isolated download --no-cache-dir --no-deps --only-binary=:all: --index-url https://pypi.org/simple --require-hashes -r requirements-build-hashes.lock -d $download
    & $py -I -c "import sys; sys.path.insert(0, '.'); from build_editions import verify_offline_inputs; from pathlib import Path; verify_offline_inputs(Path(sys.argv[1]), Path('docs/compliance/python/PYTHON_WHEEL_PROVENANCE.json'))" $download
    & $py -I -m pip --isolated install --no-index --no-cache-dir --only-binary=:all: --force-reinstall --require-hashes --find-links $download -r requirements-build-hashes.lock
    & $py -m pip check
    & $py validate_build_environment.py --lock requirements-build.lock
    & $py validate_python_wheels.py --wheelhouse $download
    $ytDlp = Join-Path $base 'yt-dlp.exe'
    Get-VerifiedFile 'https://github.com/yt-dlp/yt-dlp/releases/download/2026.12.12/yt-dlp.exe' $ytDlp '4ecf269cf8d492df9a1e5c8b52658a2b531bb18cb7739045229707fa3d8c76b6'
    $shared = Join-Path $base 'ffmpeg-n8.1.4-41-gffe6cbcbb3-win64-lgpl-shared-8.1.zip'
    Get-VerifiedFile 'https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/autobuild-2026-12-16-13-58/ffmpeg-n8.1.4-41-gffe6cbcbb3-win64-lgpl-shared-8.1.zip' $shared 'a0191b4fefe52e6f80478b59a81c04ff00eff0a61533211df8bc9fabe6e84088'
    & $py prepare_release_inputs.py $archive $inputs $ytDlp $shared
    $vendorKey = Join-Path $base 'public.key'
    Get-VerifiedFile 'https://raw.githubusercontent.com/yt-dlp/yt-dlp/2026.12.12/public.key' $vendorKey '45d6b415928b5f3e228b461fa9e6d7eb56a824931c785ece00279a06c7a6d6e5'
    $gitRoot = Split-Path (Split-Path (Get-Command git.exe -CommandType Application).Source)
    & $py ../tools/stage_yt_vendor.py (Join-Path $gitRoot 'usr/bin') $vendorKey (Join-Path $inputs 'yt-verifier')
    if ($LASTEXITCODE) { throw 'Leitor de assinaturas divergente' }
    New-Item -ItemType Directory -Path (Split-Path $wheels) | Out-Null
    Copy-Item -LiteralPath $download -Destination $wheels -Recurse
    & $py validate_frozen_candidate.py validate-externals --root $inputs
    foreach ($name in 'yt-dlp.exe','ffmpeg.exe','ffprobe.exe','deno.exe') {
        if (Test-Path $name) { throw 'Executável inesperado no checkout' }
    }
    # Os perfis Qt sem componentes precisam de um checkout sem executáveis.
    # Execute os testes de mídia com os mesmos módulos junto dos quatro PE verificados.
    $nativeTests = New-Item -ItemType Directory -Path (Join-Path $inputs 'tests')
    Copy-Item -LiteralPath 'tests/test_file_content_previews.py','tests/test_goal15_regressions.py' -Destination $nativeTests.FullName
    & $py -B -m unittest discover -s $nativeTests.FullName -k NativeVideoTests -k NativeDirectVideoTests -v
    $media = New-Item -ItemType Directory -Path '../.qt-lab/goal05-componentes'
    Set-Content -LiteralPath (Join-Path $media.FullName '.gitignore') -Value '*'
    Copy-Item -LiteralPath "$inputs/Midia" -Destination $media.FullName -Recurse
    Remove-Item -LiteralPath (Join-Path $nativeTests.FullName 'test_file_content_previews.py'),(Join-Path $nativeTests.FullName 'test_goal15_regressions.py')
    Remove-Item -LiteralPath $nativeTests.FullName
    exit 0
}

$env:EDUDOWNLOADER_MEDIA_ROOT = $inputs
$env:PATH = "$inputs;$env:PATH"
if ($Stage -eq 'test') {
    & $py -m ruff check . ../tools
    & $py -m ruff format --check . ../tools
    & $py -m unittest discover -s ../tools -v
    & $py ../tools/trust_inventory.py "$base/sbom"
    git diff --no-index --ignore-space-at-eol ../tools/sources.cdx.json "$base/sbom/sources.cdx.json"
    & $py run_test_suite.py
    $env:QT_QPA_PLATFORM = 'windows'
    Get-ChildItem tests/test_qt*.py | Sort-Object Name | ForEach-Object {
        & $py -m unittest "tests.$($_.BaseName)" -v
    }
    exit 0
}

$compiler = Join-Path $base 'is.exe'
Get-VerifiedFile 'https://github.com/jrsoftware/issrc/releases/download/is-7_1_1/innosetup-7.1.1-x64.exe' $compiler '8a5a6711c3766a6e5fb74f280ba0e3551e719ce94538d901fdbd1f8f9920b3f0'
$sig = Get-AuthenticodeSignature -LiteralPath $compiler
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.GetNameInfo('SimpleName',$false) -ne 'Pyrsys B.V.') { throw 'Assinatura do fornecedor inválida' }
# Exercitar apenas a verificação do SDK com a assinatura existente do fornecedor.
# O arquivo do Inno está vinculado ao SHA acima. Nenhuma chave é aberta.
@'
from pathlib import Path
import sys
import windows_signing as w
w.verify_signature(
    Path(sys.argv[1]),
    expected_publisher="CN=Pyrsys B.V., O=Pyrsys B.V., S=Noord-Holland, C=NL",
    expected_thumbprint="E0AB19C8D38CBF9C44709925122A7A02F8C70CB7",
    signtool=Path(sys.argv[2]),
)
print("SignTool verify /pa /all /tw OK - Inno Setup 7.1.1 (Pyrsys B.V.)")
'@ | & $py -B - $compiler $signTool
$target = Join-Path $base 'inno'
$process = Start-Process -FilePath $compiler -ArgumentList '/PORTABLE=1','/CURRENTUSER','/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',('/DIR="'+$target+'"') -Wait -WindowStyle Hidden -PassThru
if ($process.ExitCode) { throw 'Inno Setup indisponível' }
$iscc = Join-Path $target 'ISCC.exe'
if ((Get-FileHash $iscc).Hash -ne 'E0F9F1DC32032650C6629F6DEE41EB6D20BA140E4E3C07C25D8A24F9BA781644') { throw 'Compilador divergente' }
$commit = git rev-parse HEAD
if ($commit -ne $env:GITHUB_SHA) { throw 'SHA inesperado' }
try {
    & $py build_editions.py community --expected-version 3.1.0 --inputs $inputs --output-root "$base/build"
} catch {
    $failed = @(Get-ChildItem "$base/build" -Filter steps.json -Recurse -File)
    if ($failed.Count -eq 1) {
        $last = Get-Content -LiteralPath $failed[0].FullName -Raw | ConvertFrom-Json | Select-Object -Last 1
        if ($last.exit_code -ne 0 -and $last.step -match '^[a-z0-9-]+$') {
            $log = Join-Path $failed[0].DirectoryName ($last.step + '.log')
            if ($last.step -eq 'full-suite') {
                Select-String -LiteralPath $log -Pattern '^(FAIL|ERROR|AssertionError|FRESH_PROCESS_TOTAL|FAILED)' | ForEach-Object { Write-Output $_.Line }
            } else {
                Get-Content -LiteralPath $log -Tail 12
            }
        }
    }
    throw
}
$roots = @(Get-ChildItem "$base/build" -Directory)
if ($roots.Count -ne 1) { throw 'Build ambíguo' }
$run = $roots[0].FullName
$portable = Join-Path $run 'dist/EduDownloader-3.1.0-Portable-Windows-x64'
& $py build_community_installer.py --iscc $iscc --portable $portable --output "$base/setup"
$report = Join-Path $base 'report'
& $py ../tools/trust_inventory.py $report --portable $portable --installer "$base/setup/EduDownloader-3.1.0-Setup-Windows-x64.exe"
@{sha=$commit; run=$env:GITHUB_RUN_ID; attempt=$env:GITHUB_RUN_ATTEMPT; workflow=$env:GITHUB_WORKFLOW_REF; image=$env:ImageVersion} | ConvertTo-Json | Set-Content "$report/origin.json"
Copy-Item -LiteralPath "$base/setup/instalador-qa.json","$run/evidence/full-suite.log","$run/evidence/composition.json" -Destination $report
if (git status --porcelain) { throw 'Arquivos inesperados no checkout' }
$exe = Join-Path $portable 'EduDownloader.exe'
$sha = (Get-FileHash $exe).Hash
"exe=$exe" | Out-File -FilePath $env:GITHUB_OUTPUT -Append -Encoding utf8
"hash=$sha" | Out-File -FilePath $env:GITHUB_OUTPUT -Append -Encoding utf8
Write-Output "SHA Git $env:GITHUB_SHA | EduDownloader.exe $sha"
Get-ChildItem $report -File | Get-FileHash | ForEach-Object { Write-Output "$($_.Hash)  $(Split-Path $_.Path -Leaf)" }
Get-Content "$report/instalador-qa.json"
Get-Content "$report/full-suite.log" -Tail 1
