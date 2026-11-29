#!/usr/bin/env python3
"""Gera os dois cards do perfil em claro/escuro e largo/estreito. Só stdlib.

STATIC=1 gera o quadro final, sem animação.
"""
import base64
import json
import os
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
FONT = "-apple-system,BlinkMacSystemFont,'SF Pro Display','Segoe UI',Helvetica,Arial,sans-serif"
THEMES = {
    "light": dict(bg="#ffffff", bar="#f5f5f7", line="#d2d2d7", field="#e8e8ed", text="#1d1d1f",
                  muted="#6e6e73", ok="#248a3d",
                  heat=["#ebebf0", "#b7d7f7", "#74b2ee", "#2d8ae0", "#0058b0"]),
    "dark": dict(bg="#1c1c1e", bar="#2c2c2e", line="#38383a", field="#3a3a3c", text="#f5f5f7",
                 muted="#a1a1a6", ok="#30d158",
                 heat=["#2c2c2e", "#0b3a66", "#0a5aa6", "#0a84ff", "#7cc0ff"]),
}
# Um único momento de movimento. O padrão de todo elemento é o estado final.
MOTION = ("@media (prefers-reduced-motion:no-preference){"
          ".in{animation:in .6s cubic-bezier(.23,1,.32,1) both}"
          "@keyframes in{from{opacity:0;transform:translateY(8px)}}}")


def text(x, y, value, size, fill, weight=400, anchor="start", track=0.0):
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}" letter-spacing="{track}em">{escape(value)}</text>')


def document(width, height, label, theme, body):
    css = f"text{{font-family:{FONT}}}" + ("" if os.environ.get("STATIC") == "1" else MOTION)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">'
            f'<style>{css}</style>'
            f'<clipPath id="card"><rect width="{width}" height="{height}" rx="14"/></clipPath>'
            f'<g clip-path="url(#card)"><rect width="{width}" height="{height}" fill="{theme["bg"]}"/>'
            f'{body}</g><rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="13.5" '
            f'fill="none" stroke="{theme["line"]}"/></svg>\n')


def hero(profile, theme, narrow):
    """Janela estilo Safari com nome, foto e disponibilidade."""
    width, height = (400, 424) if narrow else (880, 340)
    out = [f'<rect width="{width}" height="48" fill="{theme["bar"]}"/>',
           f'<rect y="48" width="{width}" height="1" fill="{theme["line"]}"/>']
    out += [f'<circle cx="{22 + i * 20}" cy="24" r="6" fill="{color}"/>'
            for i, color in enumerate(("#ff5f57", "#febc2e", "#28c840"))]
    field_w = 250 if narrow else 360
    field_x = (width - field_w) / 2 + (28 if narrow else 0)
    out.append(f'<rect x="{field_x:g}" y="10" width="{field_w}" height="28" rx="8" fill="{theme["field"]}"/>')
    out.append(text(field_x + field_w / 2, 29, f'github.com/{profile["username"]}', 13,
                    theme["muted"], anchor="middle"))

    photo = base64.b64encode((ROOT / "data" / "photo.jpg").read_bytes()).decode()
    cx, cy, r = (200, 130, 62) if narrow else (736, 194, 92)
    out.append(f'<g class="in"><clipPath id="face"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
               f'<image x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" '
               f'clip-path="url(#face)" href="data:image/jpeg;base64,{photo}"/></g>')

    if narrow:
        x, anchor, name_y, name_size, lead_y, lead_size = 200, "middle", 240, 36, 274, 17
        meta_y, status_y, dot_x = 334, 394, 106
    else:
        x, anchor, name_y, name_size, lead_y, lead_size = 56, "start", 136, 52, 176, 22
        meta_y, status_y, dot_x = 242, 304, 61
    copy = [text(x, name_y, profile["name"], name_size, theme["text"], 700, anchor, -0.022)]
    copy += [text(x, lead_y + i * (lead_size + 7), line, lead_size, theme["text"], anchor=anchor, track=-0.008)
             for i, line in enumerate(profile["headline"])]
    copy += [text(x, meta_y + i * 22, line, 15, theme["muted"], anchor=anchor)
             for i, line in enumerate(profile["context"])]
    copy.append(f'<circle cx="{dot_x}" cy="{status_y - 5}" r="4.5" fill="{theme["ok"]}"/>')
    copy.append(text(dot_x + 13, status_y, profile["status"], 15, theme["text"], 500))
    out.append(f'<g class="in" style="animation-delay:.08s">{"".join(copy)}</g>')

    label = " ".join([profile["name"] + ".", *profile["headline"], *profile["context"], profile["status"] + "."])
    return document(width, height, label, theme, "".join(out))


def plural(n, word):
    return f"{n:,} {word}" if n == 1 else f"{n:,} {word}s"


def activity(data, theme, narrow):
    """Total do ano, grade de contribuições e uma linha de resumo."""
    weeks = {}
    for item in data["days"]:
        day = date.fromisoformat(item["date"])
        row = day.isoweekday() % 7
        weeks.setdefault(day.toordinal() - row, []).append((row, item["count"]))
    columns = [weeks[key] for key in sorted(weeks)][-(24 if narrow else 53):]
    active = sorted(d["count"] for d in data["days"] if d["count"])
    cuts = [active[int(q * (len(active) - 1))] for q in (0.25, 0.5, 0.75)] if active else []

    width, cell, pitch = (400, 11, 14) if narrow else (880, 11, 15)
    grid_x = (width - (len(columns) * pitch - (pitch - cell))) / 2
    left = grid_x
    title = f'{plural(data["total"], "contribution")} in the last year'
    body = [text(left, 44, title, 19 if narrow else 22, theme["text"], 600, track=-0.012)]
    for i, column in enumerate(columns):
        for row, count in column:
            level = 1 + sum(count > cut for cut in cuts) if count else 0
            body.append(f'<rect x="{grid_x + i * pitch:g}" y="{66 + row * pitch}" width="{cell}" '
                        f'height="{cell}" rx="3" fill="{theme["heat"][level]}"/>')
    summary = (f'{plural(data["active_days"], "active day")} · '
               f'longest streak {plural(data["streak_longest"], "day")}')
    foot = 66 + 7 * pitch + 26
    body.append(text(left, foot, summary, 14, theme["muted"]))
    if narrow:
        body.append(text(left, foot + 20, "Grid shows the last 24 weeks", 12, theme["muted"]))
    height = foot + (40 if narrow else 24)
    return document(width, height, f"{title}. {summary}.", theme, f'<g class="in">{"".join(body)}</g>')


def main():
    profile = json.loads((ROOT / "data" / "profile.json").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    out = ROOT / "cards"
    out.mkdir(exist_ok=True)
    for mode, theme in THEMES.items():
        for narrow in (False, True):
            suffix = f'-{mode}{"-narrow" if narrow else ""}.svg'
            cards = {"hero": hero(profile, theme, narrow), "activity": activity(data, theme, narrow)}
            for name, svg in cards.items():
                (out / (name + suffix)).write_text(svg, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
