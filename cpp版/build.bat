@echo off
rem Rebuild the C++ version. ASCII only on purpose (encoding-proof).
setlocal
set "VSWHERE=C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe"
set "VSDIR="
if exist "%VSWHERE%" for /f "usebackq delims=" %%i in (`"%VSWHERE%" -products * -latest -property installationPath`) do set "VSDIR=%%i"
if not defined VSDIR (
  if exist "D:\app\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" set "VSDIR=D:\app\Microsoft Visual Studio\18\Community"
)
if not defined VSDIR (
  echo Visual Studio C++ tools not found.
  pause
  exit /b 1
)
cd /d "%~dp0"
call "%VSDIR%\VC\Auxiliary\Build\vcvars64.bat" >nul
cl /nologo /EHsc /O2 /utf-8 /MT main.cpp /Fe:game.exe /Fo:main.obj /link /SUBSYSTEM:WINDOWS user32.lib gdi32.lib
if exist main.obj del main.obj
if exist game.exe (
  echo Build OK: game.exe
) else (
  echo Build FAILED
)
pause
