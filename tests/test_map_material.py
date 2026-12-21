"""Self-check of a map's terrain material package, made from the player's own game (gamedata.GameData, then
builder.terrain_material): copies of the terrain's shaders that name parameter sets of the map's own, those sets, and the
material's references to them, before the game's own shader maps. The game uses none of it until an update replaces its
shaders, so a mistake would show only then (dark ground, or a crash). Reads the game into a temporary folder. Skipped
without the game, and on macOS (no copies there). usage: python tests/test_map_material.py"""
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from skieo_creator import builder, gamedata, install, paths, system  # noqa: E402
from skieo_creator.engine import legacy_header as lh, material_params as mp, terrain_material as tm  # noqa: E402
from skieo_creator.engine import terrain_shaders as ts  # noqa: E402

found = install.find_game()
if not system.WINDOWS or not found or not found[0]:
    print('map material: skipped (Ski-E-O for Windows not found)')
    sys.exit(0)

with tempfile.TemporaryDirectory() as t:
    paths.GAMEDATA = Path(t)
    # copying the shaders fails: the app works without them, and tries again at its next start (a new GameData)
    unpack, gamedata._unpack, gamedata.log.disabled = gamedata._unpack, None, True
    gd = gamedata.GameData(found[0])
    gd.prepare()
    assert gd.ready() and gd.files()['terrain_sets'] == []
    without = gd.material()
    gamedata._unpack, gamedata.log.disabled = unpack, False
    gd = gamedata.GameData(found[0])
    assert not gd.ready()
    gd.prepare()
    assert gamedata.GameData(found[0]).ready(), 'read once, not again at the next start'
    assert gd.material() != without, 'maps made in between are rebuilt'
    files = gd.files()

    def asset(name):
        p = gd.dir / gamedata.C / (name.removeprefix('/Game/') + '.uasset')
        return p.read_bytes(), p.with_suffix('.uexp').read_bytes()
    game = tm.parameter_sets(asset('/Game/Materials/Terrain/M_Terrain')[0], asset)
assert gd.material() == builder.material_signature(files) != builder.material_signature(dict(files, terrain=b''))
ua, ue = builder.terrain_material(files, builder.Names('test0000000000'))

# the package: the material, then the game's parameter sets under ids of the map's own
f, _, header, exports = mp._exports(ua)
assert [e['cls'] for e in exports] == ['LandscapeMaterialInstanceConstant'] + ['MaterialParameterCollection'] * 2, exports
sets = [ue[e['off'] - header:e['off'] - header + e['size']] for e in exports[1:]]
own = [d[2:18] for d in sets]
assert len(set(own)) == len(game) == 2 and not set(own) & set(game)
assert [d.replace(o, g) for d, o, g in zip(sets, own, game)] == list(game.values()), 'the game\'s default values'

# the material refers to them (property 33, ParameterCollectionParameterValues, after 28, the scalars: 22 bytes an entry,
# its value last), and they are created before its data is read
data = tm.instance(ua, ue)
present, at = mp.read_header(data)
assert 28 in present and 33 in present, present
at += 5                                                      # the parent, a flag
at += 4 + 22 * struct.unpack_from('<i', data, at)[0]
assert struct.unpack_from('<i18xi18xi', data, at) == (2, 2, 3), 'references to the exports 2 and 3'
first, serialized, created = struct.unpack_from('<3i', ua, exports[0]['entry'] + 76)
preload = struct.unpack_from('<%di' % f['preload_count'][1], ua, f['preload_offset'][1])
assert {2, 3} <= set(preload[first + serialized:first + serialized + created]), preload

# the copies name only the map's own sets, the game's shader maps after them (which win) only the game's
_, _, _, places, maps = ts._parse(data)
ends = [p[0] for p in places[1:]] + [len(maps)]
named = [[i in maps[p[0]:end] for i in own + list(game)] for p, end in zip(places, ends)]
assert named == [[True, True, False, False]] * 4 + [[False, False, True, True]] * 4, named
assert [p[1:] for p in places[:4]] == [p[1:] for p in places[4:]], 'for the same platforms and qualities'

print('map material: all checks passed')
