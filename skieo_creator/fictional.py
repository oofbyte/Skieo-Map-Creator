"""Made-up mountains: a height grid like dem.load's, grown from a rough sketch instead of downloaded.

The sketch is a small grid of heights: one of the ready shapes (`shape`), or what the player drew in the sketch view.
The land then rises to it while rivers cut into it: the stream power law (Cordonnier et al. 2016, "Large Scale Terrain
Generation from Tectonic Uplift and Fluvial Erosion"), solved from the valley up (Braun & Willett 2013), one numpy step
per distance from the valley. That makes ridges, side valleys and ravines that all drain, as on real mountains; the
uplift is adjusted on the way so the land keeps the sketch's outline. Rock steeper than it can hold slides down (not
where the sketch itself is steeper), and fine ground detail goes on top. The same settings, sketch and seed give the
same mountain.

All but the broad outline comes from the mountain model (`grower.py`), which learned it from the region's real mountains;
the rivers only make the rough shape it starts from. Should the model fail on a computer, the rivers go on to the end
alone."""
import base64
import heapq
import logging

import numpy as np

from . import dem, grower, net

log = logging.getLogger(__name__)

G = dem.G
N = 257                                           # the sketch's grid
MAX_VERT = 3000.0
STEEPEST = 0.3                                    # vertical / size at most: above it hardly any slope is skiable
FLOOR = 0.03                                      # below this share of the height the sketch is valley floor
LEVELS = ((129, 40), (257, 20), (513, 12))        # grid, erosion steps (the last one only without the model)
OVER = 0.12                                       # the land is grown this much past each edge and cropped: the map's edge
                                                  # cuts through mountains like a real one's
