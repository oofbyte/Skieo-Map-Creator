"""What the Map Creator reads out of the player's own game with retoc -- no game map is copied or shipped.

Maps are built from the Map Creator's own template (data/map_template.zip, made from scratch in the mod kit:
mod-loader-upload/kit/maptemplate.py). From the game, on first start and after every game update, it converts these from
the game's IoStore containers to legacy assets and checks them:
  * the stock map Map_mad_river_glen_real (umap / uexp): its compiled terrain material (the one thing a map has that
    cannot be made from scratch; builder.terrain_material), and its layout, which must still be the one the template
    was made for (engine/stockcheck.py; after a game update that changed it, a Map Creator update is needed)
  * the game assets the template refers to (terrain and rock materials, weather parameters, game mode, shared
    level): that they are still there
  * DA_TreeSpecies_*, DA_BiomeSettings_*: tree variants per species, species per biome
"""
import hashlib
import json
import logging
import os
import shutil
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

from . import paths, system, trees
from .engine import legacy_header as lh
from .engine import stockcheck

log = logging.getLogger(__name__)
C = 'SkiResortSimulator/Content/'
TEMPLATE_SLUG = 'maptemplate000'
STOCK_MAP = 'Map_mad_river_glen_real'
# the game assets the template refers to: /Game/<path>.<extension>
GAME_ASSETS = ['Materials/Terrain/M_Terrain.uasset', 'Materials/Terrain/M_StriatedRock.uasset',
               'Materials/MPC_Weather.uasset', 'Core/BP_SkiResortGameMode.uasset',
               'Maps/Map_Shared.umap', 'Data/DA_BiomeSettings_Northeast.uasset']
FILTERS = ['Maps/Generated/%s.' % STOCK_MAP, 'DA_TreeSpecies_', 'DA_BiomeSettings_'] + [
    a.rsplit('.', 1)[0] + '.' for a in GAME_ASSETS if not a.startswith('Data/DA_BiomeSettings_')]
REQUIRED = [C + 'Maps/Generated/%s.%s' % (STOCK_MAP, e) for e in ('umap', 'uexp')] + [C + a for a in GAME_ASSETS] + [
    'scriptobjects.bin']
FORMAT = 4                                   # bump when the cached layout or the checks change
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0
_template = None


def template_file(name):
    """a file of the map template (data/map_template.zip)"""
    with zipfile.ZipFile(paths.resource('data', 'map_template.zip')) as z:
        return z.read(name)


def template():
    """the map template's template.json: its names, tile layout and the stock map's fingerprint it was made for"""
    global _template
    if _template is None:
        _template = json.loads(template_file('template.json'))
    return _template


class GameDataError(Exception):
    pass


def run_retoc(args, cwd=None):
    exe = paths.retoc()
    r = subprocess.run([str(exe)] + [str(a) for a in args], capture_output=True, text=True, encoding='utf-8',
                       errors='replace', creationflags=NO_WINDOW, cwd=str(cwd or exe.parent))   # retoc prints UTF-8
    if r.returncode != 0:
        out = (r.stderr or r.stdout or '').strip()
        log.error('retoc %s failed: %s', args[:1], out[-2000:])
        if 'oodle' in out.lower():
            raise GameDataError('The Oodle compression library could not be downloaded. Check your internet connection '
                                'and try again.')
        raise GameDataError('Reading or writing game files failed (retoc: %s)' % out[-300:])
    return r


def game_fingerprint(game_folder):
    """changes whenever the game's base containers change (game update / verify)"""
    p = Path(game_folder) / 'SkiResortSimulator' / 'Content' / 'Paks'
    h = hashlib.sha1()
    for f in sorted(p.glob('*.utoc')):
        if f.name.startswith('global.') or f.name.startswith('SkiResortSimulator-'):
            st = f.stat()
            h.update(('%s|%d|%d' % (f.name, st.st_size, int(st.st_mtime))).encode())
    return h.hexdigest()[:16]


def _base_inputs(game_folder, work):
    """the game's own containers, for retoc (system.game_containers)"""
    paks = Path(game_folder) / 'SkiResortSimulator' / 'Content' / 'Paks'
    d = system.game_containers(paks, work)
    if d is None:
        raise GameDataError('The game\'s data files were not found in %s.' % paks)
    return d


