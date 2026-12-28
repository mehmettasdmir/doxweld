#ifndef AppVersion
  #define AppVersion "1.0.5"
#endif
#define AppName "Doxweld"
#define AppPublisher "Doxweld"
#define AppExeName "Doxweld.exe"
#define AppId "{{8C4E9F2A-6D13-4B78-9A51-4F2C0D8E3B71}}"

[Setup]
AppId={#AppId}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=Doxweld-Setup-{#AppVersion}
SetupIconFile=..\assets\doxweld.ico
UninstallDisplayIcon={app}\{#AppExeName}
UninstallDisplayName={#AppName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=force
RestartApplications=yes

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
turkish.TypeCompact=Sadece Doxweld (Hızlı ve Çevrimdışı)
english.TypeCompact=Doxweld Only (Fast and Offline)
turkish.TypeFull=Tam Kurulum (Doxweld + Ghostscript + LibreOffice)
english.TypeFull=Full Install (Doxweld + Ghostscript + LibreOffice)
turkish.TypeCustom=Özel Kurulum
english.TypeCustom=Custom Installation
turkish.CompCore=Doxweld Çekirdek Uygulaması (37/40 araç çevrimdışı hazır)
english.CompCore=Doxweld Core Application (37/40 tools ready offline)
turkish.CompGhostscript=Ghostscript (İsteğe bağlı: EPS, ISO PDF/A, CMYK, güçlü sıkıştırma)
english.CompGhostscript=Ghostscript (Optional: EPS, ISO PDF/A, CMYK, strong compression)
turkish.CompLibreOffice=LibreOffice (İsteğe bağlı: Publisher, iWork, DWG ve eski Office)
english.CompLibreOffice=LibreOffice (Optional: Publisher, iWork, DWG, and legacy Office)
turkish.TaskDesktopIcon=Masaüstüne kısayol oluştur
english.TaskDesktopIcon=Create a desktop shortcut
turkish.TaskContextMenu=Windows sağ tık menüsüne "Doxweld ile Aç" ekle
english.TaskContextMenu=Add "Open with Doxweld" to Windows right-click menu
turkish.ContextMenuOpen=Doxweld ile Aç
english.ContextMenuOpen=Open with Doxweld
turkish.ContextMenuCompress=Doxweld: PDF'yi Sıkıştır
english.ContextMenuCompress=Doxweld: Compress PDF
turkish.ContextMenuWord=Doxweld: Word'e Dönüştür
english.ContextMenuWord=Doxweld: Convert to Word
turkish.ContextMenuOcr=Doxweld: OCR (Aranabilir PDF)
english.ContextMenuOcr=Doxweld: OCR (Searchable PDF)
turkish.LaunchProgram=Doxweld uygulamasını şimdi başlat
english.LaunchProgram=Launch Doxweld now
turkish.StatusGhostscript=Ghostscript sessiz olarak kuruluyor (winget)...
english.StatusGhostscript=Installing Ghostscript silently (winget)...
turkish.StatusLibreOffice=LibreOffice sessiz olarak kuruluyor (winget)...
english.StatusLibreOffice=Installing LibreOffice silently (winget)...

[Types]
Name: "compact"; Description: "{cm:TypeCompact}"
Name: "full"; Description: "{cm:TypeFull}"
Name: "custom"; Description: "{cm:TypeCustom}"; Flags: iscustom

[Components]
Name: "core"; Description: "{cm:CompCore}"; Types: compact full custom; Flags: fixed
Name: "ghostscript"; Description: "{cm:CompGhostscript}"; Types: full
Name: "libreoffice"; Description: "{cm:CompLibreOffice}"; Types: full

[Tasks]
Name: "desktopicon"; Description: "{cm:TaskDesktopIcon}"
Name: "contextmenu"; Description: "{cm:TaskContextMenu}"

[Registry]
Root: HKCU; Subkey: "Software\Classes\*\shell\Doxweld"; ValueType: string; ValueName: ""; ValueData: "{cm:ContextMenuOpen}"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\*\shell\Doxweld"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\{#AppExeName}"",0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\*\shell\Doxweld\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExeName}"" ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\DoxweldCompress"; ValueType: string; ValueName: ""; ValueData: "{cm:ContextMenuCompress}"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\DoxweldCompress"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\{#AppExeName}"",0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\DoxweldCompress\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExeName}"" --tool compress-pdf ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\DoxweldWord"; ValueType: string; ValueName: ""; ValueData: "{cm:ContextMenuWord}"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\DoxweldWord"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\{#AppExeName}"",0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\DoxweldWord\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExeName}"" --tool pdf-to-word ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\DoxweldOcr"; ValueType: string; ValueName: ""; ValueData: "{cm:ContextMenuOcr}"; Tasks: contextmenu; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\DoxweldOcr"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\{#AppExeName}"",0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\DoxweldOcr\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExeName}"" --tool ocr-pdf ""%1"""; Tasks: contextmenu

[Files]
Source: "..\dist\Doxweld\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: core

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Code]
function HasWinget(): Boolean;
var
  LocalPath: string;
begin
  LocalPath := ExpandConstant('{localappdata}\Microsoft\WindowsApps\winget.exe');
  Result := FileExists(LocalPath);
end;

function GhostscriptExists(): Boolean;
var
  FindRec: TFindRec;
  BaseDir: string;
begin
  Result := False;
  BaseDir := ExpandConstant('{commonpf}\gs');
  if DirExists(BaseDir) then
  begin
    if FindFirst(BaseDir + '\gs*', FindRec) then
    begin
      try
        repeat
          if (FindRec.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then
          begin
            if FileExists(BaseDir + '\' + FindRec.Name + '\bin\gswin64c.exe') then
            begin
              Result := True;
              Exit;
            end;
          end;
        until not FindNext(FindRec);
      finally
        FindClose(FindRec);
      end;
    end;
  end;
end;

function ShouldInstallGhostscript(): Boolean;
begin
  Result := HasWinget() and (not GhostscriptExists());
end;

function ShouldInstallLibreOffice(): Boolean;
var
  LoExe: string;
begin
  LoExe := ExpandConstant('{commonpf}\LibreOffice\program\soffice.exe');
  Result := HasWinget() and (not FileExists(LoExe));
end;

[Run]
Filename: "{localappdata}\Microsoft\WindowsApps\winget.exe"; Parameters: "install --id ArtifexSoftware.Ghostscript -e --silent --accept-package-agreements --accept-source-agreements"; StatusMsg: "{cm:StatusGhostscript}"; Components: ghostscript; Check: ShouldInstallGhostscript; Flags: runhidden waituntilterminated skipifdoesntexist
Filename: "{localappdata}\Microsoft\WindowsApps\winget.exe"; Parameters: "install --id TheDocumentFoundation.LibreOffice -e --silent --accept-package-agreements --accept-source-agreements"; StatusMsg: "{cm:StatusLibreOffice}"; Components: libreoffice; Check: ShouldInstallLibreOffice; Flags: runhidden waituntilterminated skipifdoesntexist
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram}"; Flags: nowait postinstall skipifsilent
