"""E1M1 SIM: full-level native-style graphics, readable HUD/text.

Pure offline WAD transformation. Leaves source maps, game logic, COLORMAP,
title, face/keys, and original weapon sprites intact. This mode builds
from Classic, not from the noisy prior Art experiment.
"""
import struct
from clean_textures import candidate_patches
from tandy_art import (e1m1_wall_texture_uses, source_codes,
                       raster_patch, texture_art_style)
from minimal_art import minimal_pixel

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
    if "DOOR" in t or "EXIT" in t: return "door"
    if any(k in t for k in ("COMP","TEK","COMPUT")): return "computer"
    if any(k in t for k in ("LITE","SLAD","STEP","HAZ","SWITCH","SW1","SW2")): return "switch"
    if any(k in t for k in ("STARTAN","STARG","GREEN","STAN")): return "green"
    if any(k in t for k in ("BROWN","BRICK","WOOD","GSTONE")): return "brown"
    if any(k in t for k in ("STONE","GRAY","SHAWN","ROCK")): return "stone"
    if any(k in t for k in ("SUPPORT","METAL","PIPE","SILVER")): return "support"
    return "steel"

def sim_pixel(material,x,y):
    """Big simple DOOM forms: 2-5 colors, almost no surface noise."""
    if material in ("green","brown","steel"):
        return minimal_pixel(material if material!="steel" else "steel",x,y)
    if material == "stone":
        if y%32<3 or (x+(16 if y>=32 else 0))%32<3:return 0
        if y%32<6:return 15
        return 7
    if material == "door":
        if x<5 or x>=59 or y<5 or y>=59:return 0
        if x in (5,6,57,58) or y in (5,6,57,58):return 14
        if 29<=x<=34:return 0
        if 13<=y<18 and 19<=x<45:return 10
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
    if material=="switch":
        if x<5 or x>=59 or y<7 or y>=57:return 0
        if x in (5,6,57,58) or y in (7,8,55,56):return 14
        if 15<=x<=49 and 17<=y<=47:
            if x in (15,16,48,49) or y in (17,18,46,47):return 0
            if 25<=x<=39 and 25<=y<=38:return 10
            return 8
        return 7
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
    """Repaint raw 240x32 picture as quiet 120x32 RGBI status surface."""
    if len(data)!=60*32:
        raise ValueError("Expected packed 240x32 Tandy status bar")
    img=bytearray(len(data))
    for y in range(32):
        for x in range(120):
            # black gaps, gray steel frame, quiet black readouts.
            if y in (0,1,30,31): color=15 if y==1 else 0
            elif x in (0,1,119):color=0
            elif x in (38,39,51,52,71,72,91,92):color=0
            elif y in (3,4) and 6<x<114:color=7
            else:color=8 if (52<=x<72) else 0
            idx=y*60+x//2
            if x%2==0:img[idx]=(img[idx]&15)|(color<<4)
            else:img[idx]=(img[idx]&240)|color
    return bytes(img)

def recolor_ui_lump(name,original,parse_patch_pixels,raster_patch):
    """Simple, readable RGBI font and HUD numerals, no runtime overhead."""
    parsed=parse_patch_pixels(original)
    if parsed is None:return None
    name=name.rstrip(b"\0")
    char=None
    if name.startswith(b"STCFN") and len(name)==8 and name[5:].isdigit():
        value=int(name[5:])
        if 33<=value<=95:char=chr(value)
    elif name.startswith((b"STGANUM",b"STYSNUM",b"STGNUM")):
        digit=name[-1:]
        if digit in b"0123456789":char=chr(digit[0])
    elif name.startswith(b"WINUM") and name[-1:] in b"0123456789":
        char=chr(name[-1])
    if char is not None:
        # UI pixels are FINAL solid RGBI, never world colormap indices.
        yellow = name.startswith((b"STYSNUM",b"STGNUM"))
        color=14 if yellow else (12 if name.startswith(b"STGANUM") else 15)
        palette={0:0x00,1:(color<<4)|color}
        def pixel(x,y):
            return 1 if glyph_pixel(char,x,y) else None
        return raster_patch(original,pixel,palette,parse_patch_pixels)
    # Menu and intermission lettering: keep actual glyph silhouettes, but
    # map their many dithered hues to one bright two-tone industrial ink.
    menu=(b"M_NGAME",b"M_OPTION",b"M_LOADG",b"M_SAVEG",b"M_QUITG",
          b"M_NEWG",b"M_SKILL",b"M_JKILL",b"M_ROUGH",b"M_HURT",
          b"M_ULTRA",b"M_NMARE")
    if name in menu or name.startswith((b"WIF",b"WIOST",b"WIOBJ")):
        updated=bytearray(original)
        for (_x,_y),(offset,_val) in parsed[2].items():
            updated[offset]=0xEE
        return bytes(updated)
    return None

