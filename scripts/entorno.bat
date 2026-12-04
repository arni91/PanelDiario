@echo off
rem Decide donde vive el entorno de Python (unica fuente de la regla): fija VENV y UV_PROJECT_ENVIRONMENT.
rem Dentro de OneDrive va a %LOCALAPPDATA%\PanelDiario\venv: OneDrive no admite el .venv\.lock de uv y subiria
rem ~34 MB que se regeneran solos. Fuera de OneDrive (carpeta de desarrollo), .venv en el proyecto, como siempre.
rem Uso: call scripts\entorno.bat   (sin setlocal: las variables quedan para quien lo llama)
for %%I in ("%~dp0..") do set "PD_RAIZ=%%~fI"
set "VENV=%PD_RAIZ%\.venv"
set "ENTORNO_FUERA="
rem La comparacion la hace PowerShell con las rutas en variables de entorno: asi no se rompe con espacios,
rem & o parentesis en la ruta. Solo devuelve 1 o 0, para no pasar rutas con acentos por la consola.
for /f "usebackq delims=" %%R in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$p=$env:PD_RAIZ.TrimEnd('\')+'\'; $r='0'; foreach($o in @($env:OneDrive,$env:OneDriveConsumer,$env:OneDriveCommercial)){ if($o -and $p.StartsWith($o.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)){ $r='1' } }; $r"`) do if "%%R"=="1" set "ENTORNO_FUERA=1"
if defined ENTORNO_FUERA set "VENV=%LOCALAPPDATA%\PanelDiario\venv"
set "UV_PROJECT_ENVIRONMENT=%VENV%"
set "PD_RAIZ="
exit /b 0