# the page's sliders. unit: m (shown in ft or m), deg, % or none; zero: what 0 means; shape: only the ready
# shapes have it (a sketch is what was drawn); more: under "More controls"
PARAMS = {
    'vert_m': dict(label='Vertical drop', lo=100, hi=MAX_VERT, step=10, value=1000, unit='m',
                   hint='From the valley floor to the highest summit.'),
    'peak_m': dict(label='Summit height', lo=0, hi=8800, step=10, value=0, unit='m', zero='auto',
                   hint='Above sea level. Auto puts the valley as high as the region\'s real ones.'),
    'slope': dict(label='Average slope', lo=0, hi=45, step=1, value=0, unit='deg', zero='auto',
                  hint='Starts at the region\'s real average. Greens are about 6-14 degrees, blues 14-22, blacks above. '
                       'It comes as close as the vertical drop and the map\'s size allow.'),
    'peaks': dict(label='Number of peaks', lo=1, hi=40, step=1, value=9, unit='', shape=True,
                  hint='How many mountains share the map: few big ones or many small ones.'),
    'around': dict(label='Surrounding mountains', lo=0, hi=100, step=1, value=55, unit='%', shape=True,
                   hint='How high the mountains round the main one are, compared with it.'),
    'valley_m': dict(label='Valley width', lo=100, hi=2500, step=10, value=600, unit='m', shape=True,
                     hint='The flat floor of the main valley, for the base area.'),
    'carve': dict(label='Ravine depth', lo=0, hi=100, step=1, value=60, unit='%',
                  hint='How deep rivers cut valleys and ravines. 0 keeps the smooth outline.'),
    'spacing_m': dict(label='Ravine spacing', lo=80, hi=1500, step=10, value=380, unit='m', more=True,
                      hint='Close together for many narrow ravines, far apart for a few broad valleys.'),
    'steepest': dict(label='Steepest slope', lo=20, hi=70, step=1, value=38, unit='deg', more=True,
                     hint='Ground steeper than this slides down. What you draw steeper yourself stays.'),
    'cliffs': dict(label='Cliff bands', lo=0, hi=100, step=1, value=0, unit='%', more=True,
                   hint='Steps the steep sides into rock walls with ledges between them.'),
    'point': dict(label='Pointed peaks', lo=0, hi=100, step=1, value=50, unit='%', shape=True, more=True,
                  hint='0 = broad, high mountains; 100 = slim summits over wide low ground.'),
    'sharp': dict(label='Sharp ridges', lo=0, hi=100, step=1, value=85, unit='%', more=True,
                  hint='0 = round, worn-down tops; 100 = knife edges.'),
    'rugged': dict(label='Rough ground', lo=0, hi=100, step=1, value=40, unit='%', more=True,
                   hint='Bumps and rocks on the slopes.'),
}
# region -> (vertical drop, valley floor above sea level, average and steepest slope) of its real mountains: the median of
# 10 km squares round the game's resorts there, measured 2026-12-28 on Mapterhorn's elevation at ~20 m
REGIONS = {
    'Northeast':        (910, 290, 14, 32),
    'Rockies':          (1140, 2360, 19, 40),
    'CanadianRockies':  (1170, 1590, 20, 46),
    'Tahoe':            (880, 1850, 15, 37),
    'Utah':             (1220, 2090, 22, 42),
    'PNW':              (1200, 870, 24, 43),
    'CoastMountains':   (1760, 640, 23, 43),
    'SwissAlps':        (2280, 1200, 28, 56),
    'Scandes':          (1010, 370, 12, 34),
    'Hokkaido':         (1090, 160, 16, 36),
    'Changbai':         (660, 460, 16, 30),
    'Taebaek':          (920, 500, 22, 37),
    'Andes':            (2360, 1810, 28, 50),
    'Patagonia':        (1350, 800, 25, 43),
    'SouthernAlpsNZ':   (1340, 370, 25, 41),
    'AustralianAlps':   (900, 1130, 14, 30),
    'HawaiiAlpine':     (1290, 2890, 12, 27),
    'InteriorCanada':   (1780, 610, 21, 46),
    'Pyrenees':         (1340, 1260, 23, 46),
    'Southwest':        (1340, 2620, 25, 41),
    'CentralIdaho':     (1040, 1720, 24, 36),
    'NorthernRockies':  (1300, 1960, 22, 44),
    'FrenchAlps':       (2370, 910, 26, 53),
    'AustrianAlps':     (1550, 1300, 29, 53),
    'ItalianAlps':      (1720, 1240, 25, 62),
    'JapanAlps':        (1360, 680, 24, 42),
}
# region -> the neighbour whose ground the model gives it: its own Swiss Alps come out a third smooth plains (the real
# ones: 1 %), its own Canadian Rockies lumpy, without summits
GROUND = {'SwissAlps': 'AustrianAlps', 'CanadianRockies': 'NorthernRockies'}
STYLES = {                                        # id -> name on the page, its own defaults
    'range': ('Mountain range', {}),
    'lone': ('Lone peak', {}),
    'twins': ('Twin peaks', {}),
    'spine': ("Dragon's spine (a long ridge)", {}),
    'bowl': ("Giant's bowl (a horseshoe)", dict(carve=55)),
    'volcano': ('Volcano with a crater', dict(carve=40, around=40)),
    'spires': ('Stone spires', dict(carve=35, cliffs=35)),
    'spiral': ("Wizard's spiral (a ramp round to the top)", dict(carve=20, around=45)),
}
FACES = {'any': None, 'north': 90, 'east': 0, 'south': -90, 'west': 180}


class SketchError(ValueError):
    pass


def options():
    """what the page needs to show the controls"""
    return dict(styles=[dict(id=k, label=v[0], defaults=v[1]) for k, v in STYLES.items()], faces=list(FACES),
                regions={k: region(k) for k in REGIONS}, params=[dict(id=k, **v) for k, v in PARAMS.items()],
                steepest=STEEPEST, n=N)


def region(name):
    """the settings a region starts with: its real mountains'"""
    vert, _, slope, steepest = REGIONS[name]
    return dict(vert_m=vert, slope=slope, steepest=steepest)


def clean(p, size_m):
    """the page's settings, checked -> dict(region, style, face, seed, sketch: 0..1 grid or None, every one of PARAMS)"""
    if p.get('style') not in STYLES or p.get('face', 'any') not in FACES or p.get('region') not in REGIONS:
        raise SketchError('Pick a mountain shape.')
    own = dict(region(p['region']), **STYLES[p['style']][1])
    if p.get('sketch'):
        own['slope'] = 0                                                  # as steep as it was drawn
    out = {k: float(np.clip(float(p.get(k, own.get(k, v['value']))), v['lo'], v['hi'])) for k, v in PARAMS.items()}
    out['vert_m'] = min(out['vert_m'], STEEPEST * size_m)
    return dict(out, region=p['region'], style=p['style'], face=p.get('face', 'any'), seed=int(p.get('seed', 1)) % 2 ** 31,
                sketch=decode(p['sketch']) if p.get('sketch') else None)


