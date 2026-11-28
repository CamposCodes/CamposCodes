"""Card hero: apresentação à esquerda e retrato ASCII à direita. Só stdlib."""
from cards.common import (BLUE, GREEN, MUTED, ROOT, TEXT, anim, text, text_width,
                          window, wrap)

PORTRAIT = ROOT / "data" / "portrait.txt"
LEFT = 28          # x inicial do texto
LEFT_MAX = 412     # até x=440, antes do retrato
PORTRAIT_X = 474   # 64 colunas * 6px = 384px, termina em x=858
PORTRAIT_Y = 60    # baseline da primeira linha
PORTRAIT_LH = 10


def render(profile, data):
    lines = PORTRAIT.read_text(encoding="utf-8").splitlines()
    body = []

    y = 78
    body.append(text(LEFT, y, "❯ whoami", size=15, fill=GREEN, extra=anim("type")))
    y += 46
    body.append(text(LEFT, y, profile["name"], size=40, bold=True))
    y += 28
    body.append(text(LEFT, y, profile["role"], size=18, fill=BLUE))
    y += 24
    body.append(text(LEFT, y, profile["stack_line"], size=15, fill=MUTED))
    y += 32
    for line in wrap(profile["about"], 15, LEFT_MAX):
        body.append(text(LEFT, y, line, size=15))
        y += 20
    y += 14
    body.append(text(LEFT, y, profile["location"], size=14, fill=MUTED))
    y += 44
    body.append(text(LEFT, y, "❯ currently learning", size=15, fill=GREEN))
    y += 26
    for item in profile["learning"]:
        for k, line in enumerate(wrap(f"- {item}", 14, LEFT_MAX)):
            body.append(text(LEFT + (0 if k == 0 else 12), y, line, size=14))
            y += 20
    y += 22
    body.append(f'<circle cx="{LEFT + 4}" cy="{y - 5}" r="4" fill="{GREEN}" {anim("pulse")}/>')
    status = profile["status"]
    status_x = LEFT + 16
    body.append(text(status_x, y, status, size=15))
    cursor_x = status_x + text_width(status, 15) + 4
    body.append(text(cursor_x, y, "█", size=15, fill=GREEN, extra=anim("blink")))

    for i, line in enumerate(lines):
        body.append(text(PORTRAIT_X, PORTRAIT_Y + i * PORTRAIT_LH, line, size=10,
                         extra=anim("fade", round(i * 0.04, 2))))

    return {"hero.svg": window(880, 460, "gabriel@campos: ~", "".join(body),
                               f"{profile['name']}, {profile['role']}")}
