# The Tandy DOOM Bible

**Status:** Project charter and acceptance criteria for human developers and AI agents.  
**Target:** Real Tandy 1000 EX, 640 KB, ~7 MHz NEC V20, real-mode DOS, 16-color RGBI, Tandy PSG.  
**Agent entry point:** [AGENTS.md](../AGENTS.md).  
**Slogan: LESS TEXTURE. MORE DOOM. FASTER ON REAL TANDY HARDWARE.**

## 1 — Mission

**Make a version of DOOM that the Tandy can dominate, rather than squeeze 1993 VGA texture density into hardware that cannot express it.** The goal is a deliberately sparse, readable, coherent, atmospheric game with DOOM's familiar level layouts and mechanics, not a graphical-tech-demo or a Wolfenstein clone.

The uploaded low-complexity FPS demonstration is the *level of abstraction* to aspire to, not an asset or engine to copy. The original DOOM game's **gameplay, atmosphere and signposting matter far more than microscopic decoration**.

Priorities, highest first:
1. Correct gameplay and immediately responsive controls.
2. Readability of geometry, enemies, pickups and interactive cues **while moving**.
3. Consistent speed and input-to-frame latency on the physical ~7 MHz V20.
4. Strong DOOM identity and purposeful 16-color industrial art.
5. Pixel-level resemblance to original VGA/EGA artwork (least important).

## 2 — The DOOM identity contract

The simplification is successful ONLY if players still recognize:

| DOOM feature | Non-negotiable meaning |
| --- | --- |
| E1M1 and later levels | Real map layouts, stairs, rooms, corners, progression and secrets |
| Doors, lifts, switches, exits | Strong frames, central seams, special exit/activation cues |
| Locked/keyed progression | Unique keys/locks easily differentiated from normal doors |
| UAC computer/tech panels | One to three bold screen blocks, recognizable machine silhouette |
| Hazardous nukage | Green/toxic identity distinct from walkable floors |
| Brown, gray, green, metal walls | Distinct materials; no universal green texture replacement |
| Enemies and weapon fire | Silhouettes, actions and feedback recognized instantly |
| Pistol/shotgun and other guns | Dark central gun shape, a few light metallic edges, readable animation |
| Medkits, ammo, armor | Immediately readable shapes and color, even at low effective resolution |
| HUD | Large legible health/ammo/armor/status numbers and recognizable DOOM face |
| Light/dark/depth | Clear spatial mood, readable room boundaries |

**Simplify representation, never remove gameplay meaning.**

## 3 — Art direction: radical simplicity, still DOOM

- **Silhouette first.** At the game's effective 30-column fast-mode detail, objects must be recognizable before internal detailing is visible.
- **A wall is a shape, not a noise field.** Prefer one to four large geometric forms per texture; never rely on tiny scratches, speckles, or dense checkerboarding.
- **Color budget:** Prefer two to four dominant RGBI colors per wall material, with at most one or two small accents. This is an art goal, not a hard file limit.
- **Strong silhouettes and thick edges.** Use clearly separated dark joints, light rim edges and broad planes.
- **Hierarchy:** Ordinary walls/floors are QUIET, while doors, exit signs, switches, enemies, pickups and danger cues are LOUD.
- **Materials remain distinct:** Gray steel, deep green UAC plates, brown brick, dark voids, poison green, selective yellow/red hazard cues.
- **Avoid:** rainbow static, noisy repeated stripes, accidental grid/checkerboard, small alternating RGBI nibble patterns, busy EGA dithering, generic random pixel textures.
- **Prioritize the CRT.** Art that looks good zoomed in on a desktop but becomes color static at 30 or 60 projected columns is a failure.

### Suggested hardware RGBI roles

| Role | RGBI colors (hardware indices) |
| --- | --- |
| Dark line/seam | black 0, dark gray 8 |
| Gray industrial body | grays 7/8, white 15 sparingly |
| Green tech body | dark green 2, bright green 10 for indicators |
| Brown industrial body | brown 6, dark gray 8, yellow 14 sparingly |
| Screens/active machinery | black 0 with green 10 or cyan 11 selectively |
| Door/exit/danger accents | yellow 14 or red 4/12, not everywhere |
| Nukage | green 2/10 with a clean high-contrast boundary |
| Health/armor | white/red 15/12, green 2/10, blue 1/9 |

