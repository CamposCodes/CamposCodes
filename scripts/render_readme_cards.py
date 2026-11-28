#!/usr/bin/env python3
"""Renderiza todos os cards em cards/. STATIC=1 gera o quadro final, sem animação."""
import importlib
import json

from cards.common import ROOT

MODULES = ["hero", "tiles", "graph", "activity", "repos", "stack"]


def main():
    profile = json.loads((ROOT / "data" / "profile.json").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    out = ROOT / "cards"
    out.mkdir(exist_ok=True)
    for name in MODULES:
        for filename, content in importlib.import_module(f"cards.{name}").render(profile, data).items():
            (out / filename).write_text(content, encoding="utf-8", newline="\n")
            print(f"cards/{filename} ({len(content) // 1024} KB)")


if __name__ == "__main__":
    main()
