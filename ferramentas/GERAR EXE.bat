@echo off
rem Gera o BestaFera Mod Manager.exe numa venv local (.venv). Precisa do Python 3.12+ (python.org).
cd /d "%~dp0.."
where python >nul 2>nul || (echo Python nao encontrado. Instale pelo python.org marcando "Add python.exe to PATH". & pause & exit /b 1)
python -c "import sys; sys.exit(sys.version_info < (3, 12))" || (echo Precisa do Python 3.12 ou mais novo. & pause & exit /b 1)
if not exist .venv python -m venv .venv || (pause & exit /b 1)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
python -m pip install -e .[dev] || (pause & exit /b 1)
python -m pytest -q || (echo Os testes falharam: o .exe nao foi gerado. Mande o texto acima para revisar. & pause & exit /b 1)
python ferramentas\gerar_exe.py || (pause & exit /b 1)
echo.
echo Pronto: dist\BestaFera Mod Manager\BestaFera Mod Manager.exe
if "%1"=="nopause" exit /b 0
explorer "dist\BestaFera Mod Manager"
pause
