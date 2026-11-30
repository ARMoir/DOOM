"""Compare native Tandy VRAM to the logical framebuffer during real DOS demos."""
import argparse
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
            assert samples[0] == samples[1], demo
            print(f"{demo}: 95 gameplay frames match the reference, both native banks and melt verified.")


if __name__ == "__main__":
    main()
