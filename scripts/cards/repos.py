"""Cards de repositórios: um destaque (880px) e um card por repo (430px). Só stdlib."""
from cards.common import PANEL, BORDER, PURPLE, TEXT, MUTED, anim, text, text_width, wrap, window

FEATURED_W, FEATURED_H = 880, 176
SMALL_W, SMALL_H = 430, 180
PAD = 24
CHIP_SIZE = 14
CHIP_H = 24
CHIP_GAP = 8
RISE_STEP = 0.08   # atraso entre cards


def _fit(value, size, max_width):
    """Corta com reticências até caber em max_width (pixels)."""
    value = str(value)
    if text_width(value, size) <= max_width:
        return value
    while value and text_width(value.rstrip() + "…", size) > max_width:
        value = value[:-1]
    return value.rstrip() + "…"


def _clamp_lines(value, size, max_width, max_lines):
    """Quebra em linhas; se passar de max_lines, o restante vira reticências na última."""
    lines = wrap(value, size, max_width)
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    kept[-1] = _fit(" ".join(lines[max_lines - 1:]), size, max_width)
    return kept


def _chips(x, y, items, max_x, delay, kind="fade"):
    """Chips em linha a partir de (x, y) (topo). Quebra linha se não couber.
    Retorna (svg, linhas)."""
    out, cx, cy, rows = [], x, y, 1
    for i, item in enumerate(items):
        room = max_x - x - 16
        label = _fit(item, CHIP_SIZE, room)
        w = text_width(label, CHIP_SIZE) + 16
        if cx + w > max_x and cx > x:
            cx, cy, rows = x, cy + CHIP_H + 6, rows + 1
        out.append(
            f'<g {anim(kind, round(delay + i * 0.04, 2))}>'
            f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="{CHIP_H}" rx="5" '
            f'fill="{PANEL}" stroke="{BORDER}"/>'
            + text(round(cx + 8, 1), cy + 17, label, size=CHIP_SIZE, fill=TEXT)
            + "</g>")
        cx += w + CHIP_GAP
    return "".join(out), rows


def _featured(profile):
    f = profile["featured"]
    right = FEATURED_W - PAD
    badge = f.get("badge", "")
    badge_w = text_width(badge, CHIP_SIZE) + 20 if badge else 0
    name_w = right - badge_w - 16 - PAD
    body = [text(PAD, 78, _fit(f["repo"], 26, name_w), size=26, fill=TEXT, bold=True,
                 extra=anim("rise", 0.0))]
    if badge:
        body.append(f'<g {anim("fade", 0.2)}>'
                    f'<rect x="{right - badge_w:.1f}" y="52" width="{badge_w:.1f}" height="26" rx="5" '
                    f'fill="{PANEL}" stroke="{BORDER}"/>'
                    + text(round(right - badge_w + 10, 1), 70, badge, size=CHIP_SIZE, fill=PURPLE)
                    + "</g>")
    for k, line in enumerate(_clamp_lines(f["description"], 15, FEATURED_W - 2 * PAD, 2)):
        body.append(text(PAD, 104 + k * 20, line, size=15, fill=MUTED,
                         extra=anim("fade", round(0.15 + k * 0.08, 2))))
    chips, _ = _chips(PAD, 140, f["stack"], right - 110, 0.3)
    body.append(chips)
    body.append(text(right, 157, "view repo →", size=CHIP_SIZE, fill=PURPLE, anchor="end",
                     extra=anim("fade", 0.6)))
    title = _fit("featured/" + f["repo"], 13, FEATURED_W - 74 - 16)
    return window(FEATURED_W, FEATURED_H, title, "".join(body),
                  f"Repositório em destaque: {f['repo']}", accent=PURPLE)


def _small(repo, index):
    delay = round(index * RISE_STEP, 2)
    name = repo.get("title", repo["repo"])
    inner_w = SMALL_W - 2 * PAD
    body = [text(PAD, 66, _fit(name, 18, inner_w), size=18, fill=TEXT, bold=True,
                 extra=anim("rise", delay))]
    for k, line in enumerate(_clamp_lines(repo["description"], 14, inner_w, 3)):
        body.append(text(PAD, 96 + k * 20, line, size=14, fill=MUTED,
                         extra=anim("rise", round(delay + 0.08 + k * 0.03, 2))))
    chips, _ = _chips(PAD, 148, repo["stack"], SMALL_W - PAD, round(delay + 0.2, 2))
    body.append(chips)
    title = _fit(repo["repo"], 13, SMALL_W - 74 - 16)
    return window(SMALL_W, SMALL_H, title, "".join(body), f"Repositório: {name}")


def render(profile, data):
    files = {}
    featured = profile["featured"]
    files[f"repo-{featured['id']}.svg"] = _featured(profile)
    for index, repo in enumerate(profile["repos"]):
        files[f"repo-{repo['id']}.svg"] = _small(repo, index)
    return files
