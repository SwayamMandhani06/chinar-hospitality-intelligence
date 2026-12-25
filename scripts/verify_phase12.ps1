# Consolidated Phase 12 Windows PowerShell 5.1 verification entry point.
# Preserves persistent chinar_dev data and uses disposable databases for mutating/restore checks.
[CmdletBinding()]
param(
    [switch]$SkipBrowser,
    [switch]$Benchmarks,
    [switch]$RehearseRestore
)
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
if ($root -ne 'D:\Projects\chinar-hospitality-intelligence' -or (Get-Location).Path -ne $root) {
    throw 'Run from D:\Projects\chinar-hospitality-intelligence.'
}

function Invoke-Phase12Step {
    param([string]$Label, [string]$Program, [string[]]$Arguments)
    Write-Host "`n=== $Label ==="
    & $Program @Arguments
    $code = $LASTEXITCODE
    if ($code -ne 0) {
        throw "Step '$Label' failed with exit code $code"
    }
    Write-Host "PASS: $Label (exit 0)"
}

$py = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
$prior = @($env:PYTHONPATH, $env:PLAYWRIGHT_CHANNEL, $env:DASHBOARD_SERVE)

try {
    $env:PYTHONPATH = "$root;$root\backend;$root\backend\tests"
    $env:PLAYWRIGHT_CHANNEL = 'chrome'
    $env:DASHBOARD_SERVE = '0'

    # 1. Verify prerequisites and free loopback service ports
    Invoke-Phase12Step 'Docker Compose config' 'docker' @('compose', '-p', 'chinar-intelligence', '-f', 'compose.yaml', 'config', '--quiet')
    $health = @(& docker compose -p chinar-intelligence -f compose.yaml ps --format '{{.Health}}' postgres)
    if ($LASTEXITCODE -ne 0 -or $health.Count -ne 1 -or $health[0].Trim() -ne 'healthy') {
        throw 'PostgreSQL container must be running and healthy on 127.0.0.1:5433.'
    }
    foreach ($port in @(3001, 8001)) {
        $listeners = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
        if ($listeners.Count -gt 0) {
            throw "Port $port is occupied (PID $($listeners[0].OwningProcess)). Stop conflicting processes before verification."
        }
    }

    # 2. Verify persisted datasets & migration state before suite execution
    Invoke-Phase12Step 'Inspect persisted chinar_dev baseline' $py @('-m', 'scripts.api_data')

    # 3. Full backend, Power BI PBIP, security, frontend, build, stack outage/recovery check
    & (Join-Path $PSScriptRoot 'verify_database.ps1') -Existing
    if ($LASTEXITCODE -ne 0) {
        throw "verify_database.ps1 failed with exit code $LASTEXITCODE"
    }

    # 4. Persistent + disposable Playwright E2E journeys and baseline preservation check
    if (-not $SkipBrowser) {
        Invoke-Phase12Step 'Playwright E2E (persistent + disposable + exports)' $py @('-m', 'scripts.verify_dashboard')
    } else {
        Write-Host "`nSKIPPED: Browser E2E suite (-SkipBrowser)"
    }

    # 5. Optional read-only performance benchmark sweep (sequential, Overview 9-parallel, N=4/8/16)
    if ($Benchmarks) {
        Invoke-Phase12Step 'Read-only B-chinar concurrency & latency probe' $py @(
            '-c',
            @"
import hashlib, math, secrets, socket, statistics, threading, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import uvicorn
from app.config import Settings
from app.etl.source import catalogue
from app.main import create_app

token = secrets.token_hex(24)
cfg = Settings(app_env='development', operator_sha256=hashlib.sha256(token.encode()).hexdigest(), operator_releases=['B-chinar'])
app = create_app(cfg)
sock = socket.socket(); sock.bind(('127.0.0.1', 8025))
srv = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level='warning'))
th = threading.Thread(target=srv.run, kwargs={'sockets': [sock]}, daemon=True); th.start()
while th.is_alive() and not srv.started: time.sleep(0.05)
DS = catalogue('B-chinar').scope
HDR = {'Authorization': f'Bearer {token}'}
def get(p):
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:8025/api/v1{p}', headers=HDR), timeout=30) as r:
            r.read(); return r.status, (time.perf_counter() - t0) * 1000
    except urllib.error.HTTPError as e:
        return e.code, (time.perf_counter() - t0) * 1000
try:
    mix = [
        f'/datasets/{DS}/overview?start=2025-12-01&end=2026-12-01',
        f'/datasets/{DS}/profitability?start=2025-12-01&end=2026-12-01&group=total',
        f'/datasets/{DS}/inventory/reorder?as_of=2026-11-30',
        f'/datasets/{DS}/waste/analysis?start=2025-12-01&end=2026-12-01&grain=month',
    ]
    for n in (4, 8, 16):
        t0 = time.perf_counter()
        with ThreadPoolExecutor(n) as pool:
            out = list(pool.map(get, [mix[i % len(mix)] for i in range(n)]))
        errs = sum(1 for st, _ in out if st != 200)
        lat = sorted(ms for _, ms in out)
        p95 = lat[max(0, math.ceil(0.95 * len(lat)) - 1)]
        print(f'BENCH N={n}: wall={(time.perf_counter()-t0)*1000:.1f}ms, median={statistics.median(lat):.1f}ms, p95={p95:.1f}ms, errors={errs}')
        assert errs == 0, f'Unexpected errors at N={n}: {out}'
finally:
    srv.should_exit = True; th.join(5); sock.close()
"@
        )
    }

    # 6. Optional isolated pg_dump / pg_restore verification
    if ($RehearseRestore) {
        Write-Host "`n=== Isolated PostgreSQL Backup & Restore Rehearsal ==="
        $tag = ([guid]::NewGuid().ToString('N')).Substring(0, 12)
        $restoreDb = "chinar_restore_$tag"
        $dumpFile = "/tmp/$restoreDb.dump"
        & $py -c @"
import subprocess, time
import psycopg
from dotenv import dotenv_values
from app.config import Settings
s = Settings(); pw = dotenv_values('.env')['POSTGRES_PASSWORD']
def pg(args, check=True):
    return subprocess.run(['docker', 'exec', '-e', f'PGPASSWORD={pw}', 'chinar-intelligence-postgres-1', *args], check=check, capture_output=True, text=True)
try:
    t0 = time.perf_counter()
    pg(['pg_dump', '-U', 'postgres', '-d', 'chinar_dev', '-Fc', '-f', '$dumpFile'])
    with psycopg.connect(host=s.db_host, port=s.db_port, user='postgres', password=pw, dbname='chinar_dev', autocommit=True) as a:
        a.execute('CREATE DATABASE $restoreDb TEMPLATE template0')
    with psycopg.connect(host=s.db_host, port=s.db_port, user='postgres', password=pw, dbname='$restoreDb', autocommit=True) as rc:
        rc.execute('REVOKE ALL ON DATABASE $restoreDb FROM PUBLIC')
        rc.execute('GRANT CONNECT ON DATABASE $restoreDb TO chinar_app, chinar_reader')
    pg(['pg_restore', '-U', 'postgres', '-d', '$restoreDb', '--exit-on-error', '$dumpFile'])
    with psycopg.connect(host=s.db_host, port=s.db_port, user=s.db_user, password=s.db_password.get_secret_value(), dbname='$restoreDb') as c:
        c.execute(\"SELECT set_config('chinar.dataset_id', 'B-chinar-513d6eeeaacf52', true)\")
        orders, rev = c.execute('SELECT completed_orders, net_revenue_inr FROM v_bi_reconciliation_summary').fetchone()
        assert orders == 19963 and str(rev).startswith('39338677.75')
    print(f'RESTORE_VERIFIED in {time.perf_counter()-t0:.1f}s (orders={orders}, net_revenue={rev})')
finally:
    pg(['rm', '-f', '$dumpFile'], check=False)
    with psycopg.connect(host=s.db_host, port=s.db_port, user='postgres', password=pw, dbname='chinar_dev', autocommit=True) as a:
        a.execute('DROP DATABASE IF EXISTS $restoreDb')
"@
        if ($LASTEXITCODE -ne 0) { throw 'Backup & restore rehearsal failed.' }
    }

    # 7. Final workspace integrity and whitespace check
    Invoke-Phase12Step 'Confirm persisted chinar_dev unchanged' $py @('-m', 'scripts.api_data')
    Invoke-Phase12Step 'Git working tree whitespace check' 'git' @('diff', '--check')
    Invoke-Phase12Step 'Git staged whitespace check' 'git' @('diff', '--cached', '--check')
    Write-Host "`nPHASE 12 VERIFICATION COMPLETE (exit 0)."
}
finally {
    $env:PYTHONPATH = $prior[0]
    $env:PLAYWRIGHT_CHANNEL = $prior[1]
    $env:DASHBOARD_SERVE = $prior[2]
}
