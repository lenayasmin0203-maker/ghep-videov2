#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
[Setup]
AppId={{7C1E2B4A-5D0F-4E83-9A61-3F2B8C9D1E47}
AppName=Ghép Video
AppVersion={#AppVersion}
DefaultDirName={autopf}\GhepVideo
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=output
OutputBaseFilename=GhepVideo-Setup-{#AppVersion}
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\GhepVideo.exe
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Tạo biểu tượng ngoài Desktop"
Name: "contextmenu"; Description: "Thêm menu chuột phải ""Mở bằng Ghép Video"""

[Files]
Source: "dist\GhepVideo\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Ghép Video"; Filename: "{app}\GhepVideo.exe"
Name: "{autodesktop}\Ghép Video"; Filename: "{app}\GhepVideo.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\GhepVideo.exe"; Description: "Mở Ghép Video"; Flags: nowait postinstall skipifsilent
Filename: "{app}\GhepVideo.exe"; Flags: nowait; Check: WizardSilent

[Registry]
Root: HKCU; Subkey: "Software\Classes\Directory\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Directory\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.3gp\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.3gp\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.avi\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.avi\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.flv\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.flv\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.m4v\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.m4v\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mkv\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mkv\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mov\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mov\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mp4\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.mp4\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.ts\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.ts\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webm\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webm\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.wmv\shell\GhepVideo"; ValueType: string; ValueData: "Mở bằng Ghép Video"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.wmv\shell\GhepVideo\command"; ValueType: string; ValueData: """{app}\GhepVideo.exe"" ""%1"""; Tasks: contextmenu
