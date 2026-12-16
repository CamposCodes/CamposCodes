#!/usr/bin/env python3
"""Converte data/photo.jpg numa grade 40x40 de níveis de contribuição (0 a 4).

Roda localmente, uma vez por foto nova (precisa de Pillow). O resultado,
data/photo-grid.json, é lido pelo render_readme_cards.py, que segue só stdlib.

Fundo cinza (pouca saturação e claro) vira nível 0, para o rosto se destacar.
"""
import colorsys
import json
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SIZE = 40
# Recorte quadrado dentro do anel da foto, centrado no rosto.
CROP_BOX = (62, 18, 302, 258)
# Círculo interno do anel preto da foto original (centro e raio, em pixels).
RING = (160, 160, 146)


def inside_ring(x, y):
    """(x, y) na grade -> True se o centro da célula cai dentro do anel."""
    step = (CROP_BOX[2] - CROP_BOX[0]) / SIZE
    cx, cy, radius = RING
    px, py = CROP_BOX[0] + (x + 0.5) * step, CROP_BOX[1] + (y + 0.5) * step
    return (px - cx) ** 2 + (py - cy) ** 2 < radius ** 2


def is_background(red, green, blue):
    _, lightness, saturation = colorsys.rgb_to_hls(red / 255, green / 255, blue / 255)
    return saturation < 0.10 and lightness > 0.42


def lightness_of(red, green, blue):
    return colorsys.rgb_to_hls(red / 255, green / 255, blue / 255)[1]


def equalize(grid_light, mask):
    """Distribui os pixels do rosto em 4 níveis com a mesma quantidade em cada um."""
    values = sorted(value for row, keep in zip(grid_light, mask) for value, k in zip(row, keep) if k)
    cuts = [values[int(len(values) * q)] for q in (0.25, 0.5, 0.75)]
    return [[(1 + sum(value > cut for cut in cuts)) if k else 0 for value, k in zip(row, keep)]
            for row, keep in zip(grid_light, mask)]


def drop_isolated(grid):
    """Zera pixels sem nenhum vizinho aceso: ruído do fundo."""
    size = len(grid)
    def lit(x, y):
        return 0 <= x < size and 0 <= y < size and grid[y][x] > 0
    return [[value if value == 0 or sum(lit(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                                        if dx or dy) >= 2 else 0
             for x, value in enumerate(row)] for y, row in enumerate(grid)]


def main():
    photo = Image.open(ROOT / "data" / "photo.jpg").convert("RGB").crop(CROP_BOX)
    photo = ImageOps.autocontrast(photo, cutoff=1).resize((SIZE, SIZE), Image.LANCZOS)
    pixels = photo.load()
    mask = [[inside_ring(x, y) and not is_background(*pixels[x, y]) for x in range(SIZE)] for y in range(SIZE)]
    light = [[lightness_of(*pixels[x, y]) for x in range(SIZE)] for y in range(SIZE)]
    grid = drop_isolated(equalize(light, mask))
    (ROOT / "data" / "photo-grid.json").write_text(
        json.dumps({"size": SIZE, "rows": ["".join(map(str, row)) for row in grid]}, indent=1) + "\n",
        encoding="utf-8")
    for row in grid:
        print("".join(" .:oO"[value] for value in row))


if __name__ == "__main__":
    main()
