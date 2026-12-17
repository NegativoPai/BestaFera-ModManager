@echo off
rem Gera o .exe e o instalador (dist\BestaFera-ModManager-x.y.z-Setup.exe).
rem Quem BAIXA o Mod Manager nao precisa de nada disso: o Setup.exe gerado aqui ja vem completo.
rem Este script so precisa do Python 3.12+ e do Inno Setup 6 (o montador do instalador);
rem se o Inno Setup nao estiver no PC, ele mesmo instala pelo winget do Windows e, no final,
rem desinstala de novo (so o que ele mesmo instalou: um Inno Setup que ja existia fica).
cd /d "%~dp0.."
set "INSTALOU_ISCC="
call "ferramentas\GERAR EXE.bat" nopause || exit /b 1

call :achar_iscc
if not defined ISCC (
  echo.
  echo O Inno Setup 6 ^(programa gratuito que monta o instalador^) nao esta instalado.
  echo Ele e instalado agora e removido de novo no final.
  choice /c SN /m "Continuar"
  if errorlevel 2 (echo Sem o Inno Setup nao da para gerar o instalador. & pause & exit /b 1)
  winget install --id JRSoftware.InnoSetup --exact --version 6.7.1 --accept-package-agreements --accept-source-agreements ^
    || winget install --id JRSoftware.InnoSetup --exact --accept-package-agreements --accept-source-agreements
  set "INSTALOU_ISCC=1"
  call :achar_iscc
)
if not defined ISCC (echo Nao encontrei o Inno Setup depois de instalar. Feche e abra este script de novo. & call :remover_iscc & pause & exit /b 1)

for /f "delims=" %%v in ('.venv\Scripts\python ferramentas\versao.py') do set VERSAO=%%v
"%ISCC%" "/DAppVersao=%VERSAO%" instalador\BestaFera-ModManager.iss
set "RESULTADO=%errorlevel%"
call :remover_iscc
if not "%RESULTADO%"=="0" (pause & exit /b 1)
echo.
echo Pronto: dist\BestaFera-ModManager-%VERSAO%-Setup.exe
explorer dist
pause
exit /b 0

:remover_iscc
if not defined INSTALOU_ISCC exit /b 0
echo.
echo Removendo o Inno Setup que este script instalou...
winget uninstall --id JRSoftware.InnoSetup --exact --silent --accept-source-agreements >nul 2>nul
exit /b 0

:achar_iscc
set "ISCC="
for %%p in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" "%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe" "%ProgramFiles%\Inno Setup 7\ISCC.exe" "%LocalAppData%\Programs\Inno Setup 7\ISCC.exe") do (
  if not defined ISCC if exist %%p set "ISCC=%%~p"
)
exit /b 0
