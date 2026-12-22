"""512px seamless ikat / adras: feather-edged lozenges, white + one dark tone + a mid thread tone (greyscale, tinted by code)"""
import numpy as np
def ikat(path, n=512, seed=4):
    import bpy
    r = np.random.RandomState(seed); x = np.arange(n) / n; y = np.arange(n) / n
    def per(m, amp):   # periodic smooth noise
        o = np.zeros(n)
        for k in range(1, m): o += r.normal() / k ** .6 * np.sin(2 * np.pi * (k * x + r.uniform()))
        return o / np.abs(o).max() * amp
    # each warp thread (3 px wide) slips along v => signature ikat feathering
    th = np.repeat(r.uniform(-1, 1, n // 4 + 1), 4)[:n]; g = np.repeat(r.uniform(-1, 1, n // 16 + 1), 16)[:n]; slip = per(24, .010) + g * .012 + th * .007
    X, Y = np.meshgrid(x, y); Yw = Y + slip[None]
    img = np.ones((n, n))
    def soft(d, w): return np.clip(d / w + .5, 0, 1)
    cols = 2
    for off in (0,):
        u = (X * cols) % 1; col = np.floor(X * cols); a = np.abs(u - .5) * 2; v = (Yw * 1 + col * .5) % 1; b = np.abs(v - .5) * 2
        d = a * .92 + b * 1.02                 # rhombus metric 0 centre .. ~1.9
        zig = .05 * np.sign(np.sin(b * 34)) * (a > .15)  # stepped edge
        d = d + zig
        dark = np.zeros_like(d); mid = np.zeros_like(d); w = .085
        band = lambda lo, hi: soft(d - lo, w) * soft(hi - d, w)
        dark = np.maximum(dark, soft(.20 - d, w)); mid = np.maximum(mid, band(.34, .50)); dark = np.maximum(dark, band(.62, .92)); mid = np.maximum(mid, band(1.12, 1.22)); dark = np.maximum(dark, soft(d - 1.42, w))
        # horns ("ram horn" hooks) left/right of the lozenge
        for s in (-1, 1):
            hx = (u - .5) * 2 - s * .60; hy = (v - .5) * 2
            q = np.sqrt((hx * 1.6) ** 2 + (np.abs(hy) - .60) ** 2); dark = np.maximum(dark, soft(.10 - np.abs(q - .13), .05) * .0)
        img = 1 - dark * .90 - np.clip(mid - dark, 0, 1) * .48
    # selvedge stripes between columns
    e = np.abs(((X * cols + .5) % 1) - .5) * 2; img = img * (1 - .85 * soft(.055 - e, .02)); img = np.where((e > .075) & (e < .105), img * .55, img)
    # weave: fine warp + ribbed weft sheen
    img *= .94 + .06 * np.sin(2 * np.pi * Y * 128)[...]; img *= 1 + .05 * th[None]
    img = np.clip(img, .06, 1)
    a = np.ones((n, n, 4), np.float32); a[..., 0] = img; a[..., 1] = img; a[..., 2] = img
    im = bpy.data.images.new('ikat_src', n, n); im.pixels.foreach_set(a.ravel()); im.file_format = 'PNG'; im.filepath_raw = path; im.save(); bpy.data.images.remove(im); return path
