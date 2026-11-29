# AI Agent Instructions — Tandy DOOM

**Before changing Tandy art, engine code, input, PSG audio or build packaging, read [the complete Tandy DOOM Bible](docs/TANDY_DOOM_BIBLE.md).** This root file applies to all code agents and contributors in this repository.

## Non-negotiable mission
**LESS TEXTURE. MORE DOOM. FASTER ON REAL TANDY HARDWARE.**

Build a purposefully stylized, extremely simple, readable and responsive DOOM for the actual ~7 MHz NEC V20 Tandy 1000 EX (640 KB DOS), using native 16-color RGBI and Tandy PSG. DOOM's levels, combat, monsters, doors, switches, keys, exits, hazards, HUD and recognizable silhouette language are essential. Original VGA/EGA texture fidelity is NOT the target.

## Agent rules
1. Read the [Bible](docs/TANDY_DOOM_BIBLE.md) and inspect the exact code/data paths before editing. The inherited Doom8088 WAD/map layouts are compact, not vanilla DOOM.
2. State the player-visible problem, hypothesis, expected benefit and hardware verification plan. Prefer **one small reversible experiment** to a global rewrite.
3. Do **not** respond to broken-looking walls by repeatedly blurring, remapping, blending or dithering them. First test a synthetic solid-color wall with a thick contrasting stripe on the physical Tandy. If that becomes rainbow noise, FIX THE PIXEL/COLORMAP RENDERING PATH, not more textures.
4. Draw **few large shapes, strong material contrast and bold silhouettes**. Quiet surfaces, legible important doors/exit signs/computer panels, clear hazards, pickup and enemy identity. No tiny multicolor pixel confetti or checkerboard surfaces.
5. Preserve DOOM logic and the working title/HUD, fullscreen output, one EXE launcher, Tandy PSG effects and Classic WAD. Experimental art belongs in the opt-in Art WAD, not Classic.
6. Optimize *actual CPU work* to earn FPS on a 7 MHz V20. More visually simple art does NOT necessarily improve speed if the renderer still performs the same texture fetches and per-pixel shading.
7. Respect 8086 instruction compatibility, 640 KB conventional memory, patch post/column offsets, palette/colormap handling, input latency, audio timing and original art licensing. Wolfenstein is inspiration, not freely redistributable assets.
8. Run relevant tests and DOSBox-X smoke tests, but do not claim visual quality, fast input or real-machine speed without real EX observation/timedemo. Distinguish **source verified**, **emulator verified** and **hardware verified** in reports.
9. State what changed, what stayed untouched, expected CPU/memory consequences, regression tests and quick revert instructions. Do not celebrate an image-quality failure because CI is green.

## Project landmarks
- [Tandy DOOM Bible](docs/TANDY_DOOM_BIBLE.md): **authoritative** art direction, constraints, testing and acceptance.
- [Main README](README.md): public project overview and commands.
- [Generator](tandydos/tandy_art.py), [WAD preparation](tandydos/prepare.py), [clean experiment](tandydos/clean_textures.py).
- [Renderer](tandydos/engine/r_draw.c), [video](tandydos/engine/i_vcga.c), [map loader](tandydos/engine/p_setup.c), [WAD loader](tandydos/engine/w_wad.c).
- [Build](tandydos/build.py), [test suite](tandydos/tests), [CI](.github/workflows/dos-build.yml).

## Standing brief for successor AI agents
**Do not build a compromised VGA DOOM. Build a great deliberately minimal Tandy DOOM.** Keep DOOM's game identity, map flow and combat. Eliminate visual clutter and avoid fake texture fidelity. Prioritize visual legibility **in motion**, controls, stable frame pacing and measured speed on the physical EX. Before widening the scope, prove one texture and one rendering path look right on the CRT.
