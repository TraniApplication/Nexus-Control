@echo off
setlocal
cd /d "%~dp0"
echo ==============================================
echo   NEXUS CONTROL - build (Windows 10/11 x64)
echo   Uso: build.bat            ^> pasta dist\NexusControl\NexusControl.exe + instalador
echo        build.bat onefile    ^> arquivo unico dist\NexusControl.exe
echo ==============================================

where py >nul 2>nul
if %errorlevel%==0 (set "PY=py -3") else (set "PY=python")
%PY% --version
if errorlevel 1 goto :nopython

if not exist ".venv\Scripts\python.exe" (
  %PY% -m venv .venv
  if errorlevel 1 goto :fail
)
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 goto :fail

python tools\make_icon.py
if errorlevel 1 goto :fail

python tests\test_logic.py
if errorlevel 1 goto :fail

if exist build\pyi rmdir /s /q build\pyi
if exist dist rmdir /s /q dist
if /i "%~1"=="onefile" set NEXUS_ONEFILE=1
pyinstaller --noconfirm --workpath build\pyi --distpath dist NexusControl.spec
if errorlevel 1 goto :fail

if /i "%~1"=="onefile" (
  echo.
  echo [OK] Gerado: dist\NexusControl.exe
  goto :end
)
echo.
echo [OK] Gerado: dist\NexusControl\NexusControl.exe

set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" goto :noinno
"%ISCC%" installer\NexusControl.iss
if errorlevel 1 goto :fail
echo [OK] Instalador: installer\Output\NexusControl_Setup.exe
goto :end

:noinno
echo [AVISO] Inno Setup 6 nao encontrado - instalador nao gerado.
echo         Instale em https://jrsoftware.org/isdl.php e rode build.bat novamente.
goto :end

:nopython
echo [ERRO] Python 3.10+ nao encontrado. Instale em https://www.python.org/downloads/ (marque "Add to PATH").
exit /b 1

:fail
echo [ERRO] O build falhou. Veja as mensagens acima.
exit /b 1

:end
endlocal
