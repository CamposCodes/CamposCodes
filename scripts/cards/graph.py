"""Card do grafo de contribuições (grade estilo GitHub). Só stdlib."""
from datetime import date

from cards.common import GREEN, HEAT, MUTED, TEXT, anim, esc, text, text_width, window

CELL = 11      # lado do quadrado
GAP = 3        # espaço entre quadrados
PITCH = CELL + GAP
X0 = 62        # x da primeira coluna (deixa espaço para os rótulos de dia)
Y0 = 112       # y da primeira linha (linha de domingo)
LABEL = 13     # tamanho mínimo de texto
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _sunday_index(d):
    """0 = domingo ... 6 = sábado."""
    return (d.weekday() + 1) % 7


def _quartiles(counts):
    """Limites (q1, q2, q3) dos dias com contribuição, ou None se não houver."""
    vs = sorted(c for c in counts if c > 0)
    if not vs:
        return None
    n = len(vs)

    def at(p):
        return vs[min(n - 1, int(p * (n - 1) + 0.5))]

    return at(0.25), at(0.5), at(0.75)


def _level(count, bounds):
    if count <= 0 or bounds is None:
        return 0
    q1, q2, q3 = bounds
    if count <= q1:
        return 1
    if count <= q2:
        return 2
    if count <= q3:
        return 3
    return 4


def _plural(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _grid(parsed, bounds):
    """Colunas (semanas) com os quadrados. parsed: [(date, count)] ordenado."""
    if not parsed:
        return "", 0
    d0 = parsed[0][0]
    offset = _sunday_index(d0)
    cols = {}
    for d, count in parsed:
        idx = (d - d0).days + offset
        col, row = idx // 7, _sunday_index(d)
        cols.setdefault(col, []).append((d, count, row))
    ncols = max(cols) + 1
    out = []
    for col in sorted(cols):
        cells = "".join(
            f'<rect x="{X0 + col * PITCH}" y="{Y0 + row * PITCH}" width="{CELL}" '
            f'height="{CELL}" rx="2" fill="{HEAT[_level(count, bounds)]}">'
            f'<title>{esc(d.isoformat())}: {count}</title></rect>'
            for d, count, row in cols[col])
        delay = 0.8 + 1.2 * (col / max(1, ncols - 1))
        out.append(f'<g {anim("pop", delay)}>{cells}</g>')
    return "".join(out), ncols


def _month_labels(parsed):
    """Rótulo no primeiro dia de cada mês, pulando os que colidiriam."""
    if not parsed:
        return ""
    d0 = parsed[0]
    offset = _sunday_index(d0)
    labels, last_end = [], -1e9
    for d in parsed:
        if d.day != 1 and not (d == d0 and d.day <= 14):
            continue
        col = ((d - d0).days + offset) // 7
        x = X0 + col * PITCH
        name = MONTHS[d.month - 1]
        if x < last_end + 6:
            continue
        labels.append(text(x, Y0 - 10, name, size=LABEL, fill=MUTED))
        last_end = x + text_width(name, LABEL)
    return "".join(labels)


def _weekday_labels():
    rows = {1: "Mon", 3: "Wed", 5: "Fri"}
    return "".join(
        text(X0 - 8, Y0 + row * PITCH + CELL - 1, name, size=LABEL, fill=MUTED, anchor="end")
        for row, name in rows.items())


def _legend(width, y):
    """less [swatches] more, alinhado à direita."""
    swatch_w = CELL
    gap = 4
    more_w = text_width("more", LABEL)
    less_w = text_width("less", LABEL)
    total = less_w + 6 + 5 * swatch_w + 4 * gap + 6 + more_w
    x = width - 24 - total
    out = [text(x, y, "less", size=LABEL, fill=MUTED)]
    x += less_w + 6
    for level in range(5):
        out.append(f'<rect x="{x}" y="{y - CELL + 1}" width="{swatch_w}" height="{swatch_w}" '
                   f'rx="2" fill="{HEAT[level]}"/>')
        x += swatch_w + gap
    x += 6 - gap
    out.append(text(x, y, "more", size=LABEL, fill=MUTED))
    return "".join(out)


def render(profile, data):
    width, height = 880, 236
    total = int(data.get("total") or 0)
    parsed = sorted((date.fromisoformat(d["date"]), int(d.get("count") or 0))
                    for d in data.get("days") or [])
    bounds = _quartiles([count for _, count in parsed])

    number = str(total)
    label = " contributions in the last year"
    head = (text(24, 76, number, size=32, fill=GREEN, bold=True)
            + text(24 + text_width(number, 32) + 4, 76, label, size=16, fill=TEXT))

    grid, _ = _grid(parsed, bounds)
    body = (head
            + _month_labels([d for d, _ in parsed])
            + _weekday_labels()
            + grid
            + _legend(width, Y0 + 7 * PITCH + 18))
    svg = window(width, height, "git log --graph --since=1.year", body,
                 label="GitHub contributions graph for the last year")
    return {"graph.svg": svg}