class GameData:
    """The game files the Map Creator reads (see the top), extracted and checked once per game version, cached in
    %LOCALAPPDATA%/SkiEO Map Creator/gamedata."""

    def __init__(self, game_folder):
        self.game_folder = Path(game_folder)
        self.fp = game_fingerprint(game_folder)
        self.dir = paths.GAMEDATA / self.fp
        self.info = None

    def ready(self):
        try:
            info = json.loads((self.dir / 'info.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return False
        if info.get('format') != FORMAT or not all((self.dir / r).is_file() for r in REQUIRED):
            return False
        self.info = info
        return True

    def prepare(self, progress=lambda f, t: None):
        if self.ready():
            return self.info
        progress(0.05, 'Reading the game\'s map files (first start or game update)...')
        # work folder next to the game so hard links work (no copy of the multi-GB containers)
        base = system.work_root(self.game_folder)
        try:
            work = Path(tempfile.mkdtemp(prefix='.skieo_creator_', dir=base))
        except OSError:
            work = Path(tempfile.mkdtemp(prefix='skieo_creator_'))
        try:
            src = _base_inputs(self.game_folder, work)
            out = work / 'out'
            args = ['to-legacy', '--no-shaders']
            for flt in FILTERS:
                args += ['-f', flt]
            run_retoc(args + [src, out])
            progress(0.6, 'Checking the game files...')
            missing = [r for r in REQUIRED if not (out / r).is_file()]
            if missing:
                raise GameDataError('This game version is missing files the creator needs (%s). The game may have '
                                    'changed -- check for a Map Creator update.' % ', '.join(Path(m).name for m in missing))
            info = self._validate(out)
            tmp = self.dir.with_name(self.dir.name + '.tmp')
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.copytree(out, tmp)
            (tmp / 'info.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
            shutil.rmtree(self.dir, ignore_errors=True)
            os.replace(tmp, self.dir)
        finally:
            paths.remove_tree(work)
        for old in paths.GAMEDATA.iterdir():                 # keep only this game version
            if old.is_dir() and old.name != self.fp:
                shutil.rmtree(old, ignore_errors=True)
        self.info = info
        progress(1.0, 'Game files ready')
        return info

    # ------------------------------------------------------------ checks

    def _validate(self, root):
        """the game's map layout against the one the template was made for, then a dry run of every writer of the
        builder, so a changed game fails here with a clear message instead of producing a broken map"""
        from . import builder
        g = root / C
        umap = (g / 'Maps/Generated' / (STOCK_MAP + '.umap')).read_bytes()
        uexp = (g / 'Maps/Generated' / (STOCK_MAP + '.uexp')).read_bytes()
        try:
            diff = stockcheck.differences(template()['stock_fingerprint'], stockcheck.fingerprint(umap, uexp))
        except (AssertionError, ValueError, KeyError, IndexError, struct.error) as e:     # a map it can't even read
            diff = ['%s: %s' % (type(e).__name__, e)]
        if diff:
            log.error('the game\'s map layout differs from the template\'s: %s', '; '.join(diff))
            raise GameDataError('This version of Ski-E-O lays its maps out differently from the version the Map '
                                'Creator was made for, so it can\'t build maps for it yet. Check for a Map Creator update. '
                                '(%s)' % '; '.join(diff[:3]))
        try:
            species = {}
            for p in sorted((g / 'Data/Trees').glob('DA_TreeSpecies_*.uasset')):
                species[p.stem.replace('DA_TreeSpecies_', '')] = trees.species_variants(p.read_bytes(), p.with_suffix('.uexp').read_bytes())
            biome_species = {}
            for p in sorted((g / 'Data').glob('DA_BiomeSettings_*.uasset')):
                _, names, _, _ = lh.parse(p.read_bytes())
                biome_species[p.stem.replace('DA_BiomeSettings_', '')] = sorted(
                    n.replace('DA_TreeSpecies_', '') for n in names if n.startswith('DA_TreeSpecies_'))
            builder.check_templates(self.__class__._files(root))
        except (AssertionError, ValueError, KeyError, IndexError, struct.error) as e:
            log.exception('game file check failed')
            raise GameDataError('This version of Ski-E-O changed its map format, so the creator can\'t build maps for '
                                'it yet. Check for a Map Creator update. (%s: %s)' % (type(e).__name__, e))
        if not species or not biome_species:
            raise GameDataError('Tree data was not found in this game version.')
        return dict(format=FORMAT, fingerprint=self.fp, species={k: [list(v) for v in vs] for k, vs in species.items()},
                    biomes=biome_species)

    @staticmethod
    def _files(root):
        """the template's files (data/map_template.zip) and, from the game, the stock map (its terrain material) and
        scriptobjects.bin"""
        g = Path(root) / C
        s, m = TEMPLATE_SLUG, 'Map_%s_real' % TEMPLATE_SLUG
        with zipfile.ZipFile(paths.resource('data', 'map_template.zip')) as z:
            rd = z.read
            files = dict(
                umap=rd(m + '.umap'), uexp=rd(m + '.uexp'), ubulk=rd(m + '.ubulk'), layout=template()['layout'],
                guids=template()['guids'],
                obs_ua=rd('DA_BakedObstacles_%s.uasset' % m), obs_ue=rd('DA_BakedObstacles_%s.uexp' % m),
                pv_ua=rd('DA_MapPreview_%s.uasset' % m), pv_ue=rd('DA_MapPreview_%s.uexp' % m),
                htx_ua=rd('H_%s_Out.uasset' % s), htx_ue=rd('H_%s_Out.uexp' % s),
                is_ua=rd('IS_Map_%s_tuto.uasset' % s), is_ue=rd('IS_Map_%s_tuto.uexp' % s))
        return dict(files, stock_umap=(g / 'Maps/Generated' / (STOCK_MAP + '.umap')).read_bytes(),
                    stock_uexp=(g / 'Maps/Generated' / (STOCK_MAP + '.uexp')).read_bytes(),
                    scriptobjects=(Path(root) / 'scriptobjects.bin').read_bytes())

    def files(self):
        return self._files(self.dir)

    def species(self):
        return {k: [tuple(v) for v in vs] for k, vs in self.info['species'].items()}

    def biome_species(self, biome):
        return self.info['biomes'].get(biome, [])



def preserve_terrain_shaders(game_folder, utoc, material_path):
    """Restore stock terrain shader dependencies omitted by legacy conversion.
    Read hashes from the player's own game. Never ship game shaders in this app.
    """
    import re
    with tempfile.TemporaryDirectory(prefix='shader_refs_', dir=Path(utoc).parent) as td:
        work = Path(td)
        src = _base_inputs(game_folder, work)
        listing = run_retoc(['list', '--path', '--store', src]).stdout
        match = re.search(r'Content/Maps/Generated/' + re.escape(STOCK_MAP) +
                          r'\.umap\s+"StoreEntry \{(.*?)\}"', listing, re.S)
        if not match:
            raise GameDataError('Could not find stock terrain shader dependencies.')
        hashes = re.findall(r'FSHAHash\(([0-9A-Fa-f]{40})\)', match.group(1))
        if not hashes:
            raise GameDataError('Stock terrain shader dependencies are empty.')
        raw = work / 'raw'
        run_retoc(['unpack-raw', utoc, raw])
        manifest = json.loads((raw / 'manifest.json').read_text(encoding='utf-8'))
        paths_map = manifest['chunk_paths']
        matches = [chunk for chunk, path in paths_map.items()
                   if path.endswith(material_path.replace('/Game/', '/Content/') + '.uasset')]
        headers = list((raw / 'chunks').glob('*00000006'))
        if len(matches) != 1 or len(headers) != 1:
            raise GameDataError('Unexpected generated terrain container layout.')
        package_id = int.from_bytes(bytes.fromhex(matches[0])[:8], 'little')
        hp = headers[0]
        header = bytearray(hp.read_bytes())
        magic, version = struct.unpack_from('<II', header)
        if magic != 0x496f436e or version not in (3, 4, 5):
            raise GameDataError('Unsupported shader dependency container version.')
        count, = struct.unpack_from('<I', header, 16)
        ids = struct.unpack_from('<%dQ' % count, header, 20)
        position = ids.index(package_id)
        size_at = 20 + 8 * count
        old_size, = struct.unpack_from('<I', header, size_at)
        buffer_at = size_at + 4
        buffer_end = buffer_at + old_size
        slot = buffer_at + 16 * position + 8
        old_count, = struct.unpack_from('<I', header, slot)
        if old_count:
            raise GameDataError('Generated terrain already has shader dependencies.')
        extra = b''.join(bytes.fromhex(h) for h in dict.fromkeys(hashes))
        # CArrayView serializes count first, followed by a relative offset.
        struct.pack_into('<II', header, slot, len(extra) // 20, buffer_end - slot)
        struct.pack_into('<I', header, size_at, old_size + len(extra))
        if version == 5:
            # The trailing serial-info offset is absolute from the header start.
            serial_at = len(header) - 20
            offset, length = struct.unpack_from('<qq', header, serial_at)
            if offset != serial_at + 16 or length != 4:
                raise GameDataError('Unexpected soft-package reference layout.')
            struct.pack_into('<q', header, serial_at, offset + len(extra))
        header[buffer_end:buffer_end] = extra
        hp.write_bytes(header)
        packed = work / 'packed'
        packed.mkdir()
        rebuilt = packed / Path(utoc).name
        run_retoc(['pack-raw', raw, rebuilt])
        container_id, = struct.unpack_from('<Q', header, 8)
        toc = rebuilt.read_bytes()
        if len(toc) < 64 or toc[:16] != b'-==--==--==--==-':
            raise GameDataError('Repacked container has an invalid TOC header.')
        packed_id, = struct.unpack_from('<Q', toc, 56)
        if packed_id != container_id:
            raise GameDataError('Repacked container ID does not match its header.')
        for suffix in ('.utoc', '.ucas'):
            os.replace(rebuilt.with_suffix(suffix), Path(utoc).with_suffix(suffix))
        log.info('Restored %d stock terrain shader dependencies', len(extra) // 20)
