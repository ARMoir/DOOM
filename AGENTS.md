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
10. **For every bug fix: update the dated bug-fix register below in this same commit/PR**, including the hardware evidence, exact root cause, test status, and how to A/B or revert.

## REQUIRED: bug-fix documentation in this file

**Every bug fix MUST update the root `AGENTS.md` in the SAME commit/PR as the code and tests.** This is part of the definition of done, not an optional follow-up or README-only note. Never delete previously recorded regressions to make the current branch look better.

For every new fix, append or update a dated entry under **Bug-fix register** with:
- **Symptom and physical evidence:** What a player sees, which EX/CRT/key behavior was reported, and which build/profile was affected.
- **Root cause / hypothesis:** Separate confirmed source defects from suspected hardware/rendering problems. Do not mislabel an art regression as a missing BSP polygon without evidence.
- **Exact fix and locations:** Files, changed asset/scan code/render algorithm, why the solution is safe, and what must NOT be modified.
- **Tests and verification:** Unit/DOSBox/real EX status **independently**, plus one concrete physical acceptance/reproduction test. A CI green check does not establish physical success.
- **Regression and reversal:** Which Classic/Minimal/SIM modes must remain unaffected and an easy A/B comparison or switch to revert.
- **Commit or issue link:** Add the actual short commit SHA if known; update pending CI/hardware status after the result arrives.

Before *any* new graphical, keyboard or performance change, read the register and check that the proposed fix does not reproduce a previously documented failure. If new CRT evidence contradicts an old "fix," label it **regression/open**, explain the corrective action, and preserve the history. If a PR fixes an existing entry, update its test status rather than adding contradictory descriptions.

## Bug-fix register — do not repeat these mistakes

### 2026-12-03 — Vertical stripes on nearby enemies under fast SIM

