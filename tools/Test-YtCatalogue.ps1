# Execução descartável de leitura. Não instala dependências nem usa o perfil pessoal.
param([Parameter(Mandatory)][ValidateSet('inspect','probe')] [string]$Stage)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$ProgressPreference = 'SilentlyContinue'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:GITHUB_REPOSITORY -cne 'John-Harrison291/EduDownloader' -or
    $env:GITHUB_REF -cne 'refs/heads/main' -or $env:GITHUB_EVENT_NAME -notin 'schedule','workflow_dispatch' -or
    $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:RUNNER_OS -ne 'Windows' -or
    $env:RUNNER_ARCH -ne 'X64' -or (git rev-parse HEAD) -cne $env:GITHUB_SHA -or
    (git status --porcelain --untracked-files=all)) { throw 'Ambiente de triagem divergente' }

$root = Join-Path $env:RUNNER_TEMP ('yt-check-' + [guid]::NewGuid().ToString('N'))
$wheels = Join-Path $root 'wheels'
New-Item -ItemType Directory -Path $root,$wheels | Out-Null
$runtime = Join-Path $root 'runtime.zip'
Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.zip' -MaximumRedirection 0 -OutFile $runtime
if ((Get-FileHash -LiteralPath $runtime -Algorithm SHA256).Hash -ne '3cc72b5a42e613a1927f9fcf8c595760164fb488ec86db37bda4d6c6f0e75d6e') {
    throw 'Runtime divergente'
}
$psf = Join-Path $root 'psf'
[IO.Compression.ZipFile]::ExtractToDirectory($runtime,$psf)
foreach ($name in 'python.exe','python314.dll','python3.dll','pythonw.exe') {
    $signature = Get-AuthenticodeSignature -LiteralPath (Join-Path $psf $name)
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.GetNameInfo('SimpleName',$false) -ne 'Python Software Foundation') {
        throw 'Assinatura do Python inválida'
    }
}
$lock = Join-Path $root 'inputs.lock'
$rows = @(Get-Content -LiteralPath 'requirements-build-hashes.lock' |
    Where-Object {$_ -cmatch '^(?:altgraph|cffi|cryptography|pycparser|packaging|pefile|pyinstaller|pywin32-ctypes|setuptools)==[0-9.]+ --hash=sha256:[a-f0-9]{64}$'})
if ($rows.Count -ne 9) { throw 'Dependências de verificação divergentes' }
$rows | Set-Content -LiteralPath $lock -Encoding ascii
$env:PIP_CONFIG_FILE = 'nul'
python -I -B -m pip --isolated --disable-pip-version-check download --no-cache-dir --no-deps --only-binary=:all: --python-version 3.14 --implementation cp --abi cp314 --abi abi3 --abi none --platform win_amd64 --index-url https://pypi.org/simple --require-hashes -r $lock -d $wheels
& (Join-Path $psf 'python.exe') -I -B -S -X utf8 ..\tools\yt_catalogue_check.py $Stage $wheels
