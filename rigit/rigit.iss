#ifndef GameVersion
  #define GameVersion "dev"
#endif
; Rig It installer (Inno Setup 6). Run from the repo root: ISCC.exe rigit\rigit.iss
; Expects the finished game in dist\
[Setup]
AppId={{B6B3C1D4-0B0E-4B5B-9C57-7E3B5C1E6A21}
AppName=Rig It
AppVersion={#GameVersion}
AppPublisher=Rig It
DefaultDirName={autopf}\Rig It
DefaultGroupName=Rig It
UninstallDisplayIcon={app}\RigIt.exe
LicenseFile=..\COPYING
SetupIconFile=..\source\main\ror.ico
OutputDir=..\installer
OutputBaseFilename=RigIt-Setup-{#GameVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"

[InstallDelete]
; the whole game is newer than any hotfix that was here
Type: files; Name: "{app}\hotfix.pak"

[Files]
Source: "..\dist\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

; Microsoft runtimes the engine needs. Downloaded by the build, removed again after setup.
Source: "..\redist\vc_redist.x64.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall
Source: "..\redist\dxwebsetup.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall

[Icons]
Name: "{group}\Rig It"; Filename: "{app}\RigIt.exe"
Name: "{autodesktop}\Rig It"; Filename: "{app}\RigIt.exe"; Tasks: desktopicon

[Run]
Filename: "{tmp}\vc_redist.x64.exe"; Parameters: "/install /quiet /norestart"; Check: not IsUpdate; StatusMsg: "Installing the Microsoft C++ runtime..."
Filename: "{tmp}\dxwebsetup.exe"; Parameters: "/Q"; Check: not IsUpdate; StatusMsg: "Installing DirectX 9 files..."
Filename: "{app}\RigIt.exe"; Description: "Play Rig It"; Flags: nowait postinstall skipifsilent
Filename: "{app}\RigIt.exe"; Flags: nowait; Check: IsUpdate

[Code]
// The game starts the installer with /UPDATE: skip the runtimes and start the game again afterwards
function IsUpdate: Boolean;
var i: Integer;
begin
  Result := False;
  for i := 1 to ParamCount do
    if CompareText(ParamStr(i), '/UPDATE') = 0 then Result := True;
end;
