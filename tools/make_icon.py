"""Gera assets/icons/nexus.ico e nexus.png (ícone do NEXUS CONTROL) com Pillow."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "assets" / "icons"
OUT.mkdir(parents=True, exist_ok=True)
S = 1024
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((32, 32, S - 32, S - 32), radius=220, fill=(20, 23, 29, 255), outline=(61, 123, 255, 255), width=28)
pad, w = 270, 110  # letra "N" estilizada
l, r, t, b = pad, S - pad, pad, S - pad
col = (61, 123, 255, 255)
d.polygon([(l, b), (l, t), (l + w, t), (r - w, b - 150), (r - w, t), (r, t), (r, b), (r - w, b), (l + w, t + 150), (l + w, b)], fill=col)
d.ellipse((S - 250, 120, S - 170, 200), fill=(139, 92, 246, 255))
img.resize((512, 512), Image.LANCZOS).save(OUT / "nexus.png")
img.save(OUT / "nexus.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("Ícones gerados em", OUT)
