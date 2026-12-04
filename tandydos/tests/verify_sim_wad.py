"""Check the finished SIM IWAD against the Classic shareware data."""
from pathlib import Path
from collections import Counter
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare import parse_patch_pixels, wad_lumps
from sim_episode import INTERMISSION_WORDS, MENU_TEXT_NAMES
from tandy_art import e1m1_wall_texture_uses
from sim_sprites import HAND_FRAMES, MASTERS
from sim_enemies import ENEMY_FAMILIES, ENEMY_TAG


def textures(lumps):
    names = lumps[b"PNAMES"]
    table = lumps[b"TEXTURE1"]
    for (offset,) in struct.iter_unpack("<I", table[4:4+4*struct.unpack_from("<I",table)[0]]):
        name, width, height, count = struct.unpack_from("<8shhh", table, offset)
        parts = []
        for ox, oy, index in struct.iter_unpack("<hhh", table[offset+14:offset+14+6*count]):
            parts.append((ox, oy, names[4+8*index:12+8*index].rstrip(b"\0")))
        yield name.rstrip(b"\0").decode(), width, height, parts


def verify_hand(blob):
    width, height, pixels = parse_patch_pixels(blob)
    head = 8 + 4*width
    marker, size = struct.unpack_from("<4sH", blob, head)
    assert marker == b"TH01"
    pos, end = head+6, head+6+size
    assert end == struct.unpack_from("<I", blob, 8)[0]
    painted = {}
    while pos < end:
        x, y, repeat, n, lm, rm = blob[pos:pos+6]
        assert repeat and n and lm in (15,255) and rm in (240,255)
        pos += 6
        for i, color in enumerate(blob[pos:pos+2*n]):
            if (i == 0 and lm == 15) or (i == 2*n-1 and rm == 240):
                continue
            for j in range(y,y+repeat):
                point = (2*x+i,j)
                assert point not in painted
                painted[point] = color
        pos += 2*n
    assert pos == end
    expected = {}
    for y in range((height*4+4)//5):
        for x in range((width*3+7)//8):
            src = (min(width-1,(x*8+4)//3), min(height-1,(y*10+5)//8))
            if src in pixels:
                expected[x,y] = pixels[src][1]
    assert painted and painted == expected


def verify(directory):
    classic = (directory / "DOOMT16.WAD").read_bytes()
    sim = (directory / "DOOMTS.WAD").read_bytes()
    old_order, original = wad_lumps(classic)
    new_order, changed = wad_lumps(sim)
    targeted = set(e1m1_wall_texture_uses(classic, old_order, original))
    assert len(targeted) == 32
    targeted.update(("SW2STRTN", "SKY1"))
    assert changed[b"PNAMES"][4:len(original[b"PNAMES"])] == original[b"PNAMES"][4:]
    in_sprites = False
    sprites = set()
    enemies = Counter()
    for (name, a, size), (same, b, other_size) in zip(old_order, new_order, strict=False):
        assert name == same
        key = name.rstrip(b"\0")
        if key == b"S_START": in_sprites = True
        if key == b"S_END": in_sprites = False
        if in_sprites and key in MASTERS:
            old, new = classic[a:a+size], sim[b:b+other_size]
            assert old[:8] == new[:8] and old != new and parse_patch_pixels(new)[2], key
            if key in HAND_FRAMES:
                verify_hand(new)
            else:
                head = 8 + 4*struct.unpack_from("<H",new)[0]
                assert new[head:head+4] == b"TI01" and struct.unpack_from("<I",new,8)[0] == head+4
            sprites.add(key)
            continue
        if in_sprites and key[:4] in ENEMY_FAMILIES:
            old, new = classic[a:a+size], sim[b:b+other_size]
            assert old[:8] == new[:8], key
            width, height, pixels = parse_patch_pixels(new)
            assert width > 0 and height > 0 and pixels.keys() == parse_patch_pixels(old)[2].keys(), key
            head = 8 + 4*width
            assert new[head:head+4] == ENEMY_TAG and struct.unpack_from("<I", new, 8)[0] == head+4, key
            assert all(color >> 4 == color & 15 for _, color in pixels.values()), key
            enemies[key[:4]] += 1
            continue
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
    assert sprites == set(MASTERS)
    assert enemies == {b"POSS": 49, b"SPOS": 49, b"TROO": 53}, enemies
    print(f"Verified 32 Hangar wall IDs, activated switch, sky, all wall masks and 128-row reads. "
          f"{len(sprites)} weapon and item frames retain their anchors. "
          f"All {sum(enemies.values())} enemy patches keep their dimensions, origins and opaque masks.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
