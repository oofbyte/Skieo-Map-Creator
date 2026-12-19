"""Offline checks of the map list entries (skieo_creator/install.py, builder.entry_spec): usage: python tests/test_install.py"""
import json
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from skieo_creator import builder, install  # noqa: E402

# a custom map is never a tutorial map: New Game takes the first tutorial map of the list as THE tutorial map, whose
# "Skip Tutorial" starts it without its starting save (no real lifts and trails)
spec = builder.entry_spec(builder.Names('killingto_ddf8'), 'Killington', 'Northeast', {'PeakElevationFeet': 4241},
                          start_save=True)
assert ['bIsTutorialMap', 'remove'] in spec['set'] and not any(i[0] == 'bIsTutorialMap' and i[1] == 'hex' for i in spec['set'])
assert ['InitialSave', 'initial_save'] in spec['set'] and ['TutorialInitialSave', 'initial_save'] in spec['set']

# a map's entry takes its biome from the game's own map list (apply_entry: the DA_BiomeSettings_* an entry there
# imports), so every biome needs a stock entry; and the nearest stock resort picks the game's newer biomes
from skieo_creator import biomes, ecology  # noqa: E402
assert {s[3] for s in biomes.STOCK} == set(biomes.BIOMES), {s[3] for s in biomes.STOCK} ^ set(biomes.BIOMES)
# every biome's trees follow patterns learned from its maps, but HawaiiAlpine's (its only map has no forest)
assert set(biomes.BIOMES) - set(ecology.patterns()['biomes']) == {'HawaiiAlpine'}, set(ecology.patterns()['biomes'])
for (lat, lon), want in [((50.96, -118.16), 'InteriorCanada'), ((42.70, 0.93), 'Pyrenees'), ((36.60, -105.45), 'Southwest'),
                         ((45.28, -111.40), 'NorthernRockies'), ((36.70, 137.83), 'JapanAlps'), ((46.02, 7.75), 'SwissAlps')]:
    assert biomes.nearest(lat, lon)[1] == want, (lat, lon, biomes.nearest(lat, lon), want)

# ... also maps packaged by 1.7.4 and older (their entries said bIsTutorialMap 01)
old = dict(spec, set=[i for i in spec['set'] if i[0] != 'bIsTutorialMap'] + [['bIsTutorialMap', 'hex', '01']])
fixed = install.custom_entry(old)
assert [i for i in fixed['set'] if i[0] == 'bIsTutorialMap'] == [['bIsTutorialMap', 'remove']], fixed['set']
assert ['DioramaVariantMap', 'ref', 'None', 'None'] in fixed['set'] and 'None' in fixed['add_names']
assert ['InitialSave', 'initial_save'] in fixed['set'], 'the starting save stays'
assert install.custom_entry(fixed)['set'].count(['bIsTutorialMap', 'remove']) == 1

# the map list of maps installed by an older version is rebuilt once, and again after a game update (it holds the game's
# own maps of the version it was built on: an update that adds resorts would stay hidden)
with tempfile.TemporaryDirectory() as tmp:
    g = install.Game(tmp)
    assert not g.registry_stale(), 'nothing installed'
    g.save_state({'format': 1, 'maps': {'mc_x': {'entry': old}}})
    assert g.registry_stale(), 'built by 1.7.4 or older'
    st = g.state()
    st['registry'] = install.REGISTRY_VERSION
    st['registry_game'] = install.gamedata.game_fingerprint(tmp)
    g.save_state(st)
    assert not g.registry_stale()
    assert json.loads(g.state_file.read_text(encoding='utf-8'))['registry'] == install.REGISTRY_VERSION
    st['registry_game'] = 'another game version'
    g.save_state(st)
    assert g.registry_stale(), 'the game was updated since'
    # ... and when a listed map's list is gone: the game turned it off (renamed .disabled) or it was deleted by hand
    st['registry_game'] = install.gamedata.game_fingerprint(tmp)
    st['maps']['mc_x']['format'] = builder.ENTRY_FORMAT
    g.save_state(st)
    assert g.registry_stale(), 'no map list in ~mods'
    for e in ('.pak', '.ucas', '.utoc'):
        (g.mods / (install.REGISTRY_PAK + e)).write_bytes(b'list')
    assert not g.registry_stale()

# the game renames a ~mods file that stopped it to <name>.disabled when the player turns it off: removing (or installing)
# the map clears those too
real = install.is_valid_game, install.game_running
install.is_valid_game, install.game_running = (lambda folder: True), (lambda: False)
try:
    with tempfile.TemporaryDirectory() as tmp:
        g = install.Game(tmp)
        g.mods.mkdir(parents=True)
        files = ['ZZZ_MC_x_P.pak', 'ZZZ_MC_x_P.ucas', 'ZZZ_MC_x_P.utoc']
        (g.mods / 'ZZZ_MC_x_P.pak.disabled').write_bytes(b'off')
        for f in files[1:]:
            (g.mods / f).write_bytes(b'map')
        g.save_state({'format': 1, 'maps': {'mc_x': dict(id='mc_x', name='X', files=files, entry={}, format=None)}})
        g.uninstall('mc_x')
        assert not list(g.mods.glob('ZZZ_MC_*')), list(g.mods.iterdir())
