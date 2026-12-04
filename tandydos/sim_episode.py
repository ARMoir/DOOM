"""E1M1 SIM: simplified original DOOM walls, original HUD, outlined word-art.

Pure offline WAD transformation. Leaves source maps, game logic, COLORMAP,
title, STBAR, face/keys and digits intact. This mode builds
from Classic, not from the noisy prior Art experiment.
"""
import struct
from tandy_art import e1m1_wall_texture_uses, source_codes
from minimal_art import minimal_pixel
from sim_walls import bake_walls
from sim_sprites import MASTERS, build_sprite
from sim_enemies import ENEMY_FAMILIES, build_enemy

# Tiny 5x7 bitmap font; original designs, not borrowed game graphics.
FONT = {
"0":("01110","10001","10011","10101","11001","10001","01110"),
"1":("00100","01100","00100","00100","00100","00100","01110"),
"2":("01110","10001","00001","00010","00100","01000","11111"),
"3":("11110","00001","00001","01110","00001","00001","11110"),
"4":("00010","00110","01010","10010","11111","00010","00010"),
"5":("11111","10000","11110","00001","00001","10001","01110"),
"6":("00110","01000","10000","11110","10001","10001","01110"),
"7":("11111","00001","00010","00100","01000","01000","01000"),
"8":("01110","10001","10001","01110","10001","10001","01110"),
"9":("01110","10001","10001","01111","00001","00010","11100"),
"A":("01110","10001","10001","11111","10001","10001","10001"),
"B":("11110","10001","10001","11110","10001","10001","11110"),
"C":("01111","10000","10000","10000","10000","10000","01111"),
"D":("11110","10001","10001","10001","10001","10001","11110"),
"E":("11111","10000","10000","11110","10000","10000","11111"),
"F":("11111","10000","10000","11110","10000","10000","10000"),
"G":("01111","10000","10000","10111","10001","10001","01111"),
"H":("10001","10001","10001","11111","10001","10001","10001"),
"I":("01110","00100","00100","00100","00100","00100","01110"),
"J":("00111","00010","00010","00010","10010","10010","01100"),
"K":("10001","10010","10100","11000","10100","10010","10001"),
"L":("10000","10000","10000","10000","10000","10000","11111"),
"M":("10001","11011","10101","10101","10001","10001","10001"),
"N":("10001","11001","10101","10011","10001","10001","10001"),
"O":("01110","10001","10001","10001","10001","10001","01110"),
"P":("11110","10001","10001","11110","10000","10000","10000"),
"Q":("01110","10001","10001","10001","10101","10010","01101"),
"R":("11110","10001","10001","11110","10100","10010","10001"),
"S":("01111","10000","10000","01110","00001","00001","11110"),
"T":("11111","00100","00100","00100","00100","00100","00100"),
"U":("10001","10001","10001","10001","10001","10001","01110"),
"V":("10001","10001","10001","10001","10001","01010","00100"),
"W":("10001","10001","10001","10101","10101","10101","01010"),
"X":("10001","10001","01010","00100","01010","10001","10001"),
"Y":("10001","10001","01010","00100","00100","00100","00100"),
"Z":("11111","00001","00010","00100","01000","10000","11111"),
"!":("00100","00100","00100","00100","00100","00000","00100"),
"?":("01110","10001","00001","00010","00100","00000","00100"),
":":("00000","00100","00100","00000","00100","00100","00000"),
"-":("00000","00000","00000","11111","00000","00000","00000"),
".":("00000","00000","00000","00000","00000","00100","00100"),
"/":("00001","00001","00010","00100","01000","10000","10000"),
"_":("00000","00000","00000","00000","00000","00000","11111"),
"+":("00000","00100","00100","11111","00100","00100","00000"),
"%":("11001","11010","00100","01000","10110","00110","00000"),
}
# These remain pure and easy to unit-test.
def sim_material(texture):
    t=texture.upper()
    landmarks = {
        "SKY1": "sky", "EXITSIGN": "exit sign", "EXITDOOR": "exit door",
        "DOORTRAK": "track", "DOORSTOP": "track", "LITE3": "light",
        "NUKE24": "nukage edge", "SLADWALL": "slime wall",
        "PLANET1": "computer", "BROWNGRN": "olive", "STARGR1": "stone",
    }
    if t in landmarks: return landmarks[t]
    if t.startswith("SW1"): return "switch off"
    if t.startswith("SW2"): return "switch on"
    if t.startswith("BRNBIG"): return "brown frame"
    if "DOOR" in t: return "door"
    if t.startswith("TEKWALL"): return "conduit"
    if "COMP" in t: return "computer"
    # STEP is a stair riser/trim in DOOM, not an interactive switch!
    if t.startswith("STEP") or "STEP" in t: return "step"
    if t.startswith("LITE"): return "light"
    if any(k in t for k in ("STARTAN","STARG","GREEN","STAN")): return "green"
    if any(k in t for k in ("BROWN","BRICK","WOOD","GSTONE")): return "brown"
    if any(k in t for k in ("STONE","GRAY","SHAWN","ROCK")): return "stone"
    if any(k in t for k in ("SUPPORT","METAL","PIPE","SILVER")): return "support"
    return "steel"

