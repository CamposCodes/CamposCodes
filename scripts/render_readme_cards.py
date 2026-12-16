#!/usr/bin/env python3
"""Gera os cards SVG do perfil, todos feitos de quadrados de contribuição.

Só stdlib. Lê data/ e assets/fonts/, grava cards/. Cada card existe em tema
escuro e claro; cabeçalho e sequência também em versão estreita (celular).

Movimento: cada card se monta, segura, limpa e se monta de novo num ciclo de
CYCLE segundos. O estado sem animação é sempre o quadro final, então quem usa
prefers-reduced-motion (ou STATIC=1) vê o card pronto e parado.
"""
import base64
import hashlib
import json
import math
import os
import random
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
CYCLE = 12
WIDE = 880
SANS = "Sora,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "'DM Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
EASE = "cubic-bezier(.23,1,.32,1)"

THEMES = {
    "dark": dict(bg="#0d1117", surface="#151b23", line="#262c36", text="#e6edf3", muted="#8d96a0",
                 heat=["#161b22", "#0b3a66", "#0a5aa6", "#0a84ff", "#7cc0ff"]),
    "light": dict(bg="#ffffff", surface="#f6f8fa", line="#d1d9e0", text="#1f2328", muted="#59636e",
                  heat=["#eff2f5", "#b7d7f7", "#74b2ee", "#2d8ae0", "#0058b0"]),
}

# Fonte 5x7 para o nome. "#" é quadrado aceso.
GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
}

# Keyframes. Em todos, o estado de repouso (fora da animação) é o final.
KEYFRAMES = {
    "pop": "0%{opacity:0;transform:scale(.3)}6%{opacity:1;transform:none}86%{opacity:1;transform:none}"
           "93%,100%{opacity:0;transform:scale(.3)}",
    "noise": "0%,9%{opacity:1}17%,85%{opacity:0}92%,100%{opacity:1}",
    "lit": "0%,10%{opacity:0}16%,86%{opacity:1}92%,100%{opacity:0}",
    "rise": "0%{opacity:0;transform:translateY(10px)}6%{opacity:1;transform:none}88%{opacity:1;transform:none}"
            "94%,100%{opacity:0;transform:translateY(-4px)}",
    "draw": "0%{stroke-dashoffset:1}22%,88%{stroke-dashoffset:0}95%,100%{stroke-dashoffset:1}",
    "flip": "0%{opacity:0;transform:scaleY(0)}6%{opacity:1;transform:none}88%{opacity:1;transform:none}"
            "94%,100%{opacity:0;transform:scaleY(0)}",
    "drop": "0%{opacity:0;transform:translateY(-36px)}5%{opacity:1;transform:none}88%{opacity:1;transform:none}"
            "94%,100%{opacity:0;transform:none}",
    "type": "0%{transform:scaleX(0)}14%,90%{transform:scaleX(1)}96%,100%{transform:scaleX(0)}",
}


def font_face(family, weight, file):
    data = base64.b64encode((ROOT / "assets" / "fonts" / file).read_bytes()).decode()
    return (f"@font-face{{font-family:'{family}';font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")


FONTS = {
    "sans": [("Sora", 400, "Sora-Regular.woff2"), ("Sora", 600, "Sora-SemiBold.woff2")],
    "mono": [("DM Mono", 400, "DMMono-Regular.woff2"), ("DM Mono", 500, "DMMono-Medium.woff2")],
}


def static():
    return os.environ.get("STATIC") == "1"


def motion_css(names):
    # A camada de ruído só existe durante a animação; o quadro final não a mostra.
    base = ".noise{opacity:0}" if "noise" in names else ""
    if static() or not names:
        return base
    rules = "".join(f"@keyframes {name}{{{KEYFRAMES[name]}}}"
                    f".{name}{{animation:{name} {CYCLE}s {EASE} infinite both;"
                    f"transform-box:fill-box;transform-origin:center}}" for name in names)
    rules += ".type{transform-origin:left;animation-timing-function:steps(24,end)}"
    return base + f"@media (prefers-reduced-motion:no-preference){{{rules}}}"


def delay(seconds):
    return f' style="animation-delay:{seconds:.2f}s"' if seconds else ""


def text(x, y, value, size, fill, weight=400, anchor="start", family="sans", track=0.0, extra=""):
    face = SANS if family == "sans" else MONO
    return (f'<text x="{x:g}" y="{y:g}" font-family="{face}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{track}em"{extra}>{escape(value)}</text>')