finally:
    install.is_valid_game, install.game_running = real

# a package of a format the game crashes on (made before 1.12, for the game before CL9596) is refused
with tempfile.TemporaryDirectory() as tmp:
    for fmt in (None, 4):
        pkg = Path(tmp) / ('old%s.skimap' % fmt)
        with zipfile.ZipFile(pkg, 'w') as z:
            z.writestr('manifest.json', json.dumps(dict(format=fmt, id='x', name='X', version=1, order=0, entry={},
                                                        files=['ZZZ_MC_x_P.pak'], game_build=0)))
            z.writestr('ZZZ_MC_x_P.pak', b'map')
        try:
            install.Game.read_package(pkg)
            raise AssertionError('accepted a format %s package' % fmt)
        except install.InstallError as e:
            assert 'older version of the Map Creator' in str(e), e
    assert builder.ENTRY_FORMAT in install.FORMATS

# My Maps: a map rebuilt while its old build stays installed (out of the game's list) is offered for install again; a
# map of an older format shows installed while its files are there, so it can be uninstalled
with tempfile.TemporaryDirectory() as tmp:
    from types import SimpleNamespace
    from skieo_creator import api
    (Path(tmp) / 'ZZZ_MC_x_P.pak').write_bytes(b'map')
    state = {}
    me = SimpleNamespace(_gd=None, _game=SimpleNamespace(installed=lambda: state, mods=Path(tmp), folder=Path(tmp)))
    me._material_stale = lambda rec: api.Api._material_stale(me, rec)
    me._there = lambda m: api.Api._there(me, m)
    for rec_fmt, inst_fmt, outdated, installed in ((builder.ENTRY_FORMAT, builder.ENTRY_FORMAT, False, True),
                                                   (builder.ENTRY_FORMAT, None, False, False),
                                                   (None, None, True, True)):
        state[api.PREFIX + 'abc'] = dict(files=['ZZZ_MC_x_P.pak'], format=inst_fmt)
        v = api.Api._map_view(me, dict(slug='abc', name='A', format=rec_fmt, recipe=builder.RECIPE,
                                       spec=dict(lat=46.0, lon=7.7, size_m=6000, biome='Alps')))
        assert (v['outdated'], v['installed'], v['biome']) == (outdated, installed, 'SwissAlps'), (rec_fmt, inst_fmt, v)
    # a rebuild that was never installed (the game was running, the app closed): not installed, so Install is offered
    state[api.PREFIX + 'abc'] = dict(files=['ZZZ_MC_x_P.pak'], format=builder.ENTRY_FORMAT, version=1)
    v = api.Api._map_view(me, dict(slug='abc', name='A', format=builder.ENTRY_FORMAT, recipe=builder.RECIPE, version=2,
                                   spec=dict(lat=46.0, lon=7.7, size_m=6000, biome='SwissAlps')))
    assert not v['installed'] and not v['broken'], v

# the terrain material: maps carrying another game version's compiled instance (its shaders recompiled by a game update:
# dark grey ground, no snow) are "broken" and rebuilt; 1.12.0 kept no signature, so its game fingerprint stands in
with tempfile.TemporaryDirectory() as tmp:
    from types import SimpleNamespace
    from skieo_creator import api
    gd = SimpleNamespace(fp='game2', material=lambda: 'mat2')
    me = SimpleNamespace(_gd=gd)
    F = builder.ENTRY_FORMAT
    for rec, stale in ((dict(format=F, material='mat2'), False), (dict(format=F, material='mat1'), True),
                       (dict(format=F, game_fp='game2'), False), (dict(format=F, game_fp='game1'), True),
                       (dict(format=4, game_fp='game1'), False)):     # (an older format is "Rebuild needed" anyway)
        assert api.Api._material_stale(me, rec) == stale, rec
    me = SimpleNamespace(_gd=SimpleNamespace(fp='game2', material=lambda: None))
    assert not api.Api._material_stale(me, dict(format=F, material='mat1')), 'unknown until the game files are read'
    # the automatic rebuild (refresh_maps) takes installed maps with an old material and rebuilds the game was running
    # for; never a map that isn't installed, is of an older format, was turned off by the game (.disabled) or could
    # not be rebuilt earlier this run, and nothing before the game files are read
    recs = [dict(slug='old', format=F, material='mat1', version=1), dict(slug='ok', format=F, material='mat2'),
            dict(slug='rebuilt', format=F, material='mat2', version=2), dict(slug='notinst', format=F, material='mat1'),
            dict(slug='fmt4', format=4, game_fp='game1'), dict(slug='v112', format=F, game_fp='game1'),
            dict(slug='v112ok', format=F, game_fp='game2'), dict(slug='off', format=F, material='mat1'),
            dict(slug='failed', format=F, material='mat1')]
    inst = {api.PREFIX + r['slug']: dict(format=r['format'], version=1, files=['ZZZ_MC_%s_P.pak' % r['slug']])
            for r in recs if r['slug'] != 'notinst'}
    for r in recs:
        (Path(tmp) / ('ZZZ_MC_%s_P.pak' % r['slug'] + ('.disabled' if r['slug'] == 'off' else ''))).write_bytes(b'map')
    me = SimpleNamespace(_gd=gd, _game=SimpleNamespace(installed=lambda: inst, mods=Path(tmp)), _records=lambda: recs,
                         _refresh_failed={'failed'})
    me._material_stale = lambda rec: api.Api._material_stale(me, rec)
    me._there = lambda m: api.Api._there(me, m)
    assert [r['slug'] for r in api.Api._refresh_list(me)] == ['old', 'rebuilt', 'v112'], api.Api._refresh_list(me)
    me._gd = SimpleNamespace(fp='game2', material=lambda: None)
    assert api.Api._refresh_list(me) == []

