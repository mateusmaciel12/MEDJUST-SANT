@echo off
rem e-SANT - roda os testes automatizados (protecao de dados, conferencia, semaforo).
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -m esant testes
pause
