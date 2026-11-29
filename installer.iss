; Lux Fatura + İrsaliye - Inno Setup kurulum betiği
; Derleme (Windows): ISCC.exe installer.iss   (dist/LuxFaturaIrsaliye.exe olmalı)

#define MyAppName "Lux Fatura + Irsaliye"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Lux Yazilim"
#define MyAppExeName "LuxFaturaIrsaliye.exe"

[Setup]
AppId={{8F3A2B1C-4D5E-4F6A-9B7C-1D2E3F4A5B6C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\LuxFaturaIrsaliye
DisableProgramFilesPage=yes
DefaultGroupName=Lux Fatura + Irsaliye
OutputDir=dist
OutputBaseFilename=LuxFaturaIrsaliye-Setup
SetupIconFile=assets\icon.ico
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
