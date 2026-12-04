# Game Boy 3D Engine Techniques — Tandy DOOM Implementation Tracker

**As of:** 2026-11-29, Build #40 (commit `8b902d59549f64867fda89f5418ecb673c899305`)  
**Source:** User-supplied Reddit developer writeup, titled *"Update on the GB 3D Engine, (Wall and Floor Textures!, aswell as complex geometry!)"*. No project URL or independent code review was supplied; technical and FPS descriptions below are **claims from that writeup**, not independently verified Game Boy results.

## Original developer's system and reported performance

The developer describes a Blender-derived, non-prerendered water-mill level on a custom 32×32-cell raycaster. Cells have separate floor and ceiling heights; grid-line wall planes can have independent bottom/top heights, permitting stairs, ramps, windows, sluices, wheel pits, thin walls and open sky. Each cell stores neighbor event codes that allow a ray to skip unchanged geometry. Projection uses logarithmic distance/height representations with add-and-lookup height projection, no per-projection multiply/divide. One ray handles each 8-pixel column.

The renderer produces a **160×56 bitmap** in RAM laid out in Game Boy tile order; alternate display lines are doubled with a timer-driven scroll trick. Solid tiles refer to one of 16 shared solid tiles, neighboring identical columns share tiles, and image buffers alternate in VRAM. Original Game Boy transfers happen only during HBlank/VBlank using cycle-exact generated copy routines; the developer reports emulator verification of no invalid VRAM writes. Game Boy Color uses double-speed CPU and VBlank DMA to transfer a frame every two display frames. Far textures have smaller precomputed representations and matching flat tones in banked ROM (MBC5, 512 KB); pictures are compared pixel-for-pixel to a Python reference.

| Reported average FPS | Original Game Boy | Game Boy Color |
| --- | ---: | ---: |
| ON: textured walls, plain floors/ceilings | 12 | 28 |
| FULL: textured walls **and floors** | 9 | 22 |
| OFF: no textures; shaded walls | 19 | 30 (capped) |

These FPS numbers are **not Tandy benchmarks**, and the custom raycaster is architecturally different from DOOM's BSP and sector system.

## Exact implementation status in DOOM Build #40

