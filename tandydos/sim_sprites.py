"""RGBI masters for SIM pickups, debris and player weapons. A dot is transparent."""
import struct

from tandy_art import raster_patch


# The HUD clips the bottom third of a ready weapon. Bring the rear notch,
# fingers and fore-end into the part of the original patch visible at rest.
PISTOL = """
.....0000.......
....08ff70......
....0f7780......
....0f77880.....
....0f77780.....
...00f777880....
...0f70007800...
..060788878c60..
.06c608880cc60..
.06cc60006ccc60.
066ccc666666c60.
0666cc666666660.
.06666088666660.
.06660888806660.
0666088888806660
0666088888806660
"""
RECOIL = """
......000.......
.....08770......
....0f77780.....
....0f78780.....
...0f7787880....
...078000780....
...088000880....
..06608888060...
.0c66600006660..
0cc6666866ccc60.
06666c66666ccc60
0666666606666660
0666660088066660
"""
SHOTGUN = """
.......0f0........
......0f780.......
......0f780.......
.....0f77880......
.....0f77880......
....066666880.....
...06cc6666800....
..06cc666688660...
..0cc6688888660...
..0666077888660...
.0666607788866c60.
.0cc6600000066c60.
066c66666666666660
066666666666666660
066660888888066660
"""
PUMP = """
..............0f0.
.............0f780
............0f7780
...........0f7780.
..........0f7780..
.........0f7780...
........0f7780....
.......066680.....
......0666680.....
.....06c66680.....
....06cc6680......
...0666668080.....
..06c66680880.....
.06666680880......
06666680880.......
0666600880........
"""
FLASH = """
.....e...e.....
.....ee.ee.....
..c..efefe..c..
...ceefffeec...
.eeefffffffeee.
...cefffffec...
....eefffee....
...ec.effe.ce..
......eee......
"""
VIAL = """
....ffff....
....8778....
....7bb7....
...077b90...
..0bffb990..
.0bffbb9990.
.0bbbb99910.
.0999999910.
..01111110..
"""
HELMET = """
....0000....
..0aaaa220..
.0aaa222220.
0aa222222220
0a2222222220
0f7777888880
.0000000000.
.0220..0220.
"""
KIT = """
....088880....
...07....80...
.077777777770.
0ffff44fffff70
0ffff44fffff70
0ff444444fff70
0ff444444fff70
0ffff44fffff70
0ffff44fffff70
.088888888880.
"""
STIM = """
..07777770..
.0fff44ff70.
.0f44444f70.
.0f44444f70.
.0fff44ff70.
.0777777770.
..00000000..
"""
CLIP = """
..0ee0.
.0ee60.
0ee660.
0777780
0788880
0788880
0788880
0888880
.00000.
"""
SHELLS = """
..000..000..
.0cc40.cc40.
.0cc40.cc40.
.0c440.c440.
.0c440.c440.
.0ee60.ee60.
.06660.6660.
"""
CRATE = """
.000000000000.
07777777777770
06666666666680
06eee6eee6ee80
06ee66ee66ee80
06666666666680
00888888888800
"""
ARMOR = """
00aa0....0aa00
0aaa200002aaa0
0aaa2222222aa0
022aaa22aaa220
.0222aaaa2220.
..0222222220..
..022aaaa220..
...08888880...
"""
BARREL = """
..08888880..
.07aaaaaa70.
07aa22222a70
088888888880
078222222280
078222222280
077777777780
078222222280
078222222280
.0888888880.
"""
DROPPED_GUN = """
..........0000000000000
........077777777777780
..000000888888888888880
.066666666600066660000.
06666660000...0000.....
066660.................
"""
BLOOD = """
.......44...........
....444444...44.....
..444c44444444444...
.444444444444444444.
....4444444..4444...
"""
MARINE = """
...............000....
..............06660...
...000...000002cc60...
..0888000aa222206660..
.08888882222222244000.
0888000088822244444440
.....44444444444..444.
"""
KEY = """
.0000000000.
0ffff7777780
0aaaaaaaa220
0aa002222220
0aa002222220
0aaaaaaaa220
.0000000000.
"""


def frames(prefix, letters):
    return [(prefix + c + "0").encode() for c in letters]


MASTERS = {}


