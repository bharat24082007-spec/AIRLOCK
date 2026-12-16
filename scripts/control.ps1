# AIRLOCK CONTROL desktop entry point. No profile or Windows feature changes.
$ErrorActionPreference = 'Stop'
$runtime = Join-Path $env:LOCALAPPDATA 'AIRLOCK-Tools-v1\xray\Scripts\pythonw.exe'
$entry = Join-Path (Split-Path $PSScriptRoot -Parent) 'desktop\main.py'
if (!(Test-Path -LiteralPath $runtime -PathType Leaf)) {
    throw 'Desktop runtime missing. Run .\scripts\setup.ps1 and .\scripts\setup-xray.ps1.'
}
Start-Process -FilePath $runtime -ArgumentList @('-I', '-B', ('"' + $entry + '"')) -WindowStyle Hidden
