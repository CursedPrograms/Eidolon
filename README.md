[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

<p align="center"><img src="app/logo.png" alt="Eidolon" width="120"></p>

# Eidolon

**Website:** https://cursedprograms.github.io/Eidolon/

**A picture into a 3D model, on your own PC.** Drop in a picture of one object or character and a few seconds later
it stands in the viewer as a coloured 3D model you can turn round, then save for Blender, a game engine, the web or
a 3D printer. Part of [Atelier](https://github.com/CursedPrograms/Atelier).

**The name.** Eidolon is Greek for an image or likeness: a picture given a form you can walk round.

![Eidolon: the picture and the settings on the left, the model in the middle](images/window.jpg)

## What it does

- **One picture in**: a photo, a render or a drawing of one thing: a character, a figure, a shoe, a chair, a toy.
  Drop it, paste it (Ctrl+V) or choose it (Ctrl+O).
- **The background comes off by itself** (or it keeps a picture's own transparency), and the object is centred the
  way the model wants it. "What the model sees" shows the cut-out.
- **A 3D model out** in about 5 seconds on an RTX 2060 (the first one takes longer while TripoSR loads), with its
  colours, watertight, facing the front.
- **Sliders:** object size (how much of the frame it fills), detail (128 to 384), threshold (fuller or thinner),
  smoothing. **Only the main piece** drops stray bits the cut-out kept.
- **The viewer:** drag to turn, scroll to zoom, right-drag to move; turn slowly, wireframe, clay (no colours).
- **Save** as **GLB** (games, Blender, the web), **OBJ**, **STL** (3D printing) or **PLY**, standing on the ground,
  at a real height in centimetres if you like (Ctrl+S).
- **From the command line:** `eidolon.py --make picture.png model.glb [--resolution 256] [--threshold 25]
  [--foreground 0.85] [--smooth 0] [--height 170] [--keep-background]`.

## Start

Run `run.bat` (or `run.ps1`, `run.sh`). The first time it makes its own Python environment, reusing the PyTorch
already on the PC when it has one, and installs Eidolon's few packages; then it opens http://127.0.0.1:7890.
`--lan` serves it to other PCs and phones on the network, `--port N` moves it.

To install it, run `install.bat` (or `install.ps1`; `install.sh` on Linux): it copies Eidolon to
`%LOCALAPPDATA%\Programs\Eidolon` and adds **Atelier - Eidolon** to the Start menu and the Desktop (on Linux, to
`~/.local/share/eidolon` and the applications menu).

TripoSR's model (about 1.7 GB) is read from `F:\AIModels\triposr` when it's there, or downloads once into `models\`
(or set `EIDOLON_MODEL_DIR`).

## Minimum requirements

| | |
| --- | --- |
| **System** | Windows 10 or 11 (Linux and macOS with `run.sh`) |
| **Python** | 3.10 or newer |
| **Graphics** | an NVIDIA card with 4 GB or more for speed; the processor works, slowly |
| **Disk** | about 2 GB for the model, plus PyTorch if the PC doesn't have it |

## Credits

The 3D model comes from [TripoSR](https://github.com/VAST-AI-Research/TripoSR) by Stability AI and Tripo AI (MIT),
included in `tsr/`. The background is removed with U²-Net-p (Apache-2.0); the viewer is
[three.js](https://threejs.org) (MIT). See [NOTICE](NOTICE).

---

<br>
<div align="center">
<a href="https://github.com/Farica-Kimora">Farica☆Kimora</a> © Cursed Entertainment 2026
</div>
<br>
<div align="center">
<a href="https://cursed-entertainment.itch.io/" target="_blank">
    <img src="https://github.com/CursedPrograms/cursedentertainment/raw/main/images/logos/logo-wide-grey.png"
        alt="CursedEntertainment Logo" style="width:250px;">
</a>
</div>
<br>
<div align="center">
  <a href="https://github.com/SynthWomb" target="_blank">
    <img src="https://github.com/SynthWomb/synth.womb/raw/main/logos/synthwomb07.png" alt="SynthWomb" style="width:200px;"/>
  </a>
</div>
