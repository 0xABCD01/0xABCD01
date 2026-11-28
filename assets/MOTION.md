# Motion system — Soft Studio

Design family built around **Hex-Bug**, a rounded periwinkle bug-bot with blinking eyes, blush cheeks, and springy Berry Coral antennae. Every original animated asset is generated from one shared character rig in [`generate_soft_studio.py`](./generate_soft_studio.py) for both light and dark modes.

## Palette tokens

| Role | Light | Dark |
|---|---|---|
| Canvas | `#F6F7FC` | `#141726` |
| Surface | `#FFFFFF` | `#1C2036` |
| Border | `#DDE3F4` | `#2D3354` |
| Primary ink | `#232946` | `#F1F3FF` |
| Secondary ink | `#525C82` | `#A4ACC9` |
| Pastel primary fill / art | `#DCE4FF` / `#8FA5FF` | `#2B345E` / `#9BB0FF` |
| Accent Berry Coral | `#C43658` | `#FF6B8B` |
| Merged semantic (ink / fill) | `#1D7A5E` / `#D7F5EA` | `#6EE7B7` / `#18352E` |

## Motion rules

- **Spring physics for mascot & micro-accents only:** ease-out-back (`cubic-bezier(0.34, 1.56, 0.64, 1)` in SVG; analytical damped spring with ~12–14% overshoot in the hero GIF) plus ~110–140 ms secondary follow-through lag on both antennae.
- **Static typography:** headings, handles, and stat counters never bounce, shimmer, or glitch.
- **Frame-0 poster:** every animation opens on a balanced resting frame so static previews and initial paints look finished.
- **Reduced motion:** all animated SVGs include `@media (prefers-reduced-motion: reduce)` to freeze motion cleanly.

## Assets

1. **Hero (`hero-light.gif`, `hero-dark.gif`)** — `840×270`, 20 fps, 6.0 s seamless loop rendered locally via Playwright + Chromium + Pillow. Still editorial card on the left; right studio stage where Hex-Bug lifts a Berry Coral magnifying glass, spots a shy bug peeking from behind `{ }`, and pops a Mint patch onto it.
2. **Mascot companion (`mascot-light.svg`, `mascot-dark.svg`)** — Hex-Bug beside the About section holding its Berry Coral magnifying glass with gentle breathing bob, blinking, and lagged antenna sway.
3. **Section divider (`divider-light.svg`, `divider-dark.svg`)** — tapered hairline flanking a `{ }` pill where mini Hex-Bug hops subtly while Berry Coral pulse dots radiate outward.
4. **PR summary bar (`pr-summary-light.svg`, `pr-summary-dark.svg`)** — exact 37/89 (41.6%) merged vs 52/89 (58.4%) open progress bar with a restrained sheen sweep over the merged segment.
5. **Waving footer (`footer-light.svg`, `footer-dark.svg`)** — Hex-Bug waving goodbye with spring arm follow-through and a gently floating Berry Coral heart beside static closing copy.
6. **Section micro-icons (`icon-*-{light,dark}.svg`)** — seven `24×24` rounded Soft Studio tiles for section headings.
