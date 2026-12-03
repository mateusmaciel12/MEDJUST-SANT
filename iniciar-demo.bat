@echo off
rem e-SANT - abre a demonstracao com os 6 casos ficticios no navegador.
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -m esant demo
pause
