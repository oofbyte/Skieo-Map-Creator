<div align="center">

# Ski-E-O Map Creator

**Turn any real mountain into a playable map for Ski-E-O!**<br>
Real terrain, a forest that fits the region, and the ski area's real trails and lifts, built and installed in a
couple of minutes.

[![Download](https://img.shields.io/github/v/release/oofbyte/Skieo-Map-Creator?label=download&color=2e7d32)](https://github.com/oofbyte/Skieo-Map-Creator/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/oofbyte/Skieo-Map-Creator/total?color=1565c0)](https://github.com/oofbyte/Skieo-Map-Creator/releases)
[![Windows 10 and 11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078d4)](#download-and-play)
[![macOS, Apple silicon](https://img.shields.io/badge/macOS-Apple%20silicon-555)](#download-and-play)
[![MIT license](https://img.shields.io/github/license/oofbyte/Skieo-Map-Creator?color=555)](LICENSE)

<img src="docs/images/whistler-skimap.jpg" alt="Whistler Blackcomb's real trails and lifts in the game's Ski Map" width="100%">

<sub>Whistler Blackcomb from OpenStreetMap: 518 trails and 31 lifts, in the game's own Ski Map.</sub>

</div>

Fan-made; not affiliated with or endorsed by the developers of Ski-E-O!.

## What it does

- **Any mountain on Earth.** Search a ski area, mountain or town, drag the square over it (3 to 20 km wide) and load
  the real elevation: lidar terrain models of 1 to 10 m in the US and in most countries with ski areas (the Alps,
  Scandinavia, Spain, the UK, Japan, New Zealand, Canada and more, see [Elevation data](#elevation-data)), about
  30 m where no open model exists.
- **Fictional mountains.** No real mountain fits? Pick a region and a shape and set the height, slope, valleys and ravines,
  or sketch the outline in 3D with brushes: the Map Creator fills it in with ground like the region's real mountains.
- **Real trails and lifts.** Switch on **Real trails and lifts** and the ski area's runs and lifts from
  OpenStreetMap are built into the map, ready when you start a New Game, each run as wide as its real cut through
  the forest; T-bars, platters, rope tows and magic carpets become the game's own surface lifts. Near the runs the
  forest follows the real tree cover, so open bowls stay open and glades stay wooded.
- **A forest that fits.** The tree species of the game's own maps of the region, mixed and grouped in stands the way
  they are there, with conifers near the summits, up to the treeline, and a tree limit for slower PCs. A map keeps
  at most 1.5 million trees and canopies, about what the game's own biggest maps have, so it runs as smoothly: a
  bigger forest keeps its trees round the lifts and trails, where you play, and grows them a size larger so it
  still looks full. **Experimental mode** allows more, up to the game's full density, at a cost in frame rate (the
  game shows those trees with the **Oof's Tree Limit** mod turned on in Z's Mod Manager).
- **Snow like the game's own maps.** The game makes it on every map and builds it up through the winter.
- **Real glaciers.** Where there are glaciers, the map has them too (from OpenStreetMap), as permanent ice like on the
  game's own maps. New Game's Advanced options can switch them off.
- **3D preview.** Look the terrain over in 3D before you build it.
- **Installs itself.** The map shows up on the game's world map in its real region, with its real elevations and
  climate. **My Maps** reinstalls, removes or rebuilds your maps with the latest fixes.
- **Updates itself** from this page's releases.

## Screenshots

<table>
<tr>
<td width="50%"><img src="docs/images/whistler-3d.jpg" alt="Whistler Blackcomb in the game"></td>
<td width="50%"><img src="docs/images/stratton-3d.jpg" alt="Stratton's trails cut into the forest"></td>
</tr>
<tr>
<td align="center"><sub>Whistler Blackcomb in the game</sub></td>
<td align="center"><sub>Stratton, Vermont: every run cut into the forest</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/images/stratton-skimap.jpg" alt="Stratton in the game's Ski Map"></td>
<td width="50%"><img src="docs/images/vail-skimap.jpg" alt="Vail's front side in the game's Ski Map"></td>
</tr>
<tr>
<td align="center"><sub>Stratton in the Ski Map: 95 trails, 13 lifts</sub></td>
<td align="center"><sub>Vail in the Ski Map: 215 trails, 30 lifts</sub></td>
</tr>
</table>

<img src="docs/images/vail-back-bowls.jpg" alt="Vail's Back Bowls and Blue Sky Basin in the game's Ski Map" width="100%">

<p align="center"><sub>Vail from the west: the Back Bowls and Blue Sky Basin</sub></p>

## Download and play

1. Download it from [Releases](https://github.com/oofbyte/Skieo-Map-Creator/releases/latest):
   - **Windows:** **SkiEO-Map-Creator.exe**. It's one file, no install. Windows may warn because the exe isn't
     code-signed: click **More info**, then **Run anyway**.
   - **macOS:** **SkiEO-Map-Creator-macOS.zip**. Unzip it and move **SkiEO Map Creator.app** to Applications. The app
     isn't notarized by Apple, so the first time macOS refuses to open it: click **Done**, then open **System
     Settings > Privacy & Security**, scroll down and click **Open Anyway** next to SkiEO Map Creator. After that it
     opens normally.
2. Search a mountain or ski area, drag the square over it and press **Load Terrain**.
3. Look over the preview, name your resort, and switch on **Real trails and lifts** for a real ski area.
4. Press **Create Map**. It takes a minute or two; if the game is open, the map is installed as soon as you close it.
5. Start Ski-E-O!, choose **New Game** and pick your map in its region on the world map.

Needs Windows 10 or 11 or a Mac with Apple silicon (wherever the game runs), Ski-E-O! installed through Steam, and
an internet connection. No game files are included: the Map Creator reads what it needs from your own copy of the
game. What changed in each version:
[CHANGELOG.md](CHANGELOG.md).

## Mods

Mods for Ski-E-O, the cheat menu, Anarchy, Speed Control, the Doppelmayr R2 lifts and Alpine Buildings among them, are
installed with [Z's Mod Loader](https://mods.bigz.studio), not the Map Creator. Its installer won't install over the
UE4SS the Map Creator's old Mod Library (versions 1.2 to 1.8) put into the game, so the first time it finds the game
closed, version 1.9 takes out what that library installed: its UE4SS (unless other mods use it), its mods, its lift and
building packs and its merged build menu. Your maps stay.

## Elevation data

Each map takes the finest open terrain model that covers it: bare-earth models (no trees or buildings), mostly from
airborne lidar. Where a square spans a border or a model has gaps, the next one fills in, matched to its level and
blended in. The Terrain card names the sources a map uses; hover over it for their credits, which also go into a
shared map's package.

| Where | Source | Grid | Licence |
|---|---|---|---|
| United States | USGS 3D Elevation Program (3DEP) | 1 to 10 m | public domain |
| Most of Europe, Scandinavia, Japan, New Zealand, Australia, Canada and more | [Mapterhorn](https://mapterhorn.com/attribution): the open national models of each country (swisstopo; IGN France and Spain; BEV and the Austrian states; the German states; Kartverket; Lantmäteriet; MML; the Italian regions and INGV; GUGiK; ÚGKK SR; ČÚZK; ARSO; the Environment Agency and the Scottish and Welsh Governments; GSI; LINZ; Geoscience Australia; NRCan and others) | 0.25 to 10 m | each country's own open licence (CC BY 4.0 and the like) |
| British Columbia, where the province has flown it (most of Revelstoke, Red Mountain, Whitewater, Fernie, Silver Star, Apex, Kimberley) | LidarBC | 1 m | Open Government Licence – British Columbia |
| Ontario | Ontario Digital Terrain Model (lidar-derived) | 0.5 m | Open Government Licence – Ontario |
| New South Wales (Thredbo, Perisher) | NSW Spatial Services | 5 m | CC BY 4.0 |
| The same areas, when Mapterhorn can't be reached | swisstopo swissALTI3D, IGN LiDAR HD, IGN España MDT05, BEV ALS-DGM, Kartverket, GSI, NRCan HRDEM, ČÚZK DMR 5G, Provincia di Bolzano, Regione Piemonte, Regione Lombardia, INGV TINITALY | 1 to 10 m | their own open licences |
| Everywhere else | Terrain Tiles on AWS (Mapzen: SRTM and others) | about 30 m | open data |

About 30 m is all there is so far for Bulgaria, Romania's Carpathians, the Balkans, Greece, Turkey, the Caucasus,
Russia, Alberta's Rockies (Lake Louise, Sunshine), Victoria (Mt Buller, Hotham, Falls Creek), South America, Korea
and China: their national models are not open, or need an account. LidarBC hasn't flown the slopes of Whistler
Blackcomb, Sun Peaks, Kicking Horse, Mt Washington or Manning Park, so they are on about 30 m too. Southern Quebec
(Bromont, Owl's Head, Mont Sainte-Anne) lies inside the area USGS 3DEP covers and takes its 10 m first, as
before. A map keeps its heights, so **Rebuild** keeps its terrain as it was (and the saves on it right), whatever its
sources change later; to get a finer model for a map made before, create it again.

## If something goes wrong

- **The window stays empty (Windows).** The window is drawn by Microsoft Edge WebView2. When it can't start, the Map Creator
  tries once more with a fresh browser profile and graphics acceleration off, then says what went wrong. Usually
  WebView2 is damaged (tools that remove Microsoft Edge often leave it half removed): repair it in Windows Settings >
  Apps > Microsoft Edge WebView2 Runtime > Modify, or install it from
  [Microsoft](https://go.microsoft.com/fwlink/p/?LinkId=2124703).
- **The game closes the first time it starts after installing a map.** That can happen once: start it
  again.
- **The game crashes when it loads a custom map** (since its December 2026 update, CL9596). The map was made with a
  Map Creator before 1.12. My Maps marks such maps **Rebuild needed** and keeps them out of the game's map list:
  rebuild them.
- **The game crashes ("Fatal error") on a map built with Map Creator 1.13.1** (since the game's December 30 update,
  CL10564). Get the latest Map Creator and open it once with the game closed: it rebuilds your installed maps by itself
  (each takes about as long as when you made it). Your resorts on them stay as they are.
- **A custom map's ground is dark grey, without snow, after a game update.** Some game updates (four in December
  2026) recompile the game's shaders, and the ground of the maps built before can't load its material any more. Open the
  Map Creator once with the game closed: it rebuilds your installed maps by itself. Maps that aren't installed are
  rebuilt when you install them.
- **Your antivirus program calls the Map Creator a trojan.** The exe isn't signed and packs Python and its libraries
  into one file, as some malware does, so antivirus programs sometimes take it for some. Don't turn yours off: get the
  exe from this page's releases only, [check it](#verify-a-download), and open an
  [issue](https://github.com/oofbyte/Skieo-Map-Creator/issues) with the antivirus program's name, the exact name it
  gives the threat, the file it names and when it warned (at the download, at the start...), so that the false alarm
  can be reported to its maker. If it has already removed the exe, there is nothing left to check: download it again
  once the false alarm is cleared.
- **The game's Mods screen lists your maps under "Installed by another mod manager".** That is how the game shows
  maps the Map Creator installed; they aren't Steam Workshop items and need nothing there. If the game turned a map
  off after it stopped the game, install it again in My Maps.
- **A big map runs slowly.** The game draws every tree, with its shadow and its sway in the wind, on every frame,
  however far away, so its frame rate goes with the number of trees: Sun Peaks at 14 km with 3.6 million ran at half
  the frame rate of a normal map. Maps built since 1.8.2 keep at most 1.5 million trees and canopies, about what the
  game's own biggest maps have (Whistler: 1.42 million): if yours shows **Rebuild recommended**, rebuild it. Maps
  made in **Experimental mode** with more trees than that run slower by design. (Experimental mode is Windows only:
  Oof's Tree Limit is a Windows mod, so on macOS maps stay within the game's 1.5 million.)
- **A big map has no trees.** The game drops every tree of a map with more than 1.5 million (made in Experimental
  mode, or built before 1.8.2). Turn on **Oof's Tree Limit** in Z's Mod Manager: it raises that limit while the game
  runs, without changing any game file, so game updates don't undo it. My Maps marks those maps **Needs Oof's Tree
  Limit** until it is on. A map built before 1.8.2 can be rebuilt instead, which keeps it under the limit; maps built
  since 1.8.2 outside Experimental mode stay under it and need nothing. (Up to 1.9 the Map Creator raised
  the limit inside the game's exe, which stops the native helpers of Z's Mod Loader; 1.10 puts the game's own value
  back.)
- **Anything else:** press **Copy diagnostics** at the bottom of the Map Creator and paste it into an
  [issue](https://github.com/oofbyte/Skieo-Map-Creator/issues). The log is
  `%LOCALAPPDATA%\SkiEO Map Creator\logs\creator.log` on Windows,
  `~/Library/Application Support/SkiEO Map Creator/logs/creator.log` on macOS.

## Updates

When it starts, the Map Creator looks for a newer release here and asks before updating. The new exe is downloaded
from this page's releases, checked against the release's `SHA256SUMS.txt`, put in place of the old one and started.
Keep the exe in a folder of your own (Desktop, Documents, Downloads) so it can replace itself. **Check for updates**
at the bottom right looks again at any time. On macOS the app doesn't replace itself: when a new version is out, it
asks, then opens the release page to download it. Set the environment variable `SKIEO_NO_UPDATE=1` to skip the check at
start.

## Verify a download

Every release exe is built by GitHub Actions from the tagged source (`.github/workflows/release.yml`); nothing is
built or uploaded by hand. Three ways to check one:

1. **SHA-256**: compare with the hash on the release page and in its `SHA256SUMS.txt`:
   `certutil -hashfile SkiEO-Map-Creator.exe SHA256` (Windows) or `shasum -a 256 SkiEO-Map-Creator-macOS.zip` (macOS)
2. **Build attestation** (signed proof of which workflow run and commit built it), with the
   [GitHub CLI](https://cli.github.com): `gh attestation verify SkiEO-Map-Creator.exe --repo oofbyte/Skieo-Map-Creator`
   (the same for `SkiEO-Map-Creator-macOS.zip`)
3. **Compare with the source yourself**: check out the release tag, then
   ```
   py -3.12 -m pip install -r requirements.txt
   py -3.12 packaging\verify_exe.py SkiEO-Map-Creator.exe
   ```
   It opens the exe and checks every bundled file byte for byte and every app module as compiled code against the
   source, and lists everything else inside (Python and the libraries in `requirements.txt`).

## Privacy

What the app connects to: GitHub at each start (this repository's latest release, for updates), map tiles
(OpenStreetMap, OpenTopoMap, Esri World Imagery), place search (Photon, Nominatim), elevation data (USGS 3DEP, AWS
Terrain Tiles, Mapterhorn and, for the square you load, the national servers in [Elevation data](#elevation-data)),
the OpenStreetMap glaciers of a map that reaches above the treeline (Overpass API)
and, with **Real trails and lifts** on, the OpenStreetMap ski data (Overpass API) and tree canopy
heights (Meta / WRI, AWS Open Data). retoc downloads the Oodle compression library on first use. No accounts, no
telemetry. It writes to `%LOCALAPPDATA%\SkiEO Map Creator` (macOS: `~/Library/Application Support/SkiEO Map
Creator`) and the game's `Content\Paks\~mods` folder, inside the game's `Ski-E-O.app` on macOS (and, once,
takes out what its old Mod Library put into the game, [above](#mods)); never to your saves.

## For developers

How the maps are built, running from source, building the exe, the code layout, the tests and releasing:
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

## License

MIT, see [LICENSE](LICENSE). Bundled third-party software keeps its own license; credits for the libraries, fonts and
data sources are in `packaging/THIRD-PARTY.txt`.
