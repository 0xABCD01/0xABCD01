#!/usr/bin/env python3
"""
Deterministic Soft Studio recolor pass for vn7n24fzkq/github-profile-summary-cards.

Maps the generated GitHub Action themes (`nord_bright` for light, `github_dark`
for dark) onto the locked Soft Studio palette tokens and rounds outer card
corners to rx="16" ry="16" to match Streak Stats and Activity Graph.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_BASE = ROOT / "profile-summary-card-output"

CARDS = ("3-stats.svg", "4-productive-time.svg")

# Every source theme hex in nord_bright & github_dark is distinct, so case-insensitive
# hex replacement maps cleanly 1:1 into Soft Studio tokens.
MAPPINGS = {
    "light": {
        "src_theme": "nord_bright",
        "dst_theme": "soft-studio-light",
        "colors": {
            "#3b4252": "#232946",  # title -> Primary ink
            "#2e3440": "#525C82",  # text -> Secondary ink
            "#eceff4": "#F6F7FC",  # background -> Canvas
            "#e5e9f0": "#DDE3F4",  # border -> Border
            "#8fbcbb": "#C43658",  # icon -> Accent Berry Coral
            "#88c0d0": "#8FA5FF",  # chart -> Pastel primary art (Periwinkle)
        },
    },
    "dark": {
        "src_theme": "github_dark",
        "dst_theme": "soft-studio-dark",
        "colors": {
            "#0366d6": "#F1F3FF",  # title -> Primary ink dark
            "#77909c": "#A4ACC9",  # text -> Secondary ink dark
            "#0d1117": "#141726",  # background -> Canvas dark
            "#2e343b": "#2D3354",  # border -> Border dark
            "#8b949e": "#FF6B8B",  # icon -> Accent Berry Coral dark
            "#40c463": "#9BB0FF",  # chart -> Pastel primary art dark
        },
    },
}


def recolor_svg(svg: str, color_map: dict[str, str]) -> str:
    # Single-pass regex avoids accidental chained replacements.
    pattern = re.compile("|".join(re.escape(k) for k in color_map), re.IGNORECASE)
    lower_map = {k.lower(): v for k, v in color_map.items()}
    out = pattern.sub(lambda m: lower_map[m.group(0).lower()], svg)
    # Match Soft Studio 16px rounded card corners and crisp border stroke.
    out = re.sub(r'rx="5"\s+ry="5"', 'rx="16" ry="16"', out, count=1)
    out = re.sub(r'stroke-width="1"', 'stroke-width="1.5"', out, count=1)
    return out


def main() -> None:
    for mode, cfg in MAPPINGS.items():
        src_dir = OUT_BASE / cfg["src_theme"]
        dst_dir = OUT_BASE / cfg["dst_theme"]
        if not src_dir.exists():
            continue
        dst_dir.mkdir(parents=True, exist_ok=True)
        for card in CARDS:
            src_file = src_dir / card
            if not src_file.exists():
                continue
            svg = src_file.read_text(encoding="utf-8")
            (dst_dir / card).write_text(recolor_svg(svg, cfg["colors"]), encoding="utf-8")
            print(f"[recolor] {src_file.relative_to(ROOT)} -> {(dst_dir / card).relative_to(ROOT)}")
        # Remove raw intermediate theme directory so only Soft Studio cards are kept.
        shutil.rmtree(src_dir)

    # Also remove raw top-level README.md written by the action if present.
    raw_readme = OUT_BASE / "README.md"
    if raw_readme.exists():
        raw_readme.unlink()


if __name__ == "__main__":
    main()
