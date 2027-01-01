"""The game's biomes (all 26 of its December 2026 builds, CL9596 to CL9963: Interior BC, Pyrenees, Southwest, Central
Idaho, Northern Rockies and the French, Austrian, Italian and Japanese Alps came with them): automatic choice from the
location, default treeline / snowfall and the tree mix.

The automatic biome is the biome of the nearest real resort in the game's own map list (DA_LevelRegistry: every entry
has a latitude, longitude and biome), so a window in Chile gets the Andes, one in Norway the Scandes, one near Revelstoke
Interior BC, and so on.
Trees: the species come from the game's own niche model (ecology.py: the biome's roster and each species' niche, read
from the game); each tree's size / health from the species' patterns on the game's maps, its scale like the game's trees
at the same relative elevation (the 'sb' look: Sugar Bowl's trees, 'mrg': Mad River Glen's; measured once, offline:
data/forest_stats.json), with the meshes the game itself uses for that species.
"""
from . import geo

# (name, latitude, longitude, biome) of the game's own map entries (CL9963 = build 27524405, the same as CL9891's:
# DA_LevelRegistry without its retired entries; names are the resorts', the game's own map names are those of their peaks)
STOCK = [
    ('Whistler Blackcomb', 50.087, -122.921, 'CoastMountains'), ('Lake Louise', 51.442, -116.165, 'CanadianRockies'),
    ('Sunshine Village', 51.078, -115.776, 'CanadianRockies'), ('Kicking Horse', 51.298, -117.048, 'InteriorCanada'),
    ('Revelstoke', 50.958, -118.164, 'InteriorCanada'), ('Are', 63.400, 13.035, 'Scandes'),
    ('Hemsedal', 60.876, 8.530, 'Scandes'), ('Trysil', 61.308, 12.172, 'Scandes'),
    ('Niseko', 42.862, 140.678, 'Hokkaido'), ('Rusutsu', 42.742, 140.908, 'Hokkaido'),
    ('Furano', 43.314, 142.360, 'Hokkaido'), ('Yongpyong', 37.644, 128.681, 'Taebaek'),
    ('High1', 37.209, 128.830, 'Taebaek'), ('Muju', 35.885, 127.740, 'Taebaek'),
    ('Changbaishan', 42.102, 127.494, 'Changbai'), ('Beidahu', 43.412, 126.655, 'Changbai'),
    ('Songhua Lake', 43.673, 126.618, 'Changbai'), ('Thredbo', -36.503, 148.305, 'AustralianAlps'),
    ('Perisher', -36.394, 148.397, 'AustralianAlps'), ('Mt Buller', -37.146, 146.436, 'AustralianAlps'),
    ('The Remarkables', -45.055, 168.820, 'SouthernAlpsNZ'), ('Cardrona', -44.874, 168.948, 'SouthernAlpsNZ'),
    ('Coronet Peak', -44.920, 168.733, 'SouthernAlpsNZ'), ('Valle Nevado', -33.342, -70.273, 'Andes'),
    ('Portillo', -32.835, -70.128, 'Andes'), ('Cerro Catedral', -41.167, -71.442, 'Patagonia'),
    ('Mauna Kea', 19.821, -155.468, 'HawaiiAlpine'), ('Zermatt', 46.005, 7.735, 'SwissAlps'),
    ('Livigno', 46.525, 10.120, 'ItalianAlps'), ('Murren', 46.558, 7.864, 'SwissAlps'),
    ('Chamonix', 45.945, 6.904, 'FrenchAlps'), ("Val d'Isere-Tignes", 45.455, 6.945, 'FrenchAlps'),
    ('Courchevel', 45.400, 6.625, 'FrenchAlps'), ("Alpe d'Huez", 45.110, 6.085, 'FrenchAlps'),
    ('Verbier', 46.090, 7.270, 'SwissAlps'), ('St Moritz', 46.505, 9.805, 'SwissAlps'),
    ('St Anton', 47.145, 10.235, 'AustrianAlps'), ('Kitzbuehel', 47.425, 12.365, 'AustrianAlps'),
    ('Ischgl', 46.970, 10.300, 'AustrianAlps'), ('Soelden', 46.950, 10.970, 'AustrianAlps'),
    ('Cortina', 46.530, 12.120, 'ItalianAlps'), ('Val Gardena', 46.570, 11.730, 'ItalianAlps'),
    ('Grandvalira', 42.555, 1.705, 'Pyrenees'), ('Baqueira-Beret', 42.700, 0.955, 'Pyrenees'),
    ('Saint-Lary', 42.830, 0.290, 'Pyrenees'), ('Hakuba', 36.700, 137.820, 'JapanAlps'),
    ('Nozawa Onsen', 36.920, 138.470, 'JapanAlps'), ('Shiga Kogen', 36.750, 138.510, 'JapanAlps'),
    ('Soda Springs', 39.320, -120.380, 'Tahoe'), ('Sugar Bowl', 39.300, -120.330, 'Tahoe'),
    ('Palisades Tahoe', 39.200, -120.240, 'Tahoe'), ('Mammoth', 37.651, -119.037, 'Tahoe'),
    ('Sunlight', 39.400, -107.340, 'Rockies'), ('Steamboat', 40.460, -106.810, 'Rockies'),
    ('Vail', 39.620, -106.380, 'Rockies'), ('Taos', 36.596, -105.454, 'Southwest'),
    ('Telluride', 37.938, -107.812, 'Rockies'), ('Aspen Snowmass', 39.208, -106.949, 'Rockies'),
    ('Sun Valley', 43.671, -114.364, 'CentralIdaho'), ('Jackson Hole', 43.588, -110.828, 'NorthernRockies'),
    ('Big Sky', 45.286, -111.401, 'NorthernRockies'), ('Brighton', 40.600, -111.580, 'Utah'),
    ('Snowbird', 40.580, -111.660, 'Utah'), ('Park City', 40.650, -111.510, 'Utah'),
    ('Mt Baker', 48.860, -121.680, 'PNW'), ('Crystal Mountain', 46.930, -121.470, 'PNW'),
    ('Mt Bachelor', 43.980, -121.690, 'PNW'), ('Mad River Glen', 44.200, -72.920, 'Northeast'),
    ('Stowe', 44.530, -72.780, 'Northeast'), ('Killington', 43.600, -72.820, 'Northeast'),
]