- The owner's EX photo showed a close humanoid breaking into bright vertical stripes. In Build 43, 909 of 986 opaque texels in the front-facing zombieman used two colors at full light. The 30-column sprite drawer repeated each pair. The original sector tables could also split solid source colors in darker rooms.
- `sim_enemies.py` converts 49 zombieman, 49 shotgun guy and 53 imp patches from the pinned shareware VGA source when preparing SIM. It preserves original masked posts and repacks shared EGA columns independently. `r_draw.c` and `i_vcga.c` use solid lighting for these marked sprites. The fast overlay samples one packed byte per column for enemies within 96 units and reuses world-column depth clips, including on mirrored rotations. Farther enemies use the usual sample rate. All map and gameplay lumps remain byte-identical.
- The packaged-WAD audit checks all 151 masks and anchors. The DOS harness checks each approaching enemy against an empty view, both VRAM banks, six gamma settings, 34 light rows, and 95 combat frames against reference drawing. The standard Hangar emulator route tied Build 43. The staged fight took five extra timer tics across 95 post-entry frames. [Measurements and matched captures](docs/TANDY_DOOM_BIBLE.md#reading-enemies-in-hangar)
- [Tested renderer and art revision `3782c9b`](https://github.com/ARMoir/DOOM/commit/3782c9bf6df93c60aa1a127400ea678649fba00c). Windows and Linux DOSBox-X both passed the native combat checks. The independently packaged ZIP boots directly into fast SIM on an emulated Tandy.
- Physical follow-up is open. Launch plain `DOOM` on the EX and check a rotating rifleman, the shotgunner's raised weapon and an approaching imp against a wall. `-tex classic` selects Classic art. For an exact old-SIM A/B, boot [the Build 43 revision](https://github.com/ARMoir/DOOM/commit/ddc9fd7e58df6b2d78a2d7f6825369ee25962482) or the owner's previous DOS directory.

### 2026-11-29 — Fast SIM as the Tandy default, with Hangar landmarks protected

- The EX owner requested a no-switch build and a 15 FPS target. Build 41 still selected Classic on automatic Tandy detection. Its flat classifier also passed a far WAD name to near `memcmp` in the 16-bit medium memory model. Its catch-all gray class included doors, hazard edges and the PLANET1 computer. These were source defects. The previous physical reports concerned stair and gray-wall legibility.
- The selector now resolves the final profile once after adapter detection. Native fast Tandy loads SIM, four-row textured cues, shaded ordinary walls, the Classic HUD and PSG effects by default. The explicit `-tex sim`, `-walls on/near/off`, `-tex flat`, other artwork, high-detail and sound choices remain available. `r_data.c` copies eight name bytes from the WAD segment and only flattens recognized ordinary materials. BROWN1 retains the entrance posts' authored band. Unrecognized textures retain their art. Fixed-colormap powerups retain their textured lighting.
- For the 30-column DOS renderer, `i_vcga.c` compares packed pixel groups before expanding them into native video memory. The melt invalidates the comparison copy. Full redraws restore it, and the status bar follows its own refresh requests. The comparison copy uses 7,680 additional zone bytes. Two lookup tables occupy 1,024 bytes. If the larger allocation fails, the engine uses the reference renderer. Solid spans reuse a packed RGBI word. `r_draw.c` classifies tiers once per span and uses exact 8086 division for first-octant slopes.
- At 3,000 fixed DOSBox-X cycles with an 8086, Tandy PSG and no EMS/XMS, the complete 96-tic Hangar run took 355 timer tics in Build 41's flat profile and 238 in this default. The 95 post-entry frames took 190 tics (17.50 FPS). E1M7's quick demo reached 20.15 FPS after entry. The complete Hangar run still includes the melt. These are emulator measurements. Physical V20 speed and CRT legibility await the EX test.
- CI exercises the starting profile, explicit overrides and adapter-specific WADs. A separate Watcom test build checks all 32 Hangar material classifications plus the sky and activated switch, reads both native video banks during melts, and compares 95 gameplay frames in each of E1M1 and E1M7 with the reference path. On hardware, run `BENCH FPS` for like-for-like timings. Check the entry posts, stair lips, exit switch and slime boundary while turning. `-refdraw` restores reference drawing on the same art. `-tex classic` selects the original artwork.

### 2026-11-29 — Hangar composite walls, clipped stair art and switch states

- The reported EX staircase photo prompted a check of the shipped E1M1 data. The previous generator repainted each component at its own scale. This made a 64-placement light repeat a tiny button, gave EXITSIGN door art, drew a separate lip on both halves of STEP6, and missed SW2STRTN when the switch changed state. The photo alone cannot establish a missing map face.
- `sim_walls.py` assembles the original patch coverage, including negative offsets and cutouts. `sim_episode.py` paints each texture in its own coordinate system. The 32 mapped walls, activated switch and sky now need 34 single-patch definitions for 157 former placements. Existing texture IDs and logical heights still control pegging. Shared texture IDs also use the new art elsewhere in SIM.
- The opaque drawer indexes 128 source rows even on an eight-row riser. `SIMC` lumps supply a complete tiled period immediately before each ordinary post chain. Masked walls use the original post lengths and holes. `SIMW` uses ordinary full-height posts. In `r_data` and `r_draw` the signed byte that selects a direct column replaces the previous overlap flag. Identical columns share storage. The release-data check compares every original map lump, all texture IDs, each opacity mask and the full sampler address range.
- The 30-column Watcom FastWalls loop in `i_vcga.c` holds both source segments and the output pointer across four-row groups. It removes the per-group 16-bit color multiplication and keeps the C sampler's midpoint and exact tail. At four Hangar tics the complete framebuffers matched the C reference byte for byte. Three paired DOSBox-X runs at 3,000 fixed cycles returned 365 versus 358 realtics for 96 gametics (9.205 versus 9.385 FPS) against `82cc409b`.
- Compare `DOOM -tand -tex sim` with `-nofastwalls` at the first staircase and the exit switch. Use `BENCH SIM` for repeatable E1M1 timings. Select `-tex classic` for the original wall set. The real EX still needs a new staircase photo and timings.

### 2026-11-29 — Tandy loading, menu, intermission and HUD readability

- Previous EX photos showed difficult text and missing status labels. Startup forced 80-column text with a low-contrast banner. SIM's outline list skipped the level names, entering caption, options and several results labels. Expanding a centered patch also moved its original ink left.
- `i_main.c` and `d_main.c` provide 40-column Tandy startup and shorter progress lines. `sim_episode.py` outlines 40 menu/intermission words and accounts for the engine's left, center and right anchors. `-hudcontrast` selects separate bright digit patches and native label strips at load time in `st_stuff.c`. The original ST assets remain the default. The face, keys, digit dimensions and positions retain their original data or geometry.
- The source suite, packaged-WAD audit and 29 DOSBox-X smoke runs passed locally. The stock demo runs on E1M7, so the release suite also runs a fixed 96-tic E1M1 sequence in 30-column, 60-column and original-sampler modes. Four emulator captures showed the optional HUD changes confined to the status bar. On the EX compare both HUDs, open Load Game, and finish Hangar to check the results text. Omit `-hudcontrast` for the original HUD.

### 2026-11-29 — E1M1 stair risers incorrectly depicted as switches (**source fix committed; physical validation pending**)
- **Symptom:** Physical Tandy EX screenshot shows disconnected green/gray/black shapes at what appears to be the stairway. User reports some gray surfaces seem absent. It is **not yet proven** that any map polygon fails to render.
- **Confirmed defect:** `tandydos/sim_episode.py:sim_material()` classified any texture containing `STEP` as `switch`, causing DOOM stair-riser material to use a big button/control-panel graphic rather than a stair edge. Other gray surfaces had too little contrast against flat gray floors/ceilings.
- **Fix:** Commit `007690d141`: classify `STEP...` as a dedicated `step` material **before** switch matching. Use a continuous, at-least-eight-source-pixel-wide light stair lip, medium-gray riser, dark base seam; broaden gray masonry joints. Keep WAD map geometry, original COLORMAP, FastWalls algorithm, HUD and Classic untouched.
- **Tests:** `tandydos/tests/test_sim_episode.py` asserts `STEP6` resolves to `step`, not `switch`, and checks continuous leading bands. CI and real EX verification must be recorded separately.
- **Hardware check:** On the real Tandy, revisit the same E1M1 staircase using `DOOM -tand -tex sim` and `DOOM -tand -tex sim -nofastwalls`. If the edge appears only without FastWalls, investigate vertical sample quantization. If absent in both, inspect patch opacity/posts, overlapping textures and geometry. **Do not claim the gray-face problem is fully resolved until the photograph confirms it.**

### 2026-11-29 — SIM HUD and custom 5×7 text regression (**code rollback committed; physical confirmation pending**)
- **Symptom:** Physical EX photographs of SIM show gigantic, barely legible red digits, lost AMMO/HEALTH/ARMOR labels and noisy/inconsistent text. User explicitly said the HUD was **not an improvement**.
- **Cause:** The first full-level SIM generator replaced `STBAR` with a blank industrial backdrop and overwrote `STCFN`, `STGANUM`, `STYSNUM`, `STGNUM` glyph patches with scaled 5×7 shapes, destroying established letterform proportions and labels.
- **Fix:** Commits `6441298386`, `0e3f305d80`, `9deb272286`: restore **byte-identical Classic** SIM `STBAR`, numeric glyphs, faces and message font; retain the original UI word-art ink for menu/intermission and add only a black halo around it in `tandydos/sim_episode.py:outlined_text_patch`. Do not revert the much better wall colors in order to address HUD issues.
- **Tests:** `tandydos/tests/test_sim_episode.py` verifies HUD unchanged from Classic and outline preserves original pixels and alignment. **CRT legibility and outline spacing remain to be confirmed physically**.
- **Regression guard:** Future UI experiments must be separately selectable, compare real pixel sizes on 160×200 CRT, and never silently overwrite original HUD/text in Classic or SIM. If outlines clip, debug patch origin, width, and post format, not generic blurring.

### 2026-11-29 — Original Tandy 1000 EX inverted-T arrow keys ignored (**hardware verified by user**)
- **Symptom:** The dedicated EX cursor keys did not move the player, although numeric keypad arrows worked.
- **Cause:** `tandydos/engine/i_system.c` recognized only IBM XT keypad directional scan codes (up `48h`, left `4Bh`, down `50h`, right `4Dh`).
- **Fix:** Commit `63b6208a00`: map original Tandy inverted-T raw make scan codes **up `29h`, left `2Bh`, down `4Ah`, right `4Eh`** to existing `KEYD_UP/DOWN/LEFT/RIGHT`, preserving break events (make | `80h`). Gate the native mapping by Tandy ROM signature detected before IRQ1 hook, independent of the graphics overlay; preserve keypad support and IBM PC grave/backslash semantics.
- **Tests:** `tandydos/tests/test_tandy_keyboard.py` checks code maps, hardware gate and key-up path. User subsequently reported **“The Tandy keys did work great!”** on the real EX. Do not remove or overwrite this confirmed behavior.
- **Regression guard:** Check held-key release (no stuck walking/turning), menus, automap, keypad, and PC keyboard behavior when editing input/ISR/queue. Be cautious of extra keyboard latency on ~7 MHz hardware.

### 2026-11-29 — Watcom M_CheckParm type mismatch (**CI verified**)
- **Symptom:** First experimental `-fastwalls` build failed compiling `tandydos/engine/i_vcga.c` with Watcom E1062 inconsistent return type.
- **Cause:** A new local `extern int M_CheckParm(char*)` conflicted with the existing `int16_t` declaration in `doomdef.h` for the 16-bit ABI.
- **Fix:** Commit `7ffe1aefd2`: remove the competing declaration and use the canonical header prototype. Follow the target 16-bit ABI and headers; do not guess `int` widths.
- **Verification:** Subsequent Build #30 compiled and passed DOSBox-X tests. Compiler regression is closed.

### 2026-11-29 — SIM font test fixture failed initially (**CI verified**)
- **Symptom:** First combined SIM CI run failed custom glyph assertion and patch generation because the test passed a null raster function.
- **Fix:** Commit `5a1acfd53e`: use the real `raster_patch` fixture and assert on an actually lit glyph pixel. Later source/CI checks passed; this is a test-fixture fix, not evidence that the 5×7 HUD looked acceptable on CRT (it did not, and was reverted).
- **Regression guard:** Keep WAD integrity, glyph post, anchor/origin and real-screen readability separate; a test pass cannot replace a physical quality check.

### E1M1 wall-art and performance lessons (**ongoing**)
- **Earlier failure:** EGA color-pair blending and dense texture conversion yielded rainbow confetti; a 5-patch Clean experiment and later 64-patch full Art redraw did not establish readable world graphics. Never claim "all texture names covered" means all wall surfaces are correct.
- **Successful direction:** Build #28 `DOOMTM.WAD` showed broad green/brown shapes and was a *physically observed visual improvement*. This is the basis for simple original DOOM material families in `DOOMTS.WAD` (`-tand -tex sim`).
- **Engineering limitation:** `tandydos/engine/i_vcga.c` optional four-row wall sampler (`-fastwalls`; SIM default) reduces some texture/lighting lookups but may swallow thin horizontal seams/steps. Measure an identical scene with `-nofastwalls`; the user reported Build #30 *felt faster*, but a precise hardware FPS gain has **not** been established.
- **Invariant:** Preserve Classic `DOOMT16.WAD`, Minimal `DOOMTM.WAD`, SIM `DOOMTS.WAD`, and available Clean/Art profiles for A/B. `-tand` is the short Tandy fast selector; `-tex sim` selects the profile, automatically enabling FastWalls; `-nofastwalls` disables it for comparison.

## 2026-11-29 — Game Boy 3D engine ideas adapted: optional Tandy flat walls (NEW; hardware not yet verified)

- **Source supplied by user:** Reddit developer describes a *different* Game Boy engine with raycasting over a 32×32 grid, per-cell floor/ceiling heights, thin walls, logarithmic projections, tile deduplication, and OFF/ON/FULL modes. Reported real-hardware average Game Boy FPS: ON 12; FULL 9; OFF 19. Game Boy Color: ON 28; FULL 22; OFF 30 (cap). These are **the Reddit author's results**, not Tandy metrics.
- **Applicable learning:** skip texture/lighting fetches when a wall face is just a shaded color; preserve geometric discontinuities and distant readability. Do NOT import their grid raycaster, VRAM HBlank/DMA schedule, ROM-bank format, or measured FPS as if they applied to Tandy.
- **Implementation:** `DOOM -tand -tex flat` is an alias for `-tex sim -walls off`, using **the identical SIM WAD and original DOOM BSP / sector geometry**. `DOOM -tand -tex sim -walls near` tests distance-dependent textured-near / flat-far drawing. Existing `DOOM -tand -tex sim` stays unchanged. Tandy-only: `r_data.c` classifies material colors ONCE while reading TEXTURE1; `r_draw.c` bypasses texture-column lookup/composition, skips projection texture-coordinate math for fully flat tiers and preserves original clipping; `i_vcga.c` writes solid RGBI scanline bytes with no colormap sampling. Doors, switches, exits, stairs, lights, computers, support, and masked midtextures remain textured. Texture/lighting modes are explicit; the original per-column and four-row samplers are still present.
- **Rationale / expected CPU win:** fewer per-pixel world texture reads, less WAD decompression/compositing and (for eligible full-flat columns) fewer fixed-point projection and reciprocal calculations. The solid mode still draws every output row and copies the framebuffer; fewer color variations do not eliminate video writes. Possible visual tradeoff: flat walls may lack navigational depth or material cues; **real 7 MHz V20 timedemo and CRT test are required**.
- **Regression/verification:** new `test_tandy_flatwalls.py` and DOSBox-X smoke tests cover command parsing, clipping paths and startup. They do not prove native frame rate or visual quality. Compare identical E1M1 viewpoints and demos with `-tex sim`, `-tex flat`, `-tex sim -walls near`. If stairs seem missing, use `-tex sim -nofastwalls` and check STEP/tier geometry; never alter the BSP merely to match a Game Boy raycaster.
- **Unimplemented ideas (do not claim complete):** table-driven logarithmic projections, HBlank/DMA transfer tricks, tile sharing, dynamic mipmap texture copies, user-initiated in-game mode cycling. Those need distinct hardware-specific studies and actual benchmarks.

## Game Boy research: full implementation inventory and next priorities

The source-based, line-item **[Game Boy 3D technique tracker](docs/GAMEBOY_3D_TECHNIQUE_TRACKER.md)** is mandatory reading before new Tandy renderer, framebuffer, projection, texture LOD or benchmark work. It distinguishes features actually in Build #40, partial analogues, unimplemented features and GB/GBC-specific mechanisms that should not be transplanted directly.

**Current status:** implemented: optional OFF-style solid walls (`-tex flat`), simplified SIM texture baseline and high-detail comparison, coarse per-material shading, basic distance-based flat-far LOD. Partial: skipping texture-coordinate math on eligible wall tiers and retaining original DOOM sector/step geometry. **Not yet implemented:** logarithmic projection LUTs, matching-column reuse, skipping solid framebuffer writes, precomputed multi-resolution texture assets, live mode cycling, hardware frame counter and specialized timing/data transfer techniques. HBlank DMA, original GB tile VRAM, MBC5 banking and double-speed CPU are nonportable without new Tandy-specific designs.

**Next priority:** measure and improve Tandy framebuffer writes/copies *before* more artwork simplification; then repeated-column/solid-span experiments, projection lookup tables, true texture LOD, and only then live mode switching. Isolate one optimization per comparison. The Build #40 fixed-cycle 96-tic emulator FPS was 58.947 SIM vs 58.947 flat at 30 columns and 55.081 SIM vs 56.000 flat at 60 columns; **not real V20 speed**. See the full tracker for physical acceptance criteria and all Game Boy techniques.

## Hangar weapons, pickups and corners

On the EX, plain `DOOM` selects SIM. For changes to SIM sprites, preserve each patch's dimensions and offsets, sector lighting, powerups, occlusion and the bottom of the view at row 128. Test the visible portion of a ready weapon with the HUD on screen. At pickup distance the medkit must show a cross with a horizontal bar, the vial must retain its blue body, and a floor stain must read separately from ammo.

Only marked pickup and debris frames within 160 map units of view depth use the 120-pixel horizontal sampler. Distant things and other actors use the ordinary sprite path. The pistol and shotgun use precomputed masked rows. Compare the same 96-tic Hangar and E1M7 routes when changing either path. Keep ordinary wall shading stable across BSP splits and retain the texture selector's landmark exceptions. The packaged-WAD and DOS framebuffer tests exercise these constraints. [Matched captures and timings](docs/TANDY_DOOM_BIBLE.md#hangar-readability-on-the-tandy)

## Project landmarks
- [Tandy DOOM Bible](docs/TANDY_DOOM_BIBLE.md): **authoritative** art direction, constraints, testing and acceptance.
- [Game Boy 3D technique tracker](docs/GAMEBOY_3D_TECHNIQUE_TRACKER.md): complete implemented/partial/outstanding/platform-specific inventory, priority queue and benchmark evidence.
- [Main README](README.md): public project overview and commands.
- [Generator](tandydos/tandy_art.py), [WAD preparation](tandydos/prepare.py), [clean experiment](tandydos/clean_textures.py).
- [Renderer](tandydos/engine/r_draw.c), [video](tandydos/engine/i_vcga.c), [map loader](tandydos/engine/p_setup.c), [WAD loader](tandydos/engine/w_wad.c).
- [Build](tandydos/build.py), [test suite](tandydos/tests), [CI](.github/workflows/dos-build.yml).

## Standing brief for successor AI agents
**Do not build a compromised VGA DOOM. Build a great deliberately minimal Tandy DOOM.** Keep DOOM's game identity, map flow and combat. Eliminate visual clutter and avoid fake texture fidelity. Prioritize visual legibility **in motion**, controls, stable frame pacing and measured speed on the physical EX. Before widening the scope, prove one texture and one rendering path look right on the CRT.
