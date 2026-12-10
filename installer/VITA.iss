#define MyAppName "VITA Invoice Intelligence"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "Vitavolt Global"

[Setup]
AppId={{B75A4B2E-41B7-4A44-9D9D-74B7C81A8F03}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\Vitavolt\VITA Invoice Intelligence
DefaultGroupName=Vitavolt\VITA Invoice Intelligence
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist-installer
OutputBaseFilename=VITA-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Ek seçenekler:"; Flags: checked

[Files]
Source: "..\dist\VITA.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Vitavolt\VITA Invoice Intelligence"; Filename: "{app}\VITA.exe"
Name: "{autodesktop}\VITA Invoice Intelligence"; Filename: "{app}\VITA.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\VITA.exe"; Description: "VITA'yı şimdi başlat"; Flags: postinstall nowait skipifsilent
