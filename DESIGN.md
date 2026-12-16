# Design

**World: a night desk made of squares.** Everything is built from contribution squares, dark-first, continuing the opening loop, which is recolored into the same blue ramp (inverted on light).

- **Color:** one blue contribution ramp per theme (`THEMES` in `scripts/render_readme_cards.py`). Card background equals GitHub's page background so the profile reads as one sheet. Language colors are the only other hues, because there color is data.
- **Type:** Sora (400/600) for prose; DM Mono (400/500) only for code, logs and numbers. Both OFL, subset to Latin-1 and embedded as woff2 (`assets/fonts`).
- **Shape:** squares with ~22% corner radius; 1px card stroke, radius 12; no shadows.
- **Motion:** every card builds, holds, clears and builds again on a 12 s cycle, each with its own move (name lights out of noise, branch line draws, tiles flip, towers drop, streak lights day by day, push types out). The resting state is always the finished frame; `prefers-reduced-motion` and `STATIC=1` show it still.
- **Opening:** `assets/intro-*.gif`, the looping video, 640×360, 12 fps, 32 colors, grayscale mapped onto the theme ramp with ffmpeg `curves`, corners baked to each theme's page color.
