"""Offline checks of the shaders kept in a map's terrain material (skieo_creator/engine/terrain_shaders.py) on a made-up
shader library and material: usage: python tests/test_terrain_shaders.py"""
import json
import struct
import sys
import tempfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from skieo_creator import gamedata  # noqa: E402
from skieo_creator.engine import terrain_shaders as ts  # noqa: E402


def u32(*v):
    return struct.pack('<%dI' % len(v), *v)


# three shaders in two groups, the first group packed; a shader's code ends with the size of its optional data
code = [b'first' + u32(0), b'the second' + b'extras' + u32(6), b'third' + u32(0)]
kinds, hashes = [0, 3, 3], [b'shader-%d' % i for i in range(3)]
groups, ids = [code[0] + code[1], code[2]], [b'group-zero--', b'group-one---']
order = [2, 0, 1]                                        # the shader map lists them in its own order
library = b''.join([
    u32(1), u32(2), b'OTHERMAP', b'MAP-HASH', u32(3), *hashes, u32(2), *ids, u32(2), u32(3, 1), u32(0, 3),
    u32(3), *[struct.pack('<Q', kinds[i] | g << 4 | at << 34) for i, (g, at) in enumerate([(0, 0), (0, len(code[0])), (1, 0)])],
    u32(2), u32(3, 2, len(groups[0]), 7), u32(5, 1, len(groups[1]), len(groups[1])),
    u32(6), u32(*order, 0, 1, 2)])
chunks = {ts.LIBRARIES['PCD3D_SM6']: library, ids[0].hex(): b'packed!', ids[1].hex(): groups[1]}


def unpack(b, size):
    assert (b, size) == (b'packed!', len(groups[0]))
    return groups[0]


# the game's parameter sets, by their ids
sets = {b'id-of-weather---': b'\0\2id-of-weather---its values', b'id-of-rock------': b'\0\1id-of-rock------'}


# a material with a shader map for this library's platform and one for another platform
def material(platforms):
    names = [b'Lit', b'PCD3D_SM6', b'METAL_SM6']
    maps = [b'map for ' + names[p] + b''.join(sets) + u32(1, p, 0) + h for p, h in platforms]
    places = [(sum(map(len, maps[:i])), 4, 4) for i in range(len(maps))]
    return b''.join([b'the material\'s settings', u32(len(maps), len(names)), *[u32(len(n) + 1) + n + b'\0hash' for n in names],
                     u32(len(maps)), *[ts.LOC.pack(*p) for p in places], u32(sum(map(len, maps))), *maps]), maps


data, (ours, other) = material([(1, b'MAP-HASH'), (2, b'elsewher')])
start, end, names, places, maps = ts._parse(data)
assert names == ['Lit', 'PCD3D_SM6', 'METAL_SM6'] and maps == ours + other and places == [(0, 4, 4), (len(ours), 4, 4)]

new, new_sets = ts.embed(data, chunks.__getitem__, unpack, sets)
own = [d[2:18] for d in new_sets]                        # the map's own sets: the game's with ids of their own
assert not set(own) & set(sets) and len(set(own)) == 2
assert new_sets == [d.replace(i, o) for (i, d), o in zip(sets.items(), own)]
copy = b''.join([ours[:-20].replace(b''.join(sets), b''.join(own)), u32(0), ours[-16:], u32(3), *[hashes[i] for i in order], u32(3)] + [
    struct.pack('<QIIBBHQ', 12, len(code[i]), len(code[i]) - (6 if i == 1 else 0), kinds[i], 0, 0, len(code[i])) + code[i]
    + ts.NO_SYMBOLS for i in order])
assert new[:start] == data[:start] and new[start + 4:end] == data[start + 4:end], 'only the counts change before the places'
n_start, n_end, n_names, n_places, n_maps = ts._parse(new)
assert (n_start, n_end, n_names) == (start, end, names)
assert n_maps == copy + maps, 'the copy first, the game\'s own shader maps (which win while the game has them) last'
assert n_places == [(0, 4, 4), (len(copy), 4, 4), (len(copy) + len(ours), 4, 4)]

# no symbols: a valid empty compressed buffer, else the engine can't load the material
magic, crc, blocks, raw, total = struct.unpack('>II4xIQQ', ts.NO_SYMBOLS[:32])
assert len(ts.NO_SYMBOLS) == total == 64 and magic == 0xb7756362 and crc == zlib.crc32(ts.NO_SYMBOLS[8:]) and (blocks, raw) == (1, 0)

# another platform's material (macOS) stays as it is
mac, _ = material([(2, b'elsewher')])
assert ts.embed(mac, None, None, sets) == (mac, [])

# a set the shaders don't name (the game's copy of it can't be the right one): no copies
try:
    ts.embed(data, chunks.__getitem__, unpack, {b'id-of-something-': b''})
    raise AssertionError('accepted a set the shaders don\'t name')
except ValueError:
    pass

# a library that changed: reading it fails, and the maps then get the material as the game has it
for bad in (u32(2) + library[4:], library + b'\0'):
    try:
        ts.Library(bad)
    except ValueError:
        continue
    raise AssertionError('accepted a changed library')
gamedata.log.disabled = True                            # it logs why
gamedata.terrain_material.instance = lambda umap, uexp: data
gamedata.run_retoc = lambda args: Path(args[3]).write_bytes(library + b'\0')
with tempfile.TemporaryDirectory() as t:
    root = Path(t) / 'out'
    g = root / gamedata.C / 'Maps/Generated'
    g.mkdir(parents=True)
    for e in ('.umap', '.uexp'):
        (g / (gamedata.STOCK_MAP + e)).write_bytes(b'')
    m = root / gamedata.C / 'Materials/Terrain'
    m.mkdir(parents=True)
    for e in ('.uasset', '.uexp'):
        (m / ('M_Terrain' + e)).write_bytes(b'')
    gamedata.terrain_material.parameter_sets = lambda m_terrain, read: sets
    assert gamedata.GameData._terrain(root, 'the game') == (data, None)

    # then the game's files count as read for this run of the app only: its next start tries again. And a cache that
    # lost a parameter set is read again (a map without it would stop the game after such an update)
    gd = object.__new__(gamedata.GameData)
    gd.dir = Path(t) / 'cache'
    for f in gamedata.REQUIRED + [gamedata.TERRAIN, gamedata.TERRAIN_SET % 0]:
        (gd.dir / f).parent.mkdir(parents=True, exist_ok=True)
        (gd.dir / f).write_bytes(b'')
    for n, gd._read, ready in ((1, False, True), (0, False, True), (2, True, False), (None, False, False), (None, True, True)):
        (gd.dir / 'info.json').write_text(json.dumps(dict(format=gamedata.FORMAT, sets=n)), encoding='utf-8')
        assert gd.ready() == ready, (n, gd._read)

print('terrain shaders: all checks passed')
