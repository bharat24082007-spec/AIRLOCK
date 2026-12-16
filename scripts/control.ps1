# AIRLOCK CONTROL desktop entry point. No profile or Windows feature changes.
$ErrorActionPreference = 'Stop'
$tools = Join-Path $env:LOCALAPPDATA 'AIRLOCK-Tools-v1'
$runtime = Join-Path $tools 'xray\Scripts\pythonw.exe'
$entry = Join-Path (Split-Path $PSScriptRoot -Parent) 'desktop\main.py'
$generation = Join-Path $tools 'runtime.current.json'
if (!(Test-Path -LiteralPath $runtime -PathType Leaf) -or !(Test-Path -LiteralPath $generation -PathType Leaf)) {
    throw 'Desktop runtime generation missing. Run .\scripts\setup.ps1 and .\scripts\setup-xray.ps1.'
}
foreach ($component in @($tools, (Join-Path $tools 'xray'), (Split-Path $runtime -Parent), $runtime, $generation)) {
    if ((Get-Item -LiteralPath $component -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'Desktop runtime path is redirected. Review the AIRLOCK runtime installation.'
    }
}
Start-Process -FilePath $runtime -ArgumentList @('-I', '-B', ('"' + $entry + '"')) -WindowStyle Hidden
