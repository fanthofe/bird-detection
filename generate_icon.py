"""Génère l'icône PétrelDetect : silhouette d'oiseau + cercle de détection bleu."""
from PIL import Image, ImageDraw
import math


def draw_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size / 256  # facteur d'échelle

    # — Fond dégradé sombre arrondi —
    for i in range(int(128 * s)):
        alpha = int(220 * (1 - i / (128 * s)))
        d.rounded_rectangle(
            [i, i, size - i, size - i],
            radius=int(32 * s),
            outline=(15, 23, 42, alpha),
        )
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=int(32 * s), fill=(15, 23, 42, 235))

    # — Cercle de détection bleu (extérieur) —
    cx, cy = size * 0.52, size * 0.50
    r_outer = size * 0.40
    lw = max(2, int(4 * s))
    d.ellipse(
        [cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer],
        outline=(59, 130, 246, 255),
        width=lw,
    )

    # — Cercle intérieur pointillé —
    r_inner = size * 0.26
    n_dots = 24
    dot_r = max(1, int(2.5 * s))
    for i in range(n_dots):
        angle = 2 * math.pi * i / n_dots
        px = cx + r_inner * math.cos(angle)
        py = cy + r_inner * math.sin(angle)
        if i % 2 == 0:
            d.ellipse([px - dot_r, py - dot_r, px + dot_r, py + dot_r], fill=(96, 165, 250, 200))

    # — Réticule (croix bleue) —
    gap = size * 0.08
    arm = size * 0.14
    lw2 = max(1, int(2 * s))
    # horizontal
    d.line([(cx - r_outer + lw, cy), (cx - gap, cy)], fill=(59, 130, 246, 255), width=lw2)
    d.line([(cx + gap, cy), (cx + r_outer - lw, cy)], fill=(59, 130, 246, 255), width=lw2)
    # vertical
    d.line([(cx, cy - r_outer + lw), (cx, cy - gap)], fill=(59, 130, 246, 255), width=lw2)
    d.line([(cx, cy + gap), (cx, cy + r_outer - lw)], fill=(59, 130, 246, 255), width=lw2)

    # — Silhouette oiseau (pétrel en vol) —
    # Corps
    bx, by = size * 0.50, size * 0.46
    body_pts = [
        (bx - 0.18 * size, by + 0.04 * size),
        (bx - 0.06 * size, by - 0.06 * size),
        (bx + 0.05 * size, by - 0.08 * size),
        (bx + 0.16 * size, by - 0.03 * size),
        (bx + 0.10 * size, by + 0.06 * size),
        (bx + 0.00 * size, by + 0.08 * size),
        (bx - 0.08 * size, by + 0.07 * size),
    ]
    d.polygon(body_pts, fill=(248, 250, 252, 255))

    # Aile gauche (déployée vers le bas-gauche)
    wing_l = [
        (bx - 0.06 * size, by - 0.01 * size),
        (bx - 0.24 * size, by + 0.12 * size),
        (bx - 0.30 * size, by + 0.18 * size),
        (bx - 0.20 * size, by + 0.10 * size),
        (bx - 0.08 * size, by + 0.05 * size),
    ]
    d.polygon(wing_l, fill=(226, 232, 240, 255))

    # Aile droite (déployée vers le bas-droite)
    wing_r = [
        (bx + 0.08 * size, by - 0.01 * size),
        (bx + 0.28 * size, by + 0.10 * size),
        (bx + 0.33 * size, by + 0.16 * size),
        (bx + 0.22 * size, by + 0.08 * size),
        (bx + 0.10 * size, by + 0.05 * size),
    ]
    d.polygon(wing_r, fill=(226, 232, 240, 255))

    # Queue
    tail = [
        (bx + 0.10 * size, by + 0.05 * size),
        (bx + 0.18 * size, by + 0.14 * size),
        (bx + 0.12 * size, by + 0.15 * size),
        (bx + 0.04 * size, by + 0.08 * size),
    ]
    d.polygon(tail, fill=(203, 213, 225, 255))

    # Tête + bec
    head_center = (bx - 0.10 * size, by - 0.06 * size)
    hr = size * 0.055
    d.ellipse(
        [head_center[0] - hr, head_center[1] - hr,
         head_center[0] + hr, head_center[1] + hr],
        fill=(248, 250, 252, 255),
    )
    beak = [
        (bx - 0.16 * size, by - 0.07 * size),
        (bx - 0.24 * size, by - 0.05 * size),
        (bx - 0.17 * size, by - 0.02 * size),
    ]
    d.polygon(beak, fill=(248, 250, 252, 255))

    # Oeil
    ex, ey = bx - 0.11 * size, by - 0.07 * size
    er = max(1, size * 0.018)
    d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(15, 23, 42, 255))

    # — Point central du réticule —
    pr = max(2, int(4 * s))
    d.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=(59, 130, 246, 255))

    return img


def main():
    sizes = [16, 32, 48, 64, 128, 256]
    frames = [draw_icon(sz) for sz in sizes]

    output = "src/assets/petrel_detect.ico"
    import os
    os.makedirs("src/assets", exist_ok=True)
    frames[0].save(
        output,
        format="ICO",
        sizes=[(sz, sz) for sz in sizes],
        append_images=frames[1:],
    )
    print(f"Icône générée : {output}")

    # Aperçu PNG 256px
    frames[-1].save("src/assets/petrel_detect_preview.png")
    print("Aperçu PNG : src/assets/petrel_detect_preview.png")


if __name__ == "__main__":
    main()
