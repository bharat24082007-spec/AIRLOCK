# Install per-user detector dependencies only. Never changes browser registration.
$ErrorActionPreference = "Stop"
$root = Join-Path $env:LOCALAPPDATA "AIRLOCK-Tools-v1"
$repo = Split-Path $PSScriptRoot -Parent

function Invoke-AirlockTool([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Tool failed: $Program ($LASTEXITCODE)" }
}

function Get-AirlockArchive([string]$Uri, [string]$Output, [string]$Sha) {
    if (-not (Test-Path -LiteralPath $Output)) {
        Invoke-WebRequest -Uri $Uri -OutFile $Output -UseBasicParsing
    }
    if ((Get-FileHash -LiteralPath $Output -Algorithm SHA256).Hash -ne $Sha) {
        throw "Archive integrity failure: $Output"
    }
}

New-Item -ItemType Directory -Force -Path $root | Out-Null
if ((Get-Item -LiteralPath $root -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
    throw 'AIRLOCK tool directory is redirected.'
}
$bootstrap = Join-Path $root 'bootstrap'
$uv = Join-Path $bootstrap 'Scripts\uv.exe'
if (-not (Test-Path -LiteralPath $uv)) {
    Invoke-AirlockTool 'python' @('-I','-m','venv',$bootstrap)
    Invoke-AirlockTool "$bootstrap\Scripts\python.exe" @('-I','-m','pip','install','uv==0.13.15')
}
$py = Join-Path $root 'runtime\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $py)) {
    Invoke-AirlockTool $uv @('venv','--python','3.12.16','--managed-python',"$root\runtime")
}
Invoke-AirlockTool $uv @('pip','install','--python',$py,'--require-hashes','--only-binary',':all:','-r',"$repo\requirements.lock")
$wheel = 'en_core_web_sm-3.8.0-py3-none-any.whl'
Get-AirlockArchive "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/$wheel" "$root\$wheel" '1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85'
Invoke-AirlockTool $uv @('pip','install','--python',$py,'--no-deps',"$root\$wheel")
Invoke-AirlockTool $uv @('pip','check','--python',$py)

$go = Join-Path $root 'go\bin\go.exe'
if (-not (Test-Path -LiteralPath $go)) {
    Get-AirlockArchive 'https://go.dev/dl/go1.27.5.windows-amd64.zip' "$root\go.zip" 'd32fac0b088b92c35df5c230fd5e8a71f3b68c5196c5c53dd349cbcb989e1847'
    Expand-Archive -LiteralPath "$root\go.zip" -DestinationPath $root
}
if ((& $go version) -ne 'go version go1.27.5 windows/amd64') {throw 'Unexpected Go compiler'}
$oldCGO = $env:CGO_ENABLED
$oldToolchain = $env:GOTOOLCHAIN
Push-Location "$repo\native"
try {
    $env:CGO_ENABLED = '0'
    $env:GOTOOLCHAIN = 'local'
    Invoke-AirlockTool $go @('mod','download')
    Invoke-AirlockTool $go @('mod','verify')
    Invoke-AirlockTool $go @('build','-trimpath','-buildvcs=false','-mod=readonly','-o',"$root\bridge8.exe",'.')
    Invoke-AirlockTool $go @('build','-trimpath','-buildvcs=false','-mod=readonly',
        '-ldflags=-X=github.com/zricethezav/gitleaks/v8/version.Version=8.30.1',
        '-o',"$root\gitleaks-cli.exe",'github.com/zricethezav/gitleaks/v8')
    $module = & $go list -m -f '{{.Dir}}' github.com/zricethezav/gitleaks/v8
    if ($LASTEXITCODE) {throw 'Gitleaks module not found'}
    # Go module cache files can carry the read-only attribute into a copy.
    $license = Join-Path $root 'gitleaks.LICENSE'
    if (-not (Test-Path -LiteralPath $license)) {
        Copy-Item -LiteralPath "$module\LICENSE" -Destination $license
    }
    if ((Get-FileHash -LiteralPath "$module\LICENSE").Hash -ne (Get-FileHash -LiteralPath $license).Hash) {
        throw 'The installed Gitleaks notice differs from the pinned module'
    }
} finally {
    $env:CGO_ENABLED = $oldCGO
    $env:GOTOOLCHAIN = $oldToolchain
    Pop-Location
}
Write-Output 'Detector dependencies prepared. Run .\scripts\setup-xray.ps1 to verify and activate all worker images.'
