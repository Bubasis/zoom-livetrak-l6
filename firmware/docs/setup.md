# Build from source

Everything here runs offline on your computer; nothing talks to the mixer
until you install (see the [README](../README.md#install)). On Windows, or
without Python, use the [browser patcher](https://bubasis.github.io/zoom-livetrak-l6/)
instead.

## 1. Requirements

macOS or Linux and **Python 3.12 or newer**. The compiler comes as a Python
package (zig 0.13). Node.js is optional; with it, the checks also run the
browser patcher's own code.

## 2. Python environment

From the `firmware/` folder:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 3. Zoom's v1.20 firmware

Download **L6 v1.20** from Zoom's
[L6 support page](https://zoomcorp.com/en/us/digital-mixer-multi-track-recorders/digital-mixer-recorder/livetrak-l6-final/l6-support/)
(the LiveTrak **L6**, not the L6max, which has its own firmware). Unzip it and
copy `L6_v1.20_E/L6.BIN` to `Reference/L6_v1.20_E/L6.BIN`, then check it:

```sh
shasum -a 256 Reference/L6_v1.20_E/L6.BIN
```

```text
64f1f36b8383176b5d841911fbf3c16205139a313ee88be906f313b1a98a33fb
```

The tools refuse any other file. `Reference/` is ignored by git: Zoom's
firmware is never committed.

## 4. Build and check

Run every offline check (a few minutes):

```sh
python tools/firmware/verify_scenes_all.py
python tests/emulation/verify_patcher.py
```

Build the release:

```sh
PYTHONPATH=tools/firmware:tools/device python tools/firmware/build_release.py
```

This writes `release/2.0.0/`: `L6.BIN`, `SHA256SUMS`, `manifest.json` and
`recipe.json` (the same release for the browser patcher, also copied to
`patcher/recipes/`). The image is reproducible: the build stops if it differs
from the published hash:

```text
ef6368ba1c396351d0c9c2c80abd6b3b30e1c96131a8949df31983b05ac17d94  L6.BIN
```

An independent review of the image (it is reconstructed from the compiled
code and checked against Zoom's protected regions):

```sh
PYTHONPATH=tools/firmware:tools/device python tools/firmware/review_scenes_image.py
```

Then [install](../README.md#install).

## Trying the patcher locally

```sh
python -m http.server -d patcher
```

Open http://localhost:8000 (opening `index.html` as a file cannot load the
recipe).

## Local files

`Reference/`, `release/`, `build/`, `analysis/`, `.zig-cache/` and
`src/**/*.elf` are build inputs or output and are ignored by git.
