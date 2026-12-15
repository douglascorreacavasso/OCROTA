; OCROTA — candidato de instalação por usuário.
; Versão do EMPACOTAMENTO, não uma nova versão dos motores.
#ifndef PackageVersion
  #define PackageVersion "0.1.0"
#endif
#ifndef OutputFile
  #define OutputFile "Instalar_Windows"
#endif

[Setup]
AppId=DouglasCorreaCavasso.OCROTA
AppName=OCROTA
AppVersion={#PackageVersion}
AppPublisher=Douglas Correa Cavasso
DefaultDirName={localappdata}\Programs\OCROTA
DefaultGroupName=OCROTA
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UsePreviousAppDir=yes
UsePreviousTasks=yes
DisableProgramGroupPage=yes
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\OCROTA.exe
OutputDir=..\dist\installer
OutputBaseFilename={#OutputFile}

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\OCROTA\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\OCROTA"; Filename: "{app}\OCROTA.exe"
Name: "{userdesktop}\OCROTA"; Filename: "{app}\OCROTA.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\OCROTA.exe"; Description: "{cm:LaunchProgram,OCROTA}"; Flags: nowait postinstall skipifsilent

[Code]
const
  UninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\DouglasCorreaCavasso.OCROTA_is1';

function ParsePart(var S: String; var Value: Integer; NeedDot: Boolean): Boolean;
var
  P, I: Integer;
  Part: String;
begin
  P := Pos('.', S);
  Result := False;
  if NeedDot then begin
    if P < 2 then Exit;
    Part := Copy(S, 1, P - 1);
    Delete(S, 1, P);
  end else begin
    if P <> 0 then Exit;
    Part := S;
    S := '';
  end;
  if Length(Part) = 0 then Exit;
  for I := 1 to Length(Part) do
    if (Part[I] < '0') or (Part[I] > '9') then Exit;
  Value := StrToIntDef(Part, -1);
  Result := (Value >= 0) and (Value <= 9999);
end;

function ParseVersion(S: String; var A, B, C: Integer): Boolean;
begin
  Result := ParsePart(S, A, True) and ParsePart(S, B, True) and ParsePart(S, C, False);
end;

function InitializeSetup(): Boolean;
var
  Current: String;
  CA, CB, CC, NA, NB, NC: Integer;
begin
  Result := True;
  if RegQueryStringValue(HKCU64, UninstallKey, 'DisplayVersion', Current) then begin
    if (not ParseVersion(Current, CA, CB, CC)) or
       (not ParseVersion('{#PackageVersion}', NA, NB, NC)) then begin
      Log('OCROTA: unknown installed or candidate version; blocked.');
      if not WizardSilent then MsgBox('Versao instalada desconhecida. Nenhuma alteracao realizada.', mbError, MB_OK);
      Result := False;
      Exit;
    end;
    if (CA > NA) or ((CA = NA) and (CB > NB)) or
       ((CA = NA) and (CB = NB) and (CC > NC)) then begin
      Log('OCROTA: downgrade blocked.');
      if not WizardSilent then MsgBox('Uma versao superior ja esta instalada. Downgrade bloqueado.', mbInformation, MB_OK);
      Result := False;
      Exit;
    end;
    Log('OCROTA: existing installation detected; reuse previous directory.');
  end;
end;