**Crucial renderer caveat:** a texture's source byte can be an **8-bit EGA color-pair index**, not the final Tandy 4-bit color. Verify the source-pixel → light COLORMAP → packed RGBI nibble → framebuffer path. Global colormap averaging previously destroyed contrast. Do NOT blindly write a desired RGBI nibble into arbitrary source patch pixels.

## 4 — Asset budgets and concrete designs

| Element | Minimal Tandy design | Preserve |
| --- | --- | --- |
| Main tech wall | 1–2 broad slabs, one heavy black join, one pale edge | DOOM UAC techbase |
| Brown/gray wall | 2–3 huge blocks with staggered joints | Material/room distinction |
| Computer bank | 1–3 large colored monitor rectangles with thick frame | UAC computers |
| Ordinary door | Large metal halves, dark center seam | Opens, not decorative |
| Exit door | Thick frame, bold unique sign/light | Important exit |
| Support/trim | Dark post or heavy gray pillar | Depth and landmarks |
| Hazard | Clear green toxic plane and contrasting boundary | Dangerous vs safe |
| Floor/ceiling | Mostly solid; no checkerboard wallpaper | Space and level changes |
| Pistol | Dark muzzle/slide + 1–2 metal highlights and broad glove | DOOM weapon identity |
| Shotgun | Larger barrel/pump silhouette; clearly different | DOOM weapon identity |
| Medkit | Simple case with prominent red cross | Health identity |
| Armor | Broad green or blue chest/helmet shape | Armor grade and pickup |
| Enemies | Distinct body/head proportions and clear attacks | Threat recognition |
| HUD | Keep proven readable face and numbers | Always legible |

Wolfenstein 3D is a **readability and big-shape reference only**, not a source of art we may freely bundle. Prefer new, original artwork.

## 5 — Art must also help the CPU (but only if measured)

**Simpler-looking texture pixels do not automatically make the game faster.** If the engine still computes the same columns and shade lookups, CPU use may be unchanged.

Consider reversible optimizations only after confirming clean visuals:
- Solid-shaded wall spans with a few thick bands instead of sampling elaborate textures for every output pixel.
- Lower internal projection column count if controls, geometry and enemies remain clear.
- Less fixed-point math, fewer texture lookups, fewer cache misses, less banked framebuffer copying.
- Fewer costly effects / unnecessary PSG updates, better keyboard queue and frame pacing.

Name the actual CPU operation removed and measure it. The fast 30-column mode might become the final preferred style; 60-column “high” is not automatically a better player experience.

**No invented performance claims.** DOSBox-X timedemo is a regression check, NOT a reliable 7 MHz V20 FPS measurement. Benchmark the same scene on the real EX using a physical timedemo and record responsiveness, startup and sound separately.

## 6 — Mandatory engineering and WAD-format safeguards

- User launches one DOOM.EXE. Tandy video uses native 160×200 16-color hardware with a lower-resolution internal framebuffer; keep the working fullscreen scanline conversion.
- Fast: `DOOM -tandy` (30 projected columns). Detailed: `DOOM -tandyhi` (60 projected columns).
- Preserve **Classic**: `DOOMT16.WAD`, **Clean**: `DOOMTC.WAD`, **Art**: `DOOMTA.WAD`. Art changes go in opt-in `-textures art` until physical tests justify making them standard.
- Preserve improved title screen, HUD, launcher, PSG effects and gameplay logic while experimenting.
- WAD layouts are **Doom8088-specific compact formats**: E1M1 SIDEDEFS 7 bytes, compact TEXTURE1; inspect `tandydos/engine/p_setup.c` and `r_data.c`.
- Validate modified patch posts, column offsets, dimensions, sprite anchors, lump ordering, lighting lookup indices, memory use, DOS 8086 compatibility, and game starts.
- The earlier repetitive 16-step PSG music is opt-in; do not turn it back on by default.
- Do not add features that risk keyboard response. DOOM is a fast-action game, not a slideshow.
- No unauthorized third-party Wolfenstein artwork redistribution.

