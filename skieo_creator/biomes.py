"""The game's 26 December 2026 biome regions: automatic choice from the location, default treeline / snowfall and the tree mix.

The automatic biome is the biome of the nearest real resort in the game's own map list (DA_LevelRegistry: every entry
has a latitude, longitude and biome), so a window in Chile gets the Andes, one in Norway the Scandes, and so on.
Trees: the species come from the game's own niche model (ecology.py: the biome's roster and each species' niche, read
from the game); each tree's size / health from the species' patterns on the game's maps, its scale like the game's trees
at the same relative elevation (the 'sb' look: Sugar Bowl's trees, 'mrg': Mad River Glen's; measured once, offline:
data/forest_stats.json), with the meshes the game itself uses for that species.
"""
from . import geo

# (name, latitude, longitude, biome) of the game's own map entries (build 26174965; its Alps are our Swiss Alps)
STOCK = [('Åreskutan (Legacy)', 63.400001525878906, 13.03499984741211, 'Scandes'),
 ('Whistler', 50.08700180053711, -122.9209976196289, 'CoastMountains'),
 ('Lake Louise', 51.44200134277344, -116.16500091552734, 'CanadianRockies'),
 ('Sunshine Village', 51.077999114990234, -115.7760009765625, 'CanadianRockies'),
 ('Kicking Horse', 51.29800033569336, -117.0479965209961, 'InteriorCanada'),
 ('Revelstoke', 50.95830154418945, -118.1635971069336, 'InteriorCanada'),
 ('Are', 63.400001525878906, 13.03499984741211, 'Scandes'),
 ('Hemsedal', 60.875999450683594, 8.529999732971191, 'Scandes'),
 ('Trysil', 61.30799865722656, 12.17199993133545, 'Scandes'),
 ('Niseko', 42.86199951171875, 140.67750549316406, 'Hokkaido'),
 ('Rusutsu', 42.742000579833984, 140.9080047607422, 'Hokkaido'),
 ('Furano', 43.31399917602539, 142.36000061035156, 'Hokkaido'),
 ('Yongpyong', 37.64400100708008, 128.68099975585938, 'Taebaek'),
 ('High1', 37.20899963378906, 128.8300018310547, 'Taebaek'),
 ('Muju', 35.8849983215332, 127.73999786376953, 'Taebaek'),
 ('Changbaishan', 42.102298736572266, 127.49400329589844, 'Changbai'),
 ('Beidahu', 43.412200927734375, 126.65519714355469, 'Changbai'),
 ('Songhua Lake', 43.67319869995117, 126.6177978515625, 'Changbai'),
 ('Thredbo', -36.50299835205078, 148.30499267578125, 'AustralianAlps'),
 ('Perisher', -36.39350128173828, 148.39700317382812, 'AustralianAlps'),
 ('Mt Buller', -37.145999908447266, 146.43600463867188, 'AustralianAlps'),
 ('Remarkables', -45.05500030517578, 168.82000732421875, 'SouthernAlpsNZ'),
 ('Cardrona', -44.874000549316406, 168.947998046875, 'SouthernAlpsNZ'),
 ('Coronet Peak', -44.91999816894531, 168.73300170898438, 'SouthernAlpsNZ'),
 ('Valle Nevado', -33.34199905395508, -70.27349853515625, 'Andes'),
 ('Portillo', -32.834999084472656, -70.12799835205078, 'Andes'),
 ('Cerro Catedral', -41.16699981689453, -71.44200134277344, 'Patagonia'),
 ('Mauna Kea', 19.82069969177246, -155.4680938720703, 'HawaiiAlpine'),
 ('Zermatt', 46.005001068115234, 7.735000133514404, 'SwissAlps'),
 ('Livigno', 46.525001525878906, 10.119999885559082, 'ItalianAlps'),
 ('Murren', 46.557701110839844, 7.86359977722168, 'SwissAlps'),
 ('Chamonix', 45.945098876953125, 6.903800010681152, 'FrenchAlps'),
 ('Val Disere Tignes', 45.45500183105469, 6.945000171661377, 'FrenchAlps'),
 ('Courchevel', 45.400001525878906, 6.625, 'FrenchAlps'),
 ('Alpe Dhuez', 45.11000061035156, 6.085000038146973, 'FrenchAlps'),
 ('Verbier', 46.09000015258789, 7.269999980926514, 'SwissAlps'),
 ('St Moritz', 46.505001068115234, 9.805000305175781, 'SwissAlps'),
 ('St Anton', 47.14500045776367, 10.234999656677246, 'AustrianAlps'),
 ('Kitzbuehel', 47.42499923706055, 12.364999771118164, 'AustrianAlps'),
 ('Ischgl', 46.970001220703125, 10.300000190734863, 'AustrianAlps'),
 ('Soelden', 46.95000076293945, 10.970000267028809, 'AustrianAlps'),
 ('Cortina', 46.529998779296875, 12.119999885559082, 'ItalianAlps'),
 ('Val Gardena', 46.56999969482422, 11.729999542236328, 'ItalianAlps'),
 ('Grandvalira', 42.55500030517578, 1.7050000429153442, 'Pyrenees'),
 ('Baqueira Beret', 42.70000076293945, 0.9549999833106995, 'Pyrenees'),
 ('Saint Lary', 42.83000183105469, 0.28999999165534973, 'Pyrenees'),
 ('Hakuba', 36.70000076293945, 137.82000732421875, 'JapanAlps'),
 ('Nozawa Onsen', 36.91999816894531, 138.47000122070312, 'JapanAlps'),
 ('Shiga Kogen', 36.75, 138.50999450683594, 'JapanAlps'),
 ('Soda Springs', 39.31999969482422, -120.37999725341797, 'Tahoe'),
 ('Sugar Bowl', 39.29999923706055, -120.33000183105469, 'Tahoe'),
 ('Palisades Tahoe', 39.20000076293945, -120.23999786376953, 'Tahoe'),
 ('Mammoth', 37.651100158691406, -119.03690338134766, 'Tahoe'),
 ('Sunlight', 39.400001525878906, -107.33999633789062, 'Rockies'),
 ('Steamboat', 40.459999084472656, -106.80999755859375, 'Rockies'),
 ('Vail', 39.619998931884766, -106.37999725341797, 'Rockies'),
 ('Taos', 36.596099853515625, -105.45439910888672, 'Southwest'),
 ('Telluride', 37.9375, -107.81230163574219, 'Rockies'),
 ('Aspen Snowmass', 39.20840072631836, -106.9489974975586, 'Rockies'),
 ('Sun Valley', 43.67100143432617, -114.36399841308594, 'CentralIdaho'),
 ('Jackson Hole', 43.587501525878906, -110.8279037475586, 'NorthernRockies'),
 ('Big Sky', 45.285701751708984, -111.40119934082031, 'NorthernRockies'),
 ('Brighton', 40.599998474121094, -111.58000183105469, 'Utah'),
 ('Snowbird', 40.58000183105469, -111.66000366210938, 'Utah'),
 ('Park City', 40.650001525878906, -111.51000213623047, 'Utah'),
 ('Mt Baker', 48.86000061035156, -121.68000030517578, 'PNW'),
 ('Crystal Mtn', 46.93000030517578, -121.47000122070312, 'PNW'),
 ('Mt Bachelor', 43.97999954223633, -121.69000244140625, 'PNW'),
 ('Mad River Glen', 44.20000076293945, -72.91999816894531, 'Northeast'),
 ('Stowe', 44.529998779296875, -72.77999877929688, 'Northeast'),
 ('Killington', 43.599998474121094, -72.81999969482422, 'Northeast')]

