"""Dev tool: turn an image into ASCII art for the terminal.

Usage: python tools/make_ascii.py <image> data/art/reminder_portrait.txt [width]
Needs Pillow locally (pip install pillow); the game container doesn't.
"""
import sys

from PIL import Image, ImageOps

RAMP = " .,:;-=+*#%@"  # dark -> bright (for dark terminals)


def to_ascii(path: str, width: int) -> str:
    img = ImageOps.autocontrast(Image.open(path).convert("L"), cutoff=2)
    w, h = img.size
    img = img.crop((int(w * 0.22), int(h * 0.05), int(w * 0.82), int(h * 0.78)))  # face and shoulders
    w, h = img.size
    height = int(h / w * width * 0.5)  # terminal cells are ~2x taller than wide
    img = img.resize((width, height))
    px = list(img.tobytes())
    rows = ["".join(RAMP[p * (len(RAMP) - 1) // 255] for p in px[r * width:(r + 1) * width]) for r in range(height)]
    return "\n".join(r.rstrip() for r in rows) + "\n"


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    width = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    with open(dst, "w", encoding="utf-8") as f:
        f.write(to_ascii(src, width))
