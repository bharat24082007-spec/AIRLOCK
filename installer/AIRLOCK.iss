#define Version "0.16.0-dev"
#define PreviousCompatible "0.15.0-dev"
#define ProductId "AIRLOCK-LAUNCHPAD-8A3EBFA5-9D93-4E64-9222-4093678AAD86"
#define RemoveKey "Software\Microsoft\Windows\CurrentVersion\Uninstall\" + ProductId + "_is1"

[Setup]
AppId={#ProductId}
AppName=AIRLOCK
AppVersion={#Version}
AppVerName=AIRLOCK {#Version} (experimental)
AppPublisher=AIRLOCK
DefaultDirName={localappdata}\Programs\AIRLOCK
DefaultGroupName=AIRLOCK
UninstallDisplayIcon={app}\AIRLOCK.exe
SetupIconFile=..\desktop\airlock.ico
Uninstallable=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.22000
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=yes
UsePreviousTasks=no
InfoBeforeFile=experimental.txt
SetupLogging=yes
Compression=lzma2/fast
SolidCompression=yes
OutputBaseFilename=AIRLOCK-{#Version}-x64-Setup
OutputDir={#BuildOutput}
ExtraDiskSpaceRequired=524288000
SetupMutex=Local\AIRLOCK.LAUNCHPAD.SETUP
AppMutex=Local\AIRLOCK.LAUNCHPAD.DESKTOP,Local\AIRLOCK.LAUNCHPAD.BROWSER,Local\AIRLOCK.LAUNCHPAD.TK,Local\AIRLOCK.LAUNCHPAD.MAINTENANCE
CloseApplications=no
RestartApplications=no

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts"; Flags: unchecked
Name: expo; Description: "Add AIRLOCK Expo Mode to the Start Menu"; GroupDescription: "Shortcuts"; Flags: unchecked
Name: chrome; Description: "Register the AIRLOCK Chrome native host"; GroupDescription: "Optional browser integration"; Flags: unchecked
Name: edge; Description: "Register the AIRLOCK Edge native host"; GroupDescription: "Optional browser integration"; Flags: unchecked

[Files]
Source: "{#BuildOutput}\AIRLOCK.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#BuildOutput}\AIRLOCK.exe"; DestDir: "{app}"; DestName: "AIRLOCK-Paste.exe"; Flags: ignoreversion
Source: "{#BuildOutput}\AIRLOCK.exe"; DestDir: "{app}"; DestName: "AIRLOCK-Files.exe"; Flags: ignoreversion
Source: "{#PayloadDir}\*"; DestDir: "{app}\releases\{#ReleaseId}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\AIRLOCK"; Filename: "{app}\AIRLOCK.exe"; WorkingDir: "{app}"
Name: "{group}\AIRLOCK Expo Mode"; Filename: "{app}\AIRLOCK.exe"; Parameters: "--expo"; WorkingDir: "{app}"; Tasks: expo
Name: "{userdesktop}\AIRLOCK"; Filename: "{app}\AIRLOCK.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\AIRLOCK.exe"; Parameters: "--setup-complete"; Description: "Launch AIRLOCK"; Flags: nowait postinstall skipifsilent; Check: DeploymentReady

[Code]
const
  SetupGate = 'Local\AIRLOCK.LAUNCHPAD.SETUP';
  ActiveGates = 'Local\AIRLOCK.LAUNCHPAD.DESKTOP,Local\AIRLOCK.LAUNCHPAD.BROWSER,Local\AIRLOCK.LAUNCHPAD.TK,Local\AIRLOCK.LAUNCHPAD.MAINTENANCE';
  RemovalKey = '{#RemoveKey}';

var
  Initialized: Boolean;

function FileAttributes(const Path: String): LongWord;
  external 'GetFileAttributesW@kernel32.dll stdcall';

function DriveType(const Path: String): LongWord;
  external 'GetDriveTypeW@kernel32.dll stdcall';

function OpenFileForMaintenance(const Path: String; Access, Share: LongWord;
  Security: LongWord; Disposition, Flags: LongWord; Template: THandle): THandle;
  external 'CreateFileW@kernel32.dll stdcall';

function CloseFileHandle(Handle: THandle): Boolean;
  external 'CloseHandle@kernel32.dll stdcall';

function IsDirectorySafe(Path: String): Boolean;
var
  Attributes: LongWord;
begin
  Result := False;
  while Length(Path) > 3 do begin
    Attributes := FileAttributes(Path);
    if (Attributes <> $FFFFFFFF) and
       (((Attributes and $400) <> 0) or ((Attributes and $10) = 0)) then Exit;
    Path := ExtractFileDir(Path);
  end;
  Result := True;
end;

function DirectoryEmpty(Path: String): Boolean;
var
  Entry: TFindRec;
begin
  Result := True;
  if FindFirst(AddBackslash(Path) + '*', Entry) then
    try
      repeat
        if (Entry.Name <> '.') and (Entry.Name <> '..') then begin
          Result := False;
          Exit;
        end;
      until not FindNext(Entry);
    finally
      FindClose(Entry);
    end;
end;

function LockedBinary(const Path: String): Boolean;
var
  Handle: THandle;
begin
  Result := False;
  if not FileExists(Path) then Exit;
  { Probe for delete access and exclusive reading without changing the file. }
  Handle := OpenFileForMaintenance(Path, $80010000, 0, 0, 3, $00200000, 0);
  if Handle = THandle(-1) then begin
    Log('AIRLOCK binary unavailable for maintenance: ' + Path);
    Result := True;
  end else
    CloseFileHandle(Handle);
end;

function ReleaseBusy(const Directory: String): Boolean;
var
  Entry: TFindRec;
  Path, Extension: String;
begin
  Result := False;
  if not DirExists(Directory) then Exit;
  if not IsDirectorySafe(Directory) then begin
    Log('AIRLOCK maintenance refused redirected directory: ' + Directory);
    Result := True;
    Exit;
  end;
  if FindFirst(AddBackslash(Directory) + '*', Entry) then
    try
      repeat
        if (Entry.Name <> '.') and (Entry.Name <> '..') then begin
          Path := AddBackslash(Directory) + Entry.Name;
          if (Entry.Attributes and $400) <> 0 then begin
            Log('AIRLOCK maintenance refused redirected entry: ' + Path);
            Result := True;
          end else if (Entry.Attributes and $10) <> 0 then begin
            if ReleaseBusy(Path) then Result := True;
          end else begin
            Extension := Lowercase(ExtractFileExt(Entry.Name));
            if ((Extension = '.exe') or (Extension = '.dll') or (Extension = '.pyd')) and
               LockedBinary(Path) then Result := True;
          end;
        end;
      until not FindNext(Entry);
    finally
      FindClose(Entry);
    end;
end;

function RetainedReleaseBusy(const Directory: String): Boolean;
var
  Entry: TFindRec;
  Path, Manifest: String;
begin
  Result := False;
  if not DirExists(Directory) then Exit;
  if not IsDirectorySafe(Directory) then begin
    Result := True;
    Exit;
  end;
  if FindFirst(AddBackslash(Directory) + 'r-*', Entry) then
    try
      repeat
        if ((Entry.Attributes and $10) <> 0) and (Length(Entry.Name) = 26) then begin
          Path := AddBackslash(Directory) + Entry.Name;
          Manifest := Path + '\payload.json';
          if not IsDirectorySafe(Path) then begin
            Log('AIRLOCK maintenance refused redirected release: ' + Path);
            Result := True;
          end else if FileExists(Manifest) and ((FileAttributes(Manifest) and $400) = 0) and
             (Entry.Name = 'r-' + Copy(Lowercase(GetSHA256OfFile(Manifest)), 1, 24)) then begin
            if ReleaseBusy(Path) then Result := True;
          end else begin
            Log('AIRLOCK maintenance could not verify the retained release: ' + Path);
            Result := True;
          end;
        end;
      until not FindNext(Entry);
    finally
      FindClose(Entry);
    end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Destination, Volume, Previous, PreviousVersion: String;
  FreeBytes, TotalBytes: Int64;
begin
  Result := '';
  Destination := ExpandConstant('{app}');
  Volume := AddBackslash(ExtractFileDrive(Destination));
  if CheckForMutexes(ActiveGates) then
    Result := 'Close AIRLOCK and disconnect its browser extension before installing.'
  else if (Length(Destination) < 5) or (Copy(Destination, 2, 2) <> ':\') or
          (DriveType(Volume) <> 3) or not IsDirectorySafe(Destination) or
          not IsDirectorySafe(Destination + '\releases\{#ReleaseId}') then
    Result := 'Choose a local installation directory with no redirected folders.'
  else if not GetSpaceOnDisk64(Volume, FreeBytes, TotalBytes) or (FreeBytes < {#RequiredBytes}) then
    Result := 'There is insufficient free space for the private runtime and staged worker images.'
  else if RegQueryStringValue(HKCU, RemovalKey, 'InstallLocation', Previous) then begin
    if CompareText(RemoveBackslashUnlessRoot(Previous), RemoveBackslashUnlessRoot(Destination)) <> 0 then
      Result := 'Install into the existing AIRLOCK destination or uninstall that copy first.'
    else if not RegQueryStringValue(HKCU, RemovalKey, 'DisplayVersion', PreviousVersion) or
            ((PreviousVersion <> '{#Version}') and (PreviousVersion <> '{#PreviousCompatible}')) then
      Result := 'This installer cannot update the installed version. Use a compatible AIRLOCK package.'
    else if ReleaseBusy(Destination + '\releases\{#ReleaseId}') then
      Result := 'An AIRLOCK binary or path is unavailable for repair. See the Setup log for the exact path.';
  end else if not DirectoryEmpty(Destination) then
    Result := 'For a first installation, choose a new or empty directory.';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Bundle, Args: String;
  ExitCode: Integer;
begin
  if CurStep <> ssPostInstall then Exit;
  Bundle := ExpandConstant('{app}\releases\{#ReleaseId}');
  Args := '-I -B "' + Bundle + '\installer\deploy.py" prepare {#ManifestHash}';
  if WizardIsTaskSelected('chrome') then Args := Args + ' chrome';
  if WizardIsTaskSelected('edge') then Args := Args + ' edge';
  WizardForm.StatusLabel.Caption := 'Verifying the private runtime and running isolated readiness checks...';
  try
    Initialized := ExecAndLogOutput(Bundle + '\python\python.exe', Args, Bundle, SW_HIDE,
                                   ewWaitUntilTerminated, ExitCode, nil) and (ExitCode = 0);
  except
    Log(GetExceptionMessage);
  end;
  if not Initialized then
    Log('AIRLOCK initialization failed. No new release was selected.');
end;

function DeploymentReady: Boolean;
begin
  Result := Initialized;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if (CurPageID = wpFinished) and not Initialized then begin
    WizardForm.FinishedHeadingLabel.Caption := 'AIRLOCK initialization failed';
    WizardForm.FinishedLabel.Caption :=
      'Setup could not verify the new release. See the Setup log for the failing stage. Close Setup and retry with a reviewed package.';
  end;
end;

function GetCustomSetupExitCode: Integer;
begin
  Result := 0;
  if not Initialized then Result := 9;
end;

function InitializeUninstall: Boolean;
var
  Root: String;
begin
  Result := False;
  if CheckForMutexes(SetupGate) then Exit;
  CreateMutex(SetupGate);
  if CheckForMutexes(ActiveGates) then begin
    Log('AIRLOCK still has an active desktop, browser or maintenance session.');
    SuppressibleMsgBox('Close AIRLOCK and disconnect its browser extension before uninstalling.',
                       mbError, MB_OK, IDOK);
    Exit;
  end;
  Root := ExpandConstant('{app}');
  if RetainedReleaseBusy(Root + '\releases') then begin
    SuppressibleMsgBox('An AIRLOCK release is in use or unavailable. See the uninstall log for the exact path.',
                       mbError, MB_OK, IDOK);
    Exit;
  end;
  Result := True;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Args, Bundle: String;
  ExitCode: Integer;
begin
  if CurUninstallStep <> usUninstall then Exit;
  CreateMutex(SetupGate);
  if CheckForMutexes(ActiveGates) then
    RaiseException('Close AIRLOCK and disconnect its browser extension before uninstalling.');
  Args := 'uninstall';
  if not UninstallSilent then
    if SuppressibleMsgBox('Also remove AIRLOCK local policy and activity history? Choose No to preserve them. Exports are always preserved.',
                         mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      Args := Args + ' remove-data';
  { Use this installer's deployment logic even after rolling back the active runtime. }
  Bundle := ExpandConstant('{app}\releases\{#ReleaseId}');
  if not ExecAndLogOutput(Bundle + '\python\python.exe',
                         '-I -B "' + Bundle + '\installer\deploy.py" ' + Args, Bundle,
                         SW_HIDE, ewWaitUntilTerminated, ExitCode, nil) then ExitCode := 1;
  if ExitCode <> 0 then
    RaiseException('AIRLOCK cleanup did not complete. See the uninstall log and retry after closing AIRLOCK.');
end;