## 7 — Mandatory iterative workflow

1. **Baseline:** Film current Classic and Art at a repeatable E1M1 viewpoint; compare both fast and high detail.
2. **Diagnostic before new art:** Render a truly solid wall in known, high-contrast RGBI colors with a black seam. If it still appears as rainbow stripes, STOP — debug colormap, texture column addressing and framebuffer packing.
3. **Single vertical slice:** One green UAC wall with one very broad panel/seam; next one door, one computer/switch, and one hazard.
4. **Readability test:** Verify each object at the effective screen resolution **in motion**, not as an idealized source texture.
5. **Runtime benchmark:** If performance is the goal, try an optional cheap *solid-shaded wall drawing* path with fewer texture samples; compare real hardware timedemo and input.
6. **Only then expand:** Once one wall and one door work on the physical CRT, scale to brown/gray materials and further E1M1 assets. Do not rewrite 36 textures at once again.
7. **Document evidence:** What changed? Which assets/paths? How do you revert? Unit/CI status? Physical EX validation? Any actual FPS difference?

## 8 — Acceptance gates (NOT just CI)

- [ ] Map/doors/enemies/weapons/pickups/level flow still work.
- [ ] Floors, walls, weapon silhouettes and interactive signs are recognizable while moving.
- [ ] No unintentional dithering, rainbow confetti, garbled HUD or broken geometry.
- [ ] Movement/turning input is responsive on the actual EX, not merely DOSBox.
- [ ] Sound is not distracting or repetitive; effects remain distinct.
- [ ] Comparable hardware timedemo and real-machine subjective feedback recorded for speed changes.
- [ ] No conventional-memory/8086 errors, WAD corruption or Classic regressions.
- [ ] Source/unit tests and DOSBox-X smoke tests pass.
- [ ] Clearly label **source-level**, **emulator**, and **hardware** verification separately.

**The full visual goal cannot be marked complete without a physical CRT test.**

## 9 — Lessons that future AI must not forget

- **Good:** The custom title screen and HUD were noticeably better than Doom8088 in the user's real-hardware comparisons.
- **Bad:** Global EGA/VGA color averaging and colormap reconstruction made world surfaces flattened or noisy, not attractive.
- **Bad:** The “Clean” experiment changed ~285 pixels across 5 patches; the user barely saw any wall improvement.
- **Bad:** Even redesigning 64 patches that cover all 32 E1M1-referenced texture names did not itself prove that the world was visually compelling. Coverage is not quality.
- **Good:** Replacing the intentional checkerboard floor/ceiling dithering with stable solid RGBI colors reduced clutter.
- **Needs work:** 7 MHz V20 movement latency, busy walls and repetitive sound affect playability more than impressive title art.
- **Reference direction:** An intentionally ultra-simple FPS video demonstrated that sparse geometry and clear wall planes can look strikingly DOOM-like. Match its degree of simplicity, not its specific art.

## 10 — AI/PR reporting contract

Every graphics or performance change should report:

**Problem → Hypothesis → Minimal/reversible patch → Actual assets/code touched → Measurable expected result → Automated test outcome → Real EX test outcome (or NOT TESTED) → Regression/revert procedure.**

If a change merely paints the same number of pixels differently, do not call it an optimization. If screenshots look wrong even with solid test textures, fix the rendering path instead of producing more WAD art.

**Final question for every change:** *Does this make the game more clearly DOOM and more responsive on a real Tandy, or just add technical complexity?*

## E1M1 full-level SIM profile and shorthand

SIM bakes the 32 Hangar wall textures, the sky and the activated switch
into individual column patches. Paint the complete texture so layers,
lights and signs retain their scale. Check the union of masked posts
against the original texture before shipping.

The Classic HUD is the default. The separate `-hudcontrast` option
uses the original digit silhouettes in amber and four labels at native
pixel size. The menus and intermission use outlined original lettering.
Use `BENCH SIM` to time both wall samplers on the same Hangar route.

