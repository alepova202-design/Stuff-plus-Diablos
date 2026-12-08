"""Recorta las capturas del dashboard y les pone marcadores numerados (coordenadas en px CSS; captura a 1.5x)."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SRC, DST = Path(sys.argv[1]), Path(sys.argv[2])
K = 1.5
ORANGE = (232, 112, 42)
FONT = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", int(19 * K))

SHOTS = {  # nombre: (alto de recorte, [(x, y), ...] esquina de cada elemento)
    "portada": (980, [(53, 324), (53, 495), (837, 495), (53, 751)]),
    "simulador": (1462, [(55, 263), (58, 695), (453, 265), (453, 433), (55, 988)]),
    "plan": (1160, [(55, 208), (56, 286), (56, 485), (56, 666), (934, 667)]),
    "conteo": (920, [(53, 208), (53, 285), (823, 285)]),
    "caida": (900, [(55, 199), (55, 287), (55, 362), (55, 790)]),
}

for name, (h, marks) in SHOTS.items():
    im = Image.open(SRC / f"{name}.png").convert("RGB")
    im = im.crop((0, 0, im.width, min(im.height, int(h * K))))
    d = ImageDraw.Draw(im)
    r = 15 * K
    for i, (x, y) in enumerate(marks, 1):
        cx, cy = (x - 24) * K, (y - 4) * K
        d.ellipse((cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3), fill=(255, 255, 255))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ORANGE)
        d.text((cx, cy + 1), str(i), fill=(255, 255, 255), font=FONT, anchor="mm")
    im.save(DST / f"manual_{name}.png", optimize=True)
    print(name, im.size)
