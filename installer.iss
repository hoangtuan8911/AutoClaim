#define MyAppName "AutoClaim"
#define MyAppVersion "2.2.1"
#define MyAppPublisher "Nick Lai"
#define MyAppExeName "AutoClaim.exe"

[Setup]
AppId={{8F3C2A91-6B47-4D12-9E80-7A1B2C3D4E5F}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\TaKebong\AutoClaim
DefaultGroupName=TaKebong
DisableDirPage=no
UsePreviousAppDir=yes
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=AutoClaim_Setup
SetupIconFile=tkb.ico
Compression=lzma
SolidCompression=yes
PrivilegesRequired=lowest
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Tạo shortcut trên Desktop"; GroupDescription: "Shortcut:"

[Files]
Source: "build\exe\AutoClaim.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "build\pack\Template_Claim.xlsx"; DestDir: "{app}"; DestName: "Template_Claim.xlsx"; Flags: onlyifdoesntexist
Source: "build\pack\OT Form.docx"; DestDir: "{app}"; DestName: "OT Form.docx"; Flags: onlyifdoesntexist
Source: "tkb.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "Huong_dan_AutoClaim.pdf"; DestDir: "{app}"; Flags: ignoreversion
Source: "build\pack\settings.dat"; DestDir: "{app}"; Flags: onlyifdoesntexist

[Icons]
Name: "{group}\AutoClaim"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\tkb.ico"; AppUserModelID: "TaKebong.AutoClaim"
Name: "{autodesktop}\AutoClaim"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\tkb.ico"; Tasks: desktopicon; AppUserModelID: "TaKebong.AutoClaim"
Name: "{group}\Gỡ cài đặt AutoClaim"; Filename: "{uninstallexe}"; IconFilename: "{app}\tkb.ico"

[Registry]
Root: HKCU; Subkey: "Software\Classes\Applications\AutoClaim.exe\shell\uninstall"; ValueType: string; ValueName: ""; ValueData: "Gỡ cài đặt AutoClaim"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\AutoClaim.exe\shell\uninstall\command"; ValueType: string; ValueName: ""; ValueData: """{uninstallexe}"""; Flags: uninsdeletekey

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Mở AutoClaim"; Flags: nowait postinstall skipifsilent
