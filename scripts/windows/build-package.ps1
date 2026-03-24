param(
    [switch]$SkipFrontend,
    [switch]$SkipPyInstaller
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$FrontendDir = Join-Path $Root "frontend"
$BackendDir = Join-Path $Root "backend"
$SpecPath = Join-Path $Root "installer\\windows\\gamerr.spec"

Write-Host "Building Gamerr package from $Root"

if (-not $SkipFrontend) {
    Write-Host "Building frontend"
    Push-Location $FrontendDir
    try {
        & "C:\Program Files\nodejs\npm.cmd" run build
    } finally {
        Pop-Location
    }
}

if (-not $SkipPyInstaller) {
    Write-Host "Building Windows executable"
    Push-Location $Root
    try {
        & "C:\Users\Edwar\AppData\Local\Programs\Python\Python312\python.exe" -m PyInstaller --noconfirm $SpecPath
    } finally {
        Pop-Location
    }
}

Write-Host "Build complete"