def base_height(p):
    """metres above sea level of the valley floor"""
    return max(p['peak_m'] - p['vert_m'], 0.0) if p['peak_m'] else float(REGIONS[p['region']][1])


def encode(z):
    """0..1 grid -> the text the page and the map's files hold it as (base64, 16 bits a point)"""
    return base64.b64encode(np.rint(np.clip(z, 0, 1) * 65535).astype('<u2').tobytes()).decode('ascii')


def decode(text):
    try:
        z = np.frombuffer(base64.b64decode(text, validate=True), '<u2')
    except (ValueError, TypeError):
        z = np.empty(0)
    if z.size != N * N:
        raise SketchError('The sketch could not be read. Draw it again.')
    z = z.reshape(N, N).astype(np.float64)
    if np.ptp(z) < 1:
        raise SketchError('The sketch is still flat. Raise some ground first.')
    return (z - z.min()) / np.ptp(z)


# ---------------------------------------------------------------- helpers

def _noise(n, rng, lo, hi, beta=2.0):
    """smooth random field, mean 0, spread 1, with features lo..hi per side (amplitude ~ 1 / frequency ** beta)"""
    m = 2 * n if n <= 1024 else 2048              # (the field repeats every m)
    f = np.hypot(np.fft.fftfreq(m, 1 / m)[:, None], np.fft.rfftfreq(m, 1 / m)[None]) * n / m
    a = np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-9) ** -(beta + 1) * lo ** beta, 0)
    z = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((m, m))) * a, s=(m, m))[:n, :n]
    return (z - z.mean()) / max(z.std(), 1e-12)


def _up(z, n):
    """z on another grid of the same square (cubic: no creases)"""
    t = np.linspace(0, z.shape[0] - 1, n)
    return dem.sample_cubic(z, *np.meshgrid(t, t, indexing='ij'))


def _low(z, sigma):
    """gaussian blur (over the whole grid at once: dem.gaussian takes seconds for wide ones)"""
    pad = int(3 * sigma) + 1
    p = np.pad(z, pad, mode='edge')
    m = p.shape[0]
    f2 = np.fft.fftfreq(m)[:, None] ** 2 + np.fft.rfftfreq(m)[None] ** 2
    return np.fft.irfft2(np.fft.rfft2(p) * np.exp(-2 * (np.pi * sigma) ** 2 * f2), s=(m, m))[pad:-pad, pad:-pad]


