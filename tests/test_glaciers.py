"""Self-check of the glaciers (skieo_creator/glaciers.py, builder.patch_glaciers): the ice mask from made-up OpenStreetMap
data, and its place in the map template. No game, no downloads. usage: python tests/test_glaciers.py"""
import json
import struct
import sys
import tempfile
import types
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from skieo_creator import api, builder, gamedata, geo, glaciers, net, resort, trees  # noqa: E402
from skieo_creator.engine import legacy_header as lh  # noqa: E402

LAT, LON, SIZE = 46.0, 7.7, 10000.0
grid, els, ids = geo.LocalGrid(LAT, LON), [], iter(range(1, 10 ** 6))


def way(x0, y0, x1, y1, tags=None):
    """a rectangle in metres east / north of the map's middle"""
    ring = []
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        la, lo = grid.to_latlon(x, y)
        ring.append(next(ids))
        els.append(dict(type='node', id=ring[-1], lat=float(la), lon=float(lo)))
    els.append(dict(type='way', id=next(ids), nodes=ring + ring[:1], **(dict(tags=tags) if tags else {})))
    return els[-1]['id']


ICE = {'natural': 'glacier'}
way(1000, 2000, 3000, 4000, ICE)                                        # north-east quarter: 4 km2
way(-4000, 3000, -3000, 4000, dict(ICE, **{'glacier:type': 'rock'}))    # a rock glacier: rubble
way(-4000, -4000, -3500, -3500)                                         # a way without tags: not a glacier by itself
els.append(dict(type='relation', id=next(ids), tags=ICE, members=[      # 9 km2 round a rock of 1 km2 ...
    dict(type='way', ref=way(-4000, -4000, -1000, -1000), role='outer'),
    dict(type='way', ref=way(-3000, -3000, -2000, -2000), role='inner')]))
way(-2600, -2600, -2400, -2400, ICE)                                    # ... with a small glacier of its own on it
m = glaciers.mask(dict(elements=els), LAT, LON, SIZE)
assert m.shape == (1024, 1024) and m.dtype == np.uint8 and {0, 255} <= set(np.unique(m)), np.unique(m)


def ice(x, y):
    return bool(glaciers.on_ice(m, 0.5 + x / SIZE, 0.5 - y / SIZE))


assert m[300, 700] == 255 and m[700, 700] == 0 and m[870, 154] == 255, 'row 0 is north, column 0 west'
assert ice(2000, 3000) and not ice(2000, -3000) and not ice(-3500, 3500)
assert ice(-3500, -3500) and not ice(-2800, -2800) and ice(-2500, -2500)
assert abs(glaciers.share(m) * 100 - (4 + 8 + 0.04)) < 0.2, glaciers.share(m) * 100       # km2 (outlines drawn 5 m wide)
assert glaciers.mask(dict(elements=[]), LAT, LON, SIZE) is None
assert glaciers.mask(dict(elements=[e for e in els if e.get('tags', {}).get('glacier:type')]), LAT, LON, SIZE) is None

# in the map: the environment settings get the game's own layout (Zermatt's header and sizes), and everything stored
# after them moves along
um, ue = (gamedata.template_file(builder.TMAP + e) for e in ('.umap', '.uexp'))
i, o, size = builder.environment(um)
ue = builder.patch_environment(um, ue, 4000.0, 1500.0)
um2, ue2 = builder.patch_glaciers(um, ue, m)
i2, o2, size2 = builder.environment(um2)
assert (i2, o2, size2 - size, len(ue2) - len(ue), len(um2)) == (i, o, 4 + 1024 * 1024 + 8, size2 - size, len(um))
assert ue2[o:o + 10].hex() == '00060208010a05063903', ue2[o:o + 10].hex()
n, = struct.unpack_from('<i', ue2, o + 22)
assert n == 1024 * 1024 and ue2[o + 26:o + 26 + n] == m.tobytes()
assert struct.unpack_from('<2i2f', ue2, o + 26 + n) == (1024, 1024, 4000.0, 1500.0), 'its size, then peak and base'
f, f2 = lh.parse(um)[0], lh.parse(um2)[0]
assert f2['bulk_data_start'][1] - f['bulk_data_start'][1] == size2 - size
count, start = f['exports_count'][1], f['exports_offset'][1]
stride = ((f['cell_imports_offset'][1] if f['cell_imports_offset'][1] > 0 else f['depends_offset'][1]) - start) // count
end, end2 = 0, 0
for k in range(count):
    (s, a), (s2, a2) = (struct.unpack_from('<qq', b, start + k * stride + 28) for b in (um, um2))
    if k != i:
        assert s == s2 and ue[a - len(um):a - len(um) + s] == ue2[a2 - len(um2):a2 - len(um2) + s2], 'export %d' % k
    end, end2 = max(end, a + s), max(end2, a2 + s2)
assert end2 - end == size2 - size
try:
    builder.patch_glaciers(um2, ue2, m)
    raise AssertionError('patched twice')
except ValueError:
    pass

# no trees on the ice; the others stand where they stood without it
G, SP = trees.G, SIZE / (trees.G - 1)
yy, xx = np.mgrid[0:G, 0:G]
H = np.rint((np.hypot(xx - G / 2, yy - G / 2) / G) * 30000 - 32768).astype(np.int64)
SC = 1500.0 / 65535
species = {'Spruce': [(z, c, 'SM_%d_%d' % (z, c)) for z in range(4) for c in (0, 1, 2)]}


def forest(ice_mask):
    rec = trees.forest(H, 500.0, SP, SC, 'SwissAlps', 2200.0, 0.0, species, ['Spruce'], 7, max_trees=60000, ice=ice_mask)[0]
    a = np.frombuffer(rec, np.uint8).reshape(-1, trees.STRIDE)[:, :8].copy().view('<i4') / 1000.0
    return {tuple(p) for p in a.tolist()}


every, off = forest(None), forest(m)
on = {p for p in every if glaciers.on_ice(m, p[0] / SIZE, p[1] / SIZE)}
assert len(on) > 500 and off == every - on, (len(every), len(on), len(off))

# downloaded once, kept with the map; no question asked where all is below the treeline or made up; a failed download is told apart
with tempfile.TemporaryDirectory() as tmp:
    asked, job, real = [], types.SimpleNamespace(cancel=net.NEVER), glaciers.fetch
    f = Path(tmp) / 'glaciers.json'

    def ask(peak, biome='SwissAlps', **more):
        spec = dict(lat=LAT, lon=LON, size_m=SIZE, biome=biome, slug='x', **more)
        api.Api._glaciers(job, spec, peak, f, lambda *a: None)
        return spec['glaciers']

    def busy(*a):
        raise resort.ResortError('busy')
    try:
        glaciers.fetch = busy
        assert ask(1000.0) is None and ask(4000.0) is False and not f.exists()
        glaciers.fetch = lambda *a: asked.append(1) or json.dumps(dict(elements=els)).encode()
        assert ask(4000.0, fictional=True) is None and not asked
        assert ask(4000.0) is True and ask(4000.0) is True and len(asked) == 1 and f.is_file()
    finally:
        glaciers.fetch = real
for osm in (False, True):
    want = builder.recipe(dict(osm=osm))
    assert [builder.recipe(dict(osm=osm), dict(glaciers=g)) for g in (3.5, None, False)] == [want, want, want - 1]
print('glaciers: all checks passed')
