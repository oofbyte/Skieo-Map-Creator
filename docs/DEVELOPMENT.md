# Developing the Map Creator

How the maps are built, how to run and build the app from source, where things are, and how a release is made.
For players, see the [README](../README.md).

## How it works

1. **Elevation** (`dem.py`, the sources in `dem_sources.py`): the finest open bare-earth model covering the square,
   then the next ones for what it leaves (a border, gaps), each matched to the level of the finer one along the edge
   and blended in over 24 grid steps (`dem.merge`). Order: USGS 3DEP in the US; LidarBC, Ontario's lidar DTM; then
   Mapterhorn (tiles.mapterhorn.com: the open national models in one Terrarium tile set, whose zoom 13 and finer
   tiles exist only where it has national data); then each country's own server (swisstopo, IGN France and Spain,
   BEV, Kartverket, GSI, NRCan HRDEM, CUZK, NSW, Bolzano, Piemonte, Lombardia, INGV TINITALY) for what Mapterhorn
   lacks or when it can't be reached; AWS Terrain Tiles (~30 m) for the rest. A source is a server that resamples
   (WCS, WMS, ArcGIS ImageServer: `dem.Gridded`, `dem.ImageServer`), web Mercator tiles (`dem.XyzTiles`) or
   GeoTIFF tiles read with range requests (`dem.Tiled`, `cog.py`: the overview the grid needs, only the tiles under
   the square; LZW goes to Pillow's libtiff, Deflate and the predictors are decoded with numpy, so no imagecodecs).
   Each raster is sampled from its own projection (`crs.py`: transverse Mercator, Lambert conic and azimuthal, polar
   stereographic, LV95, Helmert datum shifts, forward only) onto the game's 2017 x 2017 landscape grid on a local
   transverse Mercator projection (`geo.py`). A map keeps its heights (`maps/<slug>/dem.npy`), which Rebuild builds
   on again, and the ids of the sources it was made from (`'ca_bc_lidar+mapterhorn'`), which a map made before the
   heights were kept loads again (the old `'3dep'`, `'3dep2'` and `'terrarium'` give the terrain of 1.10 bit for bit);
   `dem_sources.VERSION` goes up when sources change.
   A **fictional mountain** (`fictional.py`) takes this step's place: a height grid like `dem.load`'s, grown from a rough
   sketch (a ready shape, or the player's from the sketch view, `web/sketch3d.js`) by simulated river erosion, then
   given the ground of the region's real mountains by a small neural network (`grower.py`, numpy only, on the
   processor; weights in `data/mountains.npz`). Should the network fail, the erosion does it all. `PARAMS`
   there is the one list of the page's values (`web/fictional.js` makes the sliders from it) and `REGIONS` holds each
   biome's measured vertical drop, valley height and slopes. The map keeps its settings in `fictional.json`; the same
   settings and seed give the same mountain.
2. **The template and the game's data**: every map is the Map Creator's own template (`data/map_template.zip`), made from
   scratch in the mod kit and laid out like the game's own maps: a level (landscape of 32 x 32 components, the
   environment settings, the edge wall, the game mode and the shared level), a forest, map
   preview, height texture and starting save asset, each of the game's own classes holding only our values (see
   "The map template" below). `gamedata.py` reads from the player's game, with retoc, into a cache: the stock map
   Mad River Glen for one thing only, the compiled terrain material that every game map carries (made from the
   material's node graph, which only the game's developer has); and that map's layout, which must still be the one the
   template was made for (`engine/stockcheck.py`), plus the tree species and biomes. It dry-runs every writer before
   the first build. Nothing of the game's ships with the Map Creator, and no game map is copied. retoc reads the game's
   `Content/Paks` folder itself (`system.game_containers`): it mounts only the containers right in the folder, not
   `~mods`, so no mod's copy of a package comes out. Only when another container sits next to the game's are the
   game's set apart in a work folder: hard links, or copies on drives without them (exFAT: `[WinError 1]`, and the
   17 GB base container took up to 20 minutes to copy).