def sim_pixel(material,x,y):
    """Big simple DOOM forms: 2-5 colors, almost no surface noise."""
    if material in ("green","brown","steel"):
        return minimal_pixel(material if material!="steel" else "steel",x,y)
    if material == "olive":
        if y < 5 or y >= 59: return 8
        return 2 if 13 <= y < 24 else 6
    if material == "brown frame":
        return 8 if y < 7 or x < 8 else 6
    if material == "track":
        return 7 if 20 <= x < 43 else 8
    if material == "light":
        return 15 if 16 <= x < 48 else 8
    if material == "slime wall":
        return 2 if y >= 48 else 8
    if material == "nukage edge":
        if y < 12: return 7
        return 10 if y < 24 else 2
    if material == "conduit":
        if 9 <= x < 18 or 41 <= x < 50: return 7
        return 0 if x < 9 or 32 <= x < 41 else 8
    if material == "sky":
        # Two low ridgelines meet at the wrapping panorama seam.
        distant = 24 + abs((x+9) % 32 - 16) // 2
        near = 38 + abs(x % 32 - 16) // 2
        if y < distant: return 7
        return 8 if y < near else 6
    if material == "exit sign":
        if y < 6 or y >= 58: return 8
        # One EXIT inscription across the assembled 64 x 16 sign.
        if 8 <= x < 56 and 10 <= y < 52:
            letter, cell = divmod(x - 8, 12)
            if cell < 10 and FONT["EXIT"[letter]][(y-10)//6][cell//2] == "1":
                return 15
        return 4
    if material in ("switch on","switch off"):
        # The switch in SW1STRTN sits between x=16..47, y=72..103
        # on the 64 x 128 base panel. Keep it there in both states.
        if not (16 <= x < 48 and 36 <= y < 52):
            return minimal_pixel("green",x,y)
        if x < 20 or x >= 44 or y < 38 or y >= 50: return 8
        active = material == "switch on"
        if (38 <= y < 43 if active else 45 <= y < 50):
            return 10 if active else 12
        return 0
    if material == "stone":
        # Large gray stone blocks. Broad shadow courses distinguish
        # risers and wall face from the flat gray floor/ceiling.
        if y%32 < 4 or (x+(16 if y>=32 else 0))%32 < 4: return 0
        if 4 <= y%32 < 9: return 8
        if (x+(16 if y>=32 else 0))%32 in (4,5,6): return 15
        return 7
    if material == "step":
        # Stair riser: unbroken horizontal edge, recessed vertical
        # face, broad pale leading lip. NO switch-button shape.
        # The band is intentionally 8px tall to survive 4-row sampling.
        if y < 8: return 0
        if y < 16: return 15
        if y < 24: return 7
        if y >= 56: return 0
        if x < 4 or x >= 60: return 0
        return 8
    if material in ("door","exit door"):
        if x<5 or x>=59 or y<5 or y>=59:return 0
        if x in (5,6,57,58) or y in (5,6,57,58):return 7
        if 29<=x<=34:return 0
        if 10<=y<20 and 12<=x<52:return 14 if material == "exit door" else 7
        return 8
    if material == "computer":
        if x<4 or x>=60 or y<5 or y>=59:return 0
        if x in (4,5,58,59) or y in (5,6,57,58):return 8
        if 12<=y<39 and 10<=x<55:
            if x in (10,11,32,33,53,54) or y in (12,13,37,38):return 15
            if (14<=x<30 and 17<=y<23) or (36<=x<51 and 23<=y<30):return 10
            return 0
        if 46<=y<=52 and 15<=x<=25:return 14
        return 8
    if material=="support":
        if x<7 or x>56:return 0
        if x in (7,8,55,56):return 15
        if x in (12,13,29,30,49,50):return 0
        return 8
    raise ValueError("unknown material "+material)

def glyph_pixel(char,x,y):
    bitmap=FONT.get(char.upper(),FONT["?"])
    return bitmap[min(6,y*7//64)][min(4,x*5//64)]=="1"

def clean_hud_background(data):
    """Draw just the label strips in the alternate 120 x 32 packed HUD."""
    if len(data)!=60*32:
        raise ValueError("Expected packed 240x32 Tandy status bar")
    img = bytearray(data)
    letters = {
        "A": (2,5,7,5,5), "M": (5,7,7,5,5), "O": (7,5,5,5,7),
        "H": (5,5,7,5,5), "P": (6,5,6,4,4), "R": (6,5,6,5,5),
        "S": (7,4,7,1,7),
    }
    def put(x, y, color):
        i = y*60 + x//2
        shift = 0 if x % 2 else 4
        img[i] = (img[i] & ~(15 << shift)) | (color << shift)
    for left, right, label in ((0,18,"AMMO"), (18,37,"HP"),
                                (37,52,"ARMS"), (67,88,"ARMOR")):
        origin = left + (right - left - (4*len(label)-1))//2
        for y in range(23,32):
            for x in range(left,right):
                put(x,y,0)
        for index, letter in enumerate(label):
            for row, bits in enumerate(letters[letter]):
                for col in range(3):
                    if bits & (4 >> col):
                        put(origin + 4*index + col,25 + row,15)
    return bytes(img)

def outlined_text_patch(original, parser, horizontal_anchor="left"):
    """Outline original DOOM word art without destroying its letter shapes.

    These UI patches are unlit packed RGBI: keep original ink bytes,
    add a black 2-pixel x / 1-row y halo, and adjust patch offsets
    so the original letters remain at the same onscreen coordinates.
    """
    parsed = parser(original)
    if parsed is None: return None
    width, height, pixels = parsed
    if width + 4 > 320 or height + 2 > 254: return None
    left, top = struct.unpack_from("<hh", original, 4)
    original_coords = set(pixels)
    halo = set()
    for x, y in original_coords:
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-1, 0, 1):
                coord = (x + dx, y + dy)
                if coord not in original_coords and -2 <= coord[0] < width + 2 and -1 <= coord[1] < height + 1:
                    halo.add(coord)
    # Centered and right-aligned callers already move the origin left when
    # the patch becomes wider. Compensate only the remaining displacement.
    shift = {"left": 2, "center": 0, "right": -2}[horizontal_anchor]
    result = bytearray(struct.pack("<hhhh", width+4, height+2, left+shift, top+1))
    result.extend(bytes(4*(width+4)))
    for col in range(width+4):
        struct.pack_into("<I", result, 8+col*4, len(result))
        x = col - 2
        y = 0
        while y < height+2:
            loc = (x, y-1)
            if loc not in original_coords and loc not in halo:
                y += 1
                continue
            first = y
            values = bytearray()
            while y < height+2:
                loc = (x, y-1)
                if loc in original_coords:
                    off, _ = pixels[loc]
                    values.append(original[off])
                elif loc in halo:
                    values.append(0x00)
                else:
                    break
                y += 1
            result.extend((first, len(values), 0))
            result.extend(values)
            result.append(0)
        result.append(255)
    return bytes(result)


MENU_TEXT_NAMES = (
    b"M_NGAME", b"M_OPTION", b"M_LOADG", b"M_SAVEG", b"M_QUITG",
    b"M_NEWG", b"M_SKILL", b"M_JKILL", b"M_ROUGH",
    b"M_HURT", b"M_ULTRA", b"M_NMARE",
    b"M_OPTTTL", b"M_ENDGAM", b"M_MESSG", b"M_MSGON", b"M_MSGOFF",
    b"M_ARUN", b"M_GAMMA", b"M_SVOL", b"M_SFXVOL", b"M_MUSVOL",
)
INTERMISSION_WORDS = (b"WIENTER", b"WIF", b"WIOSTK", b"WIOSTI", b"WISCRT2",
                      b"WITIME", b"WIMSTT", b"WIPAR", b"WISUCKS")


def recolor_ui_lump(name, original, parse_patch_pixels, raster_patch=None):
    """Do NOT change status bar, its font, face, digits, or message font."""
    name = name.rstrip(b"\0")
    if name in (b"WIENTER", b"WIF") or name.startswith(b"WILV0"):
        return outlined_text_patch(original, parse_patch_pixels, "center")
    if name == b"WISUCKS":
        return outlined_text_patch(original, parse_patch_pixels, "right")
    if name in MENU_TEXT_NAMES or name in INTERMISSION_WORDS:
        return outlined_text_patch(original, parse_patch_pixels)
    return None

def hangar_demo():
    """A fixed 96-tic single-player E1M1 camera and movement sequence."""
    header = bytes((109, 2, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0))
    # Forward, turn left across the starting room, walk, then pan back.
    moves = ((24, 25, 0), (16, 0, 4), (32, 25, 0), (24, 0, -4))
    return header + b"".join(struct.pack("<bbbB", forward, 0, turn, 0) * ticks
                             for ticks, forward, turn in moves) + b"\x80"


def make_sim_wad(classic, wad_lumps, parse_patch_pixels, HEADER, ENTRY, vga=None):
    order, lumps = wad_lumps(classic)
    uses = e1m1_wall_texture_uses(classic, order, lumps)
    source = source_codes(lumps[b"COLORMAP"])
    replacements, additions, report = bake_walls(
        lumps, uses, parse_patch_pixels, source,
        sim_material, sim_pixel)
    sprite_count = 0
    enemy_count = 0
    vga_lumps = wad_lumps(vga)[1] if vga is not None else {}
    in_sprites = False
    for name, _, _ in order:
        key = name.rstrip(b"\0")
        if key == b"S_START":
            in_sprites = True
        elif key == b"S_END":
            in_sprites = False
        elif in_sprites and key in MASTERS:
            replacements[key] = build_sprite(key, lumps[key], source, parse_patch_pixels)
            sprite_count += 1
        elif in_sprites and key[:4] in ENEMY_FAMILIES:
            replacements[key] = build_enemy(key, lumps[key], vga_lumps.get(key), parse_patch_pixels)
            enemy_count += 1
    outlined = []
    for key, blob in lumps.items():
        new = recolor_ui_lump(key, blob, parse_patch_pixels)
        if new is not None:
            replacements[key] = new
            outlined.append(key.decode("ascii"))

    # The default ST* assets keep their original bytes and directory indices.
    if b"STBAR" in lumps:
        additions[b"SIMBAR"] = clean_hud_background(lumps[b"STBAR"])
    for digit in range(10):
        key = ("STGANUM%d" % digit).encode("ascii")
        if key in lumps:
            blob = lumps[key]
            parsed = parse_patch_pixels(blob)
            if parsed is None:
                raise ValueError("Invalid HUD digit " + key.decode())
            bright = bytearray(blob)
            for offset, value in parsed[2].values():
                if value:
                    bright[offset] = 0xee
            additions[("SIMNUM%d" % digit).encode("ascii")] = bytes(bright)
    additions[b"SIMDEMO"] = hangar_demo()
    if additions.keys() & lumps.keys():
        raise ValueError("SIM resource name collision")

    result = bytearray(HEADER.size)
    directory = []

    def append(name, payload):
        directory.append(ENTRY.pack(len(result), len(payload), name))
        result.extend(payload)

    for name, offset, size in order:
        key = name.rstrip(b"\0")
        append(name, replacements.get(key, classic[offset:offset+size]))
    for name, payload in additions.items():
        append(name, payload)
    HEADER.pack_into(result, 0, b"IWAD", len(directory), len(result))
    result.extend(b"".join(directory))
    report.update(e1m1_wall_textures=len(uses), sidedef_references=sum(uses.values()),
                  outlined_text_lumps=len(outlined), simplified_sprite_frames=sprite_count,
                  enemy_sprite_frames=enemy_count, classic_hud="preserved",
                  optional_hud="-hudcontrast", colormap="untouched",
                  maps_and_gameplay="untouched", benchmark="SIMDEMO (E1M1, 96 tics)")
    return bytes(result), report
