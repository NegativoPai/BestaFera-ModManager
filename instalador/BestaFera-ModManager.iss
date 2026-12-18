; Instalador do BestaFera Mod Manager (Inno Setup 6).
; Gerado pelo GitHub Actions (.github/workflows/release.yml) ou por "ferramentas\GERAR INSTALADOR.bat".
;
; Transparência e confiança:
; - instala só para o usuário atual, SEM pedir administrador (nada vai para Arquivos de Programas
;   nem para o registro do sistema);
; - a tela "Antes de instalar" diz exatamente o que acontece, onde e o que o app faz na internet;
; - aparece em "Aplicativos instalados" do Windows e tem desinstalador;
; - ao desinstalar não sobra nada: o próprio app (--desinstalar) devolve os jogos ao original ou
;   mantém os mods, como o usuário escolher, e depois a pasta de dados é apagada. Ela só fica se
;   ainda guardar backups que não puderam ser usados (jogo aberto, por exemplo), e o usuário é avisado.
; - três idiomas: português (Brasil), inglês (EUA) e espanhol (América Latina).
; - atualização pelo próprio app: ele baixa este instalador, confere o SHA-256 e o abre com
;   /SILENT /NOCANCEL /ATUALIZACAO=1. Só a barra de progresso aparece, o idioma e as opções da instalação
;   anterior são mantidos e o app abre de novo no fim. A pasta de dados não é tocada.

#define AppNome "BestaFera Mod Manager"
#define AppExe "BestaFera Mod Manager.exe"
#ifndef AppVersao
  #define AppVersao "0.4.0"
#endif