# look of the trees ('sb' Sugar Bowl's / 'mrg' Mad River Glen's, forest_stats.json), default snowfall (median
# of the biome's own entries), treeline (m) as a + b * (|lat| - lat0), and extra rules
BIOMES = {
    'Northeast': dict(label='Northeast (New England / Quebec)', look='mrg', snow=1.02,
                      treeline=(1250.0, -45.0, 44.0)),
    'Rockies': dict(label='Rocky Mountains (Colorado)', look='sb', snow=1.02, treeline=(3550.0, -110.0, 39.0)),
    'CanadianRockies': dict(label='Canadian Rockies', look='sb', snow=1.0, treeline=(2250.0, -60.0, 51.0)),
    'Tahoe': dict(label='Sierra Nevada / Tahoe', look='sb', snow=1.15, treeline=(3000.0, -150.0, 38.5)),
    'Utah': dict(label='Utah (Wasatch)', look='sb', snow=1.1,
                 treeline=(3300.0, -100.0, 40.6)),
    'PNW': dict(label='Pacific Northwest (Cascades)', look='mrg', snow=1.0,
                treeline=(2400.0, -170.0, 44.0)),
    'CoastMountains': dict(label='Coast Mountains (BC)', look='mrg',
                           snow=1.0, treeline=(1900.0, -60.0, 50.0)),
    'SwissAlps': dict(label='Swiss Alps', look='sb',
                      snow=0.85, treeline=(2200.0, -40.0, 46.0)),
    'Scandes': dict(label='Scandinavia', look='sb',
                    snow=0.75, treeline=(1000.0, -55.0, 61.0)),
    'Hokkaido': dict(label='Hokkaido (Japan)', look='mrg', snow=0.8,
                     treeline=(1100.0, -100.0, 43.0)),
    'Changbai': dict(label='Northeast China', look='sb',
                     snow=0.9, treeline=(2000.0, -60.0, 42.0)),
    'Taebaek': dict(label='Korea', look='mrg', snow=0.9,
                    treeline=(2000.0, 0.0, 37.0)),
    'Andes': dict(label='Andes (Chile / Argentina)', look='sb',
                  snow=1.0, treeline=(2400.0, -60.0, 33.0)),
    'Patagonia': dict(label='Patagonia', look='mrg', snow=1.0, treeline=(1650.0, -45.0, 41.0)),
    'SouthernAlpsNZ': dict(label='New Zealand', look='mrg', snow=0.79, treeline=(1300.0, -30.0, 43.0)),
    'AustralianAlps': dict(label='Australian Alps', look='sb', snow=0.94, treeline=(1850.0, -60.0, 36.5)),
    'HawaiiAlpine': dict(label='Hawaii (alpine)', look=None, snow=1.0, treeline=(0.0, 0.0, 20.0)),
    # the game's biomes of its later updates (CL9596). Look: the nearer of the two to the tree sizes on the game's own
    # maps of the biome (Taos sits between them); snow: median of the biome's map entries; treeline: the game's
    # TreeLineMeters at its reference point, falling with latitude like the real ranges' (Interior BC: Selkirk / Monashee
    # forest limit ~2100-2200 m at 51 N; Pyrenees ~2300 m; Sangre de Cristo ~3500 m at 36.6 N; Sawtooth / Salmon River
    # Mts ~2900 m; Tetons ~3000 m at 43.6 N, falling north like Colorado's; French, Austrian and Italian Alps
    # 2000-2200 m, ~40 m per degree north like the Swiss; Japan Alps (Hakuba) ~2500 m at 36.7 N, ~100 m per degree like
    # Hokkaido's)
    'InteriorCanada': dict(label='Interior BC (Selkirks / Purcells)', look='mrg', snow=1.0,
                           treeline=(2100.0, -60.0, 51.0)),
    'Pyrenees': dict(label='Pyrenees (Spain / Andorra / France)', look='mrg', snow=0.74,
                     treeline=(2300.0, -60.0, 42.6)),
    'Southwest': dict(label='Southwest (Taos / New Mexico)', look='sb', snow=1.0,
                      treeline=(3500.0, -110.0, 36.6)),
    'CentralIdaho': dict(label='Central Idaho (Sun Valley)', look='sb', snow=1.0,
                         treeline=(2900.0, -100.0, 43.7)),
    'NorthernRockies': dict(label='Northern Rockies (Montana / Wyoming)', look='mrg', snow=1.0,
                            treeline=(3000.0, -110.0, 43.6)),
    'FrenchAlps': dict(label='French Alps', look='mrg', snow=0.81, treeline=(2100.0, -40.0, 45.9)),
    'AustrianAlps': dict(label='Austrian Alps', look='mrg', snow=0.79, treeline=(2000.0, -40.0, 47.1)),
    'ItalianAlps': dict(label='Italian Alps & Dolomites', look='mrg', snow=0.86, treeline=(2200.0, -40.0, 46.5)),
    'JapanAlps': dict(label='Japanese Alps (Honshu)', look='sb', snow=0.96, treeline=(2500.0, -100.0, 36.7)),
}


