"""Génère les images BMP pour l'assistant d'installation Inno Setup."""
from PIL import Image, ImageDraw, ImageFont
import math, os

os.makedirs(os.path.dirname(__file__), exist_ok=True)


def draw_bird_silhouette(d, cx, cy, size, color):
    s = size / 256
    bx, by = cx, cy
    body_pts = [
        (bx - 0.18*size*s, by + 0.04*size*s),
        (bx - 0.06*size*s, by - 0.06*size*s),
        (bx + 0.05*size*s, by - 0.08*size*s),
        (bx + 0.16*size*s, by - 0.03*size*s),
        (bx + 0.10*size*s, by + 0.06*size*s),
        (bx + 0.00*size*s, by + 0.08*size*s),
        (bx - 0.08*size*s, by + 0.07*size*s),
    ]
    d.polygon(body_pts, fill=color)
    wing_l = [
        (bx - 0.06*size*s, by - 0.01*size*s),
        (bx - 0.24*size*s, by + 0.12*size*s),
        (bx - 0.30*size*s, by + 0.18*size*s),
        (bx - 0.08*size*s, by + 0.05*size*s),
    ]
    d.polygon(wing_l, fill=color)
    wing_r = [
        (bx + 0.08*size*s, by - 0.01*size*s),
        (bx + 0.28*size*s, by + 0.10*size*s),
        (bx + 0.33*size*s, by + 0.16*size*s),
        (bx + 0.10*size*s, by + 0.05*size*s),
    ]
    d.polygon(wing_r, fill=color)
    hr = size * 0.055 * s
    d.ellipse([bx-0.10*size*s-hr, by-0.06*size*s-hr,
               bx-0.10*size*s+hr, by-0.06*size*s+hr], fill=color)
    beak = [
        (bx-0.16*size*s, by-0.07*size*s),
        (bx-0.24*size*s, by-0.05*size*s),
        (bx-0.17*size*s, by-0.02*size*s),
    ]
    d.polygon(beak, fill=color)


def draw_reticule(d, cx, cy, r, color, lw=2):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=color, width=lw)
    gap = r * 0.2
    d.line([(cx-r, cy), (cx-gap, cy)], fill=color, width=lw)
    d.line([(cx+gap, cy), (cx+r, cy)], fill=color, width=lw)
    d.line([(cx, cy-r), (cx, cy-gap)], fill=color, width=lw)
    d.line([(cx, cy+gap), (cx, cy+r)], fill=color, width=lw)
    d.ellipse([cx-3, cy-3, cx+3, cy+3], fill=color)


# — Bannière latérale (164 x 314 px) —
banner = Image.new("RGB", (164, 314), (15, 23, 42))
d = ImageDraw.Draw(banner)

# Dégradé vertical
for y in range(314):
    ratio = y / 314
    r = int(15 + (30 - 15) * ratio)
    g = int(23 + (58 - 23) * ratio)
    b = int(42 + (92 - 42) * ratio)
    d.line([(0, y), (164, y)], fill=(r, g, b))

# Décorations cercles
for i, (cx, cy, radius, alpha) in enumerate([
    (82, 80, 55, 60), (82, 80, 38, 80), (82, 80, 22, 100),
]):
    overlay = Image.new("RGBA", banner.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse([cx-radius, cy-radius, cx+radius, cy+radius],
               outline=(59, 130, 246, alpha), width=2)
    banner = Image.alpha_composite(banner.convert("RGBA"), overlay).convert("RGB")
    d = ImageDraw.Draw(banner)

draw_reticule(d, 82, 80, 52, (59, 130, 246), lw=2)
draw_bird_silhouette(d, 82, 78, 80, (248, 250, 252))

# Ligne séparatrice
d.line([(20, 155), (144, 155)], fill=(59, 130, 246), width=1)

# Texte
d.text((82, 170), "PétrelDetect", fill=(248, 250, 252), anchor="mm")
d.text((82, 192), "v1.0", fill=(100, 116, 139), anchor="mm")
d.text((82, 240), "Détection automatique", fill=(148, 163, 184), anchor="mm")
d.text((82, 258), "pétrels & rats", fill=(148, 163, 184), anchor="mm")
d.text((82, 295), "© Conservation Pétrels", fill=(71, 85, 105), anchor="mm")

banner.save(os.path.join(os.path.dirname(__file__), "wizard_banner.bmp"))
print("wizard_banner.bmp généré (164x314)")


# — Petite icône (55 x 55 px) —
icon_small = Image.new("RGB", (55, 55), (15, 23, 42))
d = ImageDraw.Draw(icon_small)
draw_reticule(d, 27, 27, 22, (59, 130, 246), lw=2)
draw_bird_silhouette(d, 27, 26, 40, (248, 250, 252))
icon_small.save(os.path.join(os.path.dirname(__file__), "wizard_icon.bmp"))
print("wizard_icon.bmp généré (55x55)")

print("\nTout est prêt. Ouvre Inno Setup et compile petrel_detect_setup.iss")
