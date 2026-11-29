"""Check the finished SIM IWAD against the Classic shareware data."""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare import parse_patch_pixels, wad_lumps
from sim_episode import INTERMISSION_WORDS, MENU_TEXT_NAMES
from tandy_art import e1m1_wall_texture_uses


def textures(lumps):
    names = lumps[b"PNAMES"]
    table = lumps[b"TEXTURE1"]
    for (offset,) in struct.iter_unpack("<I", table[4:4+4*struct.unpack_from("<I",table)[0]]):
        name, width, height, count = struct.unpack_from("<8shhh", table, offset)
        parts = []
        for ox, oy, index in struct.iter_unpack("<hhh", table[offset+14:offset+14+6*count]):
            parts.append((ox, oy, names[4+8*index:12+8*index].rstrip(b"\0")))
        yield name.rstrip(b"\0").decode(), width, height, parts


def verify(directory):
    classic = (directory / "DOOMT16.WAD").read_bytes()
    sim = (directory / "DOOMTS.WAD").read_bytes()
    old_order, original = wad_lumps(classic)
    new_order, changed = wad_lumps(sim)
    targeted = set(e1m1_wall_texture_uses(classic, old_order, original))
    assert len(targeted) == 32
    targeted.update(("SW2STRTN", "SKY1"))
    assert changed[b"PNAMES"][4:len(original[b"PNAMES"])] == original[b"PNAMES"][4:]
    for (name, a, size), (same, b, other_size) in zip(old_order, new_order, strict=False):
        assert name == same
        key = name.rstrip(b"\0")
        if key in (b"TEXTURE1",b"PNAMES",*MENU_TEXT_NAMES,*INTERMISSION_WORDS) or key.startswith(b"WILV0"):
            continue
        assert classic[a:a+size] == sim[b:b+other_size], key
    assert len(new_order) > len(old_order)
    assert {n.rstrip(b"\0") for n,_,_ in new_order[len(old_order):]} >= {
        b"SIMBAR", b"SIMDEMO", *(("SIMNUM%d" % i).encode() for i in range(10))}

    seen = set()
    cached = {}
    for old, new in zip(textures(original), textures(changed), strict=True):
        name, width, height, parts = old
        assert old[:3] == new[:3], name
        if name not in targeted:
            assert old == new, name
            continue
        seen.add(name)
        [(ox, oy, key)] = new[3]
        assert (ox, oy) == (0, 0)
        blob = changed[key]
        w, h, pixels = parse_patch_pixels(blob)
        assert (w, h) == (width, height)
        coverage = set()
        for ox, oy, original_key in parts:
            if original_key not in cached:
                cached[original_key] = list(parse_patch_pixels(original[original_key])[2])
            coverage.update((x+ox,y+oy) for x,y in cached[original_key]
                            if 0 <= x+ox < width and 0 <= y+oy < height)
        assert pixels.keys() == coverage, name
        # Check the entire 7-bit sampler domain for every physical column,
        # including the slopes that wrap beyond short risers and sign posts.
        for x in range(width):
            pos = struct.unpack_from("<I", blob, 8+x*4)[0]
            start = pos-128 if key.startswith(b"SIMC") else pos+3
            assert 8+4*width <= start <= len(blob)-128, (name,x)
            for y in range(128):
                pixel = pixels.get((x,y % height))
                if pixel is not None:
                    assert blob[start+y] == pixel[1], (name,x,y)
    assert seen == targeted
    print("Verified 32 Hangar wall IDs, activated switch, sky, all opacity masks and 128-row reads.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