def make_sim_wad(classic,wad_lumps,parse_patch_pixels,HEADER,ENTRY):
    order,lumps=wad_lumps(classic)
    wall_uses=e1m1_wall_texture_uses(classic,order,lumps)
    patches={}
    for name,patch in candidate_patches(lumps):
        patches.setdefault(name,[]).append(patch)
    # Shared patches get the look of their highest-frequency texture.
    targets={}
    for name,count in sorted(wall_uses.items(),key=lambda z:(-z[1],z[0])):
        if name not in patches:
            raise ValueError("E1M1 references unresolvable texture "+name)
        for patch in patches[name]:
            if patch not in targets:targets[patch]=(name,count)
    source=source_codes(lumps.get(b"COLORMAP"))
    changes={}
    family_counts={}
    for patch,(texture,count) in targets.items():
        if patch not in lumps:raise ValueError("missing patch "+repr(patch))
        style=sim_material(texture)
        blob=lumps[patch]
        if parse_patch_pixels(blob) is None:
            raise ValueError("Invalid patch "+repr(patch))
        changes[patch]=raster_patch(blob,lambda x,y,s=style:sim_pixel(s,x,y),
                                   source,parse_patch_pixels,preserve_coverage=True)
        family_counts[style]=family_counts.get(style,0)+1
    changed_ui=[]
    for key,blob in lumps.items():
        if key in changes:continue
        if key==b"STBAR":
            changes[key]=clean_hud_background(blob)
            changed_ui.append("STBAR")
        elif (key.startswith((b"STCFN",b"STGANUM",b"STYSNUM",b"STGNUM",
                               b"WINUM",b"M_",b"WIF",b"WIOST",b"WIOBJ"))):
            new=recolor_ui_lump(key,blob,parse_patch_pixels,raster_patch)
            if new is not None:
                changes[key]=new
                changed_ui.append(key.decode("ascii","replace"))
    # Rebuild IWAD directory preserving original order and game map bytes.
    result=bytearray(HEADER.size)
    directory=[]
    modified=set()
    for name,off,size in order:
        key=name.rstrip(b"\0")
        payload=changes.get(key,classic[off:off+size])
        if key in changes:modified.add(key)
        directory.append(ENTRY.pack(len(result),len(payload),name))
        result.extend(payload)
    HEADER.pack_into(result,0,b"IWAD",len(directory),len(result))
    result.extend(b"".join(directory))
    if not set(changes).issubset(modified):raise ValueError("missing WAD replacements")
    if sum(family_counts.values())<len(wall_uses):
        # This is normal: shared wall patches can serve multiple textures.
        pass
    return bytes(result),{
        "e1m1_wall_textures":len(wall_uses),
        "sidedef_references":sum(wall_uses.values()),
        "wall_patch_lumps":len(targets),
        "material_counts":family_counts,
        "text_and_hud_lumps":len(changed_ui),
        "ui_examples":",".join(changed_ui[:28]),
        "colormap":"untouched",
        "maps_and_gameplay":"untouched",
        "real_tandy_speed":"requires hardware validation",
    }