def _step(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- the ready shapes

def shape(p, size_m):
    """a ready sketch: heights 0 (valley floor) .. 1 on the N x N grid, turned and bent by the seed. Mountains from edge
    to edge: the style's own among lower ones, and a winding valley past it (at +x) for the base area"""
    style, rng = p['style'], np.random.default_rng([p['seed'], 1])
    t = np.linspace(-1, 1, N)
    y, x = np.meshgrid(t, t, indexing='ij')                               # y runs south, as the map's rows
    a = rng.uniform(-np.pi, np.pi)
    if FACES[p['face']] is not None:
        a = np.radians(FACES[p['face']]) + 0.08 * a
    x, y = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)
    bend = 0.015 if style == 'spiral' else 0.07
    x, y = x + bend * _noise(N, rng, 1.5, 10), y + bend * _noise(N, rng, 1.5, 10)
    r, th = np.hypot(x, y), np.arctan2(y, x)
    cone = lambda d, wide: np.clip(1 - d / wide, 0, 1)
    far = 2 / np.sqrt(p['peaks'])                                         # from peak to peak
    m = int(np.ceil(1.5 / far)) + 1
    others = np.zeros((N, N))
    for i in range(-m, m + 1):                                            # a loose grid of peaks, past the edges too
        for j in range(-m, m + 1):
            cx, cy = (i + rng.uniform(-0.38, 0.38)) * far, (j + 0.5 * (i % 2) + rng.uniform(-0.38, 0.38)) * far
            tall, wide = rng.uniform(0.55, 1), rng.uniform(1.0, 1.45) * far
            np.maximum(others, tall * cone(np.hypot(x - cx, y - cy), wide), out=others)
    others /= others.max()
    if style == 'range':
        h = others
    elif style == 'twins':
        d = rng.uniform(0.32, 0.42)
        h = np.maximum(cone(np.hypot(x - 0.1, y - d), 1.0), rng.uniform(0.84, 0.94) * cone(np.hypot(x + 0.1, y + d), 1.0))
    elif style == 'spine':
        off = np.abs(x + 0.15 - 0.2 * np.sin(y * rng.uniform(2.5, 3.6) + rng.uniform(0, 6)))
        h = cone(off, 0.95) * (0.88 + 0.12 * np.cos(y * rng.uniform(9, 13)))
    elif style == 'bowl':
        gap = 0.1 + 0.9 * _step((np.abs(th) - 0.25) / 0.9)                # open towards the valley
        rim = np.abs(r - 0.52)
        h = np.where(r < 0.52, np.maximum(cone(rim, 0.42) * gap, 0.1 * (x < 0.3)), cone(rim, 0.75) * gap)
    elif style == 'volcano':
        h = cone(r, 1.2) ** 1.25
        rim = 0.76 - 0.09 * np.clip(x / 0.16, -1, 1)                      # lower on one side, to ski out
        h = np.minimum(h, rim - 0.17 + 0.18 * _step(r / 0.17) + 2 * np.maximum(r - 0.2, 0))
    elif style == 'spires':
        h = 0.65 * cone(r, 1.3)
        for _ in range(int(rng.integers(18, 28))):
            b, d = rng.uniform(0, 2 * np.pi), 0.75 * np.sqrt(rng.uniform(0, 1))
            q = np.hypot(x - d * np.cos(b), (y - d * np.sin(b)) * rng.uniform(0.7, 1.4)) / rng.uniform(0.03, 0.055)
            h = np.maximum(h, h + rng.uniform(0.15, 0.4) * _step(1.9 - q) * _step(h / 0.25))
    elif style == 'spiral':
        way = th / (2 * np.pi) + 0.5                                      # a ledge that climbs one storey a turn
        s = cone(r, 1.0) * 4 - way
        h = np.maximum((np.floor(s) + _step((s - np.floor(s) - 0.45) / 0.55) + way) / 4, 0)
    else:
        h = cone(r, 1.15)
    if style != 'range':                                                  # lower mountains round it, to the edges
        rest = p['around'] / 100 * others * _step((r - 0.3) / 0.5)
        h = np.maximum(h, rest) if style == 'spiral' else 0.5 * (h + rest + np.sqrt((h - rest) ** 2 + 0.003))
    h = (h - h.min()) / np.ptp(h)
    if style != 'spiral':
        h = h ** (0.45 * 2.8 ** (p['point'] / 100))                       # 50 %: as little low ground as real ranges
    path = np.abs(x - 0.74 - 0.10 * np.sin(y * rng.uniform(2.5, 4) + rng.uniform(0, 6)))
    h = np.minimum(h, 2.2 * np.maximum(path - p['valley_m'] / size_m, 0))                            # the valley
    return h / h.max()


# ---------------------------------------------------------------- rivers

def _edge(n):
    e = np.zeros((n, n), bool)
    e[0] = e[-1] = e[:, 0] = e[:, -1] = True
    return e


def _drain(h, sea):
    """raise the floor of every hollow, so that water runs from everywhere to the sea cells (priority flood)"""
    n = h.shape[0]
    z, done = h.ravel().tolist(), sea.ravel().tolist()
    q = [(z[i], i) for i in np.flatnonzero(sea).tolist()]
    heapq.heapify(q)
    while q:
        v, i = heapq.heappop(q)
        r, c = divmod(i, n)
        for a in (r - 1, r, r + 1):
            if 0 <= a < n:
                for b in (c - 1, c, c + 1):
                    if 0 <= b < n and not done[a * n + b]:
                        k = a * n + b
                        done[k] = True
                        z[k] = max(z[k], v + 1e-7)
                        heapq.heappush(q, (z[k], k))
    return np.array(z).reshape(n, n)