# a map package never replaces a file another mod put in ~mods (its own older files and the app's ZZZ_MC_ maps it may)
real = install.is_valid_game, install.game_running
install.is_valid_game, install.game_running = (lambda folder: True), (lambda: False)
try:
    with tempfile.TemporaryDirectory() as tmp:
        g = install.Game(tmp)
        g.mods.mkdir(parents=True)
        (g.mods / 'ZZZ_Theirs_P.pak').write_bytes(b'theirs')
        pkg = Path(tmp) / 'x.skimap'
        with zipfile.ZipFile(pkg, 'w') as z:
            z.writestr('manifest.json', json.dumps(dict(format=builder.ENTRY_FORMAT, id='x', name='X', version=1, order=0,
                                                        entry={}, files=['ZZZ_Theirs_P.pak'], game_build=0)))
            z.writestr('ZZZ_Theirs_P.pak', b'mine')
        try:
            g.install(pkg)
            raise AssertionError("replaced another mod's file")
        except install.InstallError as e:
            assert 'would replace ZZZ_Theirs_P.pak' in str(e), e
        assert (g.mods / 'ZZZ_Theirs_P.pak').read_bytes() == b'theirs' and not g.installed()
finally:
    install.is_valid_game, install.game_running = real

# macOS: the running game is found by its command line (the kernel's process name is cut to 16 characters there)
calls = []
real_run, real_mac = install.system.subprocess.run, install.system.MAC
install.system.subprocess.run = lambda argv, **kw: calls.append(argv) or type('R', (), {'returncode': 0})()
install.system.MAC = True
try:
    assert install.game_running() and calls == [['pgrep', '-f', 'MacOS/skieogame-Mac-Shipping']], calls
finally:
    install.system.subprocess.run, install.system.MAC = real_run, real_mac

# the game's containers for retoc: its Paks folder itself (retoc doesn't look into ~mods), without hard links or the
# 17 GB copy that made "Reading the game's map files" take 20 minutes and installing fail on exFAT drives (WinError 1);
# a work folder only when another container sits beside the game's
with tempfile.TemporaryDirectory() as tmp:
    paks = Path(tmp) / 'Paks'
    (paks / '~mods').mkdir(parents=True)
    for n in ('global.utoc', 'global.ucas', 'SkiResortSimulator-Windows.utoc', 'SkiResortSimulator-Windows.ucas',
              'SkiResortSimulator-Windows.pak', '~mods/ZZZ_Registry_P.utoc', '~mods/ZZZ_Registry_P.ucas'):
        (paks / n).write_bytes(n.encode())
    assert install.system.game_containers(paks, Path(tmp) / 'w1') == paks and not (Path(tmp) / 'w1').exists()
    (paks / 'Legacy_P.pak').write_bytes(b'mod')                   # a mod's legacy pak beside the game's: a work folder
    w = install.system.game_containers(paks, Path(tmp) / 'w0')
    assert w == Path(tmp) / 'w0' / 'in' and len(list(w.iterdir())) == 4, list(w.iterdir())
    (paks / 'Legacy_P.pak').unlink()
    (paks / 'Loose_P.utoc').write_bytes(b'mod')
    (paks / 'Loose_P.ucas').write_bytes(b'mod')
    real_link = install.system.os.link

    def no_links(src, dst):
        raise OSError(1, 'Incorrect function')                 # what exFAT answers
    install.system.os.link = no_links
    try:
        d = install.system.game_containers(paks, Path(tmp) / 'w2')
    finally:
        install.system.os.link = real_link
    assert d == Path(tmp) / 'w2' / 'in' and sorted(f.name for f in d.iterdir()) == [
        'SkiResortSimulator-Windows.ucas', 'SkiResortSimulator-Windows.utoc', 'global.ucas', 'global.utoc'], list(d.iterdir())
    assert (d / 'global.utoc').read_bytes() == b'global.utoc', 'copied'
    (paks / 'global.ucas').unlink()
    assert install.system.game_containers(paks, Path(tmp) / 'w3') is None
print('install: all checks passed')
