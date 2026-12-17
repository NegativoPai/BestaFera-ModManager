@echo off
rem Abre o Mod Manager direto do codigo (bom para testar). Rode o ferramentas\GERAR EXE.bat uma vez antes.
cd /d "%~dp0.."
if not exist .venv (echo Rode o ferramentas\GERAR EXE.bat primeiro. & pause & exit /b 1)
call .venv\Scripts\activate.bat
python -m bestafera_modmanager