def _cut(h, sea):
    """a way out of every hollow towards the sea cells: the water cuts through what holds it (Lindsay 2016)"""
    n = h.shape[0]
    z, done, back = h.ravel().tolist(), sea.ravel().tolist(), [-1] * (n * n)
    q = [(z[i], i) for i in np.flatnonzero(sea).tolist()]
    heapq.heapify(q)
    while q:
        _, i = heapq.heappop(q)
        r, c = divmod(i, n)
        for a in (r - 1, r, r + 1):
            if 0 <= a < n:
                for b in (c - 1, c, c + 1):
                    if 0 <= b < n and not done[a * n + b]:
                        k = a * n + b
                        done[k], back[k] = True, i
                        heapq.heappush(q, (z[k], k))
                        v, j = z[k], i
                        while j >= 0 and z[j] >= v:                       # lower the way it came, down to the way out
                            v -= 1e-4
                            z[j] = v
                            j = back[j]
    return np.array(z).reshape(n, n)


def _ends(foot, p):
    """where water may stay: the map's edge and beyond, and a crater or basin that was drawn (foot: the sketch, 0..1)"""
    edge = _edge(foot.shape[0])
    if p['sketch'] is None and p['style'] != 'volcano':
        return edge
    return edge | (_drain(foot, edge) - foot > 0.06)


def _streams(h, sea, dx, silt=0.9, side=0.5, far=6):
    """hollows (metres): they silt up (a deep one that much), and a stream finds its way out: as deep as it has to cut,
    less to its sides (`side` metres a metre, up to `far` points away)"""
    deep = _drain(h, sea) - h
    h = h + np.maximum(min(silt, 0.5) * deep, silt * deep - 6)
    cut = np.pad(h - _cut(h, sea), far)
    for i in range(far):                                                  # (its bed is 5 points wide: it is rounded later)
        for ax in (0, 1):
            for by in (1, -1):
                cut = np.maximum(cut, np.roll(cut, by, ax) - side * dx * (i > 1))
    return h - _low(cut[far:-far, far:-far], 1)                           # (rounded)


def _rivers(h, want, sea, a0, steps, rng, cancel, dt=0.15):
    """land that rises towards the heights `want` against its rivers, on an n x n grid (the map's side is 1). sea: cells
    that stay at `want`, where the water leaves. a0: the ground (area) a slope drains before a stream forms on it: the
    smaller, the more ravines"""
    n = h.shape[0]
    dx, land, ids = (1 + 2 * OVER) / (n - 1), ~sea.ravel(), np.arange(n * n)
    off = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    hop, far = np.array([a * n + b for a, b in off]), np.array([np.hypot(a, b) for a, b in off])
    luck = 1 + 0.7 * rng.random((8, n, n), np.float32)                    # else streams run along the grid's 8 directions
    wide = 0.03 / dx
    low = _low(want, wide) + 0.01
    lift = want / np.sqrt(a0) * 0.3
    for it in range(steps):
        cancel.check()
        p = np.pad(h, 1, constant_values=np.inf)
        drop = np.stack([(h - p[1 + a:n + 1 + a, 1 + b:n + 1 + b]) / np.hypot(a, b) for a, b in off])
        k = np.where(drop > 0, drop * luck, -1).argmax(0).ravel()         # (about) the steepest way down
        root = ~land | (drop.max(0).ravel() <= 0)
        to = np.where(root, ids, ids + hop[k])
        depth, j = (~root).astype(np.int64), to                           # cells to the valley (pointer doubling)
        while True:
            add = depth[j]
            if not add.any():
                break
            depth, j = depth + add, j[j]
        order = np.argsort(depth, kind='stable')
        ends = np.cumsum(np.bincount(depth))
        rows = [order[a:b] for a, b in zip(ends[:-1], ends[1:])]
        area = np.full(n * n, dx * dx)
        for i in reversed(rows):
            np.add.at(area, to[i], area[i])
        z = h.ravel() + (lift * dt * np.sqrt(a0)).ravel()
        z[root] = np.where(land, z, want.ravel())[root]
        f = dt * np.sqrt(area + a0) / (dx * far[k])
        for i in rows:
            z[i] = np.maximum((z[i] + f[i] * z[to[i]]) / (1 + f[i]), z[to[i]] + 1e-7)
        h = z.reshape(n, n)
        if it % 2:                                                        # keep to the sketch's outline
            lift = lift * np.clip(low / (_low(h, wide) + 0.01), 0.6, 1.6)
    return h


