"""Diagnostic MINIMAL Tandy DOOM wall slice — no runtime cost increase.

Uses only three actual E1M1 material families and deliberately flat,
high-contrast RGBI source codes. This is a graphics pipeline experiment,
NOT a measured 7 MHz speed optimization.

No third-party game art is copied. Classic/Clean/Art remain untouched.
"""
import struct
from clean_textures import candidate_patches
from tandy_art import (e1m1_wall_texture_uses, raster_patch, source_codes)

# RGBI hardware colors, not palette RGB triples.
# Deliberately use no random texture sampling or per-pixel dithering.
def minimal_pixel(material, x, y):
    """Return an unmistakable wall form with <=3 visible color roles."""
    # We force the same geometric language at the source patch dimensions.
    # 0 black; 8 dark gray; 2 green; 6 brown; 7 light gray; 14 yellow.
    if material == "brown":
        # Big brick slabs with a 4px seam only once every 32 pixels.
        if y % 32 < 3 or (x + (16 if y >= 32 else 0)) % 64 < 3:
            return 0
        if y % 32 < 7:
            return 14
        return 6
    if material == "green":
        # One inset tech panel, not 16 columns of noisy texture.
        if x < 4 or x >= 60 or y < 4 or y >= 60:
            return 0
        if x in (4,5,58,59) or y in (4,5,58,59):
            return 8
        if x in (29,30,31) or y in (31,32):
            return 0
        if 12 <= x <= 21 and 12 <= y <= 16:
            return 14
        return 2
    # industrial steel: large plates, one thick diagonal/vertical rib
    if x < 3 or x >= 61 or y < 3 or y >= 61:
        return 0
    if x in (3,4,59,60) or y in (3,4,59,60):
        return 15
    if x in (31,32) or y in (31,32):
        return 0
    return 8

MATERIAL = {
    "BROWN1": "brown",
    "BROWNGRN": "brown",
    "STARTAN3": "green",
}


def build_minimal_wad(classic_wad, wad_lumps, parse_patch_pixels,
                      header, entry):
    """Replace precisely the 3 most-used E1M1 wall texture names.

    No sprites, colormap, DOOM maps, weapon, title, HUD or audio changes.
    Failure to resolve an E1M1 target fails packaging rather than
    silently producing a WAD whose walls remain unchanged.
    """
    order, lumps = wad_lumps(classic_wad)
    used = e1m1_wall_texture_uses(classic_wad, order, lumps)
    selected = sorted(used.items(), key=lambda item: (-item[1], item[0]))[:3]
    found = {name for name, _ in selected}
    if found != set(MATERIAL):
        raise ValueError("Unexpected E1M1 wall set; inspect target names: " +
                         repr(selected))
    by_texture = {}
    for tex_name, patch in candidate_patches(lumps):
        by_texture.setdefault(tex_name, []).append(patch)
    source = source_codes(lumps.get(b"COLORMAP"))
    changes = {}
    report = []
    for name, references in selected:
        patches = by_texture.get(name)
        if not patches:
            raise ValueError("Missing minimal wall texture: " + name)
        modified = 0
        for patch_name in patches:
            if patch_name in changes:
                continue
            blob = lumps.get(patch_name)
            if parse_patch_pixels(blob) is None:
                raise ValueError("Invalid wall patch: " + repr(patch_name))
            material = MATERIAL[name]
            def artist(x, y, material=material):
                return minimal_pixel(material, x, y)
            changes[patch_name] = raster_patch(
                blob, artist, source, parse_patch_pixels,
                preserve_coverage=True)
            modified += 1
        report.append("%s(%d sidedef references, %s, %d patches)" %
                      (name, references, MATERIAL[name], modified))
    result = bytearray(header.size)
    entries = []
    for name, offset, length in order:
        patch = changes.get(name.rstrip(b"\0"))
        data = classic_wad[offset:offset+length] if patch is None else patch
        entries.append(entry.pack(len(result), len(data), name))
        result.extend(data)
    header.pack_into(result, 0, b"IWAD", len(entries), len(result))
    result.extend(b"".join(entries))
    stats = {
        "selected": "; ".join(report),
        "total_e1m1_wall_references": sum(used.values()),
        "selected_references": sum(c for _, c in selected),
        "selected_percentage": round(100 * sum(c for _, c in selected) /
                                     max(1,sum(used.values())), 1),
        "changed_wall_patch_lumps": len(changes),
        "original_colormap": "unchanged",
        "other_graphics_and_gameplay": "unchanged",
        "runtime_fps_improvement": "NOT CLAIMED",
        "test_purpose": "Verify solid wall pixels through real RGBI renderer"
    }
    return bytes(result), stats
