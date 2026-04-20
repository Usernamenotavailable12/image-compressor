#!/usr/bin/env python3
"""
imgpress — Batch image compressor → Progressive JPEG
Usage: imgpress [OPTIONS] FILE [FILE ...]

Converts PNG/JPG/JPEG images to optimised, web-ready Progressive JPEGs.
"""

import argparse
import sys
import os
import glob
from pathlib import Path

try:
    from PIL import Image, ImageFile
    ImageFile.LOAD_TRUNCATED_IMAGES = True
except ImportError:
    sys.exit("[ERROR] Pillow is not installed. Run: pip install Pillow")

# ── ANSI colours (disabled automatically on Windows without colour support) ──
RESET  = "\033[0m"
BOLD   = "\033[1m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
RED    = "\033[31m"
CYAN   = "\033[36m"
GREY   = "\033[90m"

def colour_ok():
    """True if the terminal is likely to render ANSI codes."""
    if os.name == "nt":
        # Windows 10 1511+ supports ANSI in conhost / Windows Terminal
        import ctypes
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
            return True
        except Exception:
            return False
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()

USE_COLOUR = colour_ok()

def c(code, text):
    return f"{code}{text}{RESET}" if USE_COLOUR else text


def human(n_bytes):
    for unit in ("B", "KB", "MB", "GB"):
        if abs(n_bytes) < 1024:
            return f"{n_bytes:.1f} {unit}"
        n_bytes /= 1024
    return f"{n_bytes:.1f} TB"


def resolve_inputs(patterns):
    """Expand globs, walk directories, de-duplicate, return sorted list of Paths."""
    seen = set()
    result = []
    exts = {".png", ".jpg", ".jpeg"}

    for pat in patterns:
        p = Path(pat)
        if p.is_dir():
            candidates = []
            for ext in exts:
                candidates.extend(p.rglob(f"*{ext}"))
                candidates.extend(p.rglob(f"*{ext.upper()}"))
        else:
            candidates = [Path(g) for g in glob.glob(pat, recursive=True)] or [p]

        for c_path in candidates:
            if c_path.suffix.lower() in exts and c_path not in seen:
                seen.add(c_path)
                result.append(c_path)

    return sorted(result)


def compress_image(src: Path, dst: Path, quality: int,
                   max_w: int, max_h: int, strip_meta: bool) -> dict:
    """
    Load *src*, optionally resize, save as progressive JPEG to *dst*.
    Returns a stats dict.
    """
    orig_size = src.stat().st_size

    img = Image.open(src)

    # ── Normalise colour mode ─────────────────────────────────────────────────
    if img.mode in ("RGBA", "LA", "P"):
        # Flatten transparency onto a white canvas
        bg = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        bg.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
        img = bg
    elif img.mode != "RGB":
        img = img.convert("RGB")

    orig_w, orig_h = img.size

    # ── Optional downscale ────────────────────────────────────────────────────
    if max_w or max_h:
        mw = max_w or orig_w
        mh = max_h or orig_h
        img.thumbnail((mw, mh), Image.LANCZOS)

    new_w, new_h = img.size

    # ── Strip EXIF / metadata ─────────────────────────────────────────────────
    if strip_meta:
        import io as _io
        buf = _io.BytesIO()
        img.save(buf, format="BMP")
        buf.seek(0)
        img = Image.open(buf)
        img.load()

    # ── Save as Progressive JPEG ──────────────────────────────────────────────
    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(
        dst,
        format="JPEG",
        quality=quality,
        optimize=True,
        progressive=True,   # ← the key flag
        subsampling=2 if quality < 85 else 0,   # 4:2:0 for smaller files, 4:4:4 for high quality
    )

    new_size = dst.stat().st_size
    saved    = orig_size - new_size
    ratio    = saved / orig_size * 100 if orig_size else 0

    return {
        "orig_size": orig_size,
        "new_size":  new_size,
        "saved":     saved,
        "ratio":     ratio,
        "orig_dim":  (orig_w, orig_h),
        "new_dim":   (new_w, new_h),
    }


def build_dst(src: Path, out_dir: Path | None,
              suffix: str, keep_tree: bool, root: Path) -> Path:
    stem  = src.stem + suffix
    fname = stem + ".jpg"

    if out_dir:
        if keep_tree:
            try:
                rel = src.relative_to(root)
            except ValueError:
                rel = Path(src.name)
            return out_dir / rel.parent / fname
        return out_dir / fname
    else:
        return src.parent / fname


