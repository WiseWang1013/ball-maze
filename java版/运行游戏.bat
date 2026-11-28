@echo off
cd /d "%~dp0"
where javaw >nul 2>nul && (start "" javaw -jar "%~dp0game.jar" & exit /b)
where java >nul 2>nul && (start "" java -jar "%~dp0game.jar" & exit /b)
if exist "D:\app\jdk17\bin\javaw.exe" (start "" "D:\app\jdk17\bin\javaw.exe" -jar "%~dp0game.jar" & exit /b)
echo Java not found. Please install Java 8 or newer.
pause