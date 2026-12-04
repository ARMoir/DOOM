"""Solid RGBI art for the three monster families placed in shareware Hangar."""
import struct
from collections import Counter, defaultdict


ENEMY_FAMILIES = (b"POSS", b"SPOS", b"TROO")
ENEMY_TAG = b"TE01"


def enemy_ink(family, index):
    """Translate the pinned shareware VGA palette's material ramps to RGBI."""
    if index in (4, 168, 208, 224):
        return 15
    if 160 <= index < 168 or 209 <= index < 232 or 248 <= index <= 249:
        return 14 if index < 216 or 224 <= index <= 229 else 12
    if 16 <= index < 48 or 169 <= index < 192:
        return 12 if index < 24 or 169 <= index < 180 else 4
    if 48 <= index < 80:
        if family == b"TROO":
            if index <= 65:
                return 12
            if index <= 73:
                return 6
            return 8 if index <= 77 else 0
        if index <= 59:
            return 7
        if index <= 64:
            return 12
        return 6 if index <= 76 else 8
    if 80 <= index < 112:
        if index <= (92 if family == b"TROO" else 85):
            return 15
        if index <= 101:
            return 7
        return 8 if index <= 109 else 0
    if 112 <= index < 128:
        if family == b"SPOS":
            return 8 if index < 120 else 0
        return 2
    if 152 <= index < 160:
        return 2 if family == b"POSS" and index <= 155 else 8
    if 128 <= index < 152:
        return 7 if index <= 135 else 6
    if index in (1, 2) or 232 <= index <= 239:
        return 6 if family == b"TROO" else 0
    return 8 if index in (3, 5, 9, 10, 11) else 0


def build_enemy(name, original, vga, parser):
    """Keep every post and mask. Repack columns independently of EGA aliasing."""
    if vga is None or original[:8] != vga[:8]:
        raise ValueError(f"{name!r}: missing or mismatched VGA sprite geometry")
    width, height, left, top = struct.unpack_from("<hhhh", original)
    old, reference = parser(original), parser(vga)
    if old is None or reference is None or old[2].keys() != reference[2].keys():
        raise ValueError(f"{name!r}: EGA/VGA sprite masks differ")

    # Anchor 2x2 paint cells to the actor across poses. Keep transparent
    # samples out of each vote and preserve small bright features.
    family = name[:4]
    imp_eyes = family == b"TROO" and name[4:5] in b"ABCDEFG"
    inks = {}
    cells = defaultdict(Counter)
    for (x, y), (_, index) in reference[2].items():
        color = enemy_ink(family, index)
        if imp_eyes and y < height//4 and 176 <= index < 192:
            color = 12
        inks[x, y] = color
        cells[(x-left)//2, (y-top)//2][color] += 1
    dominant = {cell: counts.most_common(1)[0][0] for cell, counts in cells.items()}
    result = bytearray(original[:8] + bytes(4*width) + ENEMY_TAG)
    seen = {}
    for x in range(width):
        pos = struct.unpack_from("<I", original, 8+4*x)[0]
        column = bytearray()
        while original[pos] != 255:
            y0, length = original[pos:pos+2]
            column.extend((y0, length, 0))
            for y in range(y0, y0+length):
                ink = inks[x, y]
                if ink not in (12, 14, 15) and not (family == b"TROO" and ink == 4):
                    ink = dominant[(x-left)//2, (y-top)//2]
                column.append(17 * ink)
            column.append(0)
            pos += length+4
        column.append(255)
        key = bytes(column)
        if key not in seen:
            seen[key] = len(result)
            result.extend(key)
        struct.pack_into("<I", result, 8+4*x, seen[key])
    return bytes(result)