def square(x, y, size, fill, cls="", wait=0.0, radius=None):
    radius = max(1.5, size * 0.22) if radius is None else radius
    klass = f' class="{cls}"' if cls else ""
    return (f'<rect x="{x:g}" y="{y:g}" width="{size:g}" height="{size:g}" rx="{radius:g}" '
            f'fill="{fill}"{klass}{delay(wait) if cls else ""}/>')


def document(width, height, label, theme, body, fonts=("sans",), motions=()):
    faces = "".join(font_face(*spec) for kind in fonts for spec in FONTS[kind])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">'
            f'<style>{faces}{motion_css(motions)}</style>'
            f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" '
            f'fill="{theme["bg"]}" stroke="{theme["line"]}"/>{body}</svg>\n')


# ---------------------------------------------------------------- cabeçalho

def name_cells(lines, columns):
    """Conjunto de (coluna, linha) acesos para cada linha de texto, centralizada."""
    lit = set()
    for line_index, word in enumerate(lines):
        width = len(word) * 6 - 1
        left = (columns - width) // 2
        for char_index, char in enumerate(word):
            for row, bits in enumerate(GLYPHS[char]):
                for col, bit in enumerate(bits):
                    if bit == "#":
                        lit.add((left + char_index * 6 + col, line_index * 9 + row))
    return lit


def photo_block(grid, theme, x0, y0, pitch):
    cell = pitch - 1
    out = []
    for y, row in enumerate(grid["rows"]):
        for x, level in enumerate(row):
            level = int(level)
            if level and theme is THEMES["light"]:
                level = 5 - level  # na rampa clara o nível alto é o tom escuro; a foto inverteria
            if level:
                out.append(square(x0 + x * pitch, y0 + y * pitch, cell, theme["heat"][level],
                                  "pop", (x + y) * 0.018, radius=1.2))
    return "".join(out)


def header(profile, grid, theme, narrow):
    """Foto em grade 40x40 e o nome que acende no meio de um gráfico aleatório."""
    rng = random.Random(7)
    if narrow:
        width, height = 400, 556
        photo_x, photo_y, photo_pitch = 80, 32, 6
        columns, rows, pitch, field_x, field_y = 46, 16, 8, 16, 300
        text_x, anchor, lines_y = 200, "middle", (466, 494, 528)
    else:
        width, height = WIDE, 324
        photo_x, photo_y, photo_pitch = 44, 40, 6
        columns, rows, pitch, field_x, field_y = 50, 16, 10, 336, 40
        text_x, anchor, lines_y = 336, "start", (244, 272, 300)
    cell = pitch - 2
    lit = name_cells(profile["name"].upper().split(), columns)
    base, letters, noise = [], [], []
    for row in range(rows):
        for col in range(columns):
            x, y = field_x + col * pitch, field_y + row * pitch
            base.append(square(x, y, cell, theme["heat"][0]))
            if (col, row) in lit:
                letters.append(square(x, y, cell, theme["heat"][4], "lit", col * 0.03))
            level = rng.choices(range(5), weights=(46, 26, 14, 9, 5))[0]
            if level:
                noise.append(square(x, y, cell, theme["heat"][level], "noise", rng.random() * 0.6))
    body = [photo_block(grid, theme, photo_x, photo_y, photo_pitch), *base, *letters, *noise]

    copy = [text(text_x, lines_y[0], profile["headline"], 20 if not narrow else 17, theme["text"], 400,
                 anchor, track=-0.01),
            text(text_x, lines_y[1], profile["context"], 15, theme["muted"], anchor=anchor)]
    status = profile["status"]
    if narrow:
        dot_x = text_x - (len(status) * 8.2) / 2 - 10
        copy.append(text(text_x + 8, lines_y[2], status, 15, theme["text"], 600, anchor))
    else:
        dot_x = text_x + 5
        copy.append(text(text_x + 18, lines_y[2], status, 15, theme["text"], 600))
    copy.append(square(dot_x - 5, lines_y[2] - 10, 10, theme["heat"][3], "pop", 1.2, radius=2.5))
    body.append(f'<g class="rise"{delay(0.9)}>{"".join(copy[:-1])}</g>{copy[-1]}')
    label = f'{profile["name"]}. {profile["headline"]}. {profile["context"]}. {status}.'
    return document(width, height, label, theme, "".join(body), ("sans",), ("pop", "noise", "lit", "rise"))


