@echo off
rem Eidolon: a picture into a 3D model. The first time it makes venv\ (reusing this PC's PyTorch when it has a CUDA
rem one; otherwise it installs PyTorch) and Eidolon's few packages; then it opens http://127.0.0.1:7890.
rem TripoSR's model (1.7 GB) comes from F:\AIModels\triposr, or downloads once. Anything after the name goes on to
rem eidolon.py (--port N, --lan, --make PICTURE OUT.glb ...).
setlocal
cd /d "%~dp0"
where python >nul 2>nul || (echo Python 3.10+ isn't on the PATH: get it from python.org.& pause & exit /b 1)
if not exist venv\Scripts\python.exe python -m venv --system-site-packages venv || goto :fail
set "PY=%~dp0venv\Scripts\python.exe"
rem (not an if-block: %INDEX% inside one is read before its set lines run, so pip got an empty --index-url)
"%PY%" -c "import torch" 2>nul && goto :torch_ok
set "INDEX=https://download.pytorch.org/whl/cpu"
where nvidia-smi >nul 2>nul && set "INDEX=https://download.pytorch.org/whl/cu124"
echo Installing PyTorch, a few GB, once ...
"%PY%" -m pip install --no-cache-dir torch==2.6.0 --index-url %INDEX% || goto :fail
:torch_ok
fc /b requirements.txt venv\requirements.installed >nul 2>&1
if errorlevel 1 (
    echo Installing Eidolon's packages, once ...
    "%PY%" -m pip install -q -r requirements.txt || goto :fail
    copy /y requirements.txt venv\requirements.installed >nul
)
"%PY%" eidolon.py %*
exit /b
:fail
echo Setup failed, see above.
pause
exit /b 1
