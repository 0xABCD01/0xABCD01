#!/usr/bin/env python3
"""
Soft Studio asset generator (Round 2) for 0xABCD01's GitHub profile redesign.

Generates all original 2D animated assets in both light and dark themes using
the locked Soft Studio design tokens and shared Hex-Bug character rig:
  - hero-light.gif / hero-dark.gif                       (840x270, 20fps, 6.0s loop + gentle sparkles, < 1.2 MB)
  - divider-light.svg / divider-dark.svg                 (840x56 animated section divider)
  - pr-summary-light.svg / pr-summary-dark.svg           (840x104 animated PR summary bar)
  - peek-recognition-light.svg / peek-recognition-dark.svg (184x148 Hex-Bug peeking over Hall-of-Fame card)
  - peek-contact-light.svg / peek-contact-dark.svg       (184x140 Hex-Bug peeking over studio envelope)
  - wave-light.svg / wave-dark.svg                       (840x56 animated dual-layer wave strip above footer)
  - footer-light.svg / footer-dark.svg                   (840x136 animated waving footer)
  - icon-{section}-{light,dark}.svg                      (24x24 subtly animated section micro-icons)

(The About companion is the Blender 3D Hex-Bug loop rendered by assets/render_mascot_3d.py.)

All animated SVGs open on a clean frame-0 poster, separate static SVG positioning
from CSS keyframe transforms (nested <g>), and honor @media (prefers-reduced-motion: reduce).
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Dict, List

from PIL import Image
from playwright.sync_api import sync_playwright

ASSETS_DIR = Path(__file__).resolve().parent

# Locked Soft Studio palette tokens
THEMES: Dict[str, Dict[str, str]] = {
    "light": {
        "outer_bg": "#FFFFFF",       # GitHub light page background for crisp anti-aliased GIF corners
        "canvas": "#F6F7FC",
        "surface": "#FFFFFF",
        "border": "#DDE3F4",
        "ink": "#232946",
        "ink_sec": "#525C82",
        "pastel_fill": "#DCE4FF",
        "art": "#8FA5FF",
        "art_hi": "#B8C7FF",
        "art_lo": "#6E87EE",
        "art_foot": "#667FE8",
        "antenna_stem": "#232946",
        "outline": "#232946",
        "accent": "#C43658",
        "accent_soft": "#F4D5DE",
        "blush": "#C43658",
        "blush_op": "0.30",
        "shy_body": "#E98AA2",
        "shy_hi": "#F8BAC9",
        "shy_lo": "#D16984",
        "mint_ink": "#1D7A5E",
        "mint_fill": "#D7F5EA",
        "mint_mid": "#34B38A",
        "shadow_hex": "#D5DCEF",
        "stage_glow": "#E7ECFF",
        "lens_fill": "rgba(220, 228, 255, 0.42)",
        "code_bar": "#E8EDFA",
        "sparkle_b": "#8FA5FF",
    },
    "dark": {
        "outer_bg": "#0D1117",       # GitHub dark page background for crisp anti-aliased GIF corners
        "canvas": "#141726",
        "surface": "#1C2036",
        "border": "#2D3354",
        "ink": "#F1F3FF",
        "ink_sec": "#A4ACC9",
        "pastel_fill": "#2B345E",
        "art": "#9BB0FF",
        "art_hi": "#C4D2FF",
        "art_lo": "#748CEB",
        "art_foot": "#6E86E5",
        "antenna_stem": "#C7D4FF",
        "outline": "#1C223B",
        "accent": "#FF6B8B",
        "accent_soft": "#4A2334",
        "blush": "#FF6B8B",
        "blush_op": "0.42",
        "shy_body": "#FF8DA6",
        "shy_hi": "#FFB8C8",
        "shy_lo": "#E06381",
        "mint_ink": "#6EE7B7",
        "mint_fill": "#18352E",
        "mint_mid": "#34D399",
        "shadow_hex": "#0B0D18",
        "stage_glow": "#232A4A",
        "lens_fill": "rgba(155, 176, 255, 0.24)",
        "code_bar": "#283052",
        "sparkle_b": "#9BB0FF",
    },
}

FONT_ROUNDED = "'Nunito', 'Varela Round', ui-rounded, 'SF Pro Rounded', 'Liberation Sans', system-ui, -apple-system, sans-serif"
FONT_SANS = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Liberation Sans', sans-serif"
FONT_MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"

HEX_BUG_BODY_PATH = (
    "M 0 -29 "
    "C 15 -29, 27 -24, 33 -13 "
    "C 38 -3, 38 11, 33 21 "
    "C 27 31, 15 35, 0 35 "
    "C -15 35, -27 31, -33 21 "
    "C -38 11, -38 -3, -33 -13 "
    "C -27 -24, -15 -29, 0 -29 Z"
)

HEX_BUG_BELLY_PATH = (
    "M -19 19 C -12 13, 12 13, 19 19 C 16 28, 9 32, 0 32 C -9 32, -16 28, -19 19 Z"
)


def hex_bug_defs(prefix: str, t: Dict[str, str]) -> str:
    return f"""
    <linearGradient id="{prefix}-body-grad" x1="18%" y1="8%" x2="84%" y2="94%">
      <stop offset="0%" stop-color="{t['art_hi']}"/>
      <stop offset="48%" stop-color="{t['art']}"/>
      <stop offset="100%" stop-color="{t['art_lo']}"/>
    </linearGradient>
    <linearGradient id="{prefix}-shy-grad" x1="20%" y1="10%" x2="85%" y2="90%">
      <stop offset="0%" stop-color="{t['shy_hi']}"/>
      <stop offset="55%" stop-color="{t['shy_body']}"/>
      <stop offset="100%" stop-color="{t['shy_lo']}"/>
    </linearGradient>
    """


def hex_bug_markup(
    prefix: str,
    t: Dict[str, str],
    *,
    include_arms: bool = True,
    include_feet: bool = True,
    right_arm_wave: bool = False,
    mini: bool = False,
) -> str:
    """Reusable Hex-Bug rig with nested <g> so CSS keyframe transforms never clobber SVG positioning."""
    sw = "2.7" if not mini else "3.3"
    ant_sw = "2.6" if not mini else "3.4"
    eye_r_x = "4.4" if not mini else "4.8"
    eye_r_y = "5.5" if not mini else "5.8"
    stroke_col = t["outline"]
    ant_col = t["antenna_stem"]

    feet = ""
    if include_feet:
        feet = f"""
      <g class="{prefix}-feet">
        <rect x="-21" y="29" width="14" height="11" rx="5.5" fill="{t['art_foot']}" stroke="{stroke_col}" stroke-width="{sw}"/>
        <rect x="7" y="29" width="14" height="11" rx="5.5" fill="{t['art_foot']}" stroke="{stroke_col}" stroke-width="{sw}"/>
      </g>"""

    left_arm = ""
    right_arm = ""
    if include_arms:
        left_arm = f"""
        <g transform="translate(-31, 9)">
          <g class="{prefix}-arm-l">
            <path d="M 2 -3 C -9 -1, -13 8, -7 13 C -2 17, 5 11, 5 4 Z"
                  fill="url(#{prefix}-body-grad)" stroke="{stroke_col}" stroke-width="{sw}"
                  stroke-linecap="round" stroke-linejoin="round"/>
          </g>
        </g>"""
        if right_arm_wave:
            right_arm = f"""
            <g transform="translate(31, 6)">
              <g class="{prefix}-arm-r">
                <path d="M -2 4 C 10 0, 19 -11, 15 -19 C 11 -26, 2 -20, -1 -8 Z"
                      fill="url(#{prefix}-body-grad)" stroke="{stroke_col}" stroke-width="{sw}"
                      stroke-linecap="round" stroke-linejoin="round"/>
                <circle cx="11.5" cy="-16" r="2.2" fill="#FFFFFF" opacity="0.48"/>
              </g>
            </g>"""
        else:
            right_arm = f"""
            <g transform="translate(31, 9)">
              <g class="{prefix}-arm-r">
                <path d="M -2 -3 C 9 -1, 13 8, 7 13 C 2 17, -5 11, -5 4 Z"
                      fill="url(#{prefix}-body-grad)" stroke="{stroke_col}" stroke-width="{sw}"
                      stroke-linecap="round" stroke-linejoin="round"/>
              </g>
            </g>"""

    return f"""
      {feet}
      <g transform="translate(-13, -27)">
        <g class="{prefix}-ant-l">
          <path d="M 0 2 Q -5 -13, -15 -22" fill="none" stroke="{ant_col}" stroke-width="{ant_sw}" stroke-linecap="round"/>
          <circle cx="-16" cy="-23" r="5.6" fill="{t['accent']}" stroke="{stroke_col}" stroke-width="1.8"/>
          <circle cx="-17.7" cy="-24.6" r="1.7" fill="#FFFFFF" opacity="0.82"/>
        </g>
      </g>
      <g transform="translate(13, -27)">
        <g class="{prefix}-ant-r">
          <path d="M 0 2 Q 5 -13, 15 -22" fill="none" stroke="{ant_col}" stroke-width="{ant_sw}" stroke-linecap="round"/>
          <circle cx="16" cy="-23" r="5.6" fill="{t['accent']}" stroke="{stroke_col}" stroke-width="1.8"/>
          <circle cx="14.3" cy="-24.6" r="1.7" fill="#FFFFFF" opacity="0.82"/>
        </g>
      </g>
      {left_arm}
      <path d="{HEX_BUG_BODY_PATH}" fill="url(#{prefix}-body-grad)" stroke="{stroke_col}" stroke-width="{sw}" stroke-linejoin="round"/>
      <path d="{HEX_BUG_BELLY_PATH}" fill="{t['pastel_fill']}" opacity="0.58"/>
      <path d="M -21 -17 C -15 -23, -6 -25, 3 -24" fill="none" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round" opacity="0.55"/>
      <circle cx="-25.5" cy="-11.5" r="2.1" fill="#FFFFFF" opacity="0.50"/>
      <ellipse cx="-21.5" cy="9.5" rx="5.6" ry="3.2" fill="{t['blush']}" opacity="{t['blush_op']}"/>
      <ellipse cx="21.5" cy="9.5" rx="5.6" ry="3.2" fill="{t['blush']}" opacity="{t['blush_op']}"/>
      <g transform="translate(0, 0.5)">
        <g class="{prefix}-eyes">
          <g transform="translate(-12.5, 0)">
            <ellipse cx="0" cy="0" rx="{eye_r_x}" ry="{eye_r_y}" fill="#232946"/>
            <circle cx="-1.5" cy="-2.0" r="1.75" fill="#FFFFFF"/>
            <circle cx="1.6" cy="1.9" r="0.85" fill="#FFFFFF" opacity="0.85"/>
          </g>
          <g transform="translate(12.5, 0)">
            <ellipse cx="0" cy="0" rx="{eye_r_x}" ry="{eye_r_y}" fill="#232946"/>
            <circle cx="-1.5" cy="-2.0" r="1.75" fill="#FFFFFF"/>
            <circle cx="1.6" cy="1.9" r="0.85" fill="#FFFFFF" opacity="0.85"/>
          </g>
        </g>
      </g>
      <path d="M -4.6 9.5 Q 0 13.8, 4.6 9.5" fill="none" stroke="#232946" stroke-width="2.4" stroke-linecap="round"/>
      {right_arm}
    """


# =============================================================================
# 1. HERO ANIMATED GIF (Light + Dark, 840x270, 20fps, 6.0s seamless loop)
#    Round 2 upgrade: gentle twinkling Soft Studio stars & micro-dots around card!
# =============================================================================

def build_hero_html(mode: str) -> str:
    t = THEMES[mode]
    dark = mode == "dark"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;600&family=Nunito:wght@700;800&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 840px;
    height: 270px;
    overflow: hidden;
    background: {t['outer_bg']};
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }}
  svg {{ display: block; width: 840px; height: 270px; }}
</style>
</head>
<body>
<svg id="scene" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 270" width="840" height="270">
  <defs>
    {hex_bug_defs("hero", t)}
    <linearGradient id="hero-card-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['canvas']}"/>
      <stop offset="100%" stop-color="{'#181C30' if dark else '#EEF1FB'}"/>
    </linearGradient>
    <radialGradient id="hero-spotlight" cx="50%" cy="46%" r="52%">
      <stop offset="0%" stop-color="{t['pastel_fill']}" stop-opacity="{'0.50' if dark else '0.78'}"/>
      <stop offset="70%" stop-color="{t['pastel_fill']}" stop-opacity="{'0.14' if dark else '0.22'}"/>
      <stop offset="100%" stop-color="{t['canvas']}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="hero-card-clip">
      <rect x="4" y="4" width="832" height="262" rx="24"/>
    </clipPath>
    <clipPath id="hero-stage-clip">
      <rect x="448" y="22" width="370" height="226" rx="20"/>
    </clipPath>
  </defs>

  <rect x="0" y="0" width="840" height="270" fill="{t['outer_bg']}"/>

  <g clip-path="url(#hero-card-clip)">
    <rect x="4" y="4" width="832" height="262" fill="url(#hero-card-bg)"/>
    <circle cx="88" cy="44" r="82" fill="{t['pastel_fill']}" opacity="{'0.18' if dark else '0.48'}"/>
    <circle cx="404" cy="240" r="64" fill="{t['mint_fill']}" opacity="{'0.34' if dark else '0.58'}"/>

    <!-- Round 2: Gentle Soft Studio perimeter stars & sparkles (strictly locked palette!) -->
    <g id="amb-star-1" transform="translate(412, 42)">
      <path d="M 0 -7.5 L 1.8 -1.8 L 7.5 0 L 1.8 1.8 L 0 7.5 L -1.8 1.8 L -7.5 0 L -1.8 -1.8 Z" fill="{t['accent']}"/>
    </g>
    <g id="amb-star-2" transform="translate(26, 134)">
      <path d="M 0 -5.5 L 1.4 -1.4 L 5.5 0 L 1.4 1.4 L 0 5.5 L -1.4 1.4 L -5.5 0 L -1.4 -1.4 Z" fill="{t['art']}"/>
    </g>
    <g id="amb-star-3" transform="translate(388, 224)">
      <path d="M 0 -6 L 1.5 -1.5 L 6 0 L 1.5 1.5 L 0 6 L -1.5 1.5 L -6 0 L -1.5 -1.5 Z" fill="{t['mint_ink']}"/>
    </g>
    <g id="amb-star-4" transform="translate(220, 44)">
      <circle cx="0" cy="0" r="3.4" fill="{t['art']}"/>
    </g>
    <g id="amb-star-5" transform="translate(422, 118)">
      <circle cx="0" cy="0" r="2.8" fill="{t['mint_ink']}"/>
    </g>
  </g>
  <rect x="4" y="4" width="832" height="262" rx="24" fill="none" stroke="{t['border']}" stroke-width="1.5"/>

  <!-- LEFT EDITORIAL ZONE (100% STILL) -->
  <g id="editorial-text">
    <rect x="38" y="34" width="128" height="30" rx="15" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.3"/>
    <circle cx="56" cy="49" r="4.5" fill="{t['accent']}"/>
    <text x="69" y="53.5" font-family="'JetBrains Mono', monospace" font-size="13.5" font-weight="600" fill="{t['ink']}" letter-spacing="0.02em">0xABCD01</text>

    <text x="38" y="122" font-family="'Nunito', sans-serif" font-size="54" font-weight="800" fill="{t['ink']}" letter-spacing="-0.02em">Hafiar</text>
    <text x="40" y="155" font-family="'Inter', sans-serif" font-size="16" font-weight="500" fill="{t['ink_sec']}">Open-source contributor · Security researcher</text>
    <text x="40" y="179" font-family="'Inter', sans-serif" font-size="13.5" font-weight="400" fill="{t['ink_sec']}" opacity="0.88">Upstream patches, vulnerability research, and small tools.</text>

    <g transform="translate(38, 204)">
      <rect x="0" y="0" width="118" height="30" rx="15" fill="{t['mint_fill']}" stroke="{t['mint_ink']}" stroke-opacity="0.28" stroke-width="1.2"/>
      <circle cx="15" cy="15" r="4" fill="{t['mint_ink']}"/>
      <text x="26" y="19.5" font-family="'JetBrains Mono', monospace" font-size="12.5" font-weight="600" fill="{t['mint_ink']}">39 merged</text>

      <rect x="128" y="0" width="114" height="30" rx="15" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.2"/>
      <circle cx="143" cy="15" r="4" fill="{t['art']}"/>
      <text x="154" y="19.5" font-family="'JetBrains Mono', monospace" font-size="12.5" font-weight="500" fill="{t['ink_sec']}">51 open</text>

      <rect x="252" y="0" width="116" height="30" rx="15" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.2"/>
      <text x="266" y="19.5" font-family="'JetBrains Mono', monospace" font-size="12.5" font-weight="500" fill="{t['ink_sec']}">52 projects</text>
    </g>
  </g>

  <!-- RIGHT DIORAMA STAGE -->
  <g id="diorama">
    <rect x="448" y="22" width="370" height="226" rx="20" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.5"/>

    <g clip-path="url(#hero-stage-clip)">
      <ellipse cx="634" cy="134" rx="158" ry="96" fill="url(#hero-spotlight)"/>

      <!-- Stage twinkling corner stars & soft decor -->
      <g id="stage-star-1" transform="translate(476, 50)">
        <path d="M 0 -6.5 L 1.6 -1.6 L 6.5 0 L 1.6 1.6 L 0 6.5 L -1.6 1.6 L -6.5 0 L -1.6 -1.6 Z" fill="{t['art']}"/>
      </g>
      <g id="stage-star-2" transform="translate(790, 48)">
        <path d="M 0 -6 L 1.5 -1.5 L 6 0 L 1.5 1.5 L 0 6 L -1.5 1.5 L -6 0 L -1.5 -1.5 Z" fill="{t['accent']}"/>
      </g>
      <g id="stage-star-3" transform="translate(476, 214)">
        <circle cx="0" cy="0" r="3.4" fill="{t['mint_ink']}"/>
      </g>
      <g id="stage-star-4" transform="translate(788, 218)">
        <circle cx="0" cy="0" r="3.2" fill="{t['art']}"/>
      </g>

      <ellipse cx="634" cy="212" rx="150" ry="15" fill="{t['canvas']}" stroke="{t['border']}" stroke-width="1.1"/>
      <ellipse id="bug-shadow" cx="546" cy="209" rx="39" ry="7.5" fill="{t['shadow_hex']}" opacity="0.72"/>
      <ellipse id="code-shadow" cx="696" cy="209" rx="54" ry="7.5" fill="{t['shadow_hex']}" opacity="0.62"/>

      <!-- SHY BUG -->
      <g id="shy-bug" transform="translate(716, 158)">
        <path d="M -5 -12 Q -9 -22, -14 -24" fill="none" stroke="{t['antenna_stem']}" stroke-width="2" stroke-linecap="round"/>
        <circle cx="-14.5" cy="-24.5" r="2.6" fill="{t['accent']}"/>
        <path d="M 5 -12 Q 9 -22, 14 -24" fill="none" stroke="{t['antenna_stem']}" stroke-width="2" stroke-linecap="round"/>
        <circle cx="14.5" cy="-24.5" r="2.6" fill="{t['accent']}"/>
        <ellipse cx="-8" cy="13" rx="4" ry="2.8" fill="{t['shy_lo']}" stroke="{t['outline']}" stroke-width="1.8"/>
        <ellipse cx="8" cy="13" rx="4" ry="2.8" fill="{t['shy_lo']}" stroke="{t['outline']}" stroke-width="1.8"/>
        <ellipse cx="0" cy="0" rx="18" ry="14.5" fill="url(#hero-shy-grad)" stroke="{t['outline']}" stroke-width="2.2"/>
        <path d="M -9 -8 C -4 -11, 3 -11, 7 -8" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" opacity="0.55"/>
        <path d="M 0 -13 C 1 -4, 1 4, 0 13" fill="none" stroke="{t['outline']}" stroke-width="1.2" opacity="0.22"/>
        <ellipse cx="-10" cy="4.5" rx="3.2" ry="1.9" fill="{t['accent']}" opacity="0.38"/>
        <ellipse cx="10" cy="4.5" rx="3.2" ry="1.9" fill="{t['accent']}" opacity="0.38"/>
        <g id="shy-eyes-nervous">
          <circle cx="-6" cy="-1" r="3.4" fill="#FFFFFF" stroke="{t['outline']}" stroke-width="1.3"/>
          <circle cx="-7" cy="-1" r="1.8" fill="#232946"/>
          <circle cx="6" cy="-1" r="3.4" fill="#FFFFFF" stroke="{t['outline']}" stroke-width="1.3"/>
          <circle cx="5" cy="-1" r="1.8" fill="#232946"/>
          <path d="M -2.5 5.5 Q 0 4, 2.5 5.5" fill="none" stroke="#232946" stroke-width="1.6" stroke-linecap="round"/>
        </g>
        <g id="shy-eyes-happy" opacity="0">
          <path d="M -9.2 0.2 Q -6 -3.5, -2.8 0.2" fill="none" stroke="#232946" stroke-width="2.1" stroke-linecap="round"/>
          <path d="M 2.8 0.2 Q 6 -3.5, 9.2 0.2" fill="none" stroke="#232946" stroke-width="2.1" stroke-linecap="round"/>
          <path d="M -3.2 4.5 Q 0 7.6, 3.2 4.5" fill="none" stroke="#232946" stroke-width="1.8" stroke-linecap="round"/>
        </g>
      </g>

      <!-- CODE BRACES CARD -->
      <g id="code-card" transform="translate(696, 148)">
        <rect id="code-mint-ring" x="-57" y="-43" width="114" height="92" rx="21"
              fill="none" stroke="{t['mint_ink']}" stroke-width="3" opacity="0"/>
        <rect x="-53" y="-39" width="106" height="84" rx="18" fill="{t['canvas']}" stroke="{t['border']}" stroke-width="1.8"/>
        <circle cx="-38" cy="-25" r="3" fill="{t['accent']}" opacity="0.75"/>
        <circle cx="-28" cy="-25" r="3" fill="{t['art']}" opacity="0.75"/>
        <circle cx="-18" cy="-25" r="3" fill="{t['mint_ink']}" opacity="0.68"/>
        <text x="-38" y="23" font-family="'JetBrains Mono', monospace" font-size="44" font-weight="600" fill="{t['art']}">&#123;</text>
        <text x="12" y="23" font-family="'JetBrains Mono', monospace" font-size="44" font-weight="600" fill="{t['art']}">&#125;</text>
        <rect x="-11" y="-2" width="22" height="5.5" rx="2.75" fill="{t['code_bar']}"/>
        <rect x="-8" y="9" width="16" height="5.5" rx="2.75" fill="{t['code_bar']}"/>
        <rect x="-10" y="20" width="20" height="5.5" rx="2.75" fill="{t['mint_fill']}" opacity="0.92"/>
      </g>

      <!-- MINT PATCH STICKER -->
      <g id="mint-patch" transform="translate(758, 118) scale(0)" opacity="0">
        <g transform="rotate(-11)">
          <rect x="-23" y="-12" width="46" height="24" rx="12" fill="{t['mint_fill']}" stroke="{t['mint_ink']}" stroke-width="2.2"/>
          <circle cx="-14.5" cy="-3" r="1.35" fill="{t['mint_ink']}" opacity="0.48"/>
          <circle cx="-14.5" cy="3" r="1.35" fill="{t['mint_ink']}" opacity="0.48"/>
          <circle cx="14.5" cy="-3" r="1.35" fill="{t['mint_ink']}" opacity="0.48"/>
          <circle cx="14.5" cy="3" r="1.35" fill="{t['mint_ink']}" opacity="0.48"/>
          <path d="M -6.2 0.2 L -1.6 4.6 L 6.8 -4.4" fill="none" stroke="{t['mint_ink']}" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/>
        </g>
      </g>

      <!-- CELEBRATION SPARKLES -->
      <g id="sparkles" transform="translate(758, 116)">
        <g id="sp1" opacity="0"><path d="M 0 -7 L 1.8 -1.8 L 7 0 L 1.8 1.8 L 0 7 L -1.8 1.8 L -7 0 L -1.8 -1.8 Z" fill="{t['mint_ink']}"/></g>
        <g id="sp2" opacity="0"><circle cx="0" cy="0" r="3.6" fill="{t['sparkle_b']}"/></g>
        <g id="sp3" opacity="0"><path d="M 0 -5.5 L 1.4 -1.4 L 5.5 0 L 1.4 1.4 L 0 5.5 L -1.4 1.4 L -5.5 0 L -1.4 -1.4 Z" fill="{t['accent']}"/></g>
        <g id="sp4" opacity="0"><circle cx="0" cy="0" r="2.8" fill="{t['mint_mid']}"/></g>
      </g>

      <!-- BERRY CORAL "!" SPOT CALLOUT -->
      <g id="spot-callout" transform="translate(768, 86) scale(0)" opacity="0">
        <rect x="-13.5" y="-13.5" width="27" height="27" rx="13.5" fill="{t['accent']}"/>
        <path d="M -4.5 11.5 L -1 18.5 L 3.8 11.5 Z" fill="{t['accent']}"/>
        <rect x="-1.9" y="-7.2" width="3.8" height="8.8" rx="1.9" fill="#FFFFFF"/>
        <circle cx="0" cy="5.5" r="2.1" fill="#FFFFFF"/>
      </g>

      <!-- HEX-BUG MASCOT -->
      <g id="hexbug-root" transform="translate(546, 162)">
        <g id="hb-feet">
          <rect x="-21" y="29" width="14" height="11" rx="5.5" fill="{t['art_foot']}" stroke="{t['outline']}" stroke-width="2.6"/>
          <rect x="7" y="29" width="14" height="11" rx="5.5" fill="{t['art_foot']}" stroke="{t['outline']}" stroke-width="2.6"/>
        </g>

        <g id="hb-body-wrap">
          <g id="hb-ant-l" transform="translate(-13, -27)">
            <path d="M 0 2 Q -5 -13, -15 -22" fill="none" stroke="{t['antenna_stem']}" stroke-width="2.6" stroke-linecap="round"/>
            <circle cx="-16" cy="-23" r="5.5" fill="{t['accent']}" stroke="{t['outline']}" stroke-width="1.8"/>
            <circle cx="-17.7" cy="-24.6" r="1.6" fill="#FFFFFF" opacity="0.82"/>
          </g>
          <g id="hb-ant-r" transform="translate(13, -27)">
            <path d="M 0 2 Q 5 -13, 15 -22" fill="none" stroke="{t['antenna_stem']}" stroke-width="2.6" stroke-linecap="round"/>
            <circle cx="16" cy="-23" r="5.5" fill="{t['accent']}" stroke="{t['outline']}" stroke-width="1.8"/>
            <circle cx="14.3" cy="-24.6" r="1.6" fill="#FFFFFF" opacity="0.82"/>
          </g>

          <g id="hb-arm-l" transform="translate(-31, 9)">
            <path d="M 2 -3 C -9 -1, -13 8, -7 13 C -2 17, 5 11, 5 4 Z"
                  fill="url(#hero-body-grad)" stroke="{t['outline']}" stroke-width="2.6"
                  stroke-linecap="round" stroke-linejoin="round"/>
          </g>

          <path d="{HEX_BUG_BODY_PATH}" fill="url(#hero-body-grad)" stroke="{t['outline']}" stroke-width="2.6" stroke-linejoin="round"/>
          <path d="{HEX_BUG_BELLY_PATH}" fill="{t['pastel_fill']}" opacity="0.58"/>
          <path d="M -21 -17 C -15 -23, -6 -25, 3 -24" fill="none" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round" opacity="0.55"/>
          <circle cx="-25.5" cy="-11.5" r="2.1" fill="#FFFFFF" opacity="0.50"/>

          <ellipse cx="-21.5" cy="9.5" rx="5.6" ry="3.2" fill="{t['blush']}" opacity="{t['blush_op']}"/>
          <ellipse cx="21.5" cy="9.5" rx="5.6" ry="3.2" fill="{t['blush']}" opacity="{t['blush_op']}"/>

          <g id="hb-face">
            <g id="hb-eyes">
              <g id="hb-eye-l" transform="translate(-12.5, 0.5)">
                <ellipse cx="0" cy="0" rx="4.4" ry="5.5" fill="#232946"/>
                <circle cx="-1.5" cy="-2.0" r="1.75" fill="#FFFFFF"/>
                <circle cx="1.6" cy="1.9" r="0.85" fill="#FFFFFF" opacity="0.85"/>
              </g>
              <g id="hb-eye-r" transform="translate(12.5, 0.5)">
                <ellipse cx="0" cy="0" rx="4.4" ry="5.5" fill="#232946"/>
                <circle cx="-1.5" cy="-2.0" r="1.75" fill="#FFFFFF"/>
                <circle cx="1.6" cy="1.9" r="0.85" fill="#FFFFFF" opacity="0.85"/>
              </g>
            </g>
            <path id="hb-mouth-smile" d="M -4.6 9.5 Q 0 13.8, 4.6 9.5" fill="none" stroke="#232946" stroke-width="2.4" stroke-linecap="round"/>
            <circle id="hb-mouth-oh" cx="0" cy="11" r="3.1" fill="#232946" opacity="0"/>
            <path id="hb-mouth-yay" d="M -5.8 8.8 Q 0 15.6, 5.8 8.8 Z" fill="#232946" opacity="0"/>
          </g>

          <g id="hb-arm-glass" transform="translate(29, 8) rotate(0)">
            <g id="hb-glass" transform="translate(17, 0) rotate(22)">
              <rect x="-4" y="-8" width="8" height="30" rx="4" fill="{t['accent']}" stroke="{t['outline']}" stroke-width="2.2"/>
              <line x1="-1.2" y1="-4" x2="-1.2" y2="17" stroke="#FFFFFF" stroke-width="1.5" stroke-linecap="round" opacity="0.38"/>
              <circle cx="0" cy="-28" r="22" fill="{t['lens_fill']}" stroke="{t['accent']}" stroke-width="6"/>
              <circle cx="0" cy="-28" r="24.8" fill="none" stroke="{t['outline']}" stroke-width="1.8" opacity="0.85"/>
              <circle cx="0" cy="-28" r="18.8" fill="none" stroke="#FFFFFF" stroke-width="1.3" opacity="0.45"/>
              <path d="M -11 -37 A 14 14 0 0 1 7 -39.5" fill="none" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round" opacity="0.82"/>
              <circle cx="-13.5" cy="-32" r="1.8" fill="#FFFFFF" opacity="0.72"/>
              <g id="lens-glint" opacity="0" transform="translate(8, -35)">
                <path d="M 0 -6 L 1.6 -1.6 L 6 0 L 1.6 1.6 L 0 6 L -1.6 1.6 L -6 0 L -1.6 -1.6 Z" fill="#FFFFFF"/>
              </g>
            </g>
            <path d="M -3 -5 C 6 -7, 19 -5, 21 2 C 22 9, 12 12, -2 7 Z"
                  fill="url(#hero-body-grad)" stroke="{t['outline']}" stroke-width="2.6"
                  stroke-linecap="round" stroke-linejoin="round"/>
          </g>
        </g>
      </g>
    </g>
  </g>
</svg>

<script>
function clamp01(x) {{ return x < 0 ? 0 : (x > 1 ? 1 : x); }}
function lerp(a, b, t) {{ return a + (b - a) * t; }}
function smoothstep(t) {{ t = clamp01(t); return t * t * (3 - 2 * t); }}
function easeOutBack(t, s = 1.95) {{ t = clamp01(t); const p = t - 1; return 1 + (s + 1) * p * p * p + s * p * p; }}
function easeInOutCubic(t) {{ t = clamp01(t); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }}
function seg(t, t0, t1) {{ return clamp01((t - t0) / (t1 - t0)); }}
function springPulse(t, t0, dur, freq = 1.35) {{
  if (t < t0 || t > t0 + dur) return 0;
  const u = (t - t0) / dur;
  return Math.sin(u * Math.PI * 2 * freq) * Math.exp(-3.6 * u) * (1 - u);
}}
function blinkScale(t, centers) {{
  for (const c of centers) {{
    const d = Math.abs(t - c);
    if (d < 0.085) {{ const u = d / 0.085; return 0.12 + 0.88 * (u * u); }}
  }}
  return 1.0;
}}
function windowEnv(t, a, b, c, d, upFn = easeOutBack, downFn = easeInOutCubic) {{
  if (t <= a || t >= d) return 0;
  if (t < b) return upFn(seg(t, a, b));
  if (t <= c) return 1;
  return 1 - downFn(seg(t, c, d));
}}

function renderFrame(t) {{
  const T = 6.0;
  const phase = (t % T) / T;

  // Ambient gentle twinkling stars around card & stage (exact integer cycles over 6s for seamless loop!)
  const stars = [
    ['amb-star-1',   412,  42, 2, 0.2, 18],
    ['amb-star-2',    26, 134, 2, 1.9, -15],
    ['amb-star-3',   388, 224, 2, 3.6, 20],
    ['amb-star-4',   220,  44, 2, 2.7, 0],
    ['amb-star-5',   422, 118, 2, 4.5, 0],
    ['stage-star-1', 476,  50, 2, 0.9, 22],
    ['stage-star-2', 790,  48, 2, 2.8, -22],
    ['stage-star-3', 476, 214, 2, 1.5, 0],
    ['stage-star-4', 788, 218, 2, 4.1, 0],
  ];
  for (const [id, x, y, cycles, offset, rotAmp] of stars) {{
    const wave = 0.5 + 0.5 * Math.sin(phase * Math.PI * 2 * cycles + offset);
    const sc = 0.68 + 0.44 * wave;
    const op = 0.34 + 0.58 * wave;
    const rot = rotAmp * Math.sin(phase * Math.PI * 2 * cycles + offset);
    const el = document.getElementById(id);
    el.setAttribute('transform', `translate(${{x}}, ${{y}}) scale(${{sc.toFixed(3)}}) rotate(${{rot.toFixed(1)}})`);
    el.setAttribute('opacity', op.toFixed(3));
  }}

  const idleBreath = Math.sin(phase * Math.PI * 4);
  const idleAnt = Math.sin(phase * Math.PI * 4 - 0.55);

  const inspectEnv = windowEnv(t, 0.55, 1.32, 4.95, 5.80, (u) => easeOutBack(u, 1.5), easeInOutCubic);
  const stepX = 34 * inspectEnv;

  const hop1 = Math.sin(seg(t, 0.55, 1.05) * Math.PI);
  const hop2 = Math.sin(seg(t, 3.05, 3.55) * Math.PI) * 0.85;
  const hopY = -(hop1 * 13 + hop2 * 11);

  const sq1 = springPulse(t, 0.98, 0.45, 1.2) * 0.09;
  const sq2 = springPulse(t, 3.48, 0.45, 1.2) * 0.08;
  const scaleX = 1 + sq1 + sq2 - (hop1 + hop2) * 0.04 + idleBreath * 0.012;
  const scaleY = 1 - sq1 - sq2 + (hop1 + hop2) * 0.055 - idleBreath * 0.014;
  const bodyRot = 6.5 * inspectEnv + springPulse(t, 0.65, 0.65, 1.1) * 4.5 - springPulse(t, 3.1, 0.6, 1.1) * 5.0;

  const antLag1 = springPulse(t, 0.66, 0.75, 1.45) * 16;
  const antLag2 = springPulse(t, 1.92, 0.60, 1.5) * 13;
  const antLag3 = springPulse(t, 3.16, 0.78, 1.5) * 17;
  const antLRot = -3.5 * inspectEnv + idleAnt * 3.5 - antLag1 - antLag2 - antLag3;
  const antRRot =  3.0 * inspectEnv + idleAnt * 3.5 + antLag1 * 0.85 + antLag2 * 0.9 + antLag3 * 0.85;

  const bx = 546 + stepX;
  const by = 162 + hopY + idleBreath * 1.4;
  document.getElementById('hexbug-root').setAttribute('transform', `translate(${{bx.toFixed(2)}}, ${{by.toFixed(2)}})`);
  document.getElementById('hb-body-wrap').setAttribute('transform', `rotate(${{bodyRot.toFixed(2)}}) scale(${{scaleX.toFixed(4)}}, ${{scaleY.toFixed(4)}})`);
  const shScale = 1 - Math.abs(hopY) * 0.016;
  document.getElementById('bug-shadow').setAttribute('cx', bx.toFixed(2));
  document.getElementById('bug-shadow').setAttribute('rx', (39 * shScale).toFixed(2));
  document.getElementById('hb-ant-l').setAttribute('transform', `translate(-13, -27) rotate(${{antLRot.toFixed(2)}})`);
  document.getElementById('hb-ant-r').setAttribute('transform', `translate(13, -27) rotate(${{antRRot.toFixed(2)}})`);

  const faceX = 3.2 * inspectEnv;
  const faceY = -1.2 * windowEnv(t, 1.3, 1.8, 3.2, 3.9, smoothstep, smoothstep);
  document.getElementById('hb-face').setAttribute('transform', `translate(${{faceX.toFixed(2)}}, ${{faceY.toFixed(2)}})`);

  const ey = blinkScale(t, [0.32, 2.72, 4.55]);
  document.getElementById('hb-eye-l').setAttribute('transform', `translate(-12.5, 0.5) scale(1, ${{ey.toFixed(3)}})`);
  document.getElementById('hb-eye-r').setAttribute('transform', `translate(12.5, 0.5) scale(1, ${{ey.toFixed(3)}})`);

  const ohOp = windowEnv(t, 1.80, 1.98, 2.68, 2.90, smoothstep, smoothstep);
  const yayOp = windowEnv(t, 3.05, 3.22, 4.55, 4.90, smoothstep, smoothstep);
  const smileOp = Math.max(0, 1 - Math.max(ohOp, yayOp));
  document.getElementById('hb-mouth-smile').setAttribute('opacity', smileOp.toFixed(3));
  document.getElementById('hb-mouth-oh').setAttribute('opacity', ohOp.toFixed(3));
  document.getElementById('hb-mouth-yay').setAttribute('opacity', yayOp.toFixed(3));

  const glassLift = windowEnv(t, 0.62, 1.42, 2.78, 3.45, (u) => easeOutBack(u, 1.75), easeInOutCubic);
  const scanWobble = windowEnv(t, 1.38, 1.72, 2.62, 2.92, smoothstep, smoothstep) * Math.sin((t - 1.5) * 4.8);
  const shoulderRot = -40 * glassLift + scanWobble * 4.5;
  document.getElementById('hb-arm-glass').setAttribute('transform', `translate(29, 8) rotate(${{shoulderRot.toFixed(2)}})`);
  const wristRot = 18 + 64 * glassLift + scanWobble * 6;
  document.getElementById('hb-glass').setAttribute('transform', `translate(17, 0) rotate(${{wristRot.toFixed(2)}})`);

  const glintEnv = windowEnv(t, 1.72, 1.95, 2.15, 2.42, easeOutBack, smoothstep);
  document.getElementById('lens-glint').setAttribute('opacity', (glintEnv * 0.95).toFixed(3));
  document.getElementById('lens-glint').setAttribute('transform', `translate(8, -35) scale(${{(0.4 + 0.7 * glintEnv).toFixed(3)}}) rotate(${{(glintEnv * 35).toFixed(1)}})`);

  const shyOut = windowEnv(t, 1.10, 1.86, 4.95, 5.76, (u) => easeOutBack(u, 1.7), easeInOutCubic);
  const shyStartle = springPulse(t, 1.86, 0.50, 1.5) * 9;
  const shyHappyHop = Math.sin(seg(t, 3.25, 3.68) * Math.PI) * 7;
  const shyX = 716 + 50 * shyOut;
  const shyY = 158 - 6 * shyOut - Math.abs(shyStartle) - shyHappyHop + Math.sin(phase * Math.PI * 4) * 1.0;
  const shyRot = 6 * shyOut + shyStartle * 1.2;
  document.getElementById('shy-bug').setAttribute('transform', `translate(${{shyX.toFixed(2)}}, ${{shyY.toFixed(2)}}) rotate(${{shyRot.toFixed(2)}})`);

  const patchedState = windowEnv(t, 3.05, 3.28, 4.88, 5.25, smoothstep, smoothstep);
  document.getElementById('shy-eyes-nervous').setAttribute('opacity', (1 - patchedState).toFixed(3));
  document.getElementById('shy-eyes-happy').setAttribute('opacity', patchedState.toFixed(3));

  const spotEnv = windowEnv(t, 1.82, 2.12, 2.55, 2.86, (u) => easeOutBack(u, 2.3), easeInOutCubic);
  const spotS = Math.max(0, spotEnv);
  const spotY = 96 - 10 * spotS;
  document.getElementById('spot-callout').setAttribute('transform', `translate(768, ${{spotY.toFixed(2)}}) scale(${{spotS.toFixed(3)}})`);
  document.getElementById('spot-callout').setAttribute('opacity', clamp01(spotS * 1.4).toFixed(3));

  const patchScale = Math.max(0, windowEnv(t, 2.90, 3.32, 4.78, 5.22, (u) => easeOutBack(u, 2.4), easeInOutCubic));
  const arcU = clamp01(seg(t, 2.88, 3.22));
  const patchArcX = lerp(678, 756, arcU);
  const patchArcY = lerp(118, 118, arcU) - Math.sin(arcU * Math.PI) * 24;
  document.getElementById('mint-patch').setAttribute('transform', `translate(${{patchArcX.toFixed(2)}}, ${{patchArcY.toFixed(2)}}) scale(${{patchScale.toFixed(3)}})`);
  document.getElementById('mint-patch').setAttribute('opacity', clamp01(patchScale * 1.4).toFixed(3));

  const ringOp = windowEnv(t, 3.05, 3.35, 4.65, 5.15, smoothstep, smoothstep) * 0.72;
  document.getElementById('code-mint-ring').setAttribute('opacity', ringOp.toFixed(3));

  const spU = seg(t, 3.08, 4.10);
  if (spU > 0 && spU < 1) {{
    const burst = easeOutBack(Math.min(1, spU * 1.6), 1.4);
    const fade = spU < 0.2 ? spU / 0.2 : Math.max(0, 1 - (spU - 0.35) / 0.65);
    const configs = [['sp1', -26, -24, 1.0, 45], ['sp2', 24, -22, 0.9, 0], ['sp3', 26, 14, 0.85, -35], ['sp4', -22, 16, 0.85, 0]];
    for (const [id, dx, dy, sc, rot] of configs) {{
      const el = document.getElementById(id);
      el.setAttribute('opacity', fade.toFixed(3));
      el.setAttribute('transform', `translate(${{(dx * burst).toFixed(1)}}, ${{(dy * burst).toFixed(1)}}) scale(${{(sc * fade).toFixed(3)}}) rotate(${{(rot * spU).toFixed(1)}})`);
    }}
  }} else {{
    for (const id of ['sp1', 'sp2', 'sp3', 'sp4']) document.getElementById(id).setAttribute('opacity', '0');
  }}
}}

renderFrame(0);
window.renderFrame = renderFrame;
</script>
</body>
</html>
"""


