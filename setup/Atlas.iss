[Setup]
AppId={{BAA219B4-97E4-41BA-B393-1DEACDB40AC2}
AppName=Atlas Asset Converter
AppVersion=0.5
AppVerName=Atlas Asset Converter 0.5
VersionInfoVersion=0.5.0.0
VersionInfoDescription=Atlas Asset Converter Setup
AppPublisher=Atlas Asset Converter
AppPublisherURL=https://github.com/vitubeck007/Atlas-Asset-Converter
DefaultDirName={localappdata}\Programs\Atlas Asset Converter
DefaultGroupName=Atlas Asset Converter
DisableProgramGroupPage=yes
DisableDirPage=no
DisableWelcomePage=no
PrivilegesRequired=lowest
MinVersion=10.0.19041
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=output
SetupIconFile=Atlas.ico
UninstallDisplayIcon={app}\Atlas.exe
WizardStyle=modern dark
WizardSmallImageFile=Atlas.png
WizardImageFile=Atlas-banner.png
ShowLanguageDialog=yes
LanguageDetectionMethod=none
Compression=lzma2
SolidCompression=yes
CloseApplications=no
RestartApplications=no
SetupMutex=AtlasAssetConverterSetup
#ifdef Trial
OutputBaseFilename=Atlas-Install-Test
CreateUninstallRegKey=no
UsePreviousAppDir=no
UsePreviousLanguage=no
UsePreviousTasks=no
#else
OutputBaseFilename=Atlas-v0.5-Setup
#endif

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"; LicenseFile: "terms-en.txt"
Name: "ptBR"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"; LicenseFile: "terms-ptBR.txt"

[CustomMessages]
en.Network=Setup will download approximately 54 MB from Python.org and PyPI. After installation, conversion works offline.
ptBR.Network=O instalador baixará cerca de 54 MB do Python.org e do PyPI. Após a instalação, a conversão funciona offline.
en.Checking=Preparing the private runtime and checking image support…
ptBR.Checking=Preparando o ambiente do Atlas e verificando o suporte a imagens…
en.NetworkError=Download or integrity check failed. Check your connection and try again.
ptBR.NetworkError=Falha no download ou na verificação de integridade. Confira a conexão e tente novamente.
en.PrepareError=Atlas could not prepare its runtime. Check free space and permissions, then restart Setup.
ptBR.PrepareError=Não foi possível preparar o ambiente. Confira o espaço disponível e as permissões e reinicie o instalador.
en.Busy=Close the running Atlas session before continuing.
ptBR.Busy=Feche a sessão do Atlas em execução antes de continuar.
en.Occupied=Choose an empty folder or the existing Atlas installation.
ptBR.Occupied=Escolha uma pasta vazia ou a instalação existente do Atlas.
en.Open=Open Atlas
ptBR.Open=Abrir o Atlas

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "Prepare.exe"; Flags: dontcopy
Source: "check_runtime.py"; Flags: dontcopy
Source: "{tmp}\runtime\*"; DestDir: "{app}\runtime"; ExternalSize: 177196278; Flags: external recursesubdirs ignoreversion
Source: "payload\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "terms-en.txt"; DestDir: "{app}"; DestName: "Installation-terms.txt"; Languages: en; Flags: ignoreversion
Source: "terms-ptBR.txt"; DestDir: "{app}"; DestName: "Installation-terms.txt"; Languages: ptBR; Flags: ignoreversion

#ifndef Trial
[Icons]
Name: "{group}\Atlas"; Filename: "{app}\Atlas.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Atlas"; Filename: "{app}\Atlas.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Atlas.exe"; WorkingDir: "{app}"; Description: "{cm:Open}"; Flags: nowait postinstall skipifsilent
#endif

[Code]
var
  Downloads: TDownloadWizardPage;
  Prepared: Boolean;

procedure InitializeWizard;
begin
  Downloads := CreateDownloadPage(SetupMessage(msgWizardPreparing), CustomMessage('Network'), nil);
  Downloads.ShowBaseNameInsteadOfUrl := True;
end;

function UpdateReadyMemo(Space, NewLine, UserInfo, DirInfo, TypeInfo, ComponentsInfo,
  GroupInfo, TasksInfo: String): String;
begin
  Result := DirInfo + NewLine + NewLine + TasksInfo + NewLine + NewLine + CustomMessage('Network');
end;

function AtlasBusy: Boolean;
begin
  Result := CheckForMutexes('AtlasAssetConverterRunning');
end;

function FolderAllowed: Boolean;
var
  Search: TFindRec;
  Folder: String;
begin
  Folder := AddBackslash(WizardDirValue);
  Result := True;
  if FileExists(Folder + 'Installation-terms.txt') and FileExists(Folder + 'start_atlas.py') and
    FileExists(Folder + 'unins000.dat') then exit;
  if FindFirst(Folder + '*', Search) then begin
    try
      repeat
        if (Search.Name <> '.') and (Search.Name <> '..') then begin
          Result := False;
          exit;
        end;
      until not FindNext(Search);
    finally
      FindClose(Search);
    end;
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = wpSelectDir then begin
    Result := FolderAllowed;
    if not Result then SuppressibleMsgBox(CustomMessage('Occupied'), mbError, MB_OK, IDOK);
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
  ExitOK: Boolean;
begin
  Result := '';
  if not FolderAllowed then begin Result := CustomMessage('Occupied'); exit; end;
  if AtlasBusy then begin Result := CustomMessage('Busy'); exit; end;
  if Prepared then exit;
  Downloads.Clear;
  #include "downloads.iss"
  Downloads.Show;
  try
    try
      Downloads.Download;
    except
      Result := CustomMessage('NetworkError') + #13#10 + GetExceptionMessage;
      exit;
    end;
    Downloads.SetText(CustomMessage('Checking'), '');
    Downloads.SetProgress(0, 0);
    ExtractTemporaryFile('Prepare.exe');
    ExtractTemporaryFile('check_runtime.py');
    ExitOK := Exec(ExpandConstant('{tmp}\Prepare.exe'), '', ExpandConstant('{tmp}'),
                   SW_HIDE, ewWaitUntilTerminated, Code);
    if ExitOK and (Code = 0) then
      ExitOK := Exec(ExpandConstant('{tmp}\runtime\python.exe'), '-I -B "check_runtime.py"',
                     ExpandConstant('{tmp}'), SW_HIDE, ewWaitUntilTerminated, Code);
    Prepared := ExitOK and (Code = 0);
    if Prepared and AtlasBusy then begin Result := CustomMessage('Busy'); exit; end;
    if not Prepared then begin
      Log(Format('Runtime preparation failed (%d)', [Code]));
      Result := CustomMessage('PrepareError');
    end;
  finally
    Downloads.Hide;
  end;
end;

function InitializeUninstall: Boolean;
begin
  Result := not AtlasBusy;
  if not Result then SuppressibleMsgBox(CustomMessage('Busy'), mbError, MB_OK, IDOK);
end;
