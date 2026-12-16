param([ValidatePattern('^[a-zA-Z0-9-]{1,40}$')][string]$Build = 'launchpad')

$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$tools = Join-Path $env:LOCALAPPDATA 'AIRLOCK-Tools-v1'
$cache = Join-Path $repo '.local\launchpad-tools'
$out = Join-Path $repo ".local\$Build"
$version = '0.16.0-dev'
$pythonUri = 'https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.12.16%2B20261215-x86_64-pc-windows-msvc-install_only.tar.gz'
$pythonHash = 'b5bd28026facbca690b9bd546d98e638a1fa9351298de0896f0d31073c4e7a81'
$innoUri = 'https://github.com/jrsoftware/issrc/releases/download/is-7_1_1/innosetup-7.1.1-x64.exe'
$innoHash = '8a5a6711c3766a6e5fb74f280ba0e3551e719ce94538d901fdbd1f8f9920b3f0'
$modelHash = '1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85'

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE) { throw "Build command failed ($LASTEXITCODE): $Program" }
}

function Confirm-Digest([string]$Path, [string]$Hash) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Hash) {
        throw "Digest mismatch for $([IO.Path]::GetFileName($Path))"
    }
}

function Get-Archive([string]$Uri, [string]$Path, [string]$Hash) {
    if (!(Test-Path -LiteralPath $Path)) {
        $temporary = "$Path.download"
        try {
            Invoke-WebRequest -Uri $Uri -OutFile $temporary
            Confirm-Digest $temporary $Hash
            Move-Item -LiteralPath $temporary -Destination $Path
        } finally {
            if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary }
        }
    }
    Confirm-Digest $Path $Hash
}

New-Item -ItemType Directory -Force -Path $cache | Out-Null
New-Item -ItemType Directory -Path $out | Out-Null
Get-Archive $pythonUri "$cache\python.tar.gz" $pythonHash
Get-Archive $innoUri "$cache\inno.exe" $innoHash
$signature = Get-AuthenticodeSignature -LiteralPath "$cache\inno.exe"
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.GetNameInfo('SimpleName', $false) -ne 'Pyrsys B.V.') {
    throw 'The Inno Setup build-tool publisher did not verify.'
}
$iscc = "$cache\Inno\ISCC.exe"
if (!(Test-Path -LiteralPath $iscc)) {
    $arguments = '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER /NOICONS /DIR="' + "$cache\Inno" + '"'
    $proc = Start-Process -FilePath "$cache\inno.exe" -Wait -PassThru -WindowStyle Hidden -ArgumentList $arguments
    if ($proc.ExitCode) { throw "Inno Setup tool installation failed ($($proc.ExitCode))." }
}
$compiler = Get-AuthenticodeSignature -LiteralPath $iscc
if ($compiler.Status -ne 'Valid' -or $compiler.SignerCertificate.Thumbprint -ne $signature.SignerCertificate.Thumbprint) {
    throw 'ISCC publisher validation failed.'
}

