# Windows Installer Plan

## Target Layout

- Binaries: `C:\Program Files\Gamerr`
- Mutable data: `C:\ProgramData\Gamerr`
- Config: `C:\ProgramData\Gamerr\config.yaml`
- Logs: `C:\ProgramData\Gamerr\logs`
- SQLite DB: `C:\ProgramData\Gamerr\gamerr.db`

## Delivery Artifacts

- `Gamerr.exe` built with PyInstaller
- `WinSW-x64.exe` service wrapper
- `GamerrService.xml` WinSW service definition
- `Gamerr-Setup.exe` built with Inno Setup

## Install Modes

- System tray application
- Windows service

## Next Steps

1. Bundle `WinSW-x64.exe` into `installer/windows/bin`.
2. Validate service install, start, stop, upgrade, and uninstall on a clean Windows VM.
3. Add signing/version metadata to installer outputs.
4. Add an installer choice for custom port and advanced config editing.

## Build Commands

- Frontend + executable: `scripts/windows/build-package.ps1`
- Installer: `scripts/windows/build-installer.ps1`

## Current Service Flow

- Installer always runs `Gamerr.exe --init-runtime` to create `ProgramData` directories and a default config.
- Tray installs launch `Gamerr.exe --tray`.
- Service installs copy `WinSW-x64.exe`, install `GamerrService.xml`, and start the `Gamerr` Windows service.
- Upgrade and uninstall paths stop and uninstall any existing `Gamerr` service before replacing files.
