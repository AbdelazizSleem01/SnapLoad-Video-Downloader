; installer.iss
[Setup]
AppName=Video Downloader
AppVersion=1.0
DefaultDirName={pf}\Video Downloader
DefaultGroupName=Video Downloader
DisableProgramGroupPage=yes
OutputBaseFilename=VideoDownloaderInstaller
Compression=lzma
SolidCompression=yes
AllowNoIcons=yes
SetupIconFile=icons\app.ico

[Files]
Source: "dist\main.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "icons\app.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.txt"; DestDir: "{app}"; Flags: isreadme

[Icons]
Name: "{group}\Video Downloader"; Filename: "{app}\main.exe"; IconFilename: "{app}\app.ico"
Name: "{userdesktop}\Video Downloader"; Filename: "{app}\main.exe"; IconFilename: "{app}\app.ico"; Tasks: desktopicon

[Tasks]
Name: desktopicon; Description: "Create a desktop icon"; GroupDescription: "Additional icons:"
