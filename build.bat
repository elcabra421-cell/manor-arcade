@echo off
cd /d "%~dp0"
echo ============================================
echo   Manor Arcade - Build con PyInstaller
echo ============================================
echo.

set PYINST=C:\Users\elpol\AppData\Local\Python\pythoncore-3.14-64\Scripts\pyinstaller.exe
if not exist "%PYINST%" (
    echo [ERROR] PyInstaller no encontrado en %PYINST%
    echo Instálalo con:  pip install pyinstaller
    pause
    exit /b 1
)

:: Limpiar builds anteriores
echo [1/3] Limpiando build anterior...
if exist build rmdir /s /q build
if exist dist\ManorArcade rmdir /s /q dist\ManorArcade

:: Build
echo [2/3] Compilando Manor Arcade...
"%PYINST%" "manor.spec" --clean --noconfirm
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] El build falló. Revisa los mensajes arriba.
    pause
    exit /b 1
)

:: Copiar carpetas de usuario (no van dentro del exe)
echo [3/3] Copiando carpetas de datos...
set DEST=dist\ManorArcade

if not exist "%DEST%\roms"  mkdir "%DEST%\roms"
if not exist "%DEST%\bios"  mkdir "%DEST%\bios"
if not exist "%DEST%\data"  mkdir "%DEST%\data"

:: Copiar saves existentes (memoria de PS2, estados de guardado, etc.)
if exist saves xcopy /E /I /Q saves "%DEST%\saves"

:: Copiar portadas y vídeos de assets (pueden ser grandes, se copian aparte)
if exist assets\covers  xcopy /E /I /Q assets\covers  "%DEST%\assets\covers"
if exist assets\videos  xcopy /E /I /Q assets\videos  "%DEST%\assets\videos"
if exist assets\music   xcopy /E /I /Q assets\music   "%DEST%\assets\music"

:: Copiar emuladores
if exist emulators xcopy /E /I /Q emulators "%DEST%\emulators"

:: Activar modo portable en los emuladores (configs se guardan en su propia carpeta)
if exist "%DEST%\emulators\pcsx2"       type nul > "%DEST%\emulators\pcsx2\portable.ini"
if exist "%DEST%\emulators\duckstation" type nul > "%DEST%\emulators\duckstation\portable.txt"
if exist "%DEST%\emulators\ppsspp"      type nul > "%DEST%\emulators\ppsspp\portable.ini"
if exist "%DEST%\emulators\mgba"        type nul > "%DEST%\emulators\mgba\portable.ini"
if exist "%DEST%\emulators\dolphin"     if not exist "%DEST%\emulators\dolphin\User" mkdir "%DEST%\emulators\dolphin\User"

:: Crear carpetas de BIOS
if not exist "%DEST%\bios\ps2" mkdir "%DEST%\bios\ps2"
if not exist "%DEST%\bios\ps1" mkdir "%DEST%\bios\ps1"

:: Copiar BIOS si ya las tienes en tu máquina
if exist bios\ps2 xcopy /E /I /Q bios\ps2 "%DEST%\bios\ps2"
if exist bios\ps1 xcopy /E /I /Q bios\ps1 "%DEST%\bios\ps1"

:: La config de PCSX2 la escribe Manor Arcade al lanzar el primer juego

:: Copiar instalador de Visual C++ Redistributable (requerido por los emuladores)
if exist "vc_redist.x64.exe" copy /Y "vc_redist.x64.exe" "%DEST%\vc_redist.x64.exe"

echo.
echo ============================================
echo   Build completado: dist\ManorArcade\
echo   Ejecuta: dist\ManorArcade\ManorArcade.exe
echo ============================================
echo.
echo IMPORTANTE: Si es la primera vez en una PC nueva,
echo el cliente debe ejecutar vc_redist.x64.exe primero.
pause