def _slide(h, hold, steps, cancel):
    """ground steeper than it holds slides down (hold: the most one cell may be above the next, per cell)"""
    h, hold = h.astype(np.float32), hold.astype(np.float32)               # (twice as fast)
    for _ in range(steps):
        cancel.check()
        out = np.zeros_like(h)
        for ax in (0, 1):
            a, b = [slice(None)] * 2, [slice(None)] * 2
            a[ax], b[ax] = slice(None, -1), slice(1, None)
            a, b = tuple(a), tuple(b)
            d = h[b] - h[a]
            m = np.sign(d) * np.maximum(np.abs(d) - np.maximum(hold[a], hold[b]), 0) * 0.24
            out[a] += m
            out[b] -= m
        h = h + out
    return h.astype(np.float64)


def _tilt(h, dx, vert, fit, target, least, most):
    """the hills between the big forms made higher or lower until the land is about `target` degrees steep on average"""
    low = _low(h, 480 / dx)
    a, b = least, most                                                    # (below `least` it would be a smooth mound)
    for _ in range(9):
        k = (a * b) ** 0.5
        z = fit(low + k * (h - low))
        m = np.degrees(np.arctan(np.hypot(*np.gradient(z, dx))))[z > 0.08 * vert].mean()
        a, b = (k, b) if m < target else (a, k)
    return z


def _detail(rough, foot, sea, p, dx, rng, cancel):
    """the region's real kind of ground on a rough shape (metres, a point every dx): first its big valleys and ranges,
    on a grid eight times as wide, then smaller and smaller things, down to the gullies. foot: the smooth outline
    (metres), of which the narrow things stay if they were drawn or are what the shape is about. sea: where water may
    end"""
    n = rough.shape[0]
    drawn = p['sketch'] is not None or p['style'] in ('volcano', 'spires', 'spiral')
    blur = 1.3 * p['spacing_m']
    most = (0.24 if p['style'] == 'range' else 0.14) * n * dx             # what is narrower than this the model makes anew
    much = np.full((n, n), p['carve'] / 60)
    if drawn:                                                             # ground that was left flat stays calm
        much *= 0.35 + 0.65 * _step(foot / (0.08 * p['vert_m']))
    steep = np.hypot(*np.gradient(_low(rough, 2 * blur / dx), dx))        # (of the hills, not the flat ground round them)
    steep = max(np.percentile(steep[foot > 0.05 * p['vert_m']], 95), 1e-3)
    tall = steep / np.clip(steep, 0.13, 0.27)                             # shown to the model as steep as real mountains
    rough, foot = rough / tall, foot / tall
    for by in (2, 1) if drawn else (8, 4, 2, 1):                          # (heights and widths made smaller: the same slopes)
        lo, hi = grower.BLUR
        if by > 2 and most / by < 1.5 * lo:                               # (would only redo the next one's work)
            continue
        name, m = '/wide' if by > 1 else '', (n - 1) // by + 1
        sigma = float(np.clip(min(blur, most / by), lo, hi))
        w = _up(much, m)
        low = _low(_up(rough, m), sigma / grower.SPACING) / by
        grown = grower.grow(low, GROUND.get(p['region'], p['region']) + name, sigma, rng, cancel)
        rough = by * low + w * by * (grown - low) + np.maximum(1 - w, 0) * (_up(foot, m) - by * low)
        if name:                                                          # big hollows open into broad valleys
            open_ = _streams(rough, _up(sea.astype(float), m) > 0.5, by * dx, silt=0.2, side=0.12, far=20)
            rough += np.minimum(w, 1) * (open_ - rough)
    if drawn:
        rough += np.minimum(much, 1) * (foot - _low(foot, 2 * blur / dx))
    return rough * tall


