param()

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$InstallerScript = Join-Path $Root "installer\\windows\\gamerr.iss"
$CandidateIsccPaths = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles}\Inno Setup 6\ISCC.exe",
    (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe")
)
$Iscc = $CandidateIsccPaths | Where-Object { Test-Path $_ } | Select-Object -First 1
$WinSW = Join-Path $Root "installer\\windows\\bin\\WinSW-x64.exe"
$PackagedExe = Join-Path $Root "dist\\Gamerr.exe"

if (-not $Iscc) {
    throw "Inno Setup compiler not found in standard install locations"
}

if (-not (Test-Path $PackagedExe)) {
    throw "Packaged executable not found at $PackagedExe. Run scripts/windows/build-package.ps1 first."
}

if (-not (Test-Path $WinSW)) {
    throw "WinSW wrapper not found at $WinSW. Place WinSW-x64.exe in installer/windows/bin before building the installer."
}

Push-Location $Root
try {
    & $Iscc $InstallerScript
} finally {
    Pop-Location
}