# look of the trees ('sb' Sugar Bowl's / 'mrg' Mad River Glen's, forest_stats.json), default snowfall (median
# of the biome's own entries), treeline (m) as a + b * (|lat| - lat0), and extra rules
# New-region appearance and treelines inherit an existing climate default.
# Species rosters are read from the actual game assets.
BIOMES = {'Northeast': {'label': 'Northeast (New England / Quebec)',
               'look': 'mrg',
               'snow': 1.0219780206680298,
               'treeline': (1250.0, -45.0, 44.0)},
 'Rockies': {'label': 'Rocky Mountains',
             'look': 'sb',
             'snow': 1.021897792816162,
             'treeline': (3550.0, -110.0, 39.0)},
 'CanadianRockies': {'label': 'Canadian Rockies',
                     'look': 'sb',
                     'snow': 0.9981481730937958,
                     'treeline': (2250.0, -60.0, 51.0)},
 'Tahoe': {'label': 'Sierra Nevada / Tahoe',
           'look': 'sb',
           'snow': 1.1454545259475708,
           'treeline': (3000.0, -150.0, 38.5)},
 'Utah': {'label': 'Utah (Wasatch)',
          'look': 'sb',
          'snow': 1.1028571128845215,
          'treeline': (3300.0, -100.0, 40.6)},
 'PNW': {'label': 'Pacific Northwest (Cascades)',
         'look': 'mrg',
         'snow': 1.0,
         'treeline': (2400.0, -170.0, 44.0)},
 'CoastMountains': {'label': 'Coast Mountains (BC)',
                    'look': 'mrg',
                    'snow': 1.0,
                    'treeline': (1900.0, -60.0, 50.0)},
 'SwissAlps': {'label': 'Swiss Alps',
               'look': 'sb',
               'snow': 0.849056601524353,
               'treeline': (2200.0, -40.0, 46.0)},
 'Scandes': {'label': 'Scandinavia', 'look': 'sb', 'snow': 0.75, 'treeline': (1000.0, -55.0, 61.0)},
 'Hokkaido': {'label': 'Japan (Hokkaido)',
              'look': 'mrg',
              'snow': 0.800000011920929,
              'treeline': (1100.0, -100.0, 43.0)},
 'Changbai': {'label': 'Northeast China',
              'look': 'sb',
              'snow': 0.8999999761581421,
              'treeline': (2000.0, -60.0, 42.0)},
 'Taebaek': {'label': 'Korea', 'look': 'mrg', 'snow': 0.8999999761581421, 'treeline': (2000.0, 0.0, 37.0)},
 'Andes': {'label': 'Andes (Chile / Argentina)',
           'look': 'sb',
           'snow': 0.9999999701976776,
           'treeline': (2400.0, -60.0, 33.0)},
 'Patagonia': {'label': 'Patagonia', 'look': 'mrg', 'snow': 1.0, 'treeline': (1650.0, -45.0, 41.0)},
 'SouthernAlpsNZ': {'label': 'New Zealand',
                    'look': 'mrg',
                    'snow': 0.7866666913032532,
                    'treeline': (1300.0, -30.0, 43.0)},
 'AustralianAlps': {'label': 'Australian Alps',
                    'look': 'sb',
                    'snow': 0.9375,
                    'treeline': (1850.0, -60.0, 36.5)},
 'HawaiiAlpine': {'label': 'Hawaii (alpine)', 'look': None, 'snow': 1.0, 'treeline': (0.0, 0.0, 20.0)},
 'FrenchAlps': {'label': 'French Alps',
                'look': 'sb',
                'snow': 0.8148148059844971,
                'treeline': (2200.0, -40.0, 46.0)},
 'ItalianAlps': {'label': 'Italian Alps',
                 'look': 'sb',
                 'snow': 0.8571428656578064,
                 'treeline': (2200.0, -40.0, 46.0)},
 'AustrianAlps': {'label': 'Austrian Alps',
                  'look': 'sb',
                  'snow': 0.7857142686843872,
                  'treeline': (2200.0, -40.0, 46.0)},
 'Pyrenees': {'label': 'Pyrenees',
              'look': 'sb',
              'snow': 0.7368420958518982,
              'treeline': (2200.0, -40.0, 46.0)},
 'NorthernRockies': {'label': 'Northern Rockies',
                     'look': 'sb',
                     'snow': 0.9988372027873993,
                     'treeline': (3550.0, -110.0, 39.0)},
 'CentralIdaho': {'label': 'Central Idaho', 'look': 'sb', 'snow': 1.0, 'treeline': (3550.0, -110.0, 39.0)},
 'InteriorCanada': {'label': 'Interior Canada',
                    'look': 'sb',
                    'snow': 1.0000000298023224,
                    'treeline': (2250.0, -60.0, 51.0)},
 'Southwest': {'label': 'Southwestern US', 'look': 'sb', 'snow': 1.0, 'treeline': (3550.0, -110.0, 39.0)},
 'JapanAlps': {'label': 'Japan (Honshu / Japanese Alps)',
               'look': 'mrg',
               'snow': 0.9638554453849792,
               'treeline': (1100.0, -100.0, 43.0)}}

