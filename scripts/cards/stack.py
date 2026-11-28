"""Card de stack no formato 'cat stack.yml': um grupo por linha. Só stdlib."""
from cards.common import BAR, BLUE, BORDER, PANEL, TEXT, anim, text, text_width, window

W = 880
PAD = 20
X = 24
KEY_SIZE = 16
CHIP_SIZE = 14
CHIP_H = 24
CHIP_GAP = 8
ROW = 30          # passo vertical entre linhas de chips quando quebra
GROUP_GAP = 14
POP_STEP = 0.04   # atraso entre chips
POP_START = 0.2


def _chips(x, y, items, max_x, delay):
    """Chips a partir de (x, y), topo. Quebra linha se não couber. Retorna (svg, linhas)."""
    out, cx, cy, rows = [], x, y, 1
    for i, item in enumerate(items):
        w = text_width(item, CHIP_SIZE) + 16
        if cx + w > max_x and cx > x:
            cx, cy, rows = x, cy + ROW, rows + 1
        out.append(
            f'<g {anim("pop", round(delay + i * POP_STEP, 2))}>'
            f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="{CHIP_H}" rx="5" '
            f'fill="{PANEL}" stroke="{BORDER}"/>'
            + text(round(cx + 8, 1), cy + 17, item, size=CHIP_SIZE, fill=TEXT)
            + "</g>")
        cx += w + CHIP_GAP
    return "".join(out), rows


def render(profile, data):
    groups = profile["stack"]
    key_w = max(text_width(g["group"] + ":", KEY_SIZE) for g in groups)
    chips_x = X + key_w + 24
    max_x = W - X
    body, y, n = [], BAR + PAD, 0
    for g in groups:
        key_delay = round(POP_START + n * POP_STEP, 2)
        body.append(text(X, y + 17, g["group"] + ":", size=KEY_SIZE, fill=BLUE, bold=True,
                         extra=anim("fade", key_delay)))
        chips, rows = _chips(chips_x, y, g["items"], max_x, key_delay)
        body.append(chips)
        n += len(g["items"])
        y += (rows - 1) * ROW + CHIP_H + GROUP_GAP
    height = y - GROUP_GAP + PAD
    return {"stack.svg": window(W, height, "cat stack.yml", "".join(body), "Stack de tecnologias")}
