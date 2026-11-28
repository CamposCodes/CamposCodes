"""Cards de tiles (um por área) e botões de contato. Só stdlib."""
from cards.common import ACCENTS, BORDER, PANEL, TEXT, anim, svg, text, window

TILE_W, TILE_H = 286, 170
TILE_PAD = 16
TILE_INNER_W = TILE_W - 2 * TILE_PAD
RISE_START = 1.8   # segundos até o primeiro tile aparecer
RISE_STEP = 0.15   # atraso entre tiles


def _tile(index, tile):
    accent = ACCENTS[tile["accent"]]
    base = RISE_START + index * RISE_STEP
    body = [
        text(TILE_PAD, 84, tile["title"], size=22, fill=accent, bold=True,
             extra=anim("rise", round(base, 2))),
    ]
    for k, line in enumerate(tile["lines"]):
        body.append(text(TILE_PAD, 110 + k * 20, line, size=14, fill=TEXT,
                         extra=anim("rise", round(base + 0.08, 2))))
    body.append(text(TILE_PAD, 152, f"{tile['cta']} →", size=14, fill=accent, bold=True,
                     extra=anim("rise", round(base + 0.16, 2))))
    return window(TILE_W, TILE_H, f"{tile['id']}/", "".join(body),
                  f"{tile['title']}: {tile['cta']}", accent=accent)


def _contact(contact):
    body = (f'<rect x="1" y="1" width="198" height="46" rx="10" fill="{PANEL}" stroke="{BORDER}"/>'
            + text(100, 29, f"❯ {contact['label']}", size=15, fill=TEXT, anchor="middle"))
    return svg(200, 48, body, contact["label"])


def render(profile, data):
    files = {}
    for index, tile in enumerate(profile["tiles"]):
        files[f"tile-{tile['id']}.svg"] = _tile(index, tile)
    for contact in profile["contacts"]:
        files[f"contact-{contact['id']}.svg"] = _contact(contact)
    return files
