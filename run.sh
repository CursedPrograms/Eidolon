#!/bin/sh
# Eidolon: a picture into a 3D model. Makes venv/ once (with this Python's PyTorch), then opens http://127.0.0.1:7890.
cd "$(dirname "$0")" || exit 1
[ -x venv/bin/python ] || python3 -m venv --system-site-packages venv || exit 1
venv/bin/python -c 'import torch' 2>/dev/null || venv/bin/pip install torch==2.6.0 || exit 1
cmp -s requirements.txt venv/requirements.installed || { venv/bin/pip install -q -r requirements.txt && cp requirements.txt venv/requirements.installed; }
exec venv/bin/python eidolon.py "$@"
