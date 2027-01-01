"""Self-check of the made-up mountains (skieo_creator/fictional.py): no game, no downloads.
usage: python tests/test_fictional.py"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from skieo_creator import biomes, builder, fictional, grower, net  # noqa: E402

SIZE = 8000.0


def grow(p):
    q = fictional.clean(p, SIZE)
    return fictional.generate(q, SIZE), q


def without_model(p):
    fictional.log.disabled = True                                           # (the failure is on purpose)
    grow, grower.grow = grower.grow, None                                 # (as when its file can't be read)
    try:
        return fictional.generate(fictional.clean(p, SIZE), SIZE)
    finally:
        grower.grow = grow
        fictional.log.disabled = False


def hollow(d):
    """share of the ground that water can't leave"""
    d = d[::5, ::5].astype(float)
    return (fictional._drain(d, fictional._edge(d.shape[0])) - d > 1).mean()


def slope(d):
    return np.degrees(np.arctan(np.hypot(*np.gradient(d.astype(float), SIZE / (d.shape[0] - 1)))))


def smooth(d):
    """share of the land above a fifth of the relief without hills (less than 15 m; the real Alps: 1 %, 2026-12-31)"""
    d = d[::5, ::5].astype(float)
    hills = np.sqrt(np.maximum(fictional._low((d - fictional._low(d, 15)) ** 2, 20), 0))
    return (hills < 15)[d > d.min() + 0.2 * np.ptp(d)].mean()


def refused(p, size_m=SIZE):
    try:
        fictional.clean(p, size_m)
    except fictional.SketchError:
        return True
    return False


if __name__ == '__main__':
    assert set(fictional.REGIONS) == set(biomes.BIOMES)
    assert set(grower._load()[1]) == {b + w for b in biomes.BIOMES for w in ('', '/wide')}
    one = dict(region='Rockies', style='range', seed=5)
    # settings from the page: checked, kept in range, the region's and the shape's own where the player set none
    p = fictional.clean(dict(one, vert_m=9e9, carve=-5), SIZE)
    assert p['vert_m'] == fictional.STEEPEST * SIZE and p['carve'] == 0 and p['slope'] == fictional.REGIONS['Rockies'][2]
    assert fictional.clean(dict(one, style='volcano'), SIZE)['carve'] == 40
    assert refused(dict(one, style='cube')) and refused(dict(one, region='Moon')) and refused(dict(one, face='up'))
    flat = fictional.encode(np.zeros((fictional.N, fictional.N)))
    assert refused(dict(one, sketch=flat)) and refused(dict(one, sketch='AAAA')) and refused(dict(one, sketch='no!'))
    for style in fictional.STYLES:
        s = fictional.shape(fictional.clean(dict(one, style=style), SIZE), SIZE)
        assert s.shape == (fictional.N, fictional.N) and s.min() >= 0 and s.max() == 1, style
        assert np.abs(fictional.decode(fictional.encode(s)) - (s - s.min()) / np.ptp(s)).max() < 1e-4, style

    # a drawn mountain in the north-east, flat ground elsewhere
    t = np.linspace(-1, 1, fictional.N)
    y, x = np.meshgrid(t, t, indexing='ij')
    drawn = fictional.encode(np.clip(1 - np.hypot(x - 0.4, y + 0.4) / 0.6, 0, 1))
    jobs = [one, one, dict(one, seed=6), dict(one, region='Scandes', vert_m=700, peak_m=2500, slope=12),
            dict(one, slope=30), dict(one, sketch=drawn, vert_m=900), dict(one, region='SwissAlps', seed=4)]
    with ProcessPoolExecutor(4) as ex:
        plain = ex.submit(without_model, one)
        (a, pa), (b, _), (c, _), (low, _), (steep, _), (own, _), (swiss, _) = ex.map(grow, jobs)
        plain = plain.result()
    assert a.shape == (fictional.G, fictional.G) and a.dtype == np.float32 and np.isfinite(a).all()
    assert (a == b).all() and not np.allclose(a, c, atol=5)               # the seed decides, and nothing else
    assert abs(np.ptp(a) - pa['vert_m']) < 1 and abs(a.min() - fictional.REGIONS['Rockies'][1]) < 1
    assert abs(low.max() - 2500) < 1 and abs(np.ptp(low) - 700) < 1
    assert slope(low).mean() < slope(a).mean() < slope(steep).mean()
    assert smooth(swiss) < 0.1, smooth(swiss)                             # (57 % with the model's own Swiss ground)
    # water runs off (0.2 % of the ground round the real resorts lies in hollows)
    wet = [hollow(d) for d in (a, c, low, steep, plain)]
    assert max(wet) < 0.01, wet
    # a stream cuts no deeper than the hollow it opens, on a steep mountainside too
    y, x = np.mgrid[:120, :120]
    side = 15.0 * x - 200 * np.exp(-((x - 60) ** 2 + (y - 60) ** 2) / 30)
    edge = fictional._edge(120)
    out = fictional._streams(side, edge, 20.0, silt=0.2, side=0.12, far=20)
    assert 1 < (side - out).max() <= (fictional._drain(side, edge) - side).max()
    # without the model there is still a mountain, another one
    assert np.isfinite(plain).all() and abs(np.ptp(plain) - pa['vert_m']) < 1 and not np.allclose(a, plain, atol=5)
    # the model keeps the rough shape it is given, on a grid of any size, and can be stopped
    t = np.linspace(-1, 1, 203)
    rough = fictional._low(800 * np.exp(-3 * (t[:, None] ** 2 + t[None] ** 2)), 400 / grower.SPACING)[:, :171]
    real = grower.grow(rough, 'Utah', 400.0, np.random.default_rng(1))
    assert real.shape == rough.shape and 5 < (real - rough).std() < 80
    assert np.abs(fictional._low(real[:171], 400 / grower.SPACING) - rough[:171])[30:-30, 30:-30].mean() < 12
    stop = net.CancelToken()
    stop.cancel()
    try:
        fictional._detail(rough[:171], rough[:171], None, pa, grower.SPACING, np.random.default_rng(1), stop)
        raise AssertionError('not stopped')
    except net.Cancelled:
        pass
    # mountains from edge to edge: the flattest ninth of the map has at least the relief of the flattest real ones (0.15 of
    # the whole, the worst tenth of 70 real resorts' squares; measured 2026-12-28), and the base area is flat ground
    k = fictional.G // 3
    for i in range(3):
        for j in range(3):
            assert np.ptp(a[i * k:(i + 1) * k, j * k:(j + 1) * k]) > 0.15 * np.ptp(a), (i, j)
    H, fr = builder.heights(a, SIZE)
    r, q = builder.suggest_base(H, fr)
    assert builder.slope_deg(H, fr)[r - 14:r + 15, q - 14:q + 15].mean() < 4
    # what was drawn is where it was drawn
    r, q = np.unravel_index(int(own.argmax()), own.shape)
    assert np.hypot(q / (fictional.G - 1) - 0.7, r / (fictional.G - 1) - 0.3) < 0.08, (r, q)
    assert own[-k:, :k].max() < own.min() + 0.15 * np.ptp(own)
    print('fictional: all checks passed')