$payload = "$out\payload"
New-Item -ItemType Directory -Path $payload | Out-Null
Invoke-Checked "$env:SystemRoot\System32\tar.exe" @('-xf', "$cache\python.tar.gz", '-C', $payload)
$python = "$payload\python"
$py = "$python\python.exe"
$wheelhouse = "$out\wheels"
New-Item -ItemType Directory -Path $wheelhouse | Out-Null
$wheelCache = "$cache\wheels"
New-Item -ItemType Directory -Force -Path $wheelCache | Out-Null
foreach ($lock in @('files.lock', 'requirements.lock')) {
    Invoke-Checked $py @('-I','-B','-m','pip','--isolated','download','--disable-pip-version-check',
        '--require-hashes','--only-binary',':all:','--find-links',$wheelCache,'--dest',$wheelhouse,'-r',"$repo\$lock")
}
Get-ChildItem -LiteralPath $wheelhouse -File -Filter '*.whl' | Copy-Item -Destination $wheelCache
$remove = @('include', 'libs', 'Scripts', 'Lib\site-packages', 'Lib\ensurepip', 'Lib\idlelib', 'Lib\test')
foreach ($entry in $remove) {
    $path = Join-Path $python $entry
    if (Test-Path -LiteralPath $path) {
        $absolute = (Resolve-Path -LiteralPath $path).Path
        if (!$absolute.StartsWith("$python\", [StringComparison]::OrdinalIgnoreCase)) { throw 'Runtime path escaped staging.' }
        Remove-Item -LiteralPath $absolute -Recurse -Force
    }
}
Get-ChildItem -LiteralPath $python -Recurse -File -Filter '*.pdb' | Remove-Item -Force

$uv = "$tools\bootstrap\Scripts\uv.exe"
$site = "$python\Lib\site-packages"
$nlp = "$payload\resources\nlp-packages"
New-Item -ItemType Directory -Path $site,$nlp | Out-Null
foreach ($target in @(@($site, 'files.lock'), @($nlp, 'requirements.lock'))) {
    Invoke-Checked $uv @('pip','install','--python',$py,'--target',$target[0],'--link-mode','copy',
        '--no-index','--find-links',$wheelhouse,'--require-hashes','--only-binary',':all:','-r',"$repo\$($target[1])")
}
$model = "$tools\en_core_web_sm-3.8.0-py3-none-any.whl"
Confirm-Digest $model $modelHash
Copy-Item -LiteralPath $model -Destination $wheelhouse
Invoke-Checked $uv @('pip','install','--python',$py,'--target',$nlp,'--link-mode','copy','--no-deps',$model)
foreach ($packageRoot in @($site, $nlp)) {
    # Launched code imports the wheels directly. uv's generated command wrappers can embed the build path.
    $commands = Join-Path $packageRoot 'bin'
    if (Test-Path -LiteralPath $commands) {
        $entry = Get-Item -LiteralPath $commands -Force
        if (!$entry.PSIsContainer -or ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            !$entry.FullName.StartsWith("$packageRoot\", [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Unexpected generated command directory.'
        }
        foreach ($command in (Get-ChildItem -LiteralPath $entry.FullName -Force)) {
            if ($command.PSIsContainer -or ($command.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
                $command.Extension -notin @('.exe', '.py')) { throw 'Unexpected generated command entry.' }
            Remove-Item -LiteralPath $command.FullName -Force
        }
        Remove-Item -LiteralPath $entry.FullName
    }
    $buildMetadata = Get-ChildItem -LiteralPath $packageRoot -Recurse -File |
        Where-Object { $_.Directory.Name.EndsWith('.dist-info') -and $_.Name -in @('direct_url.json', 'uv_cache.json') }
    foreach ($metadata in $buildMetadata) {
        Remove-Item -LiteralPath $metadata.FullName -Force
    }
    $testDirectories = Get-ChildItem -LiteralPath $packageRoot -Directory -Recurse -Force |
        Where-Object Name -in @('test', 'tests', '__pycache__') | Sort-Object FullName -Descending
    foreach ($testDirectory in $testDirectories) {
        $absolute = $testDirectory.FullName
        if (!$absolute.StartsWith("$packageRoot\", [StringComparison]::OrdinalIgnoreCase)) { throw 'Unexpected wheel path.' }
        Remove-Item -LiteralPath $absolute -Recurse -Force
    }
}

Confirm-Digest "$tools\bridge8.exe" '6e85c901282588ba62a60a9cdebbd4b04ca56fdfe98dab2bf45840ba4af93275'
Confirm-Digest "$tools\gitleaks-cli.exe" '17d87b3feb27b695cce7ff2f7af932528581d8f156b256fa6dd6538910b8dcb6'
Confirm-Digest "$tools\eng.traineddata" '7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2'
foreach ($entry in @('bridge8.exe', 'gitleaks-cli.exe', 'eng.traineddata', 'gitleaks.LICENSE')) {
    Copy-Item -LiteralPath "$tools\$entry" -Destination "$payload\resources\$entry"
}
foreach ($folder in @('engine', 'xray', 'desktop', 'scripts', 'installer', 'extension', 'notices')) {
    New-Item -ItemType Directory -Path "$payload\$folder" | Out-Null
}
foreach ($folder in @('engine','xray','desktop')) {
    Get-ChildItem -LiteralPath "$repo\$folder" -File -Filter '*.py' | Copy-Item -Destination "$payload\$folder"
}
Copy-Item -LiteralPath "$repo\engine\policy.json" -Destination "$payload\engine"
Copy-Item -LiteralPath "$repo\desktop\airlock.ico" -Destination "$payload\desktop"
Copy-Item -LiteralPath "$repo\scripts\stage.py" -Destination "$payload\scripts"
Copy-Item -LiteralPath "$PSScriptRoot\deploy.py" -Destination "$payload\installer"
foreach ($entry in @('UPLOAD_RECEIVER_EVIDENCE.md', 'TESTING.md', 'PRODUCT_QUALIFICATION_MATRIX.md')) {
    Copy-Item -LiteralPath "$repo\$entry" -Destination $payload
}
New-Item -ItemType Directory -Path "$payload\evidence\phase13" | Out-Null
Copy-Item -LiteralPath "$repo\evidence\phase13\QUALIFICATION.txt" -Destination "$payload\evidence\phase13"
foreach ($entry in @('THIRD_PARTY_LICENSES.md', 'INSTALLATION_GUIDE.md', 'LIMITATIONS.md')) {
    if (Test-Path -LiteralPath "$repo\$entry") {
        Copy-Item -LiteralPath "$repo\$entry" -Destination "$payload\notices"
    }
}
Copy-Item -LiteralPath "$cache\Inno\LICENSE.TXT","$tools\go\LICENSE","$tools\go\PATENTS" -Destination "$payload\notices"

$go = "$tools\go\bin\go.exe"
Push-Location "$repo\native"
try {
    $moduleLines = Invoke-Checked $go @('version','-m',"$payload\resources\bridge8.exe")
    $moduleLines += Invoke-Checked $go @('version','-m',"$payload\resources\gitleaks-cli.exe")
    $moduleLines | ForEach-Object { if ($_ -match '^\s+dep\s') { $_.Trim() } } |
        Sort-Object -Unique | Set-Content -Encoding utf8 "$out\go-modules.txt"
    $moduleDirectories = Invoke-Checked $go @('list','-m','-f','{{.Dir}}|{{.Path}}','all')
    foreach ($line in $moduleDirectories) {
        $directory, $module = $line.Split('|', 2)
        if (!$directory -or $directory -eq "$repo\native") { continue }
        $licenses = Get-ChildItem -LiteralPath $directory -File | Where-Object { $_.Name -match '^(LICENSE|COPYING|NOTICE|PATENTS)' }
        foreach ($license in $licenses) {
            $name = ($module -replace '[^a-zA-Z0-9.-]', '_') + '--' + $license.Name
            Copy-Item -LiteralPath $license.FullName -Destination "$payload\notices\$name"
        }
    }
} finally {
    Pop-Location
}

$oldSite = $env:AIRLOCK_SITE
Push-Location $repo
try {
    $env:AIRLOCK_SITE = 'chatgpt'
    Invoke-Checked 'node.exe' @('--input-type=module','-e',
        'import {build} from "./scripts/build.mjs"; build(process.argv[1]);', "$payload\extension")
} finally {
    $env:AIRLOCK_SITE = $oldSite
    Pop-Location
}
Invoke-Checked $py @('-I','-B','-c','import tkinter, sqlite3, win32job, pikepdf, tesserocr, pypdfium2, tkinterdnd2; print(tesserocr.tesseract_version())')
$csc = "$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
Invoke-Checked $csc @('/nologo','/target:winexe','/platform:x64','/optimize+',
    "/win32icon:$repo\desktop\airlock.ico","/out:$out\AIRLOCK.exe","$PSScriptRoot\Launcher.cs")
Invoke-Checked $py @('-I','-B',"$PSScriptRoot\inventory.py",$payload,$out,$version,$pythonUri,$pythonHash,$innoUri,$innoHash)

$hash = (Get-FileHash -LiteralPath "$payload\payload.json").Hash.ToLowerInvariant()
$slot = 'r-' + $hash.Substring(0,24)
$required = (Get-ChildItem -LiteralPath $payload -File -Recurse | Measure-Object Length -Sum).Sum + 500MB
Invoke-Checked $iscc @('/Qp',"/DBuildOutput=$out","/DPayloadDir=$payload","/DReleaseId=$slot",
    "/DManifestHash=$hash","/DRequiredBytes=$required","$PSScriptRoot\AIRLOCK.iss")
$names = @("AIRLOCK-$version-x64-Setup.exe", 'AIRLOCK.exe', 'payload.json', 'airlock.cdx.json')
Copy-Item -LiteralPath "$payload\payload.json" -Destination "$out\payload.json"
$names | ForEach-Object {
    (Get-FileHash -LiteralPath "$out\$_").Hash.ToLowerInvariant() + "  $_"
} | Set-Content -Encoding ascii "$out\SHA256SUMS.txt"
Write-Output "Package: $out"
