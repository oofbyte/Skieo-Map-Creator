"""The mountain model: turns rough heights into ground with the valleys, ridges and gullies of a region's real mountains.

A small neural network (a U-Net, 2.6 million numbers) trained on the elevation round the game's real resorts. It was
trained with PyTorch, but the app needs only numpy: `grow` does the network's sums on the processor. It works at SPACING
metres a point, whatever the map's size. The weights are in data/mountains.npz."""
import functools

import numpy as np

from . import net, paths

SPACING = 20.0                                    # metres a point it was trained at
BLUR = (160.0, 900.0)                             # metres (sigma) of the blur it was trained to undo
SCALE = 100.0
CHUNK = 1 << 13                                   # points at a time, so they stay in the processor's cache


@functools.cache
def _load():
    with np.load(paths.resource('data', 'mountains.npz')) as f:
        w = {k: f[k].astype(np.float32) if f[k].dtype.kind == 'f' else f[k] for k in f.files}
    return w, [str(r) for r in w.pop('regions')]


def _conv(x, w, b):
    """3x3 convolution, the edge repeated: x (channels, rows, cols)"""
    c, h, n = x.shape
    p = np.pad(x, ((0, 0), (1, 1), (1, 1)), mode='edge')
    out = np.empty((w.shape[0], h, n), np.float32)
    rows = max(CHUNK // n, 1)
    for a in range(0, h, rows):
        e = min(a + rows, h)
        s = 0
        for i in range(3):
            for j in range(3):
                s = s + w[:, :, i, j] @ p[:, a + i:e + i, j:n + j].reshape(c, -1)
        out[:, a:e] = (s + b[:, None]).reshape(-1, e - a, n)
    return out


def _bend(x):                                     # leaky ReLU
    return np.where(x < 0, 0.2 * x, x)


def _half(x):
    return 0.25 * (x[:, ::2, ::2] + x[:, 1::2, ::2] + x[:, ::2, 1::2] + x[:, 1::2, 1::2])


def _twice(x):
    """twice the points, bilinear"""
    for ax in (1, 2):
        n = x.shape[ax]
        before, after = x.take(np.maximum(np.arange(n) - 1, 0), ax), x.take(np.minimum(np.arange(n) + 1, n - 1), ax)
        x = np.stack([0.75 * x + 0.25 * before, 0.75 * x + 0.25 * after], ax + 1).reshape(
            [2 * k if i == ax else k for i, k in enumerate(x.shape)])
    return x


def _block(w, name, x, z, rng):
    s, o = np.split(w[name + '.style.weight'] @ z + w[name + '.style.bias'], 2)
    x = _bend(_conv(x, w[name + '.c1.weight'], w[name + '.c1.bias'])) * (1 + s)[:, None, None] + o[:, None, None]
    x += w[name + '.noise'][:, None, None] * rng.standard_normal((1,) + x.shape[1:], np.float32)
    return _bend(_conv(x, w[name + '.c2.weight'], w[name + '.c2.bias']))


def grow(low, region, blur_m, rng, cancel=net.NEVER):
    """low: heights in metres every SPACING metres, smooth (blurred by blur_m) -> the same land with its detail"""
    w, regions = _load()
    levels = len([k for k in w if k.startswith('down.') and k.endswith('.noise')])
    h, n = low.shape
    m = 1 << (levels - 1)                         # (its sides must halve evenly)
    d = np.pad(low, ((0, -h % m), (0, -n % m)), mode='edge').astype(np.float32)
    t = np.log2(blur_m / 400.0) * np.arange(1, 5)
    z = np.concatenate([w['emb.weight'][regions.index(region)], np.sin(t), np.cos(t)]).astype(np.float32)
    z = w['mix.2.weight'] @ _bend(w['mix.0.weight'] @ z + w['mix.0.bias']) + w['mix.2.bias']
    gy, gx = np.gradient(d)
    x = np.stack([(d - d.mean()) / (5 * SCALE), gx / 10, gy / 10, rng.standard_normal(d.shape, np.float32)])
    skip = []
    for i in range(levels):
        cancel.check()
        x = _block(w, 'down.%d' % i, _half(x) if i else x, z, rng)
        skip.append(x)
    skip.pop()
    for i in range(levels - 1):
        cancel.check()
        x = _block(w, 'up.%d' % i, np.concatenate([_twice(x), skip.pop()]), z, rng)
    return (d + SCALE * _conv(x, w['out.weight'], w['out.bias'])[0])[:h, :n]
