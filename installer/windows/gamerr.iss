#define MyAppName "Gamerr"
#define MyAppPublisher "Gamerr"
#define MyAppURL "https://example.invalid/gamerr"
#define MyAppExeName "Gamerr.exe"
#define MyServiceWrapperSource "WinSW-x64.exe"
#define MyServiceExeName "GamerrService.exe"
#define MyServiceName "Gamerr"

[Setup]
AppId={{F4DE4BE0-0A82-4A0E-AB24-9E07CA2D4A34}
AppName={#MyAppName}
AppVersion=0.1.0
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
DefaultDirName={autopf}\Gamerr
DefaultGroupName=Gamerr
DisableProgramGroupPage=yes
OutputDir=dist\installer
OutputBaseFilename=Gamerr-Setup
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "tray"; Description: "Install as system tray application (Recommended)"; Flags: checkedonce
Name: "service"; Description: "Install as Windows Service"
Name: "launchbrowser"; Description: "Launch browser after install"; Flags: checkedonce

[Dirs]
Name: "{commonappdata}\Gamerr"
Name: "{commonappdata}\Gamerr\logs"

[Files]
Source: "..\..\dist\Gamerr.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\installer\windows\GamerrService.xml"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\installer\windows\bin\{#MyServiceWrapperSource}"; DestDir: "{app}"; DestName: "{#MyServiceExeName}"; Flags: ignoreversion; Tasks: service

[Icons]
Name: "{group}\Gamerr"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--tray"
Name: "{group}\Open Gamerr"; Filename: "http://localhost:8080"
Name: "{group}\Edit Config"; Filename: "notepad.exe"; Parameters: """{commonappdata}\Gamerr\config.yaml"""
Name: "{group}\View Logs"; Filename: "explorer.exe"; Parameters: """{commonappdata}\Gamerr\logs"""

[Run]
Filename: "{app}\{#MyAppExeName}"; Parameters: "--init-runtime"; Flags: runhidden waituntilterminated
Filename: "{app}\{#MyAppExeName}"; Parameters: "{code:GetTrayLaunchArgs}"; Description: "Launch Gamerr"; Flags: nowait postinstall skipifsilent unchecked; Tasks: tray

[Code]
var
  ResultCode: Integer;

procedure StopExistingService();
begin
  if FileExists(ExpandConstant('{app}\{#MyServiceExeName}')) then
  begin
    Exec(
      ExpandConstant('{app}\{#MyServiceExeName}'),
      'stop',
      '',
      SW_HIDE,
      ewWaitUntilTerminated,
      ResultCode
    );
    Exec(
      ExpandConstant('{app}\{#MyServiceExeName}'),
      'uninstall',
      '',
      SW_HIDE,
      ewWaitUntilTerminated,
      ResultCode
    );
  end;
end;

function GetTrayLaunchArgs(Param: string): string;
begin
  Result := '--tray';
  if not WizardIsTaskSelected('launchbrowser') then
    Result := Result + ' --no-browser';
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    StopExistingService();
  end;
  if CurStep = ssPostInstall then
  begin
    if WizardIsTaskSelected('service') then
    begin
      Exec(
        ExpandConstant('{app}\{#MyServiceExeName}'),
        'install',
        '',
        SW_HIDE,
        ewWaitUntilTerminated,
        ResultCode
      );
      Exec(
        ExpandConstant('{app}\{#MyServiceExeName}'),
        'start',
        '',
        SW_HIDE,
        ewWaitUntilTerminated,
        ResultCode
      );
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
  begin
    StopExistingService();
  end;
end;