def nearest(lat, lon):
    """(stock resort name, biome, distance km) closest to the point"""
    best = min(STOCK, key=lambda s: geo.haversine_km(lat, lon, s[1], s[2]))
    return best[0], best[3], geo.haversine_km(lat, lon, best[1], best[2])


def place(biome):
    """where a made-up mountain of the biome goes unless the player moves it: near its first resort, not on it"""
    s = next(s for s in STOCK if s[3] == biome)
    return [round(s[1] + 0.15, 3), round(s[2] + 0.15, 3)]


def default_treeline(biome, lat):
    a, b, lat0 = BIOMES[biome]['treeline']
    return max(0.0, a + b * (abs(lat) - lat0))


def defaults(lat, lon):
    name, biome, km = nearest(lat, lon)
    return dict(biome=biome, near=name, near_km=round(km), treeline=round(default_treeline(biome, lat)),
                snow=BIOMES[biome]['snow'], treelines={b: round(default_treeline(b, lat)) for b in BIOMES},
                snows={b: v['snow'] for b, v in BIOMES.items()})


# AverageAnnualSnowfallInches of the game's DA_BiomeSettings_* (CL9891, CL9963): the game shows a map's snowfall as this
# times the map's snowfall multiplier (Utah at 1.10: 385"/yr). Southwest's asset stores none (the game has no figure to
# show for it: no entry here, the page shows no inches).
SNOWFALL_IN = dict(SwissAlps=265, Andes=288, AustralianAlps=80, CanadianRockies=270, Changbai=70, CoastMountains=460,
                   HawaiiAlpine=40, Hokkaido=590, Northeast=182, PNW=388, Patagonia=118, Rockies=274, Scandes=160,
                   SouthernAlpsNZ=150, Taebaek=100, Tahoe=275, Utah=350, InteriorCanada=352, Pyrenees=190,
                   CentralIdaho=220, NorthernRockies=430, FrenchAlps=270, AustrianAlps=280, ItalianAlps=210,
                   JapanAlps=415)
# biomes the game has since renamed: maps made with the old name are rebuilt with the new one
RENAMED = {'Alps': 'SwissAlps'}


def listing():
    return [dict(id=k, label=v['label'], snow=v['snow'], snow_in=SNOWFALL_IN.get(k), place=place(k))
            for k, v in sorted(BIOMES.items(), key=lambda kv: kv[1]['label'])]