def generate(p, size_m, cancel=net.NEVER, progress=lambda f, t: None, model=True):
    """p: clean()'s settings -> heights in metres, float32 (G, G) like dem.load's"""
    vert, carve = p['vert_m'], p['carve'] / 100
    rng = np.random.default_rng([p['seed'], 2])
    s = p['sketch'] if p['sketch'] is not None else shape(p, size_m)
    k = int(np.ceil(OVER * (N - 1)))
    s = np.pad(s, k, mode='reflect')
    over = k / (N - 1)                                                    # (OVER, on the sketch's grid)
    a0 = (p['spacing_m'] / size_m) ** 2
    h, real = None, False                                                 # real: grown by the model
    for k, (n, steps) in enumerate(LEVELS):
        progress(0.02 + 0.2 * k, 'Rivers are carving valleys and ravines...')
        foot = np.clip(_up(s, n), 0, None)
        want = np.maximum(foot - FLOOR, 0)
        sea = (want <= 0) | _edge(n)
        h = want if h is None else _up(h, n)
        h = h + 0.012 * h.max() * _noise(n, rng, 6 * 2 ** k, 24 * 2 ** k, 1.0)
        h = _drain(np.where(sea, want, np.maximum(h, 1e-6)), sea)
        h = _rivers(h, want, sea, a0, steps, rng, cancel)
        dx = (1 + 2 * over) / (n - 1)
        land = h * (_low(want, 0.03 / dx) + 0.01) / (_low(h, 0.03 / dx) + 0.01)
        c = min(0.95, 1.5 * carve)
        land = c * land + (1 - c) * want + FLOOR * (1 - np.exp(-foot / FLOOR))
        if model and k == 1:
            progress(0.4, 'Growing real mountain ground...')
            try:
                n = int(round((1 + 2 * over) * size_m / grower.SPACING)) + 1
                foot = np.clip(_up(s, n), 0, None)
                land = _detail(_up(land, n) * vert, foot * vert, _ends(foot, p), p, grower.SPACING, rng, cancel)
                real = True
                break
            except net.Cancelled:
                raise
            except Exception:                                             # any computer still gets its mountain
                log.exception('the mountain model failed; going on without it')
    h = land
    progress(0.65, 'Rock slides and scree...')
    m = int(np.ceil(over * (n - 1) / (1 + 2 * over)))

    def fit(z):
        z = z - z[m:-m, m:-m].min() if real else np.maximum(z, 0)
        return z * vert / z[m:-m, m:-m].max()                             # (of the map, not of what is cropped)

    dx = (1 + 2 * over) * size_m / (n - 1)
    own = np.hypot(*np.gradient(foot * vert))                             # a cliff that was drawn stays one
    hold = np.maximum(np.tan(np.radians(p['steepest'])) * dx, 1.1 * own)
    soft = 1 - p['sharp'] / 100
    fine = 0.4 if real else 0.7                                           # (points of blur)
    h = fit(h)
    target = max(p['slope'], 5) if p['slope'] else 0
    more = (target or 1) / region(p['region'])['slope']                   # (the model's land has its region's slope already)
    span = (0.7 * min(more, 1) ** 1.5, 1.5 * max(more, 1) ** 1.5) if real else (0.1, 4.0)
    for _ in range(2 if target else 1):
        z = _tilt(h, dx, vert, fit, target, *span) if target else h
        z = _low(_slide(z, hold, 80, cancel), fine)
        z = fit(z - soft * np.maximum(z - _low(z, (20 + 130 * soft) / dx), 0))
        got = np.degrees(np.arctan(np.hypot(*np.gradient(z, dx))))[z > 0.08 * vert].mean()
        target *= np.clip(target / got, 0.6, 1.7)                         # (what slid down is made up for)
    progress(0.75, 'Streams are finding their way...')
    if not real:                                                          # a rolling valley floor
        z += 0.26 * vert ** 0.5 * _noise(n, rng, 1.5, 14, 1.8) * (1 - _step(z / (0.12 * vert)))
    z = _low(_streams(z, _ends(foot, p), dx), fine)
    progress(0.8, 'Ground detail...')
    t = (np.linspace(0, 1, G) + over) / (1 + 2 * over) * (n - 1)
    d = dem.sample_cubic(z, *np.meshgrid(t, t, indexing='ij'))
    cancel.check()
    sp = size_m / (G - 1)
    steep = np.clip(np.hypot(*np.gradient(d, sp)), 0, 1.2)
    if p['cliffs']:                                                       # rock bands, not level: they wander a little
        band = np.clip(0.07 * vert, 25, 110)
        q = d / band + 0.5 * _noise(G, rng, 2, 14, 1.5)
        d += p['cliffs'] / 100 * band * (_step((q % 1 - 0.36) / 0.28) - q % 1) * _step((steep - 0.3) / 0.35)
    rough = _noise(G, rng, size_m / 260, size_m / 25, 1.1)
    d += rough * (0.25 + steep * (0.4 + 5.0 * p['rugged'] / 100))                                    # smooth meadows
    progress(1.0, 'Mountain ready')
    return ((d - d.min()) / np.ptp(d) * vert + base_height(p)).astype(np.float32)