def nearest(lat, lon):
    """(stock resort name, biome, distance km) closest to the point"""
    best = min(STOCK, key=lambda s: geo.haversine_km(lat, lon, s[1], s[2]))
    return best[0], best[3], geo.haversine_km(lat, lon, best[1], best[2])


def default_treeline(biome, lat):
    a, b, lat0 = BIOMES[biome]['treeline']
    return max(0.0, a + b * (abs(lat) - lat0))


def defaults(lat, lon):
    name, biome, km = nearest(lat, lon)
    return dict(biome=biome, near=name, near_km=round(km), treeline=round(default_treeline(biome, lat)),
                snow=BIOMES[biome]['snow'], treelines={b: round(default_treeline(b, lat)) for b in BIOMES},
                snows={b: v['snow'] for b, v in BIOMES.items()})


# AverageAnnualSnowfallInches of the game's DA_BiomeSettings_* (build 27421340, CL9596): the game shows a map's snowfall
# as this times the map's snowfall multiplier (Utah at 1.10: 385"/yr)
SNOWFALL_IN = {'Andes': 288,
 'AustralianAlps': 80,
 'AustrianAlps': 280,
 'CanadianRockies': 270,
 'CentralIdaho': 220,
 'Changbai': 70,
 'CoastMountains': 460,
 'FrenchAlps': 270,
 'HawaiiAlpine': 40,
 'Hokkaido': 590,
 'InteriorCanada': 352,
 'ItalianAlps': 210,
 'JapanAlps': 415,
 'Northeast': 182,
 'NorthernRockies': 430,
 'Patagonia': 118,
 'PNW': 388,
 'Pyrenees': 190,
 'Rockies': 274,
 'Scandes': 160,
 'SouthernAlpsNZ': 150,
 'Southwest': None,
 'SwissAlps': 265,
 'Taebaek': 100,
 'Tahoe': 275,
 'Utah': 350}
# biomes the game has since renamed: maps made with the old name are rebuilt with the new one
RENAMED = {'Alps': 'SwissAlps'}


def listing():
    return [dict(id=k, label=v['label'], snow=v['snow'], snow_in=SNOWFALL_IN.get(k))
            for k, v in sorted(BIOMES.items(), key=lambda kv: kv[1]['label'])]


def canonical(biome, lat, lon):
    """Resolve old generic European Alps recipes using their geographic location."""
    if biome != 'Alps':
        return biome
    europe = {'SwissAlps', 'FrenchAlps', 'ItalianAlps', 'AustrianAlps', 'Pyrenees'}
    resorts = [resort for resort in STOCK if resort[3] in europe]
    return min(resorts, key=lambda resort: geo.haversine_km(lat, lon, resort[1], resort[2]))[3]
