"""Compare native Tandy VRAM to the logical framebuffer during real DOS demos."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import hashlib
import io
from pathlib import Path
import shutil
import struct
import sys
import tempfile

PORT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORT))
import build
from smoke import run_demo
from prepare import wad_lumps
from tandy_art import e1m1_wall_texture_uses
from verify_sim_wad import textures
from test_tandy_flat import rgbnearest


def make_capture_overlay(temp, watcom):
    # Instrument a private copy. Release executables contain no capture code.
    build.ENGINE = temp / "engine"
    shutil.copytree(PORT / "engine", build.ENGINE)
    driver = build.ENGINE / "i_vcga.c"
    source = driver.read_text()
    _, lumps = wad_lumps((temp / "DOOMTS.WAD").read_bytes())
    texture_count = sum(1 for _ in textures(lumps))
    pos = source.index("void I_FinishUpdate(void)")
    source = source[:pos] + r"""
static void CaptureEnemyLight(void)
{
    FILE *file = fopen("ENLIGHT.BIN", "wb");
    uint16_t gamma = _g_gamma;
    int r, ink;
    if (!file) I_Error("Cannot create ENLIGHT.BIN");
    for (_g_gamma = 0; _g_gamma <= 5; ++_g_gamma)
    {
        I_ReloadPalette();
        for (r = -1; r < 34; ++r)
        {
            int row = r < 0 ? 12 : r;
            const uint8_t* light = I_TandyEnemyLight(fullcolormap + 256*row);
            for (ink = 0; ink < 256; ink += 17) fputc(light[ink], file);
        }
        /* Reloading gamma changes the bytes behind this same row pointer. */
        I_TandyEnemyLight(fullcolormap + 12*256);
    }
    fclose(file);
    _g_gamma = gamma;
    I_ReloadPalette();
}

