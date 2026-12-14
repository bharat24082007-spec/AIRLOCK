$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
python -I -B "$repo\scripts\airlock.py" xray
if ($LASTEXITCODE) {throw 'File X-Ray could not start. Verify setup-xray.ps1.'}