[Setup]
AppId={{4910F24C-B369-4D72-A448-0E70AD46DE47}
AppName={#AppNome}
AppVersion={#AppVersao}
AppVerName={#AppNome} {#AppVersao}
AppPublisher=NegativoPai
AppPublisherURL=https://github.com/NegativoPai/BestaFera-ModManager
AppSupportURL=https://github.com/NegativoPai/BestaFera-ModManager/issues
AppUpdatesURL=https://github.com/NegativoPai/BestaFera-ModManager/releases
DefaultDirName={localappdata}\Programs\{#AppNome}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=BestaFera-ModManager-{#AppVersao}-Setup
SetupIconFile=..\recursos\icone.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppNome}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
VersionInfoVersion={#AppVersao}
VersionInfoCompany=NegativoPai
VersionInfoDescription={#AppNome} Setup
VersionInfoCopyright=GPL-3.0-or-later, NegativoPai
ShowLanguageDialog=yes
; mesmo nome do mutex em src/bestafera_modmanager/infra/instancia.py: pede para fechar o app antes
AppMutex=BestaFeraModManager
CloseApplications=yes

[Languages]
; a licença em português e em espanhol traz uma tradução de referência e o texto original em inglês
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"; LicenseFile: "licenca_pt-BR.txt"; InfoBeforeFile: "antes_de_instalar_pt-BR.txt"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\LICENSE"; InfoBeforeFile: "antes_de_instalar_en-US.txt"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"; LicenseFile: "licenca_es-419.txt"; InfoBeforeFile: "antes_de_instalar_es-419.txt"

[CustomMessages]
; código que o app entende (src/bestafera_modmanager/i18n.py): o app abre no idioma escolhido aqui
brazilianportuguese.CodigoIdioma=pt_BR
english.CodigoIdioma=en_US
spanish.CodigoIdioma=es_419
brazilianportuguese.AtalhoArea=Criar atalho na área de trabalho
english.AtalhoArea=Create a desktop shortcut
spanish.AtalhoArea=Crear un acceso directo en el escritorio
; usada só se o app não puder ser executado ao desinstalar (arquivos apagados à mão, por exemplo)
brazilianportuguese.ApagarDados=Apagar também os dados do Mod Manager?%n%nEles ficam em:%n%1%n%nAtenção: ali estão os BACKUPS dos arquivos originais dos seus jogos. Se ainda houver mods instalados, instale o Mod Manager de novo e use "Restaurar jogo original" antes de apagar. Na dúvida, escolha Não.
english.ApagarDados=Also delete the Mod Manager data?%n%nIt is stored in:%n%1%n%nWarning: that folder holds the BACKUPS of your games' original files. If any mods are still installed, install the Mod Manager again and use "Restore original game" before deleting. If unsure, choose No.
spanish.ApagarDados=¿Borrar también los datos del Mod Manager?%n%nEstán en:%n%1%n%nAtención: ahí están los RESPALDOS de los archivos originales de tus juegos. Si todavía hay mods instalados, instala el Mod Manager de nuevo y usa "Restaurar juego original" antes de borrar. Si tienes dudas, elige No.
brazilianportuguese.DadosMantidos=A pasta de dados do Mod Manager foi mantida porque ainda guarda os backups dos seus jogos:%n%1%n%nPara terminar a limpeza, instale o Mod Manager de novo, use "Restaurar jogo original" e desinstale outra vez.
english.DadosMantidos=The Mod Manager data folder was kept because it still holds your games' backups:%n%1%n%nTo finish cleaning up, install the Mod Manager again, use "Restore original game" and uninstall again.
spanish.DadosMantidos=La carpeta de datos del Mod Manager se conservó porque todavía guarda los respaldos de tus juegos:%n%1%n%nPara terminar la limpieza, instala el Mod Manager de nuevo, usa "Restaurar juego original" y desinstala otra vez.

[Tasks]
Name: "atalho"; Description: "{cm:AtalhoArea}"; Flags: unchecked

[InstallDelete]
; os arquivos do programa da versão anterior saem antes: nada velho fica misturado com o novo
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\{#AppNome}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[INI]
; idioma escolhido aqui: o app usa na primeira vez que abrir (antes de a pessoa escolher outro)
Filename: "{app}\instalador.ini"; Section: "instalador"; Key: "idioma"; String: "{cm:CodigoIdioma}"; Flags: uninsdeletesection

[Icons]
Name: "{autoprograms}\{#AppNome}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppNome}"; Filename: "{app}\{#AppExe}"; Tasks: atalho

[UninstallDelete]
; garante que a pasta do programa some inteira, mesmo com algo criado depois da instalação
Type: filesandordirs; Name: "{app}"

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppNome}}"; Flags: nowait postinstall skipifsilent
; atualização pelo próprio app (instalação silenciosa): abre a versão nova no fim
Filename: "{app}\{#AppExe}"; Flags: nowait skipifnotsilent; Check: VeioDoAtualizador

[Code]
var
  { código de saída de "BestaFera Mod Manager.exe --desinstalar" (SaidaDesinstalacao em aplicacao.py):
    0 = pode apagar os dados; 3 = dados guardam backups ainda necessários; 4 = app aberto;
    -1 = o app não rodou }
  Decisao: Integer;

{ /ATUALIZACAO=1: o próprio app abriu este instalador para se atualizar }
function VeioDoAtualizador: Boolean;
begin
  Result := ExpandConstant('{param:ATUALIZACAO|0}') = '1';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Exe, Parametros, Dados, Antiga: String;
  Codigo: Integer;
begin
  if CurUninstallStep = usUninstall then
  begin
    { antes de apagar os arquivos do programa: o app cuida dos jogos e diz o que fazer com os dados }
    Decisao := -1;
    Exe := ExpandConstant('{app}\{#AppExe}');
    Parametros := '--desinstalar';
    if UninstallSilent then
      Parametros := Parametros + ' --silencioso';
    if FileExists(Exe) and Exec(Exe, Parametros, '', SW_SHOWNORMAL, ewWaitUntilTerminated, Codigo) then
      Decisao := Codigo;
  end;
  if CurUninstallStep = usPostUninstall then
  begin
    Dados := ExpandConstant('{localappdata}\{#AppNome}');
    Antiga := ExpandConstant('{localappdata}\BestaFera ModMenu');  { nome da versão de testes }
    if Decisao = 0 then
    begin
      DelTree(Dados, True, True, True);
      DelTree(Antiga, True, True, True);
    end
    else if DirExists(Dados) and not UninstallSilent then
    begin
      if (Decisao = 3) or (Decisao = 4) then
        MsgBox(FmtMessage(CustomMessage('DadosMantidos'), [Dados]), mbInformation, MB_OK)
      else if MsgBox(FmtMessage(CustomMessage('ApagarDados'), [Dados]), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(Dados, True, True, True);
    end;
  end;
end;