On a detected Tandy, **`DOOM`** selects shaded SIM walls and the fast renderer.
For fully textured SIM walls use **`DOOM -tand -tex sim`** (aliases for
`-tandy -textures sim`). The existing four-row wall sampler is enabled
by default for `sim`, but `-nofastwalls` makes an A/B comparison.
This is a combined engineering milestone, **not proof of quality or
speed on a real 7 MHz V20**. Future AI should inspect the CRT output,
measure in both modes, and fix regressions without overwriting Classic.

## Original Tandy inverted-T keyboard keys

The EX/SX original inverted-T cursor keys use different raw IRQ1 make
scancodes than the IBM keypad: up `29h`, left `2Bh`, down `4Ah`,
right `4Eh`. Break codes add `80h`. In `i_system.c`, recognize
these on genuine Tandy hardware *in addition to* XT keypad codes;
map both press and release to existing DOOM directional events.
Do not change PC/XT grave/backslash behavior or input responsiveness.
Test on original EX keyboard in menus, automap and in-game, especially
key releases to avoid stuck movement. Emulator smoke cannot prove this.

## Real CRT feedback: restore Classic HUD and outline words

After Build #33, photos showed SIM's replacement HUD removed readable
DOOM status labels and corrupted the numeral style. Also the menu and
intermission word-art was uniformly yellow and lacked separation from
colorful backgrounds. The revised SIM profile MUST preserve original
STBAR and ST* HUD font/face/key assets untouched. It adds a black outline
to the original menu/intermission word-art while retaining original ink,
position and transparent background. Keep the speed and world artwork;
never call CRT readability verified based solely on emulator tests.

## Stair-riser regression and gray-wall contrast (hardware feedback)

Do not classify `STEP...` E1M1 textures as interactive `switch` art.
Stairs need a continuous bright lip, an unambiguous gray vertical riser
and a dark boundary visible on CRT. Preserve actual level geometry;
do not substitute a switch/button pattern for stair-step masonry.
Gray stone walls should contrast with gray floor/ceiling through broad
seams and shade bands, not high-frequency pixels. Compare `-tex sim`
with `-tex sim -nofastwalls`: the four-row wall sampler may suppress
short horizontal features. A screenshot does not by itself prove a
missing BSP face; investigate map/texture paths if both modes fail.

## Game Boy 3D research adaptation (2026-11-29)

User-supplied Reddit developer report: their original Game Boy 3D raycaster
renders 32x32 cell maps with variable floor/ceiling heights and thin walls,
uses log lookup projection, tiles for shared flat regions, and HBlank/VBlank
copy constraints; texture modes OFF/ON/FULL averaged 19/12/9 FPS on Game
Boy, with Game Boy Color 30/28/22 FPS (30 cap). These are **the developer's
reported hardware figures**, not measured on this V20 or DOOM.

**Transferable now:** bypass per-pixel texture fetches for plain wall
segments; distance-based detail (flat far, textured near); never remove
DOOM's sector height discontinuities and meaningful step/lintel/door cues.
**Not portable as-is:** GB 32x32 grid raycasting (DOOM uses BSP and
arbitrary linedef angles), ROM bank artwork, tile sharing, HBlank/DMA
and double-speed CPU. Logarithmic projection and framebuffer reuse are
possible *future* experiments requiring performance tests.

The default fast Tandy controls are equivalent to `DOOM -tand -tex flat`, flat-shaded SIM
with original geometry, and `DOOM -tand -tex sim -walls near` draws
simplified near walls with distant flat materials. Preserve doors,
switches, exits, computers, stair risers, supports and masked tiers as
textured. Keep `DOOM -tand -tex sim` as baseline and compare using a
real EX timedemo and CRT. The engine must not claim handheld FPS numbers.

## Full research inventory and outstanding experiments

Read the [Game Boy 3D technique tracker](GAMEBOY_3D_TECHNIQUE_TRACKER.md)
for a source-grounded inventory of every technique in the user-supplied
writeup, exact Build #40 status, emulator benchmark figures, V20 acceptance
criteria and an ordered next-work list. Do not treat Game Boy DMA, HBlank,
ROM banking, tile-pointers or an event-grid raycaster as drop-in Tandy
features. Do not claim their FPS from a Tandy DOSBox emulator.

