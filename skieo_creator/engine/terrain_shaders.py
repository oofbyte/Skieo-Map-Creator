"""The terrain material's compiled shaders, kept in the map itself.

A cooked material only names its shaders, by hash, in the game's shader library. A game update that touches M_Terrain
compiles new ones, and a map built before it found none of its own any more: dark grey ground, no snow. The engine also
loads a material that holds the shader code itself (FShaderMapBase::Serialize with bShareCode 0), and of several shader
maps for one platform and quality it takes the last one that loads (ProcessSerializedInlineShaderMaps). So the map's
material gets both: copies holding their code first, the game's own shader maps after them. The game draws the map with
its own shaders as long as it has them, and with the copies after it has replaced them.

The shaders read two of the game's parameter sets (MaterialParameterCollections: weather, rock slopes), which a shader
map names by an id that changes when the developer makes the set bigger -- and a set that isn't there stops the game
("Failed to find parameter collection buffer"). So the copies name sets of the map's own, the game's with its default
values and another id, which terrain_material.py puts into the map's material package: the ground then has its snow, but
not the overlays (contour lines...) the game switches on in its own set.
"""
import hashlib
import struct
import zlib

# the game's shader libraries on Windows: platform -> io chunk id (made of the library's name and platform)
LIBRARIES = {'PCD3D_SM6': 'f0ae9898367bf37a00000008', 'PCD3D_SM5': '43a55fb6473a619b00000008'}
LOC = struct.Struct('<IBB')                              # FMaterialResourceLocOnDisk: offset, feature level, quality
TAIL = 20                                                # a shader map ends: u32 bShareCode, FName platform, u64 hash

# an empty FCompressedBuffer (the debug symbols a cooked shader doesn't have): a big-endian header, no data
_h = struct.pack('>4xIQQ', 1, 0, 64) + bytes.fromhex('af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262')
NO_SYMBOLS = struct.pack('>II', 0xb7756362, zlib.crc32(_h)) + _h


class Library:
    """the header of an IoStore shader library (FIoStoreShaderCodeArchiveHeader)"""

    def __init__(self, b):
        if struct.unpack_from('<I', b)[0] != 1:
            raise ValueError('unknown shader library version')
        tables, o = [], 4
        for fmt in ('<8s', '<8s', '<12s', '<II', '<Q', '<IIII', '<I'):
            n = struct.unpack_from('<I', b, o)[0]
            s = struct.Struct(fmt)
            tables.append([s.unpack_from(b, o + 4 + s.size * i) for i in range(n)])
            o += 4 + s.size * n
        if o != len(b):
            raise ValueError('shader library layout changed')
        # shader map hashes, shader hashes, chunk id of each group, (first index, count) of each shader map, shaders
        # (type : 4, group : 30, offset in it : 30 bits), groups (first index, count, size, packed size), shader indices
        self.maps, self.hashes, self.chunks, self.ranges, self.entries, self.groups, self.indices = tables

    def shaders(self, map_hash, read, unpack):
        """[(hash, type, code)] of a shader map, in its order (read, unpack: see embed)"""
        first, n = self.ranges[self.maps.index((map_hash,))]
        raw, out = {}, []
        for i, in self.indices[first:first + n]:
            entry = self.entries[i][0]
            g, at = entry >> 4 & 0x3fffffff, entry >> 34
            g_first, g_n, size, packed = self.groups[g]
            if g not in raw:
                raw[g] = read(self.chunks[g][0].hex())
                if packed != size:
                    raw[g] = unpack(raw[g], size)
                if len(raw[g]) != size:
                    raise ValueError('a shader group of %d bytes instead of %d' % (len(raw[g]), size))
            end = min([self.entries[j][0] >> 34 for j, in self.indices[g_first:g_first + g_n]
                       if self.entries[j][0] >> 34 > at], default=size)
            out.append((self.hashes[i][0], entry & 15, raw[g][at:end]))
        return out


def _parse(data):
    """the shader maps at the end of a cooked material instance's data (SerializeInlineShaderMaps) ->
    (offset of their count, offset of the name table's end, names, places, the shader maps)"""
    for p in range(len(data) - 4, 0, -1):                # the size of the shader maps, which end the data
        if struct.unpack_from('<I', data, p)[0] != len(data) - p - 4:
            continue
        for k in range(1, 17):                           # before it their places, the first at 0
            q = p - LOC.size * k - 4
            if q > 0 and struct.unpack_from('<II', data, q) == (k, 0):
                for start in range(q - 8, -1, -1):       # before those the count and the name table
                    names = _names(data, start + 4, q) if struct.unpack_from('<I', data, start)[0] == k else None
                    if names:
                        return start, q, names, [LOC.unpack_from(data, q + 4 + LOC.size * i) for i in range(k)], data[p + 4:]
    raise ValueError('no shader maps found in the terrain material')


def _names(data, o, end):
    """the name table at o when it ends exactly at end, else None"""
    n = struct.unpack_from('<I', data, o)[0]
    o += 4
    out = []
    while len(out) < n and o + 4 <= end:
        size = struct.unpack_from('<i', data, o)[0]
        if not 0 < size <= end - o - 8:
            return None
        out.append(data[o + 4:o + 3 + size].decode('latin1'))
        o += 4 + size + 4                                # the length, the text and its two hashes
    return out if len(out) == n and o == end else None


def embed(data, read, unpack, sets):
    """(a cooked terrain material instance's data with a copy of its shaders in it, the parameter sets those name).
    read(chunk id) -> a chunk of the game's containers, unpack(bytes, size) -> Oodle data unpacked, sets: id -> data of
    the game's parameter sets M_Terrain uses. Unchanged and no sets for platforms not in LIBRARIES (macOS)"""
    start, table_end, names, places, maps = _parse(data)
    own = {i: hashlib.md5(d).digest() for i, d in sets.items()}              # the ids of the map's own sets
    libraries, copies, copy_places = {}, b'', []
    for (at, feature, quality), end in zip(places, [p[0] for p in places[1:]] + [len(maps)]):
        m = maps[at:end]
        shared, platform, _ = struct.unpack_from('<Iii', m, len(m) - TAIL)
        platform = names[platform]
        if shared != 1 or platform not in LIBRARIES:
            continue
        if platform not in libraries:
            libraries[platform] = Library(read(LIBRARIES[platform]))
        shaders = libraries[platform].shaders(m[-8:], read, unpack)
        for i in own:
            if i not in m:
                raise ValueError('a parameter set the terrain\'s shaders don\'t name')
            m = m.replace(i, own[i])
        n = struct.pack('<I', len(shaders))
        copy_places.append((len(copies), feature, quality))
        # FShaderMapResourceCode: hash, shader hashes, shaders (each: a header, its code, its symbols); a shader's code
        # ends with the size of its optional data
        copies += b''.join([m[:-TAIL], struct.pack('<I', 0), m[-TAIL + 4:], n, *[h for h, _, _ in shaders], n] + [
            struct.pack('<QIIIQ', 12, len(c), len(c) - struct.unpack_from('<I', c, len(c) - 4)[0], kind, len(c)) + c
            + NO_SYMBOLS for _, kind, c in shaders])
    if not copies:
        return data, []
    places = copy_places + [(at + len(copies), f, q) for at, f, q in places]
    n = struct.pack('<I', len(places))
    return b''.join([data[:start], n, data[start + 4:table_end], n, *[LOC.pack(*p) for p in places],
                     struct.pack('<I', len(copies) + len(maps)), copies, maps]), [d.replace(i, own[i]) for i, d in sets.items()]
