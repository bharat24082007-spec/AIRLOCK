# AIRLOCK File X-Ray. Run setup.ps1 first for the three local detectors.
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$root=Join-Path $env:LOCALAPPDATA 'AIRLOCK-Tools-v1'
$uv="$root\bootstrap\Scripts\uv.exe"
$py="$root\xray\Scripts\python.exe"
if (!(Test-Path -LiteralPath $uv)) { throw 'Run .\scripts\setup.ps1 first.' }
if (!(Test-Path -LiteralPath $py)) {
    & $uv venv --python 3.12.16 --managed-python "$root\xray"
    if ($LASTEXITCODE) {throw 'Cannot create the file runtime'}
}
& $uv pip install --python $py --require-hashes --only-binary :all: -r "$repo\files.lock"
if ($LASTEXITCODE) {throw 'File runtime installation failed'}
& $uv pip check --python $py
if ($LASTEXITCODE) {throw 'File runtime dependency conflict'}
$model="$root\eng.traineddata"
if (!(Test-Path -LiteralPath $model)) {
    Invoke-WebRequest 'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/eng.traineddata' -OutFile $model
}
if ((Get-FileHash -LiteralPath $model).Hash -ne '7D4322BD2A7749724879683FC3912CB542F19906C83BCC1A52132556427170B2') {throw 'English model checksum failed'}
& $py -I -B -c "import tkinterdnd2,win32job,pikepdf,defusedxml,PIL,pypdfium2,tesserocr;print(tesserocr.tesseract_version())"
if ($LASTEXITCODE) {throw 'Parser import failed'}
& $py -I -B "$repo\scripts\stage.py" parsers
if ($LASTEXITCODE) {throw 'Cannot stage worker dependencies'}
Write-Output 'Ready to launch with .\scripts\xray.ps1'