## Hangar readability on the Tandy

The fast world still projects 30 columns. Weapons and nearby pickups can use all 120 packed RGBI pixels across the view before it expands to the native 160-pixel display. This gives the pistol a visible slide and glove, the shotgun a wooden pump, the medkit a red cross, and loose shells two separate red cases. Barrels, dead marines and blood pools have their own shapes. The 42 revised frames share the original episode's sprite IDs, dimensions, anchors and lighting. No level edits ship in the WAD.

Both Tandy overlays recognize these frames in `DOOMTS.WAD`. Fuzz uses ordinary masked posts. World objects retain the original drawseg depth and floor/ceiling clips. Near-item detail extends to 160 map units of view depth. Distant objects use the coarse column drawer. Plain walls use their original linedef direction and sector light, so turning the player or splitting a wall in the BSP keeps the corner in the same place. The renderer continues to texture door frames, stairs, switches, lights, computers and hazard edges.

[Matched native RGBI captures](images/tandy-hangar-readability.png) show the same Hangar turn and two repeatable pickup/weapon scenes. Only the two test copies reposition objects.

| DOSBox-X at 3,000 fixed cycles, 8086, no EMS/XMS | Build 42, full run | Updated SIM, full run | Build 42, after entry | Updated SIM, after entry |
| --- | ---: | ---: | ---: | ---: |
| Hangar, 96 tics | 14.117 FPS | 13.941 FPS | 17.500 FPS | 17.227 FPS |
| E1M7, first 96 tics of DEMO3 | 15.924 FPS | 15.342 FPS | 20.151 FPS | 19.331 FPS |

Full-run figures include level entry. The post-entry window contains 95 gameplay frames. The physical EX's supplied Classic logs report 1.610 FPS after entry at fast detail and 0.920 at full detail on DEMO3. To measure this SIM build on the hardware, run `BENCH FPS` and compare the `Play` lines in `DRAWNEW.LOG` and `DRAWREF.LOG`. Both passes stop after 96 tics.

## Reading enemies in Hangar

Build 43's enemy sprites used alternating RGBI colors for skin, uniforms and shadows. On the EX these became upright stripes across a moving enemy. SIM now assigns the original shareware poses solid materials. The rifleman's green hair and gray rifle, the shotgunner's dark armor, and the imp's bright shoulder spikes and eyes help distinguish them as they turn. The 151 patch replacements retain each original opaque pixel, rotation, anchor and animation. [Compare all three enemies at the same demo tics](images/tandy-hangar-enemies.png).

Within 96 map units of view depth the fast renderer samples these actors at 60 columns across the screen, or one packed byte per sample. Farther actors use the ordinary 30-column sampler. Lighting comes from the current sector, powerup or full-bright row. Only the 16 enemy inks are collapsed to solid RGBI when that row changes. Compared with Build 43, the SIM WAD grows by 39,721 disk bytes and the fast DOS binary reported 496 fewer bytes available to the game zone in the Windows DOSBox-X run.

| DOSBox-X, 3,000 fixed cycles, 8086, Tandy PSG | Build 43 after entry | Build 44 after entry |
| --- | ---: | ---: |
| Hangar, standard route | 17.227 FPS | 17.227 FPS |
| E1M7, first 96 tics of DEMO3 | 19.331 FPS | 19.331 FPS |
| Hangar, staged three-enemy fight | 12.988 FPS | 12.739 FPS |

Each post-entry result covers 95 frames. The full 96-tic combat run took 304 and 309 timer tics respectively. The fight fixture places all three monsters at the entrance and holds the player's position with the pistol firing from tic 35. The table uses paired Windows emulator runs. A separate Linux DOSBox-X run reproduced both standard post-entry results and measured the fight at 12.887 and 12.690 FPS. On the EX, run `DOOM`, watch a soldier turn and raise his weapon against a dark wall, then compare the fixed Hangar route with `BENCH FPS`. The EX frame rate for this build is still unmeasured.
