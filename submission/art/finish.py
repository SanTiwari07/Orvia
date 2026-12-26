"""Add the glow and a soft shade behind the words, then save each picture as a JPEG.

    python finish.py <rendered folder> <out folder>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

# Which side of each picture carries words, and how strongly to shade it.
SHADE = {"hero": ("left", 0.55), "ringing": ("left", 0.45), "fork": ("top", 0.45), "gate": ("left", 0.5),
         "checks": ("top", 0.35), "town": ("top", 0.8), "horizon": ("top", 0.45)}


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for png in sorted(src.glob("*.png")):
        if png.stem.endswith("_mask"):
            continue
        img = Image.open(png).convert("RGB")
        base = np.asarray(img, np.float32) / 255
        bright = Image.fromarray((np.clip((base - 0.16) / 0.84, 0, 1) * 255).astype(np.uint8))
        for radius, gain in ((6, 0.75), (20, 0.65), (70, 0.55)):
            halo = np.asarray(bright.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255
            base = 1 - (1 - base) * (1 - np.clip(halo * gain, 0, 1))
        h, w, _ = base.shape
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        side, strength = SHADE.get(png.stem, ("left", 0.4))
        t = xx / w if side == "left" else yy / h
        shade = 1 - strength * np.clip((0.62 - t) / 0.5, 0, 1)
        vignette = 1 - 0.35 * np.clip((((xx / w - 0.5) * 2) ** 2 + ((yy / h - 0.5) * 2) ** 2 - 0.55) / 1.4, 0, 1)
        base *= (shade * vignette)[..., None]
        mask_file = src / f"{png.stem}_mask.png"
        if mask_file.exists():
            mask = np.asarray(Image.open(mask_file).convert("L").filter(ImageFilter.GaussianBlur(1)), np.float32)[..., None] / 255
            base = base * (1 - mask) + np.asarray(img, np.float32) / 255 * 0.94 * mask
        rng = np.random.default_rng(1)
        base += rng.normal(0, 0.004, base.shape[:2])[..., None]
        Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).resize((1920, 1080), Image.LANCZOS).save(
            out / f"{png.stem}.jpg", quality=88, optimize=True)
        print("finished", png.stem)


main()
