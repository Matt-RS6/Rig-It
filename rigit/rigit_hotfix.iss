; Rig It hotfix (Inno Setup 6): only what changed since the major release. Run from the repo root: ISCC.exe rigit\rigit_hotfix.iss
; Expects the changed files in hotfix\ (rigit/tools/release.py). Same AppId as the game: it goes into that folder and belongs to it.
[Setup]
AppId={{B6B3C1D4-0B0E-4B5B-9C57-7E3B5C1E6A21}
AppName=Rig It
AppVersion={#GameVersion}
AppPublisher=Rig It
DefaultDirName={autopf}\Rig It
DisableDirPage=auto
DisableProgramGroupPage=yes
CreateUninstallRegKey=no
UpdateUninstallLogAppName=no
SetupIconFile=..\source\main\ror.ico
OutputDir=..\installer
OutputBaseFilename=RigIt-Hotfix-{#GameVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin

[Files]
Source: "..\hotfix\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Run]
Filename: "{app}\RigIt.exe"; Flags: nowait

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if not FileExists(ExpandConstant('{app}\rigit.pak')) then
    Result := 'Rig It is not installed in this folder. Get the whole installer from the release page.';
end;
