"""Bake whole Hangar wall textures into ordinary Doom8088 column patches."""
import struct

COUNT = struct.Struct("<I")
TEXTURE = struct.Struct("<8shhh")
PLACEMENT = struct.Struct("<hhh")
WALL_ROWS = 128  # The opaque column drawers use a seven-bit texture index.


def coverage_mask(width, height, placements, patches):
    """Union the actual posts in texture space, clipping negative origins."""
    mask = [bytearray(height) for _ in range(width)]
    for ox, oy, index in placements:
        columns = patches(index)
        for x in range(max(0, -ox), min(len(columns), width - ox)):
            dest = mask[ox + x]
            for top, length in columns[x]:
                start = max(0, oy + top)
                stop = min(height, oy + top + length)
                if start < stop:
                    dest[start:stop] = b"\1" * (stop - start)
    return mask


def patch_posts(blob, parser):
    parsed = parser(blob)
    if parsed is None:
        raise ValueError("Invalid source wall patch")
    width, _, _ = parsed
    columns = []
    for x in range(width):
        pos = COUNT.unpack_from(blob, 8 + 4*x)[0]
        runs = []
        while blob[pos] != 255:
            top, length = blob[pos:pos + 2]
            runs.append((top, length))
            pos += length + 4
        columns.append(runs)
    return columns


def baked_patch(width, height, mask, paint, source):
    # Opaque walls sample a fixed 128-byte window. When ordinary posts do
    # not supply that window, store it immediately BEFORE each post chain.
    # Masked walls still see ordinary posts of exactly the original height.
    prefixed = height != WALL_ROWS or not all(all(column) for column in mask)
    out = bytearray(struct.pack("<hhhh", width, height, 0, 0) + bytes(4*width))
    offsets = {}
    for x, column in enumerate(mask):
        u = x * 64 // width
        colors = bytes(source[paint(u, y * 64 // height)] for y in range(height))
        if all(column):
            posts = bytes((0, height, 0)) + colors + b"\0\xff"
        else:
            posts = bytearray()
            y = column.find(b"\1")
            while y >= 0:
                end = column.find(b"\0", y)
                if end < 0:
                    end = height
                posts.extend((y, end - y, 0))
                posts.extend(colors[y:end])
                posts.append(0)
                y = column.find(b"\1", end)
            posts = bytes(posts) + b"\xff"
        prefix = b""
        if prefixed:
            period = bytes(color if visible else source[0] for color, visible in zip(colors, column))
            prefix = (period * ((WALL_ROWS + height - 1) // height))[:WALL_ROWS]
        encoded = prefix + posts
        if encoded not in offsets:
            offsets[encoded] = len(out) + len(prefix)
            out.extend(encoded)
        COUNT.pack_into(out, 8 + 4*x, offsets[encoded])
    if len(out) > 65535:
        raise ValueError("SIM wall patch exceeds the DOS segment limit")
    return bytes(out), prefixed


def bake_walls(lumps, used, parser, source, material_for, pixel):
    data, names = lumps[b"TEXTURE1"], lumps[b"PNAMES"]
    count, = COUNT.unpack_from(data)
    name_count, = COUNT.unpack_from(names)
    if not 0 < count <= (len(data)-4)//4 or len(names) != 4 + 8*name_count:
        raise ValueError("Invalid compact texture or patch-name directory")
    targets = set(used)
    for name in used:
        if name.startswith(("SW1", "SW2")):
            targets.add(("SW2" if name.startswith("SW1") else "SW1") + name[3:])
    # R_InitSky resolves SKY1 directly, outside the map's SIDEDEFS.
    records = []
    new_pnames = bytearray(names)
    new_lumps = {}
    covered = set()
    families = {}
    old_placements = 0
    cached_posts = {}

    def get_posts(index):
        if not 0 <= index < name_count:
            raise ValueError("Invalid compact wall patch index")
        if index not in cached_posts:
            key = names[4 + 8*index:12 + 8*index].rstrip(b"\0")
            cached_posts[index] = patch_posts(lumps[key], parser)
        return cached_posts[index]

    for index in range(count):
        offset, = COUNT.unpack_from(data, 4 + index*4)
        raw_name, width, height, pieces = TEXTURE.unpack_from(data, offset)
        name = raw_name.rstrip(b"\0").decode("ascii")
        start = offset + TEXTURE.size
        end = start + pieces*PLACEMENT.size
        if offset < 4 + 4*count or pieces < 1 or end > len(data):
            raise ValueError("Invalid texture record for " + name)
        if name not in targets and name != "SKY1":
            records.append(data[offset:end])
            continue
        if not 0 < width <= 320 or not 0 < height <= WALL_ROWS:
            raise ValueError("Unsupported SIM texture dimensions for " + name)
        mask = coverage_mask(width, height, PLACEMENT.iter_unpack(data[start:end]), get_posts)
        material = material_for(name)
        patch, prefixed = baked_patch(width, height, mask, lambda x,y: pixel(material,x,y), source)
        key = (("SIMC" if prefixed else "SIMW") + "%04X" % index).encode("ascii")
        if key in lumps:
            raise ValueError("SIM wall name already in use: " + key.decode())
        patch_index = (len(new_pnames) - 4) // 8
        new_pnames.extend(key)
        new_lumps[key] = patch
        records.append(TEXTURE.pack(raw_name, width, height, 1) + PLACEMENT.pack(0, 0, patch_index))
        covered.add(name)
        families[material] = families.get(material, 0) + 1
        old_placements += pieces
    if targets - covered:
        raise ValueError("Missing SIM texture(s): " + ", ".join(sorted(targets - covered)))
    COUNT.pack_into(new_pnames, 0, (len(new_pnames)-4)//8)
    directory = bytearray(COUNT.pack(count) + bytes(count*4))
    for i, record in enumerate(records):
        COUNT.pack_into(directory, 4 + 4*i, len(directory))
        directory.extend(record)
    replacements = {b"TEXTURE1": bytes(directory), b"PNAMES": bytes(new_pnames)}
    return replacements, new_lumps, {
        "baked_textures": len(covered),
        "source_patch_placements": old_placements,
        "baked_patch_bytes": sum(map(len, new_lumps.values())),
        "material_counts": families,
        "texture_names": ", ".join(sorted(covered)),
    }
