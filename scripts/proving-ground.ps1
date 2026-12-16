param(
    [Parameter(Mandatory)][string]$Output,
    [ValidateSet('core','files','receivers','isolation','overlap')][string]$Group = 'core',
    [string]$BenchPython,
    [string]$InterfaceAddress,
    [ValidateSet('clipboard','files')][string]$Overlap = 'clipboard',
    [ValidateSet('both','chrome','edge')][string]$Browser = 'both'
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$repo = Split-Path $PSScriptRoot -Parent
$managed = Join-Path $env:LOCALAPPDATA 'AIRLOCK-Tools-v1\xray\Scripts\python.exe'
$target = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Output)
if (Test-Path -LiteralPath $target) { throw 'Select a new private output directory for each attempt.' }
if ($Group -in @('files','receivers','overlap') -and !(Test-Path -LiteralPath $BenchPython -PathType Leaf)) {
    throw 'Specify the absolute file benchmark Python path.'
}
if ($Group -eq 'isolation' -and !$InterfaceAddress) {
    throw 'Provide an authorized private IPv4 address assigned to this workstation.'
}
New-Item -ItemType Directory -Path $target | Out-Null
$results = [System.Collections.Generic.List[object]]::new()

function Invoke-Check([string]$Name, [string]$Program, [string[]]$Arguments, [scriptblock]$Validate) {
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    $stdout = Join-Path $target "$Name.out.txt"
    & $Program @Arguments 1> $stdout 2> (Join-Path $target "$Name.err.txt")
    $code = $LASTEXITCODE
    $assessment = if ($code) { 'process-failed' } else { 'passed' }
    if (!$code -and $Validate) {
        try {
            $report = Get-Content -LiteralPath $stdout -Raw | ConvertFrom-Json -AsHashtable
            if (!(& $Validate $report)) { $assessment = 'benchmark-failed' }
        } catch { $assessment = 'invalid-metrics' }
    }
    $results.Add([ordered]@{ check = $Name; seconds = [Math]::Round($timer.Elapsed.TotalSeconds, 3)
        exit = $code; assessment = $assessment })
    $results.ToArray() | ConvertTo-Json -AsArray | Set-Content -Encoding utf8 (Join-Path $target 'attempt.json')
    Write-Output "$Name exit=$code assessment=$assessment"
    if ($assessment -ne 'passed') { Write-Warning "$Name failed. See this attempt's retained output." }
}

Push-Location $repo
try {
    git rev-parse HEAD | Set-Content -Encoding utf8 (Join-Path $target 'source.txt')
    git status --porcelain | Set-Content -Encoding utf8 (Join-Path $target 'worktree.txt')
    switch ($Group) {
        'core' {
            Invoke-Check 'build' 'npm.cmd' @('run','build')
            Invoke-Check 'units' 'npm.cmd' @('test')
            Invoke-Check 'clipboard' 'npm.cmd' @('run','test:browser')
            Invoke-Check 'bench' 'npm.cmd' @('run','bench')
            Invoke-Check 'desktop-ipc' $managed @('-I','-B','tests/desktop_ipc.py')
            Invoke-Check 'desktop' $managed @('-I','-B','tests/desktop_e2e.py',(Join-Path $target 'desktop'))
            Invoke-Check 'native' 'python' @('-I','-B','tests/protocol.py')
            Invoke-Check 'connection' 'node' @('tests/connection.mjs')
            Invoke-Check 'browser-vault' 'node' @('tests/vault.mjs')
            Invoke-Check 'xray-checks' $managed @('-I','-B','tests/xray_checks.py')
            Invoke-Check 'purify-checks' $managed @('-I','-B','tests/purify_checks.py')
            Invoke-Check 'gateway-checks' $managed @('-I','-B','tests/gateway_checks.py')
            Invoke-Check 'xray-ui' $managed @('-I','-B','tests/xray_ui.py')
            Invoke-Check 'purify-ui' $managed @('-I','-B','tests/purify_ui.py')
            Invoke-Check 'vault-benchmark' 'python' @('-I','-B','benchmarks/vault10.py')
        }
        'files' {
            $corpus = Join-Path $target 'xray'
            $sources = Join-Path $target 'purify'
            $exports = Join-Path $target 'exports'
            Invoke-Check 'generate-xray' $BenchPython @('-I','-B','benchmarks/file_cases.py',$corpus)
            Invoke-Check 'xray' $managed @('-I','-B','benchmarks/files.py',$corpus) {
                param($report)
                $report.total -eq 211 -and $null -ne $report.misses -and !$report.misses.Count
            }
            Invoke-Check 'generate-purify' $BenchPython @('-I','-B','benchmarks/purify_cases.py',$sources)
            Invoke-Check 'purify' $managed @('-I','-B','benchmarks/purify_run.py',$sources,$exports) {
                param($report)
                $report.cases -eq 258 -and $null -ne $report.unexpected -and !$report.unexpected.Count
            }
            Invoke-Check 'reopen' $BenchPython @('-I','-B','benchmarks/fidelity.py',$sources,$exports) {
                param($report)
                $report.checks.matching_receipts -eq 242 -and $null -ne $report.failures -and !$report.failures.Count
            }
        }
        'receivers' {
            $corpus = Join-Path $target 'corpus'
            $fixtures = Join-Path $target 'image'
            Invoke-Check 'generate' $BenchPython @('-I','-B','benchmarks/file_cases.py',$corpus)
            Invoke-Check 'receiver-image' $managed @('-I','-B','benchmarks/upload_fixtures.py',$fixtures)
            $env:AIRLOCK_UPLOAD_CORPUS = $corpus
            $env:AIRLOCK_UPLOAD_FIXTURES = $fixtures
            $env:AIRLOCK_UPLOAD_BATCHES = '20'
            $flags = @('tests/installed.mjs','--uploads','--windows-dialog','--edge-dialog')
            if ($Browser -eq 'chrome') { $flags += '--chrome-only' }
            if ($Browser -eq 'edge') { $flags += '--edge-only' }
            Invoke-Check 'receivers' 'node' $flags
        }
        'isolation' { Invoke-Check 'access' $managed @('-I','-B','tests/isolation.py',$InterfaceAddress,'--access-only') }
        'overlap' {
            Invoke-Check 'overlap' $BenchPython @('-I','-B','benchmarks/fortress_overlap.py',
                $managed,(Join-Path $target 'measurements'),$Overlap)
        }
    }
} finally {
    Pop-Location
}
if ($results.Where({ $_.assessment -ne 'passed' }).Count) { exit 1 }