static void CaptureFrame(const uint8_t __far* pixels, unsigned normal)
{
    static FILE *fp;
    unsigned header[2], bytes;
    if (!_g_timingdemo) return;
    if (!fp)
    {
        FILE *codes = fopen("CODES.BIN", "wb");
        int i;
        if (!codes) I_Error("Cannot create CODES.BIN");
        for (i = 0; i < TEXTURE_COUNT; ++i) fputc(R_TandyMaterialCode(i), codes);
        fclose(codes);
        CaptureEnemyLight();
        fp = fopen("FRAME.BIN", "wb");
    }
    if (!fp) I_Error("Cannot create FRAME.BIN");
    header[0] = (unsigned)_g_gametic;
    header[1] = normal | (drawStatusBar ? 2 : 0);
    _dos_write(fileno(fp), header, sizeof(header), &bytes);
    _dos_write(fileno(fp), pixels, 9600, &bytes);
    _dos_write(fileno(fp), videomemory, 8000, &bytes);
    _dos_write(fileno(fp), videomemory + 0x2000, 8000, &bytes);
}
""".replace("TEXTURE_COUNT", str(texture_count)) + source[pos:]
    for buffer, normal in (("_s_screen", 1), ("frontbuffer", 0)):
        call = f"I_DrawBuffer({buffer});"
        assert source.count(call) == 1
        source = source.replace(call, call + f"\n    CaptureFrame({buffer}, {normal});")
    driver.write_text(source)
    build.build("tandy", watcom, temp)
    (temp / "DOOMTGA.EXE").rename(temp / "DOOMTGA.OVL")


def check_frames(path):
    gameplay = {}
    melt_frames = 0
    previous = None
    record = struct.Struct("<HH9600s16000s")
    for tic, flags, pixels, banks in record.iter_unpack(path.read_bytes()):
        height = 160 if flags & 2 else 128
        scan = 0
        for y in range(height):
            row = pixels[60*y:60*(y+1)]
            expanded = bytearray()
            for a, b, c in zip(row[::3], row[1::3], row[2::3]):
                expanded.extend(((a >> 4) * 17, ((a << 4) & 255) | (b >> 4), (b & 15) * 17, c))
            for _ in range(2 if y % 4 == 0 else 1):
                off = 8000*(scan % 2) + 80*(scan // 2)
                assert banks[off:off+80] == expanded, (tic, flags, scan)
                scan += 1
        if previous and height == 128:
            for off in (6400, 14400):
                assert banks[off:off+1600] == previous[off:off+1600], (tic, "HUD")
        previous = banks
        if flags & 1:
            if 2 <= tic <= 96:
                assert tic not in gameplay, tic
                gameplay[tic] = hashlib.sha256(pixels + banks).digest()
        else:
            melt_frames += 1
    assert set(gameplay) == set(range(2, 97)) and melt_frames, (len(gameplay), melt_frames)
    return gameplay


def check_materials(temp):
    wad = (temp / "DOOMTS.WAD").read_bytes()
    order, lumps = wad_lumps(wad)
    names = [name for name, *_ in textures(lumps)]
    codes = dict(zip(names, (temp / "CODES.BIN").read_bytes(), strict=True))
    ordinary = {"BROWN96": 6, "BROWN144": 6, "STARG3": 2, "STARTAN1": 2, "STARTAN3": 2}
    for name in set(e1m1_wall_texture_uses(wad, order, lumps)) | {"SKY1", "SW2STRTN"}:
        assert codes[name] == ordinary.get(name, 0), (name, codes[name])
    expected = bytearray()
    for gamma in range(6):
        table = lumps[b"COLORMAP" if gamma == 0 else f"COLORMP{gamma}".encode()]
        for row in (12, *range(34)):
            expected.extend(rgbnearest(table[row*256+ink]) for ink in range(0, 256, 17))
    assert (temp / "ENLIGHT.BIN").read_bytes() == expected, "enemy sector/powerup/gamma lighting"


def scene_wad(wad, scene):
    """Stage the same shareware actors in the starting room of a temporary IWAD."""
    data = bytearray(wad)
    order, _ = wad_lumps(data)
    start = next(i for i, e in enumerate(order) if e[0].rstrip(b"\0") == b"E1M1")
    name, offset, size = order[start+1]
    assert name.rstrip(b"\0") == b"THINGS" and size % 8 == 0
    slots = [p for p in range(offset, offset+size, 8)
             if struct.unpack_from("<h", data, p+4)[0] in (2014, 2015)]
    things = {
        "weapon": ((2001,0,8),(2035,-40,132),(2007,30,125),(24,62,110)),
        "items": ((2014,-48,91),(2015,-20,98),(2012,17,97),(2008,49,92)),
        "zombie": ((3004,-8,108),), "shotgunner": ((9,-8,108),), "imp": ((3001,-8,108),),
        "fight": ((3004,-5,105),(9,20,119),(3001,-34,120)), "empty": (),
    }[scene]
    angle = 0 if scene in ("items", "weapon") else 6
    for p, (actor, dx, dy) in zip(slots[:len(things)], things, strict=True):
        struct.pack_into("<hhhbb", data, p, 1056+dx, -3616+dy, actor, angle, 7)
    demo = next(off for n,off,_ in order if n.rstrip(b"\0") == b"SIMDEMO")
    for tic in range(96):
        forward = 20 if scene == "weapon" and tic < 5 else 0
        if scene in ("items", "weapon"):
            buttons = 20 if scene == "weapon" and tic == 18 else int(39 <= tic < 78)
        else:
            buttons = int(35 <= tic < 90)
        struct.pack_into("<bbbB", data, demo+13+4*tic, forward, 0, 0, buttons)
    return data


def captured_view(frames, tic):
    for t, flags, view, _ in struct.iter_unpack("<HH9600s16000s", frames):
        if t == tic and flags & 1:
            return view
    raise AssertionError(f"Missing tic {tic}")


def captured_row(frames, tic, y):
    view = captured_view(frames, tic)
    return bytes(color for b in view[y*60:(y+1)*60] for color in (b >> 4, b & 15))


def check_enemy_view(scene, view, background):
    # Isolate the approaching actor above the pistol before the player fires.
    colors = Counter()
    fine_pairs = 0
    for y in range(4, 96):
        for x in range(8, 54, 2):
            offset = y*60 + x
            a, b = view[offset:offset+2]
            old_a, old_b = background[offset:offset+2]
            for pixel, old in ((a, old_a), (b, old_b)):
                if pixel != old:
                    assert pixel >> 4 == pixel & 15, (scene, x, y, pixel)
                    colors[pixel >> 4] += 1
            fine_pairs += a != b and a != old_a and b != old_b
    assert fine_pairs >= 30 and sum(colors.values()) >= 250, scene
    accents = {"zombie": {2: 12, 7: 60}, "shotgunner": {4: 80, 8: 100},
               "imp": {6: 120, 12: 20, 15: 20}}
    assert all(colors[ink] >= count for ink, count in accents[scene].items()), (scene, colors)


def check_sprite_scenes(temp, emulator):
    path = temp / "DOOMTS.WAD"
    wad = path.read_bytes()
    try:
        for scene in ("items", "weapon", "empty", "zombie", "shotgunner", "imp"):
            path.write_bytes(scene_wad(wad, scene))
            run_demo(emulator, temp, "tandy", "", "Tandy 16-color (fast) (auto)",
                     "Tandy PSG", quick=False, demo="simdemo")
            dump = temp / "FRAME.BIN"
            check_frames(dump)
            frames = dump.read_bytes()
            if scene == "weapon":
                # White-hot muzzle flash, then the wooden fore-end moves left in the pump.
                assert captured_row(frames, 50, 101)[59:63].count(15) >= 2
                assert captured_row(frames, 57, 101)[34:44].count(6) >= 7
            elif scene == "items":
                # A medkit at pickup distance must show both arms of the red cross.
                narrow, wide, lower = (captured_row(frames, 36, y)[65:80] for y in (104,108,114))
                assert wide.count(4) > narrow.count(4) == lower.count(4) >= 2
                assert wide[0] == wide[10] == 15
                assert captured_row(frames,36,124)[25:33].count(9) >= 4  # blue vial
            elif scene == "empty":
                background = captured_view(frames, 24)
            else:
                check_enemy_view(scene, captured_view(frames, 24), background)
        path.write_bytes(scene_wad(wad, "fight"))
        combat = []
        for switch in ("", "-refdraw"):
            run_demo(emulator, temp, "tandy", switch, "Tandy 16-color (fast) (auto)",
                     "Tandy PSG", quick=False, demo="simdemo")
            combat.append(check_frames(temp / "FRAME.BIN"))
        assert combat[0] == combat[1], "combat framebuffer/reference"
    finally:
        path.write_bytes(wad)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    for flag in ("watcom", "emulator", "game"):
        args.add_argument("--" + flag, type=Path, required=True)
    opts = args.parse_args()
    with tempfile.TemporaryDirectory(prefix="doom-frames-") as directory:
        temp = Path(directory)
        for name in ("DOOM.EXE", "DOOMTS.WAD"):
            shutil.copyfile(opts.game / name, temp / name)
        make_capture_overlay(temp, opts.watcom.resolve())
        for demo, options in (("simdemo", ""), ("demo3", "-hudcontrast")):
            samples = []
            for path_switch in ("", "-refdraw"):
                dump = temp / "FRAME.BIN"
                dump.unlink(missing_ok=True)
                log = io.StringIO()
                try:
                    with redirect_stdout(log):
                        run_demo(opts.emulator.resolve(), temp, "tandy", (options + " " + path_switch).strip(),
                                 "Tandy 16-color (fast) (auto)", "Tandy PSG", quick=demo == "demo3",
                                 demo=demo, expected_lines=("Tandy drawing: " + ("reference" if path_switch else "fast"),))
                except RuntimeError:
                    print(log.getvalue())
                    raise
                samples.append(check_frames(dump))
                check_materials(temp)
                if demo == "simdemo":
                    # Two perpendicular green faces where the fixed route turns.
                    corner = captured_row(dump.read_bytes(), 50, 60)
                    assert corner[32:40] == bytes([2]*4 + [10]*4)
            assert samples[0] == samples[1], demo
            print(f"{demo}: 95 gameplay frames match the reference, both native banks and melt verified.")
        check_sprite_scenes(temp, opts.emulator.resolve())
        print("Verified pickups, shotgun pump and three independently shaded close enemies in DOS.")


if __name__ == "__main__":
    main()
