# Windows PowerShell 5.1. Never reimport a reference or reset a database.
[CmdletBinding()]
param([switch]$Full,[switch]$InitializeWorkspace,[switch]$SourceOnly)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if ($root -ne 'D:\Projects\chinar-hospitality-intelligence' -or (Get-Location).Path -ne $root) {
    throw 'Run from the designated project root'
}
if ($SourceOnly -and $InitializeWorkspace) { throw 'SourceOnly cannot initialize' }
$previous = $env:PYTHONPATH
function Invoke-OperationsCheck {
    param([string]$Executable,[string[]]$Arguments)
    & $Executable @Arguments
    $result = $LASTEXITCODE
    if ($result -ne 0) { throw "$Executable failed with exit $result" }
}
try {
    foreach ($file in @('.env','compose.yaml','AGENTS.md','backend\alembic.ini',
            'scripts\operations_reference.py','scripts\verify_operations.py',
            'backend\tests\test_operations_db.py','scripts\verify_database.ps1')) {
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing $file" }
    }
    $py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
    $env:PYTHONPATH = "$root;$root\backend"
    Invoke-OperationsCheck $py @('-c','import sys,psycopg,fastapi,alembic,sqlalchemy; sys.exit(int(sys.version_info[:2] != (3,12) or not __debug__))')
    $options = @('-u','-m','scripts.verify_operations')
    if ($Full) { $options += '--full' }
    if ($SourceOnly) {
        Invoke-OperationsCheck $py ($options + @('--source-only'))
        Write-Host 'Source controls only. Live checks remain pending.'
        return
    }
    foreach ($tool in @('docker','git','node','npm.cmd')) {
        Get-Command $tool -ErrorAction Stop | Out-Null
    }
    $compose = @('compose','-p','chinar-intelligence','-f','compose.yaml')
    Invoke-OperationsCheck 'docker' ($compose + @('config','--quiet'))
    $health = @(& docker @compose ps --format '{{.Health}}' postgres)
    if ($LASTEXITCODE -ne 0 -or $health.Count -ne 1 -or $health[0].Trim() -ne 'healthy') {
        throw 'Start the existing Chinar PostgreSQL service and wait for healthy status.'
    }
    Invoke-OperationsCheck $py @('-m','scripts.api_data')
    # Includes pip, exact CI lint, migration cycle, all tests, web build and live Chrome.
    & (Join-Path $PSScriptRoot 'verify_database.ps1') -Existing
    if ($LASTEXITCODE -ne 0) { throw 'Regression verification failed' }
    if ($InitializeWorkspace) {
        Invoke-OperationsCheck $py @('-m','scripts.verify_operations','--preflight')
        Write-Host 'Applying the forward migration and seeding only B-work if missing.'
        Invoke-OperationsCheck $py @('-m','scripts.api_data','--initialize','B-work')
    }
    Invoke-OperationsCheck $py $options
    Invoke-OperationsCheck 'git' @('diff','--check')
    Invoke-OperationsCheck 'git' @('diff','--cached','--check')
    Write-Host 'Operational verification completed.'
} finally {
    $env:PYTHONPATH = $previous
}
