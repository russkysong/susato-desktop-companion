; Inno Setup script. tools.build_release_app passes AppFolder, IconFile, OutputFolder and Version.
#define Name "Susato Desktop Companion"

[Setup]
AppId={{6D0B1C52-6C3B-4B7E-9C55-5A5A70C0D5E1}
AppName={#Name}
AppVersion={#Version}
DefaultDirName={autopf}\{#Name}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\{#Name}.exe
OutputDir={#OutputFolder}
OutputBaseFilename=Susato-Windows-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "{#AppFolder}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#Name}"; Filename: "{app}\{#Name}.exe"

[Run]
Filename: "{app}\{#Name}.exe"; Description: "Start Susato now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM ""{#Name}.exe"""; Flags: runhidden; RunOnceId: "QuitSusato"

[UninstallDelete]
Type: files; Name: "{userstartup}\{#Name}.cmd"
Type: filesandordirs; Name: "{%USERPROFILE}\.coding-pet"

[Code]
// A running copy keeps its files locked, so an update has to close it first.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM "{#Name}.exe"', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Result := '';
end;
