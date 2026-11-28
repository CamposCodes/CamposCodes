"""Card de atividade: estatísticas e barras mensais dos últimos 12 meses. Só stdlib."""
from datetime import date

from cards.common import BLUE, GREEN, MUTED, TEXT, anim, text, window

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
BAR_COLOR = "#484f58"   # tom discreto para os meses que não são o melhor
SLOTS = 12
LEFT, RIGHT = 40, 840   # área horizontal do gráfico
BASE = 262              # linha de base das barras
TOP = 176               # topo da barra mais alta (deixa espaço para o valor)


def _plural(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _short_date(iso):
    """'2026-10-12' -> 'Oct 12'. Retorna None se não houver data."""
    if not iso:
        return None
    d = date.fromisoformat(iso)
    return f"{MONTHS[d.month - 1]} {d.day}"


def _stat(x, width, label, value, sub=None, value_fill=TEXT):
    cx = x + width / 2
    out = [text(cx, 60, label, size=13, fill=MUTED, anchor="middle"),
           text(cx, 96, value, size=22, fill=value_fill, bold=True, anchor="middle")]
    if sub:
        out.append(text(cx, 118, sub, size=13, fill=MUTED, anchor="middle"))
    return "".join(out)


def _stats(data):
    busiest = data.get("busiest") or {}
    count = int(busiest.get("count") or 0)
    start = LEFT
    stat_w = (RIGHT - LEFT) / 4
    cells = [
        _stat(start + 0 * stat_w, stat_w, "current streak",
              _plural(int(data.get("streak_current") or 0), "day")),
        _stat(start + 1 * stat_w, stat_w, "longest streak",
              _plural(int(data.get("streak_longest") or 0), "day")),
        _stat(start + 2 * stat_w, stat_w, "active days",
              _plural(int(data.get("active_days") or 0), "day")),
        _stat(start + 3 * stat_w, stat_w, "busiest day",
              _short_date(busiest.get("date")) or "no data",
              sub=_plural(count, "contribution"), value_fill=GREEN),
    ]
    # separadores verticais entre as estatísticas
    seps = "".join(
        f'<line x1="{start + i * stat_w:.1f}" y1="46" x2="{start + i * stat_w:.1f}" '
        f'y2="124" stroke="#30363d"/>'
        for i in range(1, 4))
    return seps + "".join(cells)


def _bars(months):
    recent = (months or [])[-SLOTS:]
    if not recent:
        return ""
    values = [int(m.get("count") or 0) for m in recent]
    max_v = max(values)
    best = values.index(max_v) if max_v > 0 else None
    slot = (RIGHT - LEFT) / SLOTS
    bar_w = 40
    plot_h = BASE - TOP
    out = []
    for i, (m, v) in enumerate(zip(recent, values)):
        # posiciona as barras alinhadas à direita quando houver menos de 12 meses
        slot_i = SLOTS - len(recent) + i
        cx = LEFT + slot_i * slot + slot / 2
        h = (v / max_v) * plot_h if max_v > 0 else 0
        delay = round(0.2 + i * 0.07, 2)
        is_best = i == best
        color = BLUE if is_best else BAR_COLOR
        y = BASE - h
        out.append(
            f'<rect {anim("grow", delay)} x="{cx - bar_w / 2:.1f}" y="{y:.1f}" '
            f'width="{bar_w}" height="{h:.1f}" rx="3" fill="{color}"/>')
        out.append(text(cx, y - 8, str(v), size=13, fill=BLUE if is_best else MUTED,
                        bold=is_best, anchor="middle",
                        extra=anim("fade", round(delay + 0.4, 2))))
        mon = int(m["month"].split("-")[1])
        out.append(text(cx, BASE + 22, MONTHS[mon - 1], size=13, fill=MUTED, anchor="middle"))
    out.append(f'<line x1="{LEFT}" y1="{BASE + 0.5}" x2="{RIGHT}" y2="{BASE + 0.5}" '
               f'stroke="#30363d"/>')
    return "".join(out)


def render(profile, data):
    width, height = 880, 300
    body = _stats(data) + _bars(data.get("months"))
    svg = window(width, height, "activity --monthly", body,
                 label="Contributions per month, last 12 months, and summary statistics")
    return {"activity.svg": svg}
