#!/bin/bash
# Installs Eidolon for this user (Linux): ~/.local/share/eidolon, with a menu entry named "Atelier - Eidolon" that starts
# run.sh (which makes Eidolon's Python environment the first time). --quiet: no closing message.
set -e
cd "$(dirname "$0")"
INST="$HOME/.local/share/eidolon"
mkdir -p "$INST"
tar --exclude=.git --exclude=venv --exclude=models --exclude=__pycache__ --exclude=.github --exclude=site --exclude='*.pyc' -cf - . | (cd "$INST" && tar -xf -)
chmod +x "$INST/run.sh"
APPS="$HOME/.local/share/applications"
mkdir -p "$APPS"
cat > "$APPS/atelier-eidolon.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Atelier - Eidolon
Comment=A picture into a coloured 3D model
Exec=$INST/run.sh
Path=$INST
Icon=$INST/images/eidolon.png
Terminal=true
Categories=Graphics;3DGraphics;
EOF
echo "Installed: $INST"
[ "$1" = "--quiet" ] || echo "Start it from the menu: Atelier - Eidolon. The first start sets up Python (a few minutes)."