# ---------------------------------------------------------------- sobre

def about(profile, theme):
    """Um git log: cada linha sobre você é um commit; a linha do branch desce junto."""
    commits = profile["log"]
    top, step = 84, 32
    height = top + step * (len(commits) - 1) + 44
    body = [text(36, 44, "$ git log --oneline --graph", 14, theme["muted"], family="mono")]
    branch_x = 48
    body.append(f'<path d="M{branch_x} {top - 14}V{top + step * (len(commits) - 1)}" pathLength="1" '
                f'stroke="{theme["heat"][2]}" stroke-width="2" stroke-dasharray="1" fill="none" class="draw"/>')
    for i, (kind, message) in enumerate(commits):
        y = top + i * step
        wait = 0.15 + i * 0.22
        sha = hashlib.sha1(message.encode()).hexdigest()[:7]
        head = '<tspan fill="{0}">(HEAD -&gt; main) </tspan>'.format(theme["heat"][4]) if i == 0 else ""
        body.append(square(branch_x - 6, y - 11, 12, theme["heat"][4 if i == 0 else 3], "pop", wait, radius=3))
        body.append(f'<g class="rise"{delay(wait)}>'
                    f'<text x="72" y="{y}" font-family="{MONO}" font-size="15" fill="{theme["text"]}">'
                    f'<tspan fill="{theme["muted"]}">{sha} </tspan>{head}'
                    f'<tspan font-weight="500">{escape(kind)}:</tspan> {escape(message)}</text></g>')
    label = "About: " + "; ".join(f"{kind}: {message}" for kind, message in commits)
    return document(WIDE, height, label, theme, "".join(body), ("mono",), ("pop", "rise", "draw"))


# ---------------------------------------------------------------- stack

