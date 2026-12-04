@echo off
rem Comprueba una a una las fuentes de config.json y dice cuales responden.
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
rem Mismo entorno que instalar.bat: fuera de la carpeta si esta en OneDrive (scripts\entorno.bat)
call scripts\entorno.bat
uv run --no-dev python -m panel_diario.probar_fuentes
pause
