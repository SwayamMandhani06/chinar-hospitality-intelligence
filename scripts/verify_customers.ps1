# Windows PowerShell 5.1. No reference regeneration or reimport.
[CmdletBinding()]
param([switch]$Full,[switch]$Upgrade,[switch]$Install)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if ($root -ne 'D:\Projects\chinar-hospitality-intelligence' -or (Get-Location).Path -ne $root) {
    throw 'Run from the designated repository root.'
}
function Invoke-CustomerCheck {
    param([string]$Program,[string[]]$Arguments)
    & $Program @Arguments
    $code = $LASTEXITCODE
    if ($code -ne 0) { throw "$Program failed with exit $code" }
}
$previous = $env:PYTHONPATH
try {
    $py = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
    $env:PYTHONPATH = "$root;$root\backend"
    foreach ($tool in @('git','docker','node','npm.cmd')) {
        Get-Command $tool -ErrorAction Stop | Out-Null
    }
    Invoke-CustomerCheck $py @('-c','import sys; sys.exit(int(sys.version_info[:2] != (3,12) or not __debug__))')
    $compose = @('compose','-p','chinar-intelligence','-f','compose.yaml')
    Invoke-CustomerCheck 'docker' ($compose + @('config','--quiet'))
    $health = @(& docker @compose ps --format '{{.Health}}' postgres)
    if ($LASTEXITCODE -ne 0 -or $health.Count -ne 1 -or $health[0].Trim() -ne 'healthy') {
        throw 'Start the existing PostgreSQL service and wait for healthy status.'
    }
    if ($Install) {
        Invoke-CustomerCheck $py @('-m','pip','install','--only-binary=:all:','-r','backend/requirements-forecast.txt')
    }
    Invoke-CustomerCheck $py @('-c','import numpy,scipy,pandas,statsmodels,sklearn; print(numpy.__version__,scipy.__version__,pandas.__version__,statsmodels.__version__,sklearn.__version__)')
    Invoke-CustomerCheck $py @('-m','scripts.api_data')
    & (Join-Path $PSScriptRoot 'verify_database.ps1') -Existing
    if ($LASTEXITCODE -ne 0) { throw 'Regression checks failed.' }
    $options = @('-u','-m','scripts.customers')
    if ($Upgrade) { $options += '--upgrade' }
    if ($Full) { $options += '--full' }
    Invoke-CustomerCheck $py $options
    Invoke-CustomerCheck 'git' @('diff','--check')
    Invoke-CustomerCheck 'git' @('diff','--cached','--check')
    Write-Host 'Customer verification completed.'
} finally {
    $env:PYTHONPATH = $previous
}