def stack(icons, theme):
    """Ferramentas como blocos com logo, virando uma a uma."""
    columns, tile_w, tile_h, gap = 6, 128, 100, 12
    left = (WIDE - (columns * tile_w + (columns - 1) * gap)) / 2
    rows = math.ceil(len(icons) / columns)
    height = int(2 * 28 + rows * tile_h + (rows - 1) * gap)
    body = []
    for i, icon in enumerate(icons):
        x = left + (i % columns) * (tile_w + gap)
        y = 28 + (i // columns) * (tile_h + gap)
        scale = 28 / 24
        body.append(f'<g class="flip"{delay(0.1 + i * 0.09)}>'
                    f'<rect x="{x:g}" y="{y}" width="{tile_w}" height="{tile_h}" rx="8" '
                    f'fill="{theme["surface"]}" stroke="{theme["line"]}"/>'
                    f'<path transform="translate({x + tile_w / 2 - 14:g} {y + 22}) scale({scale:g})" '
                    f'd="{icon["path"]}" fill="{theme["text"]}"/>'
                    f'{text(x + tile_w / 2, y + 80, icon["label"], 14, theme["muted"], anchor="middle")}</g>')
    label = "Stack: " + ", ".join(icon["label"] for icon in icons)
    return document(WIDE, height, label, theme, "".join(body), ("sans",), ("flip",))


# ---------------------------------------------------------------- números

def numbers(stats, theme):
    """Métricas como torres de blocos e linguagens numa grade de 100 quadrados."""
    metrics = [("commits", stats["commits"]), ("pull requests", stats["pull_requests"]),
               ("issues", stats["issues"]), ("stars", stats["stars"]), ("public repos", stats["repositories"])]
    peak = max(value for _, value in metrics) or 1
    base_y, block, pitch = 200, 14, 16
    body = []
    for i, (label, value) in enumerate(metrics):
        center = 64 + i * 86
        blocks = 1 + round(9 * math.log10(value + 1) / math.log10(peak + 1)) if value else 0
        for level in range(blocks):
            for col in (0, 1):
                fill = theme["heat"][min(4, 1 + level * 4 // 10)]
                body.append(square(center - pitch + col * pitch + 1, base_y - (level + 1) * pitch, block, fill,
                                   "drop", 0.1 + i * 0.12 + level * 0.06, radius=3))
        body.append(f'<g class="rise"{delay(0.4 + i * 0.12)}>'
                    f'{text(center, base_y + 30, f"{value:,}", 20, theme["text"], 500, "middle", "mono")}'
                    f'{text(center, base_y + 52, label, 13, theme["muted"], anchor="middle")}</g>')

    grid_x, grid_y, cell, step = 480, 40, 14, 17
    cells = [lang for lang in stats["languages"] for _ in range(lang["percent"])]
    for index, lang in enumerate(cells):
        row, col = divmod(index, 10)
        body.append(square(grid_x + col * step, grid_y + row * step, cell, lang["color"], "pop",
                           0.2 + index * 0.014, radius=3))
    legend_x = 680
    for i, lang in enumerate(stats["languages"]):
        y = grid_y + 12 + i * 28
        body.append(f'<g class="rise"{delay(0.6 + i * 0.1)}>'
                    f'{square(legend_x, y - 10, 12, lang["color"], radius=3)}'
                    f'{text(legend_x + 22, y, lang["name"], 14, theme["text"])}'
                    f'{text(WIDE - 40, y, str(lang["percent"]) + "%", 14, theme["muted"], 400, "end", "mono")}</g>')
    body.append(text(legend_x, grid_y + 12 + len(stats["languages"]) * 28 + 6, "1 square = 1% of my code",
                     12, theme["muted"]))
    height = base_y + 80
    label = ("Numbers: " + ", ".join(f"{value:,} {name}" for name, value in metrics) + ". Languages: "
             + ", ".join(f'{lang["name"]} {lang["percent"]}%' for lang in stats["languages"]))
    return document(WIDE, height, label, theme, "".join(body), ("sans", "mono"), ("pop", "drop", "rise"))


# ---------------------------------------------------------------- sequência

def plural(n, word):
    return f"{n:,} {word}" if n == 1 else f"{n:,} {word}s"


def longest_run(days):
    """Datas (ISO) da maior sequência de dias com contribuição; a mais recente em caso de empate."""
    best, run = [], []
    for item in days:
        run = run + [item["date"]] if item["count"] else []
        if len(run) >= len(best):
            best = run
    return set(best) if best else set()


def streak(data, theme, narrow):
    """O ano de contribuições; a maior sequência acende dia a dia."""
    weeks = {}
    for item in data["days"]:
        day = date.fromisoformat(item["date"])
        row = day.isoweekday() % 7
        weeks.setdefault(day.toordinal() - row, []).append((row, item))
    columns = [weeks[key] for key in sorted(weeks)][-(24 if narrow else 53):]
    active = sorted(d["count"] for d in data["days"] if d["count"])
    cuts = [active[int(q * (len(active) - 1))] for q in (0.25, 0.5, 0.75)] if active else []
    best = sorted(longest_run(data["days"]))

    width, cell, pitch = (400, 11, 14) if narrow else (WIDE, 11, 15)
    grid_x = (width - (len(columns) * pitch - (pitch - cell))) / 2
    grid_y = 70
    title = f'{plural(data["total"], "contribution")} in the last year'
    body = [text(grid_x, 44, title, 18 if narrow else 22, theme["text"], 600, track=-0.015)]
    for i, column in enumerate(columns):
        for row, item in column:
            count = item["count"]
            level = 1 + sum(count > cut for cut in cuts) if count else 0
            x, y = grid_x + i * pitch, grid_y + row * pitch
            body.append(square(x, y, cell, theme["heat"][level], radius=2.5))
            if item["date"] in best:
                wait = 0.6 + best.index(item["date"]) * 0.12
                body.append(f'<rect x="{x - 1.5:g}" y="{y - 1.5:g}" width="{cell + 3}" height="{cell + 3}" '
                            f'rx="3.5" fill="none" stroke="{theme["heat"][4]}" stroke-width="1.5" class="pop"'
                            f'{delay(wait)}/>')
    foot = grid_y + 7 * pitch + 26
    summary = (f'Longest streak {plural(data["streak_longest"], "day")} · '
               f'current {plural(data["streak_current"], "day")} · {plural(data["active_days"], "active day")}')
    if narrow:
        body.append(text(grid_x, foot, f'Longest streak {plural(data["streak_longest"], "day")}', 14, theme["muted"]))
        body.append(text(grid_x, foot + 20, f'{plural(data["active_days"], "active day")} · last 24 weeks shown',
                         12, theme["muted"]))
        height = foot + 40
    else:
        body.append(text(grid_x, foot, summary, 14, theme["muted"]))
        height = foot + 26
    return document(width, height, f"{title}. {summary}.", theme, "".join(body), ("sans",), ("pop",))


# ---------------------------------------------------------------- projetos e links

def project(item, theme):
    """Card de um repositório, com uma assinatura 4x4 de quadrados derivada do nome."""
    width, height = 432, 156
    digest = hashlib.sha1(item["name"].encode()).digest()
    body = [text(28, 48, item["name"], 20, theme["text"], 600, track=-0.015)]
    body += [text(28, 78 + i * 21, line, 14, theme["muted"]) for i, line in enumerate(item["description"])]
    body.append(text(28, 132, item["tech"], 13, theme["heat"][4], family="mono"))
    for i in range(16):
        level = digest[i] % 5
        x, y = width - 28 - 4 * 13 + (i % 4) * 13, 28 + (i // 4) * 13
        body.append(square(x, y, 10, theme["heat"][level], "pop", 0.1 + i * 0.05, radius=2))
    label = f'{item["name"]}: {" ".join(item["description"])} Built with {item["tech"]}.'
    return document(width, height, label, theme, "".join(body), ("sans", "mono"), ("pop",))


def link_button(label, theme):
    width, height = 208, 52
    marks = "".join(square(24 + (i % 2) * 7, 19 + (i // 2) * 7, 6, theme["heat"][3 + (i in (0, 3))], radius=1.5)
                    for i in range(4))
    body = marks + text(48, 32, label, 15, theme["text"], 600)
    return document(width, height, label, theme, body, ("sans",))


# ---------------------------------------------------------------- rodapé

def footer(theme):
    """git push origin main, barra de progresso em quadrados e Everything up-to-date."""
    height = 150
    command = "git push origin main"
    body = [text(36, 48, "$", 15, theme["muted"], family="mono"),
            f'<clipPath id="typed"><rect x="52" y="30" width="{len(command) * 9.1 + 4:g}" height="26" '
            f'class="type"/></clipPath>',
            f'<g clip-path="url(#typed)">{text(52, 48, command, 15, theme["text"], 500, family="mono")}</g>']
    body.append(text(36, 82, "Writing objects:", 14, theme["muted"], family="mono"))
    for i in range(32):
        body.append(square(196 + i * 14, 71, 11, theme["heat"][min(4, 1 + i // 8)], "pop", 1.6 + i * 0.05,
                           radius=2.5))
    body.append(f'<g class="rise"{delay(3.4)}>'
                f'{text(660, 82, "100% done", 14, theme["muted"], family="mono")}</g>')
    body.append(f'<g class="rise"{delay(3.8)}>'
                f'{text(36, 118, "Everything up-to-date", 15, theme["heat"][4], 500, family="mono")}</g>')
    return document(WIDE, height, "git push origin main. Everything up-to-date.", theme, "".join(body),
                    ("mono",), ("pop", "rise", "type"))


# ---------------------------------------------------------------- main

def main():
    profile = json.loads((ROOT / "data" / "profile.json").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    stats = json.loads((ROOT / "data" / "stats.json").read_text(encoding="utf-8"))
    grid = json.loads((ROOT / "data" / "photo-grid.json").read_text(encoding="utf-8"))
    icons = json.loads((ROOT / "data" / "icons.json").read_text(encoding="utf-8"))
    out = ROOT / "cards"
    out.mkdir(exist_ok=True)
    for stale in out.glob("*.svg"):
        stale.unlink()
    for mode, theme in THEMES.items():
        cards = {
            f"header-{mode}": header(profile, grid, theme, False),
            f"header-{mode}-narrow": header(profile, grid, theme, True),
            f"about-{mode}": about(profile, theme),
            f"stack-{mode}": stack(icons, theme),
            f"numbers-{mode}": numbers(stats, theme),
            f"streak-{mode}": streak(data, theme, False),
            f"streak-{mode}-narrow": streak(data, theme, True),
            f"footer-{mode}": footer(theme),
        }
        for item in profile["projects"]:
            cards[f'project-{item["slug"]}-{mode}'] = project(item, theme)
        for link in profile["links"]:
            cards[f'link-{link["slug"]}-{mode}'] = link_button(link["label"], theme)
        for name, svg in cards.items():
            (out / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
