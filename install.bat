@echo off
setlocal
cd /d "%~dp0"
rem Installs Eidolon for this user: %LOCALAPPDATA%\Programs\Eidolon, with Start menu and Desktop shortcuts named
rem "Atelier - Eidolon". The shortcuts start run.bat, which makes Eidolon's Python environment the first time.
rem --quiet: no closing message.
set "INST=%LOCALAPPDATA%\Programs\Eidolon"
if not exist "%INST%" mkdir "%INST%"
rem everything but the repository, this PC's environment and models, which run.bat makes again there
robocopy "%~dp0." "%INST%" /E /NFL /NDL /NJH /NJS /NP /XD .git venv models __pycache__ .github site /XF *.pyc >nul
if errorlevel 8 ( echo Couldn't copy to %INST% & exit /b 1 )
powershell -NoProfile -Command "$s=New-Object -ComObject WScript.Shell; foreach($d in @([Environment]::GetFolderPath('Programs'),[Environment]::GetFolderPath('Desktop'))){ Remove-Item (Join-Path $d 'Eidolon.lnk') -Force -ErrorAction SilentlyContinue; $l=$s.CreateShortcut((Join-Path $d 'Atelier - Eidolon.lnk')); $l.TargetPath='%INST%\run.bat';$l.WorkingDirectory='%INST%'; $l.IconLocation='%INST%\images\eidolon.ico,0'; $l.Description='Eidolon: a picture into a coloured 3D model'; $l.WindowStyle=7; $l.Save() }"
echo Installed: %INST%
if /i not "%~1"=="--quiet" echo Start it from the Start menu or the Desktop: "Atelier - Eidolon". The first start sets up Python (a few minutes).
exit /b 0
