# Run in normal Windows PowerShell with Docker Desktop running and 3001/8001 free.
param([switch]$Existing)
$ErrorActionPreference = 'Stop'
function Invoke-ChinarCheck {
    param([string]$Program, [string[]]$Parameters)
    & $Program @Parameters
    $code = $LASTEXITCODE
    Write-Host "$Program $($Parameters -join ' ') -> exit $code"
    if ($code -ne 0) { throw "Check failed with exit $code" }
}

Push-Location (Split-Path -Parent $PSScriptRoot)
$previousChannel = $env:PLAYWRIGHT_CHANNEL
try {
    $py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
    $compose = @('compose','-p','chinar-intelligence','-f','compose.yaml')
    Invoke-ChinarCheck 'docker' ($compose + @('config','--quiet'))
    if (-not $Existing) {
        Invoke-ChinarCheck 'docker' ($compose + @('up','-d','--wait','postgres'))
    }
    Invoke-ChinarCheck 'docker' ($compose + @('ps','postgres'))
    Invoke-ChinarCheck $py @('-m','pip','check')
    Push-Location backend
    try {
        Invoke-ChinarCheck $py @('-m','ruff','check','.','../scripts')
        Invoke-ChinarCheck $py @('-m','alembic','heads')
        Invoke-ChinarCheck $py @('-m','pytest','-q','--capture=tee-sys','--tb=short','-x')
    } finally {
        Pop-Location
    }
    foreach ($task in @('lint','typecheck','test','build')) {
        Invoke-ChinarCheck 'npm.cmd' @('--prefix','frontend','run',$task)
    }
    $env:PLAYWRIGHT_CHANNEL = 'chrome'
    Invoke-ChinarCheck $py @('scripts\check_stack.py','--launch','--verify-only')
    Invoke-ChinarCheck 'git' @('diff','--check')
    Invoke-ChinarCheck 'git' @('diff','--cached','--check')
    Invoke-ChinarCheck 'git' @('status','-sb','-uall')
} finally {
    $env:PLAYWRIGHT_CHANNEL = $previousChannel
    Pop-Location
}