def render_hero_gifs() -> None:
    fps = 20
    duration_s = 6.0
    n_frames = int(fps * duration_s)
    frame_ms = int(1000 / fps)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for mode in ("light", "dark"):
            page = browser.new_page(viewport={"width": 840, "height": 270}, device_scale_factor=1)
            page.set_content(build_hero_html(mode), wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")
            page.wait_for_timeout(150)

            rgb_frames: List[Image.Image] = []
            for idx in range(n_frames):
                page.evaluate(f"window.renderFrame({idx / fps:.6f})")
                png_bytes = page.screenshot(type="png")
                rgb_frames.append(Image.open(io.BytesIO(png_bytes)).convert("RGB"))
            page.close()

            sample_indices = [0, 18, 30, 44, 62, 71, 88, 108]
            strip = Image.new("RGB", (840, 270 * len(sample_indices)))
            for i, sidx in enumerate(sample_indices):
                strip.paste(rgb_frames[sidx], (0, i * 270))
            palette_img = strip.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)

            pal_frames = [f.quantize(palette=palette_img, dither=Image.Dither.NONE) for f in rgb_frames]
            out_path = ASSETS_DIR / f"hero-{mode}.gif"
            pal_frames[0].save(
                out_path,
                save_all=True,
                append_images=pal_frames[1:],
                duration=frame_ms,
                loop=0,
                optimize=True,
                disposal=0,
            )
            print(f"[hero-{mode}.gif] {n_frames} frames @ {fps}fps -> {out_path.stat().st_size / 1024:.1f} KB")
        browser.close()