3. **Build** (`builder.py`): the template is filled in:
   - **Heights and scale:** landscape heights and all their mip levels (made the way Unreal makes them), edge-normal
     rings and grid scale (`engine/terrain_write.py`, `engine/provider_write.py`); component bounds and collision;
     the map frame (size, height scale); and the edge wall, whose edge the terrain is fitted to (`engine/map_frame.py`).
   - **Forest:** in the game's baked-obstacle format (`trees.py`): stands of the tree species the game's own maps of
     the biome have, mixed and placed by height, slope, sun, wetness and ridges as there (`ecology.py`,
     `data/tree_patterns.json`, see below), conifers only near the summits (`biomes.py`). The game's frame rate goes
     with the tree instances it draws (every tree and each living broadleaf or larch canopy: shadow and wind each frame,
     however far), not with their triangles, so a forest over its budget (`trees.tree_budget`: the Max trees count,
     at most `trees.TREE_BUDGET` instances, as many as the game's own biggest maps, unless the map is made in
     experimental mode) thins out, least around the lifts and trails, the trees it keeps a size larger where that
     keeps the ground covered (`data/tree_meshes.json`: the meshes of each kind of tree, see below).
   - **Terrain material:** a package of the map's own (`MI_<slug>_Terrain`) holding the game's compiled terrain
     material instance, taken from the stock map in the player's game with the package around it made new
     (`engine/terrain_material.py`: the stock map's name and import tables kept, so the material's data is used as
     it is), with the Map Creator's settings (`engine/material_params.py`). Its compiled shader maps are looked up
     by hash in the game's shader library, so a game update that recompiles the game's shaders (CL9596 -> CL9761,
     CL9891 -> CL9963, CL10036 -> CL10101, CL10231 -> CL10564) leaves every map built before it with a material that
     can't load: the ground shows dark grey and without snow, which the landscape material draws.
     `builder.material_signature` (the stock material's hash and the settings) goes into the game data cache and each
     map's `map.json` (`material`); a map whose material isn't the game's of now is rebuilt by `api.refresh_maps`, which
     the page starts when the game files are read and when the game is closed (installed maps) or by Install (the
     others). To see a map as it is after such an update without waiting for one, change the last 8 bytes (the hash) of
     the material's shader maps before packaging. **No copies of the shaders in the map:** 1.13.1 put them there, so
     that a map would keep its ground and snow, and CL10564 crashed on every such map. The update had changed the
     layout of the engine's `Scene` uniform buffer; compiled shaders name the layout they were made for by a hash, the
     engine binds nothing for one it doesn't know, and the first draw reads a null pointer. Nothing in the map can
     prevent that, and a dark ground is better than a crash.
   - **Everything else:** the height texture, the map preview (with the map's terrain generation), the preview camera
     (`builder.preview_pose`: where the game's own maps put theirs), and the map list entry. Every renamed string
     keeps its length. A map starts empty, like the game's own maps (none of them has a starting save but the
     tutorial map).
   - **Glaciers** (`glaciers.py`): the OpenStreetMap `natural=glacier` areas of the square (no rock glaciers), asked for
     once and kept with the map (`glaciers.json`; not asked for when all of the map is below the biome's treeline), as the
     mask the game's own maps carry: 1024 x 1024 bytes over the landscape, row 0 = north, 255 on ice. It goes into the
     environment settings (`builder.patch_glaciers`: `BakedGlacierMask`, `BakedGlacierMaskSize`), and `bHasGlaciers` in
     the map list entry gives New Game its Glaciers option. Checked against the game's masks of Whistler, Zermatt,
     Soelden and St. Moritz (CL10564): the same glaciers, the three larger ones within 3 % of their area. New Game
     applies that option to a map's own starting save as well, whatever version the save says it is.
   - **Real trails and lifts** (optional, `resort.py`): the ski area's OpenStreetMap lifts and pistes become the
     game's own lift and trail records in a starting save written from scratch (`startsave.py`: the ticket office
     on the base area, its hub, the trail map's bounds; read and written with `engine/gvas_tree.py`, record layouts
     from `data/save_template.bin` and `data/resort_templates.bin`, blank records of the game's save format; weather,
     snow, staff, money and the date are left to the game), each run's curves as wide as its real cut through the forest in the
     satellite canopy heights (`resort._cuts`), the forest leaves their corridors clear, and the map list entry's
     `InitialSave` makes New Game start from that save. Glades are left out: the ones OSM marks, and runs under tree
     canopy with no cleared corridor in the satellite canopy heights (`canopy.py`). A run drawn twice in OSM is built
     once. Within 300 m of the runs, glades and lifts the forest follows the real tree cover from the same canopy
     heights (`resort.tree_cover`), so open bowls and meadows stay open. Each lift record names its class and
     economy row (`EconomyRowName`, `resort.LIFTS`; drag lifts, rope tows and carpets are the game's surface lifts)
     and opens 9:00-16:00 like a new lift (`resort.OPEN_HOURS`). Trail records carry no hours: the save says it is
     version 51.38, and the game's own upgrade step to 51.103 gives every trail 7:00-16:00 (21:00 with night skiing),
     as in its tutorial save, overwriting any hours written. Neither has season fields, so both run all year.
4. **Pack and install**: retoc `to-zen` packs a `ZZZ_MC_<name>_P` pak. `install.py` adds the map to the game's
   map list (`ZZZ_Registry_P`) and copies it into `Content/Paks/~mods`. An entry's fields are in
   `engine/levelentry.py` (`FIELDS`, 32 since CL10564): after an update that changes them `tests/test_map_list.py` fails
   and the app says so; the new order and types are in the exe's property table for `LevelDefinition`. The game (since CL9750) offers to turn off a
   `~mods` file that stopped it and renames it `<name>.disabled`: install, removal and the map list rebuild delete
   such leftovers of their own files. The game's Mods screen (Steam Workshop, since CL9944) lists our files under
   "Installed by another mod manager"; a Workshop mod can't replace `/Game` assets and has no category for maps.

The window is a local web UI (`web/`: Leaflet map, three.js 3D preview) shown by pywebview: WebView2 on
Windows, WebKit on macOS. `server.py` serves it on 127.0.0.1, with a token-protected tile proxy on its own port.

Mods are not the Map Creator's business any more: they come from Z's Mod Loader. The Mod Library of versions 1.2 to
1.8 (removed in 1.9; its code is in the git history) installed UE4SS, Lua mods and lift and building packs into the
game; `oldmods.py` takes out what it installed, once per game folder, the first time the game is found closed, by its
markers and the hashes of the files it shipped. Installing a map checks that its package holds only a map
(`install.Game.only_a_map`): no asset every mod shares (the build menu, the snow caps, the map list) and none of the
game's own outside the map folders.

## Run from source

Windows 10/11 or macOS on Apple silicon, Python 3.12, Ski-E-O! installed through Steam.

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py
```

On macOS:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
```

## Build the exe and the macOS app

```
packaging\build.bat
```

This makes `dist\SkiEO-Map-Creator.exe`, a single file that bundles `web/`, `data/` and `tools/retoc.exe`.

On macOS, `packaging/build_mac.sh` makes `dist/SkiEO Map Creator.app` (arm64, ad-hoc signed by PyInstaller, not
notarized) with `tools/retoc`, and zips it as `dist/SkiEO-Map-Creator-macOS.zip`.

## macOS

What differs between the platforms is in `skieo_creator/system.py`. On macOS:

- The game folder is `<Steam>/steamapps/common/skieogame/Ski-E-O.app/Contents/UE`, so every
  `SkiResortSimulator/...` path is the same as on Windows (the paks are `SkiResortSimulator-Mac.*`). Maps go into
  `Content/Paks/~mods` inside the game's app bundle; the game loads them from there. Work folders go next to the
  bundle, never inside it.
- `tools/retoc` is retoc v0.1.5's `aarch64-apple-darwin` release build, the same version as `tools/retoc.exe`. Its
  Oodle library (`liboo2coremac64.2.9.10.dylib`) downloads next to the copy in the app folder on first use.
- Experimental mode is off and hidden (`install.TREES_UNCAPPED`): Oof's Tree Limit, which lets the game show more
  than 1.5 million trees, is a Windows mod. `restore_tree_limit` has nothing to do (the macOS game was never patched).
- The app is not replaced in place on update: a newer release with `SkiEO-Map-Creator-macOS.zip` is offered and its
  page opens.
- The old Mod Library never shipped for macOS, so `oldmods.py` doesn't run there.
- HTTPS trusts the root certificates of the Mac's keychains (`net.keychain_roots`, read with `security
  find-certificate`): the app's OpenSSL has none of its own, since python.org's looks for a `cert.pem` inside its
  Python.framework, which a player's Mac doesn't have.

## The map template

`data/map_template.zip` is the map every build fills in: a level, forest, map preview, height texture and starting
save asset, made from scratch in the mod kit (`D:\SkiModKit`, the Unreal editor project our asset packs are made in)
by `mod-loader-upload/kit/maptemplate.py`. Its editor script (`SkiModKit/Scripts/kit/build_map_template.py`, with
`MapKit` in the kit's editor module) makes a new level without World Partition and puts in it what the game's own
maps have, from the game's classes in the kit's stub of the game's module: a landscape of 32 x 32 components of 63
quads (heights from a tilted plane, so every component has a height range of its own), the environment settings,
the edge wall, the game mode, and the shared level always loaded. Stand-ins take the place of the game's assets the
level refers to (the terrain and rock materials, the game mode, the shared level) and are never cooked: the level only names them. The landscape's material instances point at a stand-in for
the terrain material package each map gets from the player's game.

`maptemplate.py` cooks only the template's packages, converts them to the 5.7 layout retoc reads, checks retoc takes
them (to-zen and back), and checks the template against the game's own map (same classes, properties and export
sizes) and against every writer of the Map Creator. It records the stock map's layout (`engine/stockcheck.py`), which
`gamedata.py` compares with the player's game, and the template's landscape and heightfield GUIDs, which every map
gets its own of (`builder.map_guids`: the engine shares terrain collision between components of the same
HeightfieldGuid). Make the template again after a game update that changes the map classes (the Map
Creator then says it needs an update) or the engine:

```
python <mod-loader-upload>\kit\stubgen.py <UHT header dump>\SkiResortSimulator D:\SkiModKit\SkiResortSimulator\Source\SkiResortSimulator
python <mod-loader-upload>\kit\build.py --cpp
python <mod-loader-upload>\kit\maptemplate.py
```

(`build.py --cpp` rebuilds the kit's C++ and the asset packs; see `mod-loader-upload/kit/README.md`.)

## Data learned from the game

`data/tree_patterns.json` holds how each biome's tree species are spread over the game's own maps (measured once,
offline; the Map Creator reads no game forest when it builds a map). To make it again
(after a game update that changes the maps' forests), extract the maps' forests and height textures, then run the
learner on them:

```
tools\retoc.exe to-legacy --no-shaders -f DA_BakedObstacles_Map_ -f Materials/Terrain/Generated/ <game>\SkiResortSimulator\Content\Paks <out>
python packaging/make_tree_patterns.py <out>\SkiResortSimulator\Content --check
```

It finds each map's latitude and biome in `biomes.STOCK` (a map missing there is skipped), so bring that list up to
date first. Take only the new biomes from the result unless a biome's own maps changed: a map is rebuilt by itself
after a game update (`api.refresh_maps`) and must keep its trees. CL9963's run (2026-12-19) added nine biomes and left
the others as they were; HawaiiAlpine has none, as its only map has no forest.

`data/tree_meshes.json` holds, for every kind of tree (species, size, state, trunk mesh), how many meshes the game
draws for it (its trunk, and its canopy if it has one) and their triangles, measured from the game's tree meshes. To
make it again (after a game update that changes the trees):

```
tools\retoc.exe to-legacy --no-shaders -f Meshes/Mountain/ -f DA_TreeSpecies_ <game>\SkiResortSimulator\Content\Paks <out>
python packaging/make_tree_meshes.py <out>\SkiResortSimulator\Content
```

`data/forest_stats.json` holds what the game's own forests are like, so the Map Creator plants its own without reading
them: trees per m2, and per look (`biomes.py`: Mad River Glen's trees or Sugar Bowl's) the trees' scale range and
their scales by height and size. To make it again:

```
tools\retoc.exe to-legacy --no-shaders -f DA_BakedObstacles_Map_mad_river_glen_real. -f DA_BakedObstacles_Map_sugar_bowl_real. <game>\SkiResortSimulator\Content\Paks <out>
python packaging/make_forest_stats.py <out>\SkiResortSimulator\Content
```

`data/save_template.bin` holds blank records of the game's save format (the ticket office, its hub, the trail map,
cleared ground) that a starting save is written from (`startsave.py`), and `save_template.json` the game's save
version. Make it again after a game update that changes the save format, from any save of the new version with a
ticket office, and the game's own starting save asset for the version numbers:

```
tools\retoc.exe to-legacy --no-shaders -f InitialSaves/ <game>\SkiResortSimulator\Content\Paks <out>
python packaging/make_save_template.py <a .sav with a ticket office> <out>\SkiResortSimulator\Content\InitialSaves\IS_Map_sugar_bowl_real_tutorial.uexp
```

## Layout

| Path | What |
|---|---|
| `skieo_creator/` | app: `main.py` (window), `api.py` (calls from the page), `system.py` (Windows / macOS differences), `builder.py`, `trees.py`, `dem.py` and `dem_sources.py` (elevation), `fictional.py` and `grower.py` (made-up mountains and the model that details them), `crs.py` (map projections), `cog.py` (GeoTIFFs over range requests), `install.py`, `oldmods.py`, `update.py` ... |
| `skieo_creator/engine/` | writers for the cooked map data (heightmaps, providers, bounds, collision, frame, headers, materials), the terrain material package (`terrain_material.py`), the check of the game's map layout (`stockcheck.py`) |
| `web/` | the UI (HTML / CSS / JS) and vendored Leaflet + three.js |
| `data/` | `map_template.zip`, the map template (see above); `save_template.bin` and `resort_templates.bin`, blank save records (from `packaging/make_save_template.py` and `make_resort_templates.py`); `cacert.pem`, Mozilla's root certificates (certifi's file, `net._tls`); the tree meshes, patterns and forest statistics |
| `tools/` | retoc.exe (MIT, https://github.com/trumank/retoc) and its license, both shipped in the exe; retoc, the macOS build, shipped in the macOS app. Nothing else goes here: `verify_exe.py` fails the release build on any file in `tools/`, `web/` or `data/` the exe doesn't ship (but `tools/retoc`) |
| `packaging/` | PyInstaller spec, build script, icon, version info, credits (`THIRD-PARTY.txt`), `verify_exe.py`; developer scripts the exe doesn't ship, such as `make_tree_patterns.py` and `make_tree_meshes.py` |
| `docs/` | this file and the README's screenshots |
| `tests/ui_drive.py` | scripted UI sessions with screenshots (`search`, `3d`, `3d-offline`, `numbox`, `osm`, ...) |
| `tests/test_resort.py` | self-check of the trail and lift import rules on made-up data |
| `tests/test_fictional.py` | self-check of the made-up mountains: settings, the same seed, slopes, water runs off, the model and what happens without it, mountains from edge to edge, a sketch stays where it was drawn (no game, no downloads) |
| `tests/test_trees.py` | self-check of the forest on a made-up mountain (no game, no downloads) |
| `tests/test_dem.py` | self-check of reading where the USGS elevation image really is (its GeoTIFF tags) |
| `tests/test_elevation.py` | self-check of the map projections against published coordinates, sampling a raster from its projection, merging sources, the COG reader and its decoders |
| `tests/dem_live.py` | live check of each elevation source on a real ski area against Mapterhorn and Terrain Tiles: coverage, offset, and the shift that lines them up (0, 0 when in place); downloads data |
| `tests/test_update.py` | self-check of the self-update (release lookup, checksums, swapping the exe) without the network |
| `tests/test_install.py` | self-check of the map list entries (never a tutorial map, the rebuild after an update, maps of an older format refused and left out) |
| `tests/test_map_list.py` | self-check of the map list entries against the player's own game: every entry of its list is read and written back unchanged, and two maps are added (the second part is skipped without the game) |
| `tests/test_glaciers.py` | self-check of the glaciers: the ice mask from made-up OpenStreetMap data, its place in the map template, no trees on it |
| `tests/test_map_package.py` | self-check that a map package holds only a map, with stand-in containers made from the game's files (skipped without the game) |
| `tests/test_oldmods.py` | self-check of taking out what the old Mod Library installed, in stand-in game folders |
| `tests/test_map_material.py` | self-check of a map's terrain material package made from the player's game: the game's own, with nothing but the settings added (skipped without the game) |
| `tests/test_main.py` | self-check of the empty-window guards (a second try, then a message, with a stand-in window; a browser profile that is still held) |
| `.github/workflows/release.yml` | builds, checks, hashes and attests the exe and the macOS app, attaches them to each release and scans the exe with Microsoft Defender |

## Releasing

1. Bump `VERSION` in `skieo_creator/__init__.py` and the versions in `packaging/version_info.txt`, and add a
   `## vX.Y.Z` section to `CHANGELOG.md`.
2. Push, then run the workflow by hand (**Actions → Release → Run workflow**): it builds and scans the exe without
   releasing anything. Start that exe once: nothing in the workflow does, and installed copies update themselves to
   what a release builds.
3. On GitHub: **Releases → Draft a new release**, create the tag `vX.Y.Z`, and publish. The description can stay
   empty.
4. The workflow builds the exe again from that tag, checks it against the source, and attaches it and `SHA256SUMS.txt` to
   the release, with the notes from `CHANGELOG.md`. It stops if the tag doesn't match the versions in step 1. A
   second job then builds the macOS app on a macOS runner, attaches `SkiEO-Map-Creator-macOS.zip` and adds its line
   to `SHA256SUMS.txt`.
5. The `scan` job scans the attached exe with Microsoft Defender. If it is red because Defender calls the exe a
   threat, report the false alarm to Microsoft: https://www.microsoft.com/en-us/wdsi/filesubmission, as a software
   developer, with the exe from the release and the name in the job's log. An alarm can also come later or from
   another antivirus program (each maker has such a form): the exe is unsigned, and unsigned one-file Python programs
   are often taken for malware.
