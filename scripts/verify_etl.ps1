# Windows PowerShell 5.1. Uses the existing local .env and a disposable test database.
[CmdletBinding()]
param(
    [switch]$Full,
    [string]$Generated = 'data\generated',
    [string]$Raw = 'data\raw'
)
$ErrorActionPreference = 'Stop'
function Invoke-EtlNative {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) { throw "$Program failed with exit $exitCode" }
}

$root = Split-Path -Parent $PSScriptRoot
$oldPath = $env:PYTHONPATH
Push-Location $root
try {
    foreach ($file in @('AGENTS.md','backend\alembic.ini','data\manifests\B-small.json',
                         '.env','compose.yaml','frontend\package-lock.json')) {
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing $file" }
    }
    foreach ($program in @('docker','git','node','npm.cmd')) {
        Get-Command $program -ErrorAction Stop | Out-Null
    }
    $py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
    Invoke-EtlNative $py @('-c','import sys; sys.exit(int(sys.version_info[:2] != (3,12)))')
    Invoke-EtlNative 'node' @('-e','process.exit(Number(process.versions.node.split(String.fromCharCode(46))[0] !== String(24)))')
    Invoke-EtlNative $py @('-m','pip','install','-r','backend\requirements-etl.txt')
    Invoke-EtlNative $py @('-m','scripts.etl','--help')
    $profiles = @('small')
    if ($Full) { $profiles += 'full' }
    if (-not $PSBoundParameters.ContainsKey('Generated') -and
        -not (Test-Path -LiteralPath (Join-Path $Generated 'small\manifest.json'))) {
        $sets = @(Get-ChildItem -LiteralPath $Generated -Directory | Where-Object {
            (Test-Path -LiteralPath (Join-Path $_.FullName 'small\manifest.json')) -and
            ((-not $Full) -or (Test-Path -LiteralPath (Join-Path $_.FullName 'full\manifest.json')))
        })
        if ($sets.Count -ne 1) { throw 'Specify -Generated with one verified profile parent.' }
        $Generated = $sets[0].FullName
    }
    foreach ($name in $profiles) {
        $dir = Join-Path $Generated $name
        if (-not (Test-Path -LiteralPath (Join-Path $dir 'manifest.json'))) {
            throw "Missing $name manifest. Use -Generated to select the existing parent folder."
        }
        Invoke-EtlNative $py @('-m','scripts.etl','inspect',"B-$name",'--root',$dir) | Out-Null
    }
    if ($Full) {
        foreach ($name in @('A1','A2')) {
            $dir = Join-Path $Raw $name
            Invoke-EtlNative $py @('-m','scripts.etl','inspect',$name,'--root',$dir) | Out-Null
        }
    }
    # Includes Compose --quiet, up --wait, live migrations and full API, UI and Git checks.
    & (Join-Path $PSScriptRoot 'verify_database.ps1')
    $env:PYTHONPATH = "$root;$root\backend"
    $run = Join-Path 'data\profiles' ('etl-' + [guid]::NewGuid().ToString('N'))
    $params = @('backend\tests\verify_imports.py','--generated',$Generated,
                '--raw',$Raw,'--output',$run)
    if ($Full) { $params += '--full' }
    Invoke-EtlNative $py $params
    foreach ($file in Get-ChildItem -LiteralPath $run -Filter '*.json') {
        $summary = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
        $fields = @('release','status','read','outcomes','total_seconds','rows_per_second',
                    'database_bytes','inr','millipaise','persisted','replay')
        $summary | Select-Object -Property $fields | ConvertTo-Json -Depth 5
    }
    Write-Host "Verified. Local reports and plans in $run"
} finally {
    $env:PYTHONPATH = $oldPath
    Pop-Location
}