# =============================================================================
# 2. ANIMATED DIVIDER SVG (Light + Dark, 840x56)
# =============================================================================

def build_divider_svg(mode: str) -> str:
    t = THEMES[mode]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 56" width="840" height="56" role="img" aria-label="Soft Studio animated section divider with Hex-Bug">
  <title>Hex-Bug Soft Studio Divider</title>
  <defs>
    {hex_bug_defs("dv", t)}
    <linearGradient id="dv-line-l" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['border']}" stop-opacity="0"/>
      <stop offset="22%" stop-color="{t['border']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{t['art']}" stop-opacity="0.75"/>
    </linearGradient>
    <linearGradient id="dv-line-r" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['art']}" stop-opacity="0.75"/>
      <stop offset="78%" stop-color="{t['border']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{t['border']}" stop-opacity="0"/>
    </linearGradient>
    <style>
      .dv-bug {{ transform-box: fill-box; transform-origin: center bottom; animation: dv-hop 4.4s cubic-bezier(0.34, 1.56, 0.64, 1) infinite; }}
      .dv-ant-l {{ transform-box: fill-box; transform-origin: 92% 95%; animation: dv-al 4.4s cubic-bezier(0.34, 1.56, 0.64, 1) -0.14s infinite; }}
      .dv-ant-r {{ transform-box: fill-box; transform-origin: 8% 95%; animation: dv-ar 4.4s cubic-bezier(0.34, 1.56, 0.64, 1) -0.14s infinite; }}
      .dv-eyes {{ transform-box: fill-box; transform-origin: center; animation: dv-blink 4.4s ease-in-out infinite; }}
      .dv-pulse-l {{ animation: dv-pl 4.4s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
      .dv-pulse-r {{ animation: dv-pr 4.4s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
      @keyframes dv-hop {{
        0%, 18%, 100% {{ transform: translateY(0px) scale(1, 1); }}
        28% {{ transform: translateY(-4px) scale(0.96, 1.05); }}
        38% {{ transform: translateY(0.8px) scale(1.04, 0.96); }}
        48% {{ transform: translateY(0px) scale(1, 1); }}
      }}
      @keyframes dv-al {{ 0%, 18%, 100% {{ transform: rotate(0deg); }} 30% {{ transform: rotate(-12deg); }} 42% {{ transform: rotate(5deg); }} 52% {{ transform: rotate(0deg); }} }}
      @keyframes dv-ar {{ 0%, 18%, 100% {{ transform: rotate(0deg); }} 30% {{ transform: rotate(12deg); }} 42% {{ transform: rotate(-5deg); }} 52% {{ transform: rotate(0deg); }} }}
      @keyframes dv-blink {{ 0%, 66%, 72%, 100% {{ transform: scaleY(1); }} 69% {{ transform: scaleY(0.1); }} }}
      @keyframes dv-pl {{ 0% {{ transform: translateX(0px); opacity: 0.95; }} 42% {{ transform: translateX(-165px); opacity: 0; }} 43%, 100% {{ transform: translateX(0px); opacity: 0; }} }}
      @keyframes dv-pr {{ 0% {{ transform: translateX(0px); opacity: 0.95; }} 42% {{ transform: translateX(165px); opacity: 0; }} 43%, 100% {{ transform: translateX(0px); opacity: 0; }} }}
      @media (prefers-reduced-motion: reduce) {{ .dv-bug, .dv-ant-l, .dv-ant-r, .dv-eyes, .dv-pulse-l, .dv-pulse-r {{ animation: none !important; }} }}
    </style>
  </defs>
  <rect x="36" y="27" width="326" height="2" rx="1" fill="url(#dv-line-l)"/>
  <rect x="478" y="27" width="326" height="2" rx="1" fill="url(#dv-line-r)"/>
  <circle cx="346" cy="28" r="3.2" fill="{t['pastel_fill']}" stroke="{t['art']}" stroke-width="1.2"/>
  <circle cx="494" cy="28" r="3.2" fill="{t['pastel_fill']}" stroke="{t['art']}" stroke-width="1.2"/>
  <circle cx="330" cy="28" r="2.1" fill="{t['mint_ink']}" opacity="0.72"/>
  <circle cx="510" cy="28" r="2.1" fill="{t['mint_ink']}" opacity="0.72"/>
  <circle class="dv-pulse-l" cx="362" cy="28" r="2.8" fill="{t['accent']}"/>
  <circle class="dv-pulse-r" cx="478" cy="28" r="2.8" fill="{t['accent']}"/>
  <rect x="364" y="6" width="112" height="44" rx="22" fill="{t['canvas']}" stroke="{t['border']}" stroke-width="1.4"/>
  <text x="385" y="33.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="15" font-weight="600" fill="{t['art']}">&#123;</text>
  <text x="455" y="33.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="15" font-weight="600" fill="{t['art']}">&#125;</text>
  <g transform="translate(420, 32) scale(0.32)">
    <g class="dv-bug">
      {hex_bug_markup("dv", t, include_arms=False, mini=True)}
    </g>
  </g>
</svg>
"""


# =============================================================================
# 3. ANIMATED PR SUMMARY BAR SVG (Light + Dark, 840x104)
# =============================================================================

def build_pr_summary_svg(mode: str) -> str:
    t = THEMES[mode]
    bar_w = 780.0
    merged_w = round(bar_w * (39.0 / 90.0), 1)
    gap = 4.0
    open_x = round(30.0 + merged_w + gap, 1)
    open_w = round(bar_w - merged_w - gap, 1)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 104" width="840" height="104" role="img" aria-label="Open source pull request summary: 90 pull requests across 52 projects, 39 merged and 51 open">
  <title>Open Source Pull Request Summary — 90 PRs across 52 projects</title>
  <defs>
    <clipPath id="pr-merged-clip"><rect x="30" y="62" width="{merged_w}" height="16" rx="8"/></clipPath>
    <linearGradient id="pr-shimmer-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <style>
      .pr-shimmer {{ animation: pr-sweep 4.8s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
      .pr-dot {{ transform-box: fill-box; transform-origin: center; animation: pr-pulse 3.2s cubic-bezier(0.34, 1.56, 0.64, 1) infinite; }}
      @keyframes pr-sweep {{ 0%, 15% {{ transform: translateX(-140px); }} 55% {{ transform: translateX(420px); }} 56%, 100% {{ transform: translateX(420px); }} }}
      @keyframes pr-pulse {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.22); }} }}
      @media (prefers-reduced-motion: reduce) {{ .pr-shimmer, .pr-dot {{ animation: none !important; }} }}
    </style>
  </defs>
  <rect x="2" y="2" width="836" height="100" rx="20" fill="{t['canvas']}" stroke="{t['border']}" stroke-width="1.5"/>
  <g transform="translate(30, 22)">
    <rect x="0" y="0" width="26" height="26" rx="8" fill="{t['mint_fill']}"/>
    <circle cx="9.5" cy="8.5" r="2.3" fill="none" stroke="{t['mint_ink']}" stroke-width="1.8"/>
    <circle cx="9.5" cy="17.5" r="2.3" fill="none" stroke="{t['mint_ink']}" stroke-width="1.8"/>
    <circle cx="17" cy="17.5" r="2.3" fill="none" stroke="{t['mint_ink']}" stroke-width="1.8"/>
    <line x1="9.5" y1="10.8" x2="9.5" y2="15.2" stroke="{t['mint_ink']}" stroke-width="1.8" stroke-linecap="round"/>
    <path d="M 11.8 8.5 C 15.5 8.5, 17 11, 17 15.2" fill="none" stroke="{t['mint_ink']}" stroke-width="1.8" stroke-linecap="round"/>
    <text x="36" y="18" font-family="{FONT_MONO}" font-size="14.5" font-weight="600" fill="{t['ink']}">90 pull requests</text>
    <text x="186" y="18" font-family="{FONT_SANS}" font-size="13.5" font-weight="500" fill="{t['ink_sec']}">· 52 projects</text>
  </g>
  <g transform="translate(566, 20)">
    <rect x="0" y="0" width="122" height="28" rx="14" fill="{t['mint_fill']}" stroke="{t['mint_ink']}" stroke-opacity="0.28" stroke-width="1.2"/>
    <circle class="pr-dot" cx="15" cy="14" r="4" fill="{t['mint_ink']}"/>
    <text x="26" y="18.2" font-family="{FONT_MONO}" font-size="12.5" font-weight="600" fill="{t['mint_ink']}">39 merged</text>
    <rect x="132" y="0" width="112" height="28" rx="14" fill="{t['pastel_fill']}" stroke="{t['art']}" stroke-opacity="0.4" stroke-width="1.2"/>
    <circle cx="147" cy="14" r="4" fill="{t['art']}"/>
    <text x="158" y="18.2" font-family="{FONT_MONO}" font-size="12.5" font-weight="600" fill="{t['ink']}">51 open</text>
  </g>
  <rect x="30" y="62" width="780" height="16" rx="8" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.1"/>
  <rect x="30" y="62" width="{merged_w}" height="16" rx="8" fill="{t['mint_ink']}"/>
  <g clip-path="url(#pr-merged-clip)"><rect class="pr-shimmer" x="30" y="60" width="110" height="20" fill="url(#pr-shimmer-grad)"/></g>
  <rect x="{open_x}" y="62" width="{open_w}" height="16" rx="8" fill="{t['art']}"/>
  <text x="32" y="92" font-family="{FONT_MONO}" font-size="11" font-weight="500" fill="{t['mint_ink']}">43.3% merged</text>
  <text x="808" y="92" text-anchor="end" font-family="{FONT_MONO}" font-size="11" font-weight="500" fill="{t['ink_sec']}">56.7% open</text>
</svg>
"""


# =============================================================================
# 4. HEX-BUG PEEK COMPANION — RECOGNITION (Light + Dark, 184x148)
# =============================================================================

def build_peek_recognition_svg(mode: str) -> str:
    t = THEMES[mode]
    dark = mode == "dark"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 184 148" width="184" height="148" role="img" aria-label="Hex-Bug peeking cheerfully over a Soft Studio recognition star card">
  <title>Hex-Bug Recognition Peek</title>
  <defs>
    {hex_bug_defs("prk", t)}
    <clipPath id="prk-clip"><rect x="3" y="3" width="178" height="142" rx="22"/></clipPath>
    <style>
      .prk-peek {{ transform-box: fill-box; transform-origin: center bottom; animation: prk-bob 4.2s cubic-bezier(0.34, 1.56, 0.64, 1) infinite; }}
      .prk-ant-l {{ transform-box: fill-box; transform-origin: 92% 95%; animation: prk-al 4.2s cubic-bezier(0.34, 1.56, 0.64, 1) -0.14s infinite; }}
      .prk-ant-r {{ transform-box: fill-box; transform-origin: 8% 95%; animation: prk-ar 4.2s cubic-bezier(0.34, 1.56, 0.64, 1) -0.14s infinite; }}
      .prk-eyes {{ transform-box: fill-box; transform-origin: center; animation: prk-blink 5.0s ease-in-out infinite; }}
      .prk-star {{ transform-box: fill-box; transform-origin: center; animation: prk-st 3.2s cubic-bezier(0.34, 1.56, 0.64, 1) infinite; }}
      .prk-sp {{ transform-box: fill-box; transform-origin: center; animation: prk-tw 3.8s ease-in-out infinite; }}
      @keyframes prk-bob {{ 0%, 100% {{ transform: translateY(0px); }} 45% {{ transform: translateY(-6px); }} 78% {{ transform: translateY(1px); }} }}
      @keyframes prk-al {{ 0%, 100% {{ transform: rotate(0deg); }} 46% {{ transform: rotate(-10deg); }} 80% {{ transform: rotate(4deg); }} }}
      @keyframes prk-ar {{ 0%, 100% {{ transform: rotate(0deg); }} 46% {{ transform: rotate(10deg); }} 80% {{ transform: rotate(-4deg); }} }}
      @keyframes prk-blink {{ 0%, 44%, 50%, 100% {{ transform: scaleY(1); }} 47% {{ transform: scaleY(0.1); }} }}
      @keyframes prk-st {{ 0%, 100% {{ transform: scale(1) rotate(0deg); }} 50% {{ transform: scale(1.13) rotate(8deg); }} }}
      @keyframes prk-tw {{ 0%, 100% {{ transform: scale(1) rotate(0deg); opacity: 0.9; }} 50% {{ transform: scale(0.55) rotate(30deg); opacity: 0.35; }} }}
      @media (prefers-reduced-motion: reduce) {{ .prk-peek, .prk-ant-l, .prk-ant-r, .prk-eyes, .prk-star, .prk-sp {{ animation: none !important; }} }}
    </style>
  </defs>

  <g clip-path="url(#prk-clip)">
    <rect x="3" y="3" width="178" height="142" fill="{t['canvas']}"/>
    <circle cx="92" cy="72" r="56" fill="{t['pastel_fill']}" opacity="{'0.30' if dark else '0.58'}"/>

    <!-- Floating studio sparkles -->
    <g transform="translate(30, 32)">
      <path class="prk-sp" d="M 0 -6 L 1.5 -1.5 L 6 0 L 1.5 1.5 L 0 6 L -1.5 1.5 L -6 0 L -1.5 -1.5 Z" fill="{t['accent']}"/>
    </g>
    <g transform="translate(154, 42)">
      <circle class="prk-sp" cx="0" cy="0" r="3.4" fill="{t['mint_ink']}"/>
    </g>

    <!-- Hex-Bug peeking over the top edge of the Hall of Fame card! -->
    <g transform="translate(92, 74) scale(0.76)">
      <g class="prk-peek">
        {hex_bug_markup("prk", t, include_arms=False, include_feet=False)}
      </g>
    </g>

    <!-- Foreground Soft Studio Recognition Card -->
    <g transform="translate(22, 82)">
      <rect x="0" y="0" width="140" height="54" rx="14" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.6"/>
      <!-- Tiny paws resting right on the top rim of the card -->
      <ellipse cx="36" cy="1" rx="9" ry="5.5" fill="{t['art']}" stroke="{t['outline']}" stroke-width="2"/>
      <ellipse cx="104" cy="1" rx="9" ry="5.5" fill="{t['art']}" stroke="{t['outline']}" stroke-width="2"/>

      <!-- Berry Coral Hall-of-Fame shield & pulsing star -->
      <g transform="translate(28, 28)">
        <circle cx="0" cy="0" r="15" fill="{t['pastel_fill']}"/>
        <g class="prk-star">
          <path d="M 0 -9.5 L 2.7 -3.2 L 9.5 -2.5 L 4.3 2.0 L 5.8 8.8 L 0 5.3 L -5.8 8.8 L -4.3 2.0 L -9.5 -2.5 L -2.7 -3.2 Z" fill="{t['accent']}"/>
        </g>
      </g>

      <!-- Clean static label bars & pill -->
      <text x="53" y="24" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{t['ink']}">Hall of Fame</text>
      <rect x="53" y="31" width="72" height="12" rx="6" fill="{t['mint_fill']}"/>
      <text x="89" y="40" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.5" font-weight="600" fill="{t['mint_ink']}">100% valid</text>
    </g>
  </g>
  <rect x="3" y="3" width="178" height="142" rx="22" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
</svg>
"""


# =============================================================================
# 5. HEX-BUG PEEK COMPANION — CONTACT (Light + Dark, 184x140)
# =============================================================================

def build_peek_contact_svg(mode: str) -> str:
    t = THEMES[mode]
    dark = mode == "dark"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 184 140" width="184" height="140" role="img" aria-label="Hex-Bug peeking over a Soft Studio envelope with a Berry Coral seal">
  <title>Hex-Bug Contact Peek</title>
  <defs>
    {hex_bug_defs("pct", t)}
    <clipPath id="pct-clip"><rect x="3" y="3" width="178" height="134" rx="22"/></clipPath>
    <style>
      .pct-peek {{ transform-box: fill-box; transform-origin: center bottom; animation: pct-bob 3.8s cubic-bezier(0.34, 1.56, 0.64, 1) infinite; }}
      .pct-ant-l {{ transform-box: fill-box; transform-origin: 92% 95%; animation: pct-al 3.8s cubic-bezier(0.34, 1.56, 0.64, 1) -0.14s infinite; }}
      .pct-ant-r {{ transform-box: fill-box; transform-origin: 8% 95%; animation: pct-ar 3.8s cubic-bezier(0.34, 1.56, 0.64, 1) -0.14s infinite; }}
      .pct-eyes {{ transform-box: fill-box; transform-origin: center; animation: pct-blink 4.8s ease-in-out infinite; }}
      .pct-seal {{ transform-box: fill-box; transform-origin: center; animation: pct-sl 3.0s cubic-bezier(0.34, 1.56, 0.64, 1) infinite; }}
      .pct-sp {{ transform-box: fill-box; transform-origin: center; animation: pct-tw 3.6s ease-in-out infinite; }}
      @keyframes pct-bob {{ 0%, 100% {{ transform: translateY(0px); }} 48% {{ transform: translateY(-5.5px); }} 82% {{ transform: translateY(1px); }} }}
      @keyframes pct-al {{ 0%, 100% {{ transform: rotate(0deg); }} 48% {{ transform: rotate(-9deg); }} 82% {{ transform: rotate(4deg); }} }}
      @keyframes pct-ar {{ 0%, 100% {{ transform: rotate(0deg); }} 48% {{ transform: rotate(9deg); }} 82% {{ transform: rotate(-4deg); }} }}
      @keyframes pct-blink {{ 0%, 54%, 60%, 100% {{ transform: scaleY(1); }} 57% {{ transform: scaleY(0.1); }} }}
      @keyframes pct-sl {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.14); }} }}
      @keyframes pct-tw {{ 0%, 100% {{ transform: translateY(0px) scale(1); opacity: 0.9; }} 50% {{ transform: translateY(-4px) scale(0.7); opacity: 0.4; }} }}
      @media (prefers-reduced-motion: reduce) {{ .pct-peek, .pct-ant-l, .pct-ant-r, .pct-eyes, .pct-seal, .pct-sp {{ animation: none !important; }} }}
    </style>
  </defs>

  <g clip-path="url(#pct-clip)">
    <rect x="3" y="3" width="178" height="134" fill="{t['canvas']}"/>
    <circle cx="92" cy="70" r="54" fill="{t['pastel_fill']}" opacity="{'0.30' if dark else '0.58'}"/>

    <g transform="translate(152, 30)">
      <path class="pct-sp" d="M 0 -5.5 L 1.4 -1.4 L 5.5 0 L 1.4 1.4 L 0 5.5 L -1.4 1.4 L -5.5 0 L -1.4 -1.4 Z" fill="{t['mint_ink']}"/>
    </g>
    <g transform="translate(32, 42)">
      <circle class="pct-sp" cx="0" cy="0" r="3.2" fill="{t['accent']}"/>
    </g>

    <!-- Hex-Bug peeking cheerfully behind the envelope -->
    <g transform="translate(92, 70) scale(0.74)">
      <g class="pct-peek">
        {hex_bug_markup("pct", t, include_arms=False, include_feet=False)}
      </g>
    </g>

    <!-- Foreground Soft Studio Envelope -->
    <g transform="translate(28, 76)">
      <rect x="0" y="0" width="128" height="52" rx="13" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.6"/>
      <!-- Envelope flap lines -->
      <path d="M 6 6 L 64 31 L 122 6" fill="none" stroke="{t['border']}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 8 46 L 44 24" fill="none" stroke="{t['border']}" stroke-width="1.3" stroke-linecap="round" opacity="0.7"/>
      <path d="M 120 46 L 84 24" fill="none" stroke="{t['border']}" stroke-width="1.3" stroke-linecap="round" opacity="0.7"/>
      <!-- Cute paws holding top rim -->
      <ellipse cx="30" cy="1" rx="8.5" ry="5.2" fill="{t['art']}" stroke="{t['outline']}" stroke-width="2"/>
      <ellipse cx="98" cy="1" rx="8.5" ry="5.2" fill="{t['art']}" stroke="{t['outline']}" stroke-width="2"/>
      <!-- Berry Coral heart seal -->
      <g transform="translate(64, 29)">
        <g class="pct-seal">
          <circle cx="0" cy="0" r="10.5" fill="{t['accent']}"/>
          <path d="M 0 -1.2 C 0 -4.2, -4.4 -4.6, -4.4 -1.4 C -4.4 1.3, 0 4.0, 0 4.0 C 0 4.0, 4.4 1.3, 4.4 -1.4 C 4.4 -4.6, 0 -4.2, 0 -1.2 Z" fill="#FFFFFF"/>
        </g>
      </g>
    </g>
  </g>
  <rect x="3" y="3" width="178" height="134" rx="22" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
</svg>
"""


# =============================================================================
# 6. ANIMATED WAVE STRIP ABOVE FOOTER (Light + Dark, 840x56)
# =============================================================================

def build_wave_svg(mode: str) -> str:
    t = THEMES[mode]
    dark = mode == "dark"
    # Seamless 2-period wave spanning 1680px (period = 840px) so translateX(-840px) loops invisibly!
    wave_back = (
        "M 0 32 "
        "C 140 10, 280 50, 420 30 "
        "C 560 10, 700 50, 840 32 "
        "C 980 10, 1120 50, 1260 30 "
        "C 1400 10, 1540 50, 1680 32 "
        "L 1680 56 L 0 56 Z"
    )
    wave_front = (
        "M 0 36 "
        "C 140 52, 280 16, 420 36 "
        "C 560 52, 700 16, 840 36 "
        "C 980 52, 1120 16, 1260 36 "
        "C 1400 52, 1540 16, 1680 36"
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 56" width="840" height="56" role="img" aria-label="Soft Studio animated wave strip">
  <title>Soft Studio Animated Wave Strip</title>
  <defs>
    <linearGradient id="wv-fade" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="10%" stop-color="#FFFFFF" stop-opacity="1"/>
      <stop offset="90%" stop-color="#FFFFFF" stop-opacity="1"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <mask id="wv-mask"><rect x="0" y="0" width="840" height="56" fill="url(#wv-fade)"/></mask>
    <linearGradient id="wv-fill" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{t['pastel_fill']}" stop-opacity="{'0.58' if dark else '0.85'}"/>
      <stop offset="100%" stop-color="{t['pastel_fill']}" stop-opacity="0"/>
    </linearGradient>
    <style>
      .wv-back {{ animation: wv-drift-l 11s linear infinite; }}
      .wv-front {{ animation: wv-drift-r 8.5s linear infinite; }}
      .wv-dot-1 {{ transform-box: fill-box; transform-origin: center; animation: wv-bob 3.2s cubic-bezier(0.37, 0, 0.63, 1) infinite; }}
      .wv-dot-2 {{ transform-box: fill-box; transform-origin: center; animation: wv-bob 3.6s cubic-bezier(0.37, 0, 0.63, 1) -1.2s infinite; }}
      .wv-dot-3 {{ transform-box: fill-box; transform-origin: center; animation: wv-bob 3.0s cubic-bezier(0.37, 0, 0.63, 1) -2.1s infinite; }}
      @keyframes wv-drift-l {{ from {{ transform: translateX(0px); }} to {{ transform: translateX(-840px); }} }}
      @keyframes wv-drift-r {{ from {{ transform: translateX(-840px); }} to {{ transform: translateX(0px); }} }}
      @keyframes wv-bob {{ 0%, 100% {{ transform: translateY(0px) scale(1); }} 50% {{ transform: translateY(-6px) scale(1.16); }} }}
      @media (prefers-reduced-motion: reduce) {{ .wv-back, .wv-front, .wv-dot-1, .wv-dot-2, .wv-dot-3 {{ animation: none !important; }} }}
    </style>
  </defs>

  <g mask="url(#wv-mask)">
    <path class="wv-back" d="{wave_back}" fill="url(#wv-fill)"/>
    <path class="wv-front" d="{wave_front}" fill="none" stroke="{t['art']}" stroke-width="2.4" stroke-linecap="round" opacity="0.72"/>
    <!-- Gentle crest accents -->
    <g transform="translate(210, 20)"><circle class="wv-dot-1" cx="0" cy="0" r="3.4" fill="{t['accent']}"/></g>
    <g transform="translate(420, 18)">
      <path class="wv-dot-2" d="M 0 -5.5 L 1.4 -1.4 L 5.5 0 L 1.4 1.4 L 0 5.5 L -1.4 1.4 L -5.5 0 L -1.4 -1.4 Z" fill="{t['mint_ink']}"/>
    </g>
    <g transform="translate(630, 22)"><circle class="wv-dot-3" cx="0" cy="0" r="3.2" fill="{t['art']}"/></g>
  </g>
</svg>
"""


# =============================================================================
# 7. ANIMATED WAVING FOOTER SVG (Light + Dark, 840x136)
# =============================================================================

def build_footer_svg(mode: str) -> str:
    t = THEMES[mode]
    dark = mode == "dark"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 136" width="840" height="136" role="img" aria-label="Soft Studio closing banner with Hex-Bug waving goodbye">
  <title>Thanks for stopping by — Hex-Bug Waving Footer</title>
  <defs>
    {hex_bug_defs("ft", t)}
    <linearGradient id="ft-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['canvas']}"/>
      <stop offset="100%" stop-color="{'#181C30' if dark else '#EEF1FB'}"/>
    </linearGradient>
    <clipPath id="ft-clip"><rect x="2" y="2" width="836" height="132" rx="22"/></clipPath>
    <style>
      .ft-bug {{ transform-box: fill-box; transform-origin: center bottom; animation: ft-bob 3.4s cubic-bezier(0.37, 0, 0.63, 1) infinite; }}
      .ft-shadow {{ transform-box: fill-box; transform-origin: center; animation: ft-sh 3.4s cubic-bezier(0.37, 0, 0.63, 1) infinite; }}
      .ft-arm-r {{ transform-box: fill-box; transform-origin: 12% 84%; animation: ft-wave 1.7s cubic-bezier(0.34, 1.56, 0.64, 1) infinite; }}
      .ft-ant-l {{ transform-box: fill-box; transform-origin: 92% 95%; animation: ft-al 1.7s cubic-bezier(0.34, 1.56, 0.64, 1) -0.14s infinite; }}
      .ft-ant-r {{ transform-box: fill-box; transform-origin: 8% 95%; animation: ft-ar 1.7s cubic-bezier(0.34, 1.56, 0.64, 1) -0.14s infinite; }}
      .ft-eyes {{ transform-box: fill-box; transform-origin: center; animation: ft-blink 5.0s ease-in-out infinite; }}
      .ft-heart {{ transform-box: fill-box; transform-origin: center; animation: ft-float-heart 3.4s cubic-bezier(0.34, 1.4, 0.64, 1) infinite; }}
      .ft-spark {{ transform-box: fill-box; transform-origin: center; animation: ft-sp 3.4s ease-in-out -1.1s infinite; }}
      @keyframes ft-bob {{ 0%, 100% {{ transform: translateY(0px) rotate(0deg); }} 50% {{ transform: translateY(-4px) rotate(-1.5deg); }} }}
      @keyframes ft-sh {{ 0%, 100% {{ transform: scaleX(1); opacity: 0.72; }} 50% {{ transform: scaleX(0.9); opacity: 0.5; }} }}
      @keyframes ft-wave {{ 0%, 100% {{ transform: rotate(0deg); }} 25% {{ transform: rotate(18deg); }} 55% {{ transform: rotate(-12deg); }} 80% {{ transform: rotate(14deg); }} }}
      @keyframes ft-al {{ 0%, 100% {{ transform: rotate(0deg); }} 30% {{ transform: rotate(-9deg); }} 65% {{ transform: rotate(5deg); }} }}
      @keyframes ft-ar {{ 0%, 100% {{ transform: rotate(0deg); }} 30% {{ transform: rotate(9deg); }} 65% {{ transform: rotate(-6deg); }} }}
      @keyframes ft-blink {{ 0%, 46%, 51%, 100% {{ transform: scaleY(1); }} 48.5% {{ transform: scaleY(0.1); }} }}
      @keyframes ft-float-heart {{ 0%, 100% {{ transform: translateY(0px) scale(1); opacity: 0.92; }} 50% {{ transform: translateY(-6px) scale(1.12); opacity: 1; }} }}
      @keyframes ft-sp {{ 0%, 100% {{ transform: scale(1) rotate(0deg); opacity: 0.85; }} 50% {{ transform: scale(0.55) rotate(30deg); opacity: 0.3; }} }}
      @media (prefers-reduced-motion: reduce) {{ .ft-bug, .ft-shadow, .ft-arm-r, .ft-ant-l, .ft-ant-r, .ft-eyes, .ft-heart, .ft-spark {{ animation: none !important; }} }}
    </style>
  </defs>

  <g clip-path="url(#ft-clip)">
    <rect x="2" y="2" width="836" height="132" fill="url(#ft-bg)"/>
    <circle cx="146" cy="74" r="56" fill="{t['pastel_fill']}" opacity="{'0.26' if dark else '0.52'}"/>
    <circle cx="766" cy="40" r="46" fill="{t['mint_fill']}" opacity="{'0.34' if dark else '0.62'}"/>
    <circle cx="798" cy="102" r="24" fill="{t['pastel_fill']}" opacity="{'0.25' if dark else '0.50'}"/>
  </g>
  <rect x="2" y="2" width="836" height="132" rx="22" fill="none" stroke="{t['border']}" stroke-width="1.5"/>

  <ellipse class="ft-shadow" cx="146" cy="113" rx="34" ry="6" fill="{t['shadow_hex']}"/>
  <g transform="translate(146, 80) scale(0.78)">
    <g class="ft-bug">
      {hex_bug_markup("ft", t, include_arms=True, right_arm_wave=True)}
    </g>
  </g>

  <g transform="translate(198, 42)">
    <g class="ft-heart">
      <path d="M 0 3.2 C 0 -1.5, -6.5 -2.2, -6.5 2.4 C -6.5 6.4, 0 10.2, 0 10.2 C 0 10.2, 6.5 6.4, 6.5 2.4 C 6.5 -2.2, 0 -1.5, 0 3.2 Z" fill="{t['accent']}"/>
    </g>
  </g>
  <g transform="translate(94, 42)">
    <path class="ft-spark" d="M 0 -6 L 1.6 -1.6 L 6 0 L 1.6 1.6 L 0 6 L -1.6 1.6 L -6 0 L -1.6 -1.6 Z" fill="{t['mint_ink']}"/>
  </g>

  <g id="ft-copy">
    <text x="242" y="56" font-family="{FONT_ROUNDED}" font-size="24" font-weight="800" fill="{t['ink']}" letter-spacing="-0.015em">Thanks for stopping by.</text>
    <text x="242" y="82" font-family="{FONT_SANS}" font-size="14" font-weight="400" fill="{t['ink_sec']}">Focused issues, security notes, and pull requests are always welcome.</text>

    <g transform="translate(242, 95)">
      <rect x="0" y="0" width="234" height="23" rx="11.5" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.1"/>
      <circle cx="13" cy="11.5" r="3.4" fill="{t['accent']}"/>
      <text x="23" y="15.1" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t['ink_sec']}">0xABCD01 · 0xabcd01.github.io</text>
    </g>
  </g>

  <g transform="translate(744, 54)">
    <rect x="0" y="0" width="58" height="28" rx="14" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.2"/>
    <text x="29" y="18.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="13" font-weight="600" fill="{t['art']}">&#123; &#125;</text>
  </g>
</svg>
"""


# =============================================================================
# 8. SUBTLY ANIMATED SECTION MICRO-ICONS (Light + Dark, 24x24)
#    Clean Frame-0 poster + @media (prefers-reduced-motion: reduce)
# =============================================================================

def build_section_icons() -> None:
    icons = {
        "about": (
            ".ia-e{transform-box:fill-box;transform-origin:center;animation:ia-b 4.6s ease-in-out infinite}"
            ".ia-a{transform-box:fill-box;transform-origin:center;animation:ia-p 3.2s cubic-bezier(.34,1.56,.64,1) infinite}"
            "@keyframes ia-b{0%,45%,51%,100%{transform:scaleY(1)}48%{transform:scaleY(.14)}}"
            "@keyframes ia-p{0%,100%{transform:scale(1)}50%{transform:scale(1.2)}}"
            "@media(prefers-reduced-motion:reduce){.ia-e,.ia-a{animation:none!important}}",
            lambda t: f"""
          <rect x="1.5" y="1.5" width="21" height="21" rx="7" fill="{t['pastel_fill']}" stroke="{t['border']}" stroke-width="1.2"/>
          <path d="M 12 6.8 C 14.8 6.8, 17 8.4, 17.5 11 C 18 13.5, 16.2 16.8, 12 16.8 C 7.8 16.8, 6 13.5, 6.5 11 C 7 8.4, 9.2 6.8, 12 6.8 Z" fill="{t['art']}" stroke="{t['outline']}" stroke-width="1.3"/>
          <g class="ia-e"><circle cx="10" cy="11.6" r="1.15" fill="#232946"/><circle cx="14" cy="11.6" r="1.15" fill="#232946"/></g>
          <circle class="ia-a" cx="8.8" cy="5.4" r="1.4" fill="{t['accent']}"/>
          <circle class="ia-a" cx="15.2" cy="5.4" r="1.4" fill="{t['accent']}"/>""",
        ),
        "recognition": (
            ".ir-s{transform-box:fill-box;transform-origin:center;animation:ir-p 3.4s cubic-bezier(.34,1.56,.64,1) infinite}"
            "@keyframes ir-p{0%,100%{transform:scale(1) rotate(0)}50%{transform:scale(1.18) rotate(10deg)}}"
            "@media(prefers-reduced-motion:reduce){.ir-s{animation:none!important}}",
            lambda t: f"""
          <rect x="1.5" y="1.5" width="21" height="21" rx="7" fill="{t['pastel_fill']}" stroke="{t['border']}" stroke-width="1.2"/>
          <path d="M 12 5.4 L 17.2 7.5 V 11.8 C 17.2 15.1, 14.9 17.6, 12 18.8 C 9.1 17.6, 6.8 15.1, 6.8 11.8 V 7.5 Z" fill="{t['surface']}" stroke="{t['ink']}" stroke-width="1.5" stroke-linejoin="round"/>
          <path class="ir-s" d="M 12 8.7 L 13 10.7 L 15.1 11 L 13.5 12.5 L 13.9 14.6 L 12 13.6 L 10.1 14.6 L 10.5 12.5 L 8.9 11 L 11 10.7 Z" fill="{t['accent']}"/>""",
        ),
        "opensource": (
            ".io-d{transform-box:fill-box;transform-origin:center;animation:io-p 3.0s cubic-bezier(.34,1.56,.64,1) infinite}"
            "@keyframes io-p{0%,100%{transform:scale(1)}50%{transform:scale(1.24)}}"
            "@media(prefers-reduced-motion:reduce){.io-d{animation:none!important}}",
            lambda t: f"""
          <rect x="1.5" y="1.5" width="21" height="21" rx="7" fill="{t['mint_fill']}" stroke="{t['mint_ink']}" stroke-opacity="0.3" stroke-width="1.2"/>
          <circle cx="8.5" cy="7.5" r="2.1" fill="none" stroke="{t['mint_ink']}" stroke-width="1.7"/>
          <circle cx="8.5" cy="16.5" r="2.1" fill="none" stroke="{t['mint_ink']}" stroke-width="1.7"/>
          <circle class="io-d" cx="15.8" cy="16.5" r="2.1" fill="{t['mint_fill']}" stroke="{t['mint_ink']}" stroke-width="1.7"/>
          <line x1="8.5" y1="9.6" x2="8.5" y2="14.4" stroke="{t['mint_ink']}" stroke-width="1.7" stroke-linecap="round"/>
          <path d="M 10.6 7.5 C 14.4 7.5, 15.8 9.8, 15.8 14.4" fill="none" stroke="{t['mint_ink']}" stroke-width="1.7" stroke-linecap="round"/>""",
        ),
        "research": (
            ".is-g{transform-box:fill-box;transform-origin:center;animation:is-t 4.0s cubic-bezier(.34,1.56,.64,1) infinite}"
            "@keyframes is-t{0%,100%{transform:rotate(0)}35%{transform:rotate(-11deg)}70%{transform:rotate(6deg)}}"
            "@media(prefers-reduced-motion:reduce){.is-g{animation:none!important}}",
            lambda t: f"""
          <rect x="1.5" y="1.5" width="21" height="21" rx="7" fill="{t['pastel_fill']}" stroke="{t['border']}" stroke-width="1.2"/>
          <g class="is-g">
            <circle cx="10.8" cy="10.8" r="4.6" fill="{t['surface']}" stroke="{t['accent']}" stroke-width="1.9"/>
            <line x1="14.3" y1="14.3" x2="18.2" y2="18.2" stroke="{t['accent']}" stroke-width="2.2" stroke-linecap="round"/>
            <circle cx="9.4" cy="9.4" r="1.1" fill="{t['art']}"/>
          </g>""",
        ),
        "tools": (
            ".it-c{animation:it-b 2.2s ease-in-out infinite}"
            "@keyframes it-b{0%,40%,100%{opacity:1}65%{opacity:.28}}"
            "@media(prefers-reduced-motion:reduce){.it-c{animation:none!important}}",
            lambda t: f"""
          <rect x="1.5" y="1.5" width="21" height="21" rx="7" fill="{t['pastel_fill']}" stroke="{t['border']}" stroke-width="1.2"/>
          <rect x="5.6" y="6.6" width="12.8" height="10.8" rx="3" fill="{t['surface']}" stroke="{t['ink']}" stroke-width="1.5"/>
          <path d="M 8.4 10.4 L 10.6 12.2 L 8.4 14" fill="none" stroke="{t['accent']}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
          <line class="it-c" x1="12.2" y1="14" x2="15.4" y2="14" stroke="{t['ink']}" stroke-width="1.7" stroke-linecap="round"/>""",
        ),
        "activity": (
            ".iv-d{transform-box:fill-box;transform-origin:center;animation:iv-p 2.8s cubic-bezier(.34,1.56,.64,1) infinite}"
            "@keyframes iv-p{0%,100%{transform:scale(1)}50%{transform:scale(1.36)}}"
            "@media(prefers-reduced-motion:reduce){.iv-d{animation:none!important}}",
            lambda t: f"""
          <rect x="1.5" y="1.5" width="21" height="21" rx="7" fill="{t['pastel_fill']}" stroke="{t['border']}" stroke-width="1.2"/>
          <path d="M 5.5 13.5 H 8.4 L 10.4 8.2 L 13.4 15.8 L 15.4 11.5 H 18.5" fill="none" stroke="{t['ink']}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
          <circle class="iv-d" cx="10.4" cy="8.2" r="1.65" fill="{t['accent']}"/>""",
        ),
        "contact": (
            ".ic-d{transform-box:fill-box;transform-origin:center;animation:ic-b 3.0s cubic-bezier(.34,1.56,.64,1) infinite}"
            "@keyframes ic-b{0%,100%{transform:translateY(0) scale(1)}50%{transform:translateY(-1.3px) scale(1.18)}}"
            "@media(prefers-reduced-motion:reduce){.ic-d{animation:none!important}}",
            lambda t: f"""
          <rect x="1.5" y="1.5" width="21" height="21" rx="7" fill="{t['pastel_fill']}" stroke="{t['border']}" stroke-width="1.2"/>
          <rect x="5.5" y="7.2" width="13" height="9.6" rx="2.6" fill="{t['surface']}" stroke="{t['ink']}" stroke-width="1.5"/>
          <path d="M 6.5 8.5 L 12 12.6 L 17.5 8.5" fill="none" stroke="{t['ink']}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
          <circle class="ic-d" cx="17.2" cy="7.4" r="2" fill="{t['accent']}"/>""",
        ),
    }
    for name, (css, body_fn) in icons.items():
        for mode in ("light", "dark"):
            t = THEMES[mode]
            svg = (
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">'
                f"<style>{css}</style>"
                f"{body_fn(t).strip()}"
                f"</svg>\n"
            )
            (ASSETS_DIR / f"icon-{name}-{mode}.svg").write_text(svg, encoding="utf-8")


def main() -> None:
    print("Building Round 2 Soft Studio SVG assets...")
    for mode in ("light", "dark"):
        (ASSETS_DIR / f"divider-{mode}.svg").write_text(build_divider_svg(mode), encoding="utf-8")
        (ASSETS_DIR / f"pr-summary-{mode}.svg").write_text(build_pr_summary_svg(mode), encoding="utf-8")
        (ASSETS_DIR / f"peek-recognition-{mode}.svg").write_text(build_peek_recognition_svg(mode), encoding="utf-8")
        (ASSETS_DIR / f"peek-contact-{mode}.svg").write_text(build_peek_contact_svg(mode), encoding="utf-8")
        (ASSETS_DIR / f"wave-{mode}.svg").write_text(build_wave_svg(mode), encoding="utf-8")
        (ASSETS_DIR / f"footer-{mode}.svg").write_text(build_footer_svg(mode), encoding="utf-8")

    build_section_icons()

    print("Rendering Round 2 Hero GIFs with gentle sparkles via Playwright + Chromium + Pillow...")
    render_hero_gifs()

    print("\n--- Round 2 2D Asset Size Report ---")
    for fname in sorted(ASSETS_DIR.glob("*-light.*")) + sorted(ASSETS_DIR.glob("*-dark.*")):
        print(f"  {fname.name:<34s} {fname.stat().st_size / 1024:7.1f} KB")


if __name__ == "__main__":
    main()
