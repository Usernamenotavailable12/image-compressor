# imgpress — Batch Image Compressor → Progressive JPEG

Convert PNG / JPG / JPEG images to web-optimised **Progressive JPEGs** in one command.

## Features

- Outputs **Progressive JPEG** (SOF2) — images render top-to-bottom as they load in browsers
- Smart compression: if the output would be *larger* than the input, the file is skipped automatically
- Batch processing: files, globs, whole directories (recursive)
- Optional downscaling (`--max-width` / `--max-height`)
- EXIF / metadata stripping (`--strip-meta`)
- Preserves directory tree structure (`--keep-tree`)
- Coloured, per-file stats with total savings summary

---

## Building the Windows .exe

You need **Python 3.9+** installed (https://python.org — tick "Add to PATH").

**Option A — double-click:**
```
build_windows.bat
```

**Option B — manual commands in PowerShell / CMD:**
```powershell
pip install pillow pyinstaller
pyinstaller --onefile --console --name imgpress imgpress.py
```

The executable lands at `dist\imgpress.exe`.  
Copy it anywhere — no Python installation required on the target machine.

---

## Usage

```
imgpress [OPTIONS] FILE [FILE ...]
```

### Arguments

| Argument | Description |
|---|---|
| `FILE ...` | Input files, glob patterns, or directories |

### Options

| Option | Default | Description |
|---|---|---|
| `-q`, `--quality` | `82` | JPEG quality 1–95 |
| `-o`, `--output DIR` | *(next to originals)* | Output directory |
| `--suffix TEXT` | *(none)* | Suffix added to filename stem, e.g. `_web` |
| `--max-width PX` | *(no limit)* | Downscale images wider than PX |
| `--max-height PX` | *(no limit)* | Downscale images taller than PX |
| `--strip-meta` | off | Strip EXIF / metadata |
| `--keep-tree` | off | Mirror source directory tree under `--output` |
| `--overwrite` | off | Overwrite existing output files |
| `--no-revert` | off | Keep output even if it ends up larger than input |

---

## Examples

```bash
# Single file
imgpress photo.png

# All JPGs in current folder, quality 75, into compressed/
imgpress *.jpg -q 75 -o compressed\

# Entire directory, cap width at 1920 px, strip EXIF
imgpress images\ -q 80 --max-width 1920 --strip-meta

# Recursive glob, preserve folder structure, add _web suffix
imgpress **\*.png -o out\ --keep-tree --suffix _web

# Force output even if slightly larger, always overwrite
imgpress *.jpg -o web\ --no-revert --overwrite
```

---

## Quality guide

| Quality | Use case |
|---|---|
| 60–70 | Thumbnails, previews |
| 75–82 | General web (recommended) |
| 85–90 | Photography portfolios |
| 92–95 | Near-lossless archiving |

---

## How Progressive JPEG works

A standard (baseline) JPEG loads from top to bottom — the browser shows a growing
strip of image. A **Progressive JPEG** encodes the image in multiple passes:

1. First pass — very low quality, full frame visible immediately
2. Subsequent passes — progressively sharpen detail

This makes pages *feel* faster even on slow connections.
The file size is usually the same or slightly smaller than baseline.
