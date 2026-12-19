# Windows PowerShell 5.1. Verification never writes business data to chinar_dev.
[CmdletBinding()]
param([ValidateSet('Verify','PublicCheck','Small','Full','A1','A2')][string]$Mode='Verify')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$previousPath = $env:PYTHONPATH
Push-Location $root
try {
    if ((Get-Location).Path -ne 'D:\Projects\chinar-hospitality-intelligence') {
        throw 'Unexpected Chinar workspace'
    }
    foreach ($file in @('AGENTS.md','.env','compose.yaml','backend\alembic.ini',
                         'frontend\package-lock.json','backend\tests\test_resources.py')) {
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing $file" }
    }
    $py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
    $env:PYTHONPATH = "$root;$root\backend"
    & $py -c 'import sys,defusedxml,fastapi,psycopg,sqlalchemy; sys.exit(int(sys.version_info[:2] != (3,12)))'
    if ($LASTEXITCODE -ne 0) { throw 'Check Python 3.12 and requirements-etl.txt' }
    if ($Mode -eq 'Verify') {
        & (Join-Path $PSScriptRoot 'verify_database.ps1')
        & $py -m scripts.api_data
    } elseif ($Mode -eq 'PublicCheck') {
        $compose = @('compose','-p','chinar-intelligence','-f','compose.yaml')
        & docker @compose config --quiet
        if ($LASTEXITCODE -ne 0) { throw 'Compose configuration failed' }
        & docker @compose up -d --wait postgres
        if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL startup failed' }
        Push-Location backend
        try {
            & $py -m ruff check . ../scripts
            if ($LASTEXITCODE -ne 0) { throw 'Ruff failed' }
            & $py -m pytest -q --capture=tee-sys --tb=short -x -rA `
                tests/test_etl_db.py::test_public_fixture_validation `
                tests/test_etl_db.py::test_isolated_public_observations `
                tests/test_etl_db.py::test_live_public_import_boundary
            if ($LASTEXITCODE -ne 0) { throw 'Targeted public-source regression failed' }
        } finally {
            Pop-Location
        }
        & git diff --check
        if ($LASTEXITCODE -ne 0) { throw 'Git whitespace check failed' }
        & git diff --cached --check
    } else {
        $release = @{Small='B-small'; Full='B-full'; A1='A1'; A2='A2'}[$Mode]
        & $py -m scripts.api_data --initialize $release
    }
    if ($LASTEXITCODE -ne 0) { throw "API verification or initialization failed ($LASTEXITCODE)" }
    Write-Host "Chinar API $Mode completed successfully."
} finally {
    $env:PYTHONPATH = $previousPath
    Pop-Location
}
