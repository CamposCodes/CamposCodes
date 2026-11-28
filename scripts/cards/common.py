"""Tema e helpers compartilhados dos cards. Só stdlib.

Regra de animação: o estado padrão de todo elemento é o estado FINAL. As
animações só existem dentro de `prefers-reduced-motion: no-preference` e somem
com STATIC=1. Não use SMIL (não respeita reduced motion).
"""
import base64
import os
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent.parent

W = 880          # largura dos cards inteiros
BAR = 36         # altura da barra de título da janela
CHAR = 0.6       # largura de um caractere = CHAR * tamanho (fonte mono)

BG = "#0d1117"
PANEL = "#161b22"
BORDER = "#30363d"
TEXT = "#e6edf3"
MUTED = "#8b949e"
GREEN = "#3fb950"
BLUE = "#58a6ff"
PURPLE = "#bc8cff"
YELLOW = "#d29922"
ACCENTS = {"green": GREEN, "blue": BLUE, "purple": PURPLE, "yellow": YELLOW}
HEAT = [PANEL, "#0e4429", "#006d32", "#26a641", "#39d353"]  # nível 0 a 4

_ANIMATIONS = """
@media (prefers-reduced-motion: no-preference){
.fade{animation:fade .5s ease-out both}
.rise{animation:rise .6s cubic-bezier(.2,.8,.2,1) both}
.pop{animation:pop .4s cubic-bezier(.3,1.5,.5,1) both;transform-box:fill-box;transform-origin:center}
.grow{animation:grow .7s cubic-bezier(.2,.8,.2,1) both;transform-box:fill-box;transform-origin:bottom}
.type{animation:type .8s steps(30,end) both}
.blink{animation:blink 1.1s steps(1) infinite}
.pulse{animation:pulse 2s ease-in-out infinite}
@keyframes fade{from{opacity:0}}
@keyframes rise{from{opacity:0;transform:translateY(14px)}}
@keyframes pop{from{opacity:0;transform:scale(.3)}}
@keyframes grow{from{transform:scaleY(0)}}
@keyframes type{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes blink{50%{opacity:0}}
@keyframes pulse{50%{opacity:.35}}
}
"""


def is_static():
    return os.environ.get("STATIC") == "1"


def esc(value):
    return escape(str(value), {'"': "&quot;"})


@lru_cache(maxsize=None)
def _font_face(weight):
    raw = (ROOT / "fonts" / f"mono-{weight}.woff").read_bytes()
    b64 = base64.b64encode(raw).decode()
    return (f"@font-face{{font-family:'M';font-weight:{weight};"
            f"src:url(data:font/woff;base64,{b64}) format('woff')}}")


def anim(kind, delay=0.0):
    """Atributos de animação. kind: fade|rise|pop|grow|type|blink|pulse.

    Não coloque no mesmo elemento um atributo `transform` e rise/pop/grow:
    envolva em um <g transform=...> por fora.
    """
    return f'class="{kind}" style="animation-delay:{delay:.2f}s"'


def text(x, y, value, size=14, fill=TEXT, bold=False, anchor="start", extra=""):
    """<text> escapado. `extra` recebe atributos crus, por exemplo anim('fade', 1)."""
    weight = 700 if bold else 400
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}" xml:space="preserve" {extra}>{esc(value)}</text>')


def text_width(value, size):
    return len(str(value)) * size * CHAR


def wrap(value, size, max_width):
    """Quebra em linhas que cabem em max_width pixels."""
    limit = max(1, int(max_width / (size * CHAR)))
    lines, line = [], ""
    for word in str(value).split():
        candidate = f"{line} {word}".strip()
        if len(candidate) <= limit or not line:
            line = candidate
        else:
            lines.append(line)
            line = word
    return lines + ([line] if line else [])


def svg(width, height, body, label):
    """Documento SVG sem moldura, com fontes e animações."""
    css = _font_face(400) + _font_face(700)
    css += "text{font-family:'M',ui-monospace,Consolas,monospace;font-variant-ligatures:none}"
    if not is_static():
        css += _ANIMATIONS
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(label)}">'
            f'<title>{esc(label)}</title><style>{css}</style>{body}</svg>\n')


def window(width, height, title, body, label, accent=BORDER):
    """Card em formato de janela de terminal. O conteúdo começa em y > BAR."""
    dots = "".join(f'<circle cx="{18 + i * 18}" cy="18" r="5" fill="{c}"/>'
                   for i, c in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")))
    frame = (f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="10" '
             f'fill="{BG}" stroke="{accent}"/>'
             f'<line x1="1" y1="{BAR}" x2="{width - 1}" y2="{BAR}" stroke="{BORDER}"/>{dots}'
             + text(74, 23, title, size=13, fill=MUTED))
    return svg(width, height, frame + body, label)
