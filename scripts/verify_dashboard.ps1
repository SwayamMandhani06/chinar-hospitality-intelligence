# Windows PowerShell 5.1. Run from the project root with Docker Desktop running.
[CmdletBinding()]
param([switch]$Serve)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if ($root -ne 'D:\Projects\chinar-hospitality-intelligence' -or (Get-Location).Path -ne $root) {
    throw 'Run from the designated project root.'
}
function Invoke-DashboardCheck {
    param([string]$File, [string[]]$Arguments)
    & $File @Arguments
    $code = $LASTEXITCODE
    Write-Host "$File exit $code"
    if ($code -ne 0) { throw "Dashboard check failed with exit $code" }
}
$prior = @($env:PYTHONPATH, $env:PLAYWRIGHT_CHANNEL, $env:DASHBOARD_SERVE)
try {
    $py = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
    $env:PYTHONPATH = "$root;$root\backend;$root\backend\tests"
    $env:PLAYWRIGHT_CHANNEL = 'chrome'
    $env:DASHBOARD_SERVE = '0'
    foreach ($port in @(3001, 8001)) {
        $listeners = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
        foreach ($conn in $listeners) {
            $owner = Get-CimInstance Win32_Process -Filter "ProcessId = $($conn.OwningProcess)" -ErrorAction SilentlyContinue
            $cmd = if ($owner) { [string]$owner.CommandLine } else { '' }
            $pname = if ($owner) { [string]$owner.Name } else { 'unknown' }
            if ($cmd -and ($cmd -like '*chinar-hospitality-intelligence*' -or $cmd -like '*next*start*3001*' -or $cmd -like '*uvicorn*8001*')) {
                Write-Host "Stopping orphaned workspace process on port $port (PID $($conn.OwningProcess), $pname)."
                Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
                Start-Sleep -Milliseconds 500
            } else {
                throw "Cannot reserve local port $port. In use by PID $($conn.OwningProcess) ($pname): $cmd"
            }
        }
        $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $port)
        try {
            $listener.ExclusiveAddressUse = $true
            $listener.Start()
        } catch {
            throw "Cannot reserve local port $port ($($_.Exception.Message)). Check for running services or Windows excluded port ranges."
        } finally { $listener.Stop() }
    }
    $compose = @('compose','-p','chinar-intelligence','-f','compose.yaml')
    Invoke-DashboardCheck 'docker' ($compose + @('config','--quiet'))
    $health = @(& docker @compose ps --format '{{.Health}}' postgres)
    if ($LASTEXITCODE -ne 0 -or $health.Count -ne 1 -or $health[0].Trim() -ne 'healthy') {
        throw 'Expected the existing healthy PostgreSQL service. No database was created or reset.'
    }
    if ($Serve) {
        $env:DASHBOARD_SERVE = '1'
    } else {
        Invoke-DashboardCheck $py @('-m','scripts.api_data')
        & (Join-Path $PSScriptRoot 'verify_database.ps1') -Existing
        if ($LASTEXITCODE -ne 0) { throw 'Regression verification failed.' }
        Invoke-DashboardCheck 'npm.cmd' @('--prefix','frontend','ls','--depth=0')
    }
    Invoke-DashboardCheck $py @('-m','scripts.verify_dashboard')
    if (-not $Serve) {
        Invoke-DashboardCheck 'git' @('diff','--check')
        Write-Host 'Review the local screenshots in artifacts/dashboard before acceptance.'
    }
} finally {
    $env:PYTHONPATH = $prior[0]
    $env:PLAYWRIGHT_CHANNEL = $prior[1]
    $env:DASHBOARD_SERVE = $prior[2]
}
