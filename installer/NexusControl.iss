; Inno Setup 6 - gera installer\Output\NexusControl_Setup.exe (rode build.bat antes, sem "onefile")
#define AppName "NEXUS CONTROL"
#define AppVersion "1.0.0"

[Setup]
AppId={{6B1F6C0E-5A53-4F0B-9E0B-7A2C1D6E9A11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=NEXUS
DefaultDirName={autopf}\NexusControl
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=NexusControl_Setup
SetupIconFile=..\assets\icons\nexus.ico
UninstallDisplayIcon={app}\NexusControl.exe
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
WizardStyle=modern

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; Flags: unchecked

[Files]
Source: "..\dist\NexusControl\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\NexusControl.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\NexusControl.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\NexusControl.exe"; Description: "Abrir o NEXUS CONTROL"; Flags: nowait postinstall skipifsilent
