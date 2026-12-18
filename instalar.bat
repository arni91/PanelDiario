@echo off
rem Instala o actualiza el Panel Diario: entorno con uv, accesos directos (Inicio y Escritorio)
rem y arranque. Si ya estaba abierto, lo reinicia. La primera vez se abre Ajustes en modo guiado.
rem Uso: instalar.bat [/silencioso]   (/silencioso: sin pausas, para lanzarlo desde otro programa)
setlocal
set "PAUSA=pause"
if /i "%~1"=="/silencioso" set "PAUSA=rem"
chcp 65001 >nul
cd /d "%~dp0"
set "PD=%~dp0"
rem VENV: .venv aqui, o %LOCALAPPDATA%\PanelDiario\venv si la carpeta esta en OneDrive (scripts\entorno.bat)
call scripts\entorno.bat

echo.
echo === Panel Diario: instalacion ===
echo.

rem --- uv: instala Python y las dependencias con las versiones fijadas en uv.lock ---
where uv >nul 2>&1 && goto :uv_ok
echo No encuentro uv (el gestor de Python que usa el proyecto).
echo Instalalo abriendo una terminal y escribiendo:
echo     winget install astral-sh.uv
echo Luego cierra esta ventana y vuelve a ejecutar instalar.bat
%PAUSA%
exit /b 1
:uv_ok

rem --- Cerrar una version anterior del panel si esta abierta (panel.py = versiones antiguas) y
rem esperar 2 s a que se cierre. Con PowerShell y no con timeout: timeout falla sin teclado.
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' -and ($_.CommandLine -like '*panel_diario*' -or $_.CommandLine -like '*panel.py*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Start-Sleep -Seconds 2" >nul 2>&1

rem --- Migracion: si el entorno va fuera de la carpeta (OneDrive), se borra el .venv antiguo de dentro
rem (el panel ya esta cerrado; los accesos directos se rehacen mas abajo con el entorno nuevo).
if defined ENTORNO_FUERA if exist "%PD%.venv\" rmdir /s /q "%PD%.venv"

rem --- Python firmado: Smart App Control (Windows 11) puede bloquear el Python que descarga uv,
rem que no esta firmado. Si hay un Python oficial de python.org (firmado), se usa ese; si no, el de uv.
set "UV_PYTHON_PREFERENCE=system"
rem Un entorno antiguo hecho con el Python de uv se rehace con el oficial si ya esta instalado.
if exist "%VENV%\pyvenv.cfg" findstr /c:"cpython-" "%VENV%\pyvenv.cfg" >nul && uv python find --system --python-preference only-system >nul 2>&1 && rmdir /s /q "%VENV%"

echo Preparando el entorno (la primera vez puede descargar Python y tarda un minuto)...
rem --no-dev: sin las herramientas de desarrollo. --inexact: si ya estan (quien programa), no las borra.
uv sync --locked --no-dev --inexact --quiet
if errorlevel 1 goto :error

rem --- Version vX.Y.Z desde git (sin git, como en una copia del .zip, se queda la que trae) ---
uv run --no-sync python scripts\escribir_version.py >nul 2>&1

rem --- La primera vez no hay config.json: el panel abre solo Ajustes en modo guiado,
rem que pregunta idioma, ciudad, agenda, equipos, mercados y noticias y escribe config.json (no va a git).


rem --- Accesos directos: Inicio (arranca con Windows) y Escritorio (para reabrirlo) ---
powershell -NoProfile -ExecutionPolicy Bypass -Command "$w=New-Object -ComObject WScript.Shell; foreach($d in @([Environment]::GetFolderPath('Startup'),[Environment]::GetFolderPath('Desktop'))){ $s=$w.CreateShortcut($d+'\Panel Diario.lnk'); $s.TargetPath=$env:VENV+'\Scripts\pythonw.exe'; $s.Arguments='-m panel_diario'; $s.WorkingDirectory=$env:PD; $s.Description='Panel Diario'; $s.IconLocation=$env:PD+'src\panel_diario\ui\common\logo.ico'; $s.Save() }"
if errorlevel 1 echo Aviso: no se pudieron crear los accesos directos.

echo.
echo Listo. Arrancando el panel:
echo  - Pildora con el tiempo arriba a la derecha del escritorio: clic para desplegar.
echo  - Arrastrala para moverla donde quieras.
echo  - Tambien: icono junto al reloj, o Ctrl+Alt+N.
echo  - Para cambiar la configuracion: Ajustes (boton del engranaje al pie del panel, o clic derecho en el icono junto al reloj).
rem --- Comprobacion del panel real (6.2.1): el propio panel mira en su pagina si tiene textos, datos
rem y titulos traducidos y lo deja en comprobacion.json; no basta con que el log diga que arranco.
set "COMPROBACION=%APPDATA%\PanelDiario\comprobacion.json"
if exist "%COMPROBACION%" del "%COMPROBACION%"
start "" "%VENV%\Scripts\pythonw.exe" -m panel_diario
echo.
echo Comprobando el panel (hasta 90 s)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$f=$env:COMPROBACION; for($i=0; $i -lt 90 -and -not (Test-Path $f); $i++){ Start-Sleep -Seconds 1 }; if(-not (Test-Path $f)){ Write-Host 'El panel no ha dejado su comprobacion: mira %APPDATA%\PanelDiario\panel.log'; exit 1 }; $r=Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json; if($r.ok){ Write-Host ('Panel ' + $r.version + ' comprobado: textos, datos y titulos bien.'); exit 0 }; Write-Host ('El panel ' + $r.version + ' no esta bien: ' + ($r.problemas -join '; ')); exit 1"
if errorlevel 1 goto :error
echo.
%PAUSA%
exit /b 0

:error
echo.
echo Algo ha fallado. Copia el texto de arriba: indica que paso ha fallado y por que.
echo Si no sabes resolverlo, abre una incidencia (issue) en GitHub con ese texto.
%PAUSA%
exit /b 1