def register(names, rows, remap=""):
    rows = rows.split()
    if len(set(map(len, rows))) != 1:
        raise ValueError("Unequal sprite row widths in " + str(names))
    table = dict(zip(remap[::2], remap[1::2], strict=True))
    pixels = tuple(tuple(None if c == "." else int(table.get(c, c), 16)
                         for c in row) for row in rows)
    for name in names:
        MASTERS[name] = pixels


register(frames("PISG", "A"), PISTOL)
register(frames("PISG", "BCD"), RECOIL)
register(frames("PISG", "E"), RECOIL, "c6")
register(frames("SHTG", "A"), SHOTGUN)
register(frames("SHTG", "BCD"), PUMP)
register(frames("PISF", "A") + frames("SHTF", "A"), FLASH)
register(frames("SHTF", "B"), FLASH, "ec")
register(frames("BON1", "AD"), VIAL)
register(frames("BON1", "BC"), VIAL, "7b")
register(frames("BON2", "AD"), HELMET)
register(frames("BON2", "BC"), HELMET, "fa")
register([b"STIMA0"], STIM)
register([b"MEDIA0"], KIT)
register([b"CLIPA0"], CLIP)
register([b"SHELA0"], SHELLS)
register([b"AMMOA0"], CRATE)
register([b"SBOXA0"], CRATE, "ec64")
register(frames("ARM1", "A"), ARMOR)
register(frames("ARM1", "B"), ARMOR, "af")
register(frames("ARM2", "A"), ARMOR, "a921")
register(frames("ARM2", "B"), ARMOR, "ab21")
register(frames("BAR1", "A"), BARREL)
register(frames("BAR1", "B"), BARREL, "ab")
register([b"SHOTA0"], DROPPED_GUN)
register([b"POL5A0"], BLOOD)
register([b"PLAYN0"], MARINE)
register([b"PLAYW0"], MARINE, "a824")
for prefix, colors in (("BKEY", "a921"), ("RKEY", "ac24"), ("YKEY", "ae26")):
    register(frames(prefix, "A"), KEY, colors)
    register(frames(prefix, "B"), KEY, colors + "7f")

HAND_FRAMES = frozenset(name for name in MASTERS if name[:4] in
                        (b"PISG", b"PISF", b"SHTG", b"SHTF"))


def hand_rows(patch, parser):
    """Pre-sample an anchored weapon at 120/320 by 160/200. Group equal rows."""
    width, height, pixels = parser(patch)
    rows = []
    for y in range((4 * height + 4) // 5):
        sy = min(height - 1, (2*y + 1)*5//8)
        row = []
        for x in range((3 * width + 7) // 8):
            sx = min(width - 1, (2*x + 1)*4//3)
            pixel = pixels.get((sx, sy))
            row.append(pixel[1] if pixel is not None else None)
        rows.append(row)
    program = bytearray()
    first = 0
    while first < len(rows):
        row = rows[first]
        end = first + 1
        while end < len(rows) and rows[end] == row:
            end += 1
        x = 0
        while x < len(row):
            if row[x] is None:
                x += 1
                continue
            left = x
            while x < len(row) and row[x] is not None:
                x += 1
            start, stop = left//2, (x+1)//2
            program.extend((start, first, end-first, stop-start,
                            0x0f if left & 1 else 0xff, 0xf0 if x & 1 else 0xff))
            for i in range(start*2, stop*2):
                program.append(row[i] if left <= i < x else 0)
        first = end
    return program


def build_sprite(name, original, source, parser):
    master = MASTERS[name]

    def sample(x, y):
        return master[y*len(master)//64][x*len(master[0])//64]

    patch = raster_patch(original, sample, source, parser)
    width = struct.unpack_from("<H", patch)[0]
    head = 8 + 4*width
    result = bytearray(patch[:head])
    if name in HAND_FRAMES:
        program = hand_rows(patch, parser)
        result.extend(b"TH01" + struct.pack("<H", len(program)) + program)
    else:
        result.extend(b"TI01")
    # Standard offsets still index ordinary posts. EGA shares identical columns.
    columns = struct.unpack_from("<%dI" % width, patch, 8) + (len(patch),)
    seen = {}
    for x, (start, stop) in enumerate(zip(columns, columns[1:])):
        column = patch[start:stop]
        if column not in seen:
            seen[column] = len(result)
            result.extend(column)
        struct.pack_into("<I", result, 8+4*x, seen[column])
    return bytes(result)