def print_row(src, dst, stats, skip_reason=None):
    name = c(CYAN, src.name)
    if skip_reason:
        print(f"  {name}  {c(YELLOW, '⚠ skipped')} — {skip_reason}")
        return

    arrow  = "→"
    ratio  = stats["ratio"]
    colour = GREEN if ratio > 0 else YELLOW

    dim_change = ""
    if stats["orig_dim"] != stats["new_dim"]:
        ow, oh = stats["orig_dim"]
        nw, nh = stats["new_dim"]
        dim_change = c(GREY, f"  [{ow}×{oh} → {nw}×{nh}]")

    saved_bytes = stats["saved"]
    if ratio > 0:
        saved_str = c(GREEN, f"-{human(saved_bytes)} ({ratio:.1f}%)")
    else:
        saved_str = c(YELLOW, f"+{human(-saved_bytes)} (larger — kept original)")

    print(
        f"  {name}"
        f"  {c(GREY, human(stats['orig_size']))} {arrow} "
        f"{c(GREY, human(stats['new_size']))}  {saved_str}{dim_change}"
    )

    if ratio < 0:
        # Output would be bigger — revert to copying original as-is? Or just warn.
        pass


def main():
    ap = argparse.ArgumentParser(
        prog="imgpress",
        description="Compress PNG/JPG images → web Progressive JPEG",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  imgpress photo.png                        # compress single file
  imgpress *.jpg -q 75 -o compressed/      # all JPGs, quality 75, into folder
  imgpress images/ -q 80 --max-width 1920  # whole directory, cap width
  imgpress **/*.png -o out/ --keep-tree    # preserve directory structure
        """,
    )
    ap.add_argument("inputs",      nargs="+",  metavar="FILE",  help="Input files, globs, or directories")
    ap.add_argument("-q","--quality", type=int, default=82,     help="JPEG quality 1-95 (default: 82)")
    ap.add_argument("-o","--output",  metavar="DIR",            help="Output directory (default: alongside originals)")
    ap.add_argument("--suffix",       default="",               help="Suffix added to stem, e.g. '_web'")
    ap.add_argument("--max-width",    type=int, default=0,      metavar="PX", help="Downscale if wider than PX")
    ap.add_argument("--max-height",   type=int, default=0,      metavar="PX", help="Downscale if taller than PX")
    ap.add_argument("--strip-meta",   action="store_true",      help="Strip EXIF / metadata")
    ap.add_argument("--keep-tree",    action="store_true",      help="Preserve directory tree under --output")
    ap.add_argument("--overwrite",    action="store_true",      help="Overwrite existing output files")
    ap.add_argument("--no-revert",    action="store_true",      help="Keep output even if it is larger than input")
    args = ap.parse_args()

    if not 1 <= args.quality <= 95:
        ap.error("--quality must be between 1 and 95")

    files = resolve_inputs(args.inputs)
    if not files:
        sys.exit(c(RED, "[ERROR] No matching image files found."))

    out_dir = Path(args.output) if args.output else None
    root    = Path(args.inputs[0]) if len(args.inputs) == 1 else Path(".")

    print(c(BOLD, f"\n  imgpress  •  {len(files)} file(s)  •  quality {args.quality}\n"))

    total_orig = total_new = 0
    ok = skipped = errors = 0

    for src in files:
        dst = build_dst(src, out_dir, args.suffix, args.keep_tree, root)

        # Avoid clobbering itself when suffix="" and src is already a .jpg
        if dst.resolve() == src.resolve():
            dst = src.parent / (src.stem + "_web.jpg")

        if dst.exists() and not args.overwrite:
            print_row(src, dst, None, skip_reason="output exists (use --overwrite)")
            skipped += 1
            continue

        try:
            stats = compress_image(src, dst, args.quality,
                                   args.max_width, args.max_height, args.strip_meta)
        except Exception as exc:
            print(f"  {c(CYAN, src.name)}  {c(RED, '[ERROR]')} {exc}")
            errors += 1
            continue

        # If output is bigger and user hasn't set --no-revert, remove it and warn
        if stats["ratio"] < 0 and not args.no_revert:
            dst.unlink(missing_ok=True)
            print_row(src, dst, stats)
            skipped += 1
            continue

        total_orig += stats["orig_size"]
        total_new  += stats["new_size"]
        print_row(src, dst, stats)
        ok += 1

    # ── Summary ───────────────────────────────────────────────────────────────
    total_saved = total_orig - total_new
    total_ratio = total_saved / total_orig * 100 if total_orig else 0

    print()
    print(c(BOLD, "  Summary"))
    print(f"  Processed : {c(GREEN, str(ok))}  skipped: {skipped}  errors: {c(RED, str(errors)) if errors else '0'}")
    if ok:
        print(f"  Total     : {human(total_orig)} → {human(total_new)}  "
              f"{c(GREEN, f'saved {human(total_saved)} ({total_ratio:.1f}%)')}")
    print()


if __name__ == "__main__":
    main()