| Technique | Status | In-repository implementation / gap |
| --- | --- | --- |
| OFF/ON/FULL-style visual modes | **Implemented, adapted** | `-tex flat`, `-tex sim`, and `-tandyhi -tex sim` provide selectable comparisons, **not** the Game Boy's literal floor-texturing FULL mode. See `tandydos/selector.c`. |
| Solid-shaded ordinary wall columns | **Implemented** | `R_DrawTandySolidWall` in `tandydos/engine/i_vcga.c` writes packed RGBI directly; `R_DrawSegTextureColumn` in `r_draw.c` bypasses wall texture fetching/composition where eligible. |
| Per-material flat color / coarse shading | **Implemented, basic** | `TandyClassifyMaterial` in `r_data.c` preclassifies wall texture names; `R_TandyShadedWallColor` in `r_draw.c` selects coarse RGBI shade from scale/light. |
| Preserve complex geometry | **Existing DOOM capability retained, not newly ported** | DOOM BSP, sidedefs, linedefs, sector heights, tier clipping, and masked textures remain; important doors, switches, `STEP` risers, exit panels, lights/computers/supports remain textured. Not the GB's grid-raycaster geometry events. |
| Skip some work for untextured walls | **Partially implemented** | `r_draw.c` skips texture coordinate/reciprocal work only when all visible tiers qualify and no masked texture requires it. General projection/BSP traversals and framebuffer writes remain. |
| Near-texture / far-flat LOD | **Basic implementation** | `-tex sim -walls near` uses scale threshold; no actual mip levels, matched flat-tone transitions, or popping-free guarantee. |
| Logarithmic projection / add-and-lookup | **Outstanding** | Current DOOM fixed-point projection still has multiplies/divides. Any LUT approach needs numerical/overflow validation for arbitrary angles and 16-bit memory constraints. |
| Event-coded traversal of unchanged cells | **Not implemented; do not port literally** | Game Boy's 32×32-cell event grid does not match DOOM geometry. Profile DOOM BSP/seg iteration and seek equivalent safe skips instead. |
| Share matching neighbor columns | **Outstanding** | No Tandy packed-framebuffer column dedup or repeated-span reuse; verify actual cost of compare/copy vs draw. |
| Skip solid-color tiles/regions | **Outstanding** | Flat renderer still writes all rows; hardware presentation still copies packed bytes. Could evaluate write coalescing, segment fills and safe unchanged-region reuse. |
| Precomputed smaller texture images in ROM | **Outstanding; adapt for DOS WAD** | No multi-resolution wall art, no matched color continuity, no ROM banking. Investigate selective precomputed distances for distinctive materials. |
| HBlank/VBlank-only copy, timer-driven doubled scanlines | **Game Boy-specific; not implemented** | Tandy VRAM/video timings and packed interleaved layout are different. Do not copy timing routines or claim the hardware supports equivalent DMA. |
| DMA / double-speed CPU / MBC5 ROM banking | **Inapplicable directly** | These are original GB/GBC platform capabilities, not Tandy EX features. |
| Double-buffered VRAM with tile pointers | **Not implemented as described** | Tandy uses a RAM framebuffer and adapter-specific transfers. Profile existing `I_FinishUpdate` before considering dirty-rectangle/column techniques; beware tearing. |
| Generated cycle-exact transfer routines + model | **Outstanding, optional** | Could model exact Tandy memory copies or precompute blitters after measuring, not before. No proof that generating code outperforms existing 8086/Watcom paths. |
| Python pixel-for-pixel render reference | **Partial testing infrastructure, not this feature** | Existing Python WAD/art tests and DOS emulator smoke tests, but no comprehensive pixel-for-pixel flat-wall renderer reference matching real Tandy frames. |
| Switch modes during gameplay via Select | **Outstanding** | Modes selected at DOS command line before launch; live mode cycling and FPS overlay are not implemented. |
| Real hardware FPS counter per mode | **Outstanding** | CI timedemo/CPU cycles are not actual ~7 MHz V20 numbers; the real Tandy needs matched-scene profiling. |

## Verified Build #40 emulator measurements

96 gametics in DOSBox-X at a fixed 50,000 cycles, **not** real Tandy 7 MHz timings:

| Mode | 30-column fast FPS | 60-column detail FPS |
| --- | ---: | ---: |
| `sim` (same SIM WAD) | 58.947 | 55.081 |
| `flat` | 58.947 | 56.000 |

At 30 columns, FPS was the same in this limited emulator test; 60 columns improved about 1.7%. Do **not** claim flat shading produces the developer's Game Boy OFF-mode speedup on the Tandy. Build #40 passed **83 unit tests** and **32 DOS emulator tests**; hardware visual verification and meaningful FPS measurements remain open.

## Reproduction / acceptance on the Tandy 1000 EX

1. Compare the **same E1M1 location/view direction** and the same demo with `DOOM -tand -tex sim`, `DOOM -tand -tex flat` and `DOOM -tand -tex sim -walls near`. For higher detail, compare `DOOM -tandyhi -tex flat` and `DOOM -tandyhi -tex sim`.
2. Examine the E1M1 staircase, exits, usable switches, doors and floor/ceiling height boundaries. A missing step in a photo may reflect art, occlusion, clipping, lighting or texture-column quantization; do **not** assume BSP corruption. If needed, compare `DOOM -tand -tex sim -nofastwalls`.
3. Record gameplay smoothness and real timedemo measurements, including wall-clock elapsed time, hardware CPU configuration (7 MHz V20), renderer mode and resolution, and any tearing; repeat runs. Emulator numbers are not real EX FPS.
4. A test passes only when geometry/cues are legible *and* speed or stability is improved. The original keyboard input fix is hardware-confirmed; don't regress scan-code press/release handling.
5. Keep Classic (`DOOMT16.WAD`), Minimal (`DOOMTM.WAD`), SIM (`DOOMTS.WAD`), original HUD and sound intact. Flat is a renderer switch on the same SIM WAD; omit flat/near switches to revert.

## Next experiments — ordered, each separately measurable and reversible

