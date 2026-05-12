[Setup]
AppName=Sistema Escolar
AppVersion=1.0
DefaultDirName={commonpf}\Sistema Escolar
DefaultGroupName=Sistema Escolar
OutputBaseFilename=SistemaEscolar_Installer
Compression=lzma
SolidCompression=yes
Uninstallable=yes
WizardStyle=modern
DisableDirPage=no
AllowUNCPath=yes

; Preprocessor define: se definido com uma URL válida, o instalador irá tentar baixar
; o executável diretamente desse endereço em vez de empacotar o payload.
; Exemplo na linha de comando do ISCC: /dAppDownloadURL="https://my.cdn.com/SistemaEscolar_final.exe"
#ifndef AppDownloadURL
#define AppDownloadURL ""
#endif

[Languages]
Name: "portuguese"; MessagesFile: "compiler:Languages\Portuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Ícones adicionais:"; Flags: unchecked

[Files]
; Copia o payload preparado por build_installer.ps1
Source: "..\installer\payload\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Sistema Escolar"; Filename: "{app}\SistemaEscolar_final.exe"
Name: "{userdesktop}\Sistema Escolar"; Filename: "{app}\SistemaEscolar_final.exe"; Tasks: desktopicon; IconFilename: "{app}\icon.ico"; IconIndex: 0

[Run]
Filename: "{app}\SistemaEscolar_final.exe"; Description: "Abrir Sistema Escolar"; Flags: nowait postinstall skipifsilent
; Execução automática desabilitada para evitar erro quando o executável não estiver disponível
; Filename: "{app}\SistemaEscolar_final.exe"; Description: "Abrir Sistema Escolar"; Flags: nowait postinstall skipifsilent

[Code]
procedure InitializeWizard();
begin
  // noop
end;

const
  AppDownloadURLStr = '{#AppDownloadURL}';

function URLDownloadToFile(Caller: Integer; URL, FileName: string; Reserved: Integer; StatusCB: Integer): Integer;
  external 'URLDownloadToFileA@urlmon.dll stdcall';

function DownloadFile(const Url, Dest: string): Boolean;
var
  hr: Integer;
begin
  Result := False;
  try
    hr := URLDownloadToFile(0, Url, Dest, 0, 0);
    Result := (hr = 0);
  except
    Result := False;
  end;
end;

function ExecPowerShellExtract(const ZipPath, DestPath: string): Boolean;
var
  Cmd, Args: string;
  ResultCode: Integer;
begin
  Result := False;
  // Usa PowerShell para extrair o ZIP: Expand-Archive -Force
  Cmd := 'powershell.exe';
  Args := '-NoProfile -NonInteractive -Command "Try { Expand-Archive -Path \"' + ZipPath + '\" -DestinationPath \"' + DestPath + '\" -Force } Catch { exit 1 }"';
  if Exec(Cmd, Args, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
  begin
    Result := (ResultCode = 0);
  end else Result := False;
end;

// Copia o template do app para a pasta de dados do usuário (LocalAppData)
// após os arquivos terem sido instalados (quando {app} já está inicializado),
// e grava o arquivo .db_key se o usuário informou a senha na página anterior.
procedure CurStepChanged(CurStep: TSetupStep);
var
  Src, Dst, AppDataFolder, KeyFile, CommonAppDataFolder, CommonKeyFile, TmpZip: string;
  KeyVal: string;
begin
  if CurStep = ssPostInstall then
  begin
    // Se uma URL foi passada via preprocessor, tenta baixar um ZIP contendo o projeto
    if (AppDownloadURLStr <> '') then
    begin
      try
        if not DirExists(ExpandConstant('{app}')) then
          ForceDirectories(ExpandConstant('{app}'));
        // Baixa para arquivo temporário
        TmpZip := ExpandConstant('{tmp}\sistema_payload.zip');
        if DownloadFile(AppDownloadURLStr, TmpZip) then
        begin
          // tenta extrair via PowerShell
          if ExecPowerShellExtract(TmpZip, ExpandConstant('{app}')) then
          begin
            // extração OK
          end else
          begin
            MsgBox('Falha ao extrair o pacote baixado. O instalador continuará usando arquivos empacotados, se houver.', mbError, MB_OK);
          end;
          // tenta remover o zip temporário (ignora falhas)
          try
            if FileExists(TmpZip) then DeleteFile(TmpZip);
          except
          end;
        end
        else
        begin
          MsgBox('Falha ao baixar o pacote de: ' + AppDownloadURLStr + '. O instalador continuará usando arquivos empacotados, se houver.', mbError, MB_OK);
        end;
      except
        // ignora erro de download e prossegue
      end;
    end;

    // Copia templates de DB para LocalAppData para uso do app
    Src := ExpandConstant('{app}') + '\\students.db';
    Dst := ExpandConstant('{localappdata}\SistemaEscolar') + '\\students.db';
    try
      if FileExists(Src) then
        CopyFile(Src, Dst, False);
    except
      // ignore
    end;
    Src := ExpandConstant('{app}') + '\\teachers.db';
    Dst := ExpandConstant('{localappdata}\SistemaEscolar') + '\\teachers.db';
    try
      if FileExists(Src) then
        CopyFile(Src, Dst, False);
    except
      // ignore
    end;

    // Grava .db_key com senha fixa definida pelo usuário/contrato
    AppDataFolder := ExpandConstant('{localappdata}\SistemaEscolar');
    CommonAppDataFolder := ExpandConstant('{commonappdata}\SistemaEscolar');
    KeyVal := '34526565';
    KeyFile := AppDataFolder + '\\.db_key';
    CommonKeyFile := CommonAppDataFolder + '\\.db_key';
    try
      if not DirExists(AppDataFolder) then
        ForceDirectories(AppDataFolder);
      SaveStringToFile(KeyFile, KeyVal, False);
    except
      // ignore gravação de chave no LocalAppData
    end;
    try
      if not DirExists(CommonAppDataFolder) then
        ForceDirectories(CommonAppDataFolder);
      // Tenta gravar também em All Users (ProgramData). Requer privilégios de escrita;
      // o instalador normalmente executa com elevação quando escreve em {commonappdata}.
      SaveStringToFile(CommonKeyFile, KeyVal, False);
    except
      // ignore gravação de chave em CommonAppData
    end;
    // Grava também a chave restrita para contas limitadas (valor fixo)
    try
      if not DirExists(AppDataFolder) then
        ForceDirectories(AppDataFolder);
      SaveStringToFile(AppDataFolder + '\\.db_key_restricted', '864325', False);
    except
      // ignore gravação de chave restrita no LocalAppData
    end;
    try
      if not DirExists(CommonAppDataFolder) then
        ForceDirectories(CommonAppDataFolder);
      SaveStringToFile(CommonAppDataFolder + '\\.db_key_restricted', '864325', False);
    except
      // ignore gravação de chave restrita em CommonAppData
    end;
  end;
end;

// Impede avançar se a senha não foi informada na página de senha
// NextButtonClick não necessário quando não há página de senha
