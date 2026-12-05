# Motion system — Soft Studio (Round 2)

Design family built around **Hex-Bug**, a rounded periwinkle bug-bot with blinking eyes, blush cheeks, and springy Berry Coral antennae. Original 2D animated assets are generated from one shared rig in [`generate_soft_studio.py`](./generate_soft_studio.py), and the 3D About companion is rendered headless via Blender 4.0.2 (`bpy` Cycles) in [`render_mascot_3d.py`](./render_mascot_3d.py).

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

- **Spring physics for mascot & micro-accents only:** ease-out-back (`cubic-bezier(0.34, 1.56, 0.64, 1)` in SVG; analytical damped spring with ~12–14% overshoot in the hero GIF) plus ~100–140 ms secondary follow-through lag on both antennae.
- **Static typography:** headings, handles, and stat counters land cleanly and remain still.
- **Frame-0 poster:** every animation opens on a balanced resting frame so static previews and initial paints look finished.
- **Reduced motion:** all animated SVGs (including the Actions-generated summary cards) include `@media (prefers-reduced-motion: reduce)` to freeze motion cleanly.

## Assets

1. **Hero (`hero-light.gif`, `hero-dark.gif`)** — `840×270`, 20 fps, 6.0 s seamless loop rendered locally via Playwright + Chromium + Pillow. Still editorial card on the left; gentle twinkling perimeter stars; right studio stage where Hex-Bug lifts a Berry Coral magnifying glass, spots a shy bug peeking from behind `{ }`, and pops a Mint patch onto it.
2. **Blender 3D mascot companion (`mascot-3d-light.gif`, `mascot-3d-dark.gif`)** — `240×220`, 16 fps, 36 frames rendered headless in Blender 4.0.2 Cycles. Plump matte-satin periwinkle 3D Hex-Bug on a studio pedestal holding a 3D Berry Coral magnifying glass beside a floating Mint check badge, with spring bounce, ±16° studio turn, eye blink, and lagged antennae.
3. **Hex-Bug peek companions (`peek-recognition-{light,dark}.svg`, `peek-contact-{light,dark}.svg`)** — Hex-Bug peeking over a Hall-of-Fame star card next to Recognition and a Berry-sealed studio envelope next to Contact.
4. **Section divider (`divider-light.svg`, `divider-dark.svg`)** — placed between every major section boundary; tapered hairline flanking a `{ }` pill cradling mini Hex-Bug with outward Berry Coral pulse beads.
5. **Animated section micro-icons (`icon-*-{light,dark}.svg`)** — seven `24×24` rounded Soft Studio tiles with subtle loops (blink, star pulse, merge node pulse, glass tilt, prompt blink, sparkline peak breathe, envelope seal bob).
6. **PR summary bar (`pr-summary-light.svg`, `pr-summary-dark.svg`)** — exact 41/92 (44.6%) merged vs 51/92 (55.4%) open progress bar with a restrained sheen sweep.
7. **Wave strip (`wave-light.svg`, `wave-dark.svg`)** — `840×56` dual-layer counter-drifting Soft Studio sine waves with Berry Coral, Mint, and Periwinkle crest accents bridging Contact into the footer.
8. **Waving footer (`footer-light.svg`, `footer-dark.svg`)** — Hex-Bug waving goodbye with spring arm follow-through and a floating Berry Coral heart beside static closing copy.
