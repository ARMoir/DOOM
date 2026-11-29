# Copilot instructions — Tandy DOOM

**Always read [root AGENTS.md](../AGENTS.md) and [the Tandy DOOM Bible](../docs/TANDY_DOOM_BIBLE.md) before changing Tandy code, WADs, graphics, audio or controls.**

**Design goal: Less texture. More DOOM. Faster on real Tandy hardware.** This is a purpose-built minimal DOOM for ~7 MHz V20, 640 KB, real Tandy 16-color RGBI. Keep DOOM's actual gameplay, atmosphere, distinctive materials and interactive cues; make huge clean shapes, quiet surfaces and strong weapons/monster silhouettes.

Do **not** recreate original noisy VGA/EGA texture fidelity, globally blend color pairs, add speckle/dithering filters, enable repetitive music by default, or make an unproven whole-level art rewrite. If one synthetic solid wall still displays as multicolor noise, debug pixel/colormap rendering first. Preserve Classic WAD, improved HUD/title, fullscreen driver, single launcher and working PSG effects. Use reversible opt-in Art experiments.

Validate compact Doom8088 format, conventional memory and 8086 compatibility. CI success proves only execution; distinguish it from actual physical Tandy CRT quality, input latency, and timedemo results. Document expected CPU savings rather than assuming simpler art is faster.
