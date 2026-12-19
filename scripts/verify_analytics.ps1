# Windows PowerShell 5.1. The default mode never imports development data.
[CmdletBinding()]
param([switch]$Full,[switch]$InitializeMissing,[switch]$Resume)
$ErrorActionPreference = 'Stop'
if ($Resume -and $InitializeMissing) { throw 'Resume never initializes releases' }
$root = Split-Path -Parent $PSScriptRoot
if ($root -ne 'D:\Projects\chinar-hospitality-intelligence' -or (Get-Location).Path -ne $root) {
    throw 'Run from the designated Chinar project root'
}
$previous = $env:PYTHONPATH
try {
    foreach ($file in @('.env','AGENTS.md','compose.yaml','backend\alembic.ini',
                         'frontend\package-lock.json','backend\tests\test_analytics_db.py',
                         'scripts\verify_analytics.py','scripts\analytics_reference.py')) {
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing $file" }
    }
    $py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
    $env:PYTHONPATH = "$root;$root\backend"
    & $py -c 'import sys,fastapi,sqlalchemy,psycopg,defusedxml; sys.exit(int(sys.version_info[:2] != (3,12) or not __debug__))'
    if ($LASTEXITCODE -ne 0) { throw 'Use Python 3.12 and the pinned requirements with assertions enabled' }
    # Includes Compose, pip check, CI Ruff, migrations, full pytest, frontend, Chrome and Git checks.
    if (-not $Resume) {
        & (Join-Path $PSScriptRoot 'verify_database.ps1')
        if ($LASTEXITCODE -ne 0) { throw 'Regression failure' }
    }
    $options = @('-u','-m','scripts.verify_analytics')
    if ($Full -or $Resume) { $options += '--full' }
    if ($InitializeMissing) {
        # Check local target, schema, registrations and prior receipts before any provisioning.
        & $py -m scripts.api_data
        if ($LASTEXITCODE -ne 0) { throw 'Development target or state check failed' }
        $compose = @('compose','-p','chinar-intelligence','-f','compose.yaml','exec')
        $psql = @('postgres','psql','-X','-v','ON_ERROR_STOP=1','-U','postgres','-d','chinar_dev')
        $query = @'
SELECT count(*) FROM pg_roles WHERE rolname IN ('chinar_owner','chinar_reader')
UNION ALL SELECT count(*) FROM pg_tables WHERE schemaname='public'
'@
        $state = @(& docker @compose -T @psql -At -c $query)
        if ($LASTEXITCODE -ne 0 -or $state.Count -ne 2) { throw 'Role inspection failed' }
        if ($state[0] -eq '0' -and $state[1] -eq '0') {
            Write-Host 'Fresh chinar_dev. Set a dedicated new chinar_owner password and retain it for the importer.'
            $create = @'
CREATE ROLE chinar_owner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE ROLE chinar_reader NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
GRANT CONNECT ON DATABASE chinar_dev TO chinar_owner;
GRANT CREATE ON SCHEMA public TO chinar_owner;
'@
            & docker @compose @psql -1 -c $create -c '\password chinar_owner'
            if ($LASTEXITCODE -ne 0) { throw 'New development role setup failed' }
        } elseif ($state[0] -ne '2') {
            throw 'Partial role setup. Check existing roles using docs/TESTING.md before proceeding.'
        }
        $options += '--initialize-missing'
    }
    & $py @options
    if ($LASTEXITCODE -ne 0) { throw 'Analytics verification failed' }
    & git diff --check
    if ($LASTEXITCODE -ne 0) { throw 'Working tree whitespace check failed' }
    & git diff --cached --check
    if ($LASTEXITCODE -ne 0) { throw 'Staged whitespace check failed' }
    Write-Host 'Analytics verification completed successfully.'
} finally {
    $env:PYTHONPATH = $previous
}