1. **Profile and optimize Tandy framebuffer writes/copies** (`i_vcga.c` / `I_FinishUpdate`). Measure time spent projecting, rasterizing and transferring; benchmark packed same-color spans, faster memory copy loops, and only-if-safe unchanged-region skips. Avoid VRAM assumptions drawn from GB tile/scanline hardware.
2. **Repeated-column / solid-span fast path** for flat walls. Test how frequently adjacent wall columns really share height, color, clipping and occlusion; compare the cost of copying against drawing. Never copy sprite or HUD pixels incorrectly.
3. **Reduced fixed-point projection cost** via table-driven approximation/precomputed reciprocals where numerically safe; validate 8086 overflow, BSP boundaries and stairs before acceptance.
4. **Real distance LOD** for distinctive textures with 2–3 curated sizes and matching flat color; retain readable switch/door/exit cues; measure WAD/memory impact and LOD transition artifacts.
5. **In-game toggle and FPS instrumentation** for same-scene experiments, only if this can be done without meaningful input/render overhead on 7 MHz hardware.
6. **Optional reference-frame test harness** that compares emulator output pixels under known camera positions. Test projected stair/door boundaries and original graphics, not only WAD post integrity.

## 2026-11-29 follow-up to Build 41

The fast Tandy driver now skips writes for unchanged groups of six source pixels in the gameplay view. It also fills solid spans four rows at a time. The 8086 slope calculation uses an exact word divide. Neither change requires logarithmic projection, VRAM tile sharing or smaller WAD mip levels. A test-only DOS build compares the native scanlines with an independent pixel expansion and compares the complete gameplay framebuffer with reference drawing in E1M1 and E1M7. Material codes are read back from the actual segmented DOS build.

Bare `DOOM` on a native Tandy uses SIM art, shaded ordinary walls, the Classic HUD and PSG effects. The foreground entrance posts retain their broad top band, and the originally authored doors, switches, steps, hazard borders and computers stay textured at every distance. Use `-walls near` for nearby ordinary wall art, `-tex sim` for textured SIM throughout, or `-tex classic` for Classic.

| Same 96-tic route, DOSBox-X 8086 at 3,000 fixed cycles | Build 41 flat, full run | New default, full run | New default, 95 frames after entry |
| --- | ---: | ---: | ---: |
| Hangar | 9.464 FPS | 14.117 FPS | 17.500 FPS |
| E1M7, first 96 tics of DEMO3 | 10.566 FPS | 15.924 FPS | 20.151 FPS |

The benchmark includes game logic, PSG effects, drawing and presentation. The full figure includes the transition. The post-entry figure times successive completed gameplay frames after it. `BENCH FPS` repeats Hangar with the same art and the reference drawer on the physical EX. Its DOS logs are `DRAWNEW.LOG` and `DRAWREF.LOG`. Hardware timings and the CRT check remain open.

## Agent handoff contract

Future agents MUST consult this file and `AGENTS.md` before touching the renderer, distinguish **implemented / partial / outstanding / platform-specific**, record any new optimization or bug in the AGENTS bug-fix register in the *same commit*, and append both measured wins and regressions here. Avoid turning this tracker into unverified performance claims. Preserve Build #40's SIM baseline and user-confirmed Tandy native arrow key support.


## Follow-up on preserving detail at corners and pickups

The default Tandy SIM renderer shades ordinary faces by the map line's orientation. The new hand and pickup paths use the 120-pixel packed view where the player needs detail. The timedemo still runs the original DOOM BSP, movement and combat. This change is sprite sampling at two detail levels. The proposed wall texture mipmaps and projection lookup experiments remain open. [Matched captures, emulator timings and EX benchmark commands](TANDY_DOOM_BIBLE.md#hangar-readability-on-the-tandy)

The fast renderer now takes two horizontal samples per world column for the three Hangar enemy families within 96 map units. In the 3,000-cycle DOSBox-X comparison, the standard Hangar and E1M7 routes tied Build 43. A staged three-enemy fight went from 12.988 to 12.739 FPS after entry. [Native captures, sampling range and test conditions](TANDY_DOOM_BIBLE.md#reading-enemies-in-hangar)
