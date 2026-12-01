# Installs Eidolon for this user (%LOCALAPPDATA%\Programs\Eidolon, Start menu and Desktop shortcuts named "Atelier - Eidolon"), through install.bat.
& cmd /c "`"$PSScriptRoot\install.bat`" $args"
exit $LASTEXITCODE
