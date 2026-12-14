[Setup]
AppId=ClipFinder.Desktop
AppName=Clip Finder
AppVersion=1.3.2-beta3
DefaultDirName={localappdata}\Programs\ClipFinder
DefaultGroupName=Clip Finder
PrivilegesRequired=lowest
OutputDir=installer
OutputBaseFilename=ClipFinder-Setup-1.3.2-beta3
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=assets\ClipFinder.ico
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: checkedonce
[Files]
Source: "dist\ClipFinder\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Clip Finder"; Filename: "{app}\ClipFinder.exe"
Name: "{userdesktop}\Clip Finder"; Filename: "{app}\ClipFinder.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\ClipFinder.exe"; Description: "Launch Clip Finder"; Flags: nowait postinstall skipifsilent
