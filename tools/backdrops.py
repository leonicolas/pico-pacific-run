#!/usr/bin/env python3
"""Draw Pacific Run's stage backdrops (the horizon BG layers) as 16-bit style
pixel art, in normal colour, over sprites/bg/stageNN-0.png.

usage: python3 tools/backdrops.py [N ...]     (default: every stage)
then:  python3 tools/make_stages.py           (codes them for the device)

This OVERWRITES the backdrops of the stages named: hand-edited ones too.

Each backdrop keeps its file's current size (the atlas budget depends on it)
and tiles left to right (it scrolls). Mountains have lit and shaded faces
split along diagonals from each peak, an optional snow line and a rim light;
hills are two rows with a lit crest; cities are two rows of towers with lit
windows. Shading between two colours uses an ordered 2x2 dither. A layer
holds at most 4 colours (make_stages.MAX_BG_COLOURS); pinned colours (the
sprite colours) cost no palette index, so the shading leans on them.
"""
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_art  # noqa: E402

W = 320
BAYER = ((0, 2), (3, 1))
P = make_art.COLOURS                          # pinned colours: free to use

# per stage: kind and art direction; colours are (r, g, b)
STAGES = {
    1: ("hills", dict(back=(150, 190, 210), front=P["stone"], shade=(150, 190, 210), seed=11, amp=(7, 5))),
    2: ("mountains", dict(lit=(130, 160, 180), shade=(90, 120, 140), snow=P["white"], forest=P["darkleaf"],
                          seed=21, peaks=5, rough=0.5, snowline=0.35)),
    3: ("mountains", dict(lit=(215, 215, 230), shade=(190, 190, 210), snow=P["white"], seed=31, peaks=4,
                          rough=0.15, snowline=0.3, low=0.35)),
    4: ("city", dict(back=(90, 100, 130), front=P["cardark"], window=(250, 220, 40), seed=41)),   # the HUD yellow
    5: ("hills", dict(back=(130, 150, 80), front=(100, 130, 70), shade=P["darkleaf"], trees=P["darkleaf"],
                      seed=51, amp=(9, 6))),
    6: ("mountains", dict(lit=(200, 140, 90), shade=(170, 90, 60), base=P["carshade"], seed=61, peaks=3,
                          rough=0.15, mesa=True)),
    7: ("mountains", dict(lit=P["white"], shade=(200, 200, 190), base=P["stone"], seed=71, peaks=6, rough=0.6)),
    8: ("city", dict(back=(150, 160, 175), front=P["stone"], window=P["white"], bridge=P["carbody"], seed=81)),
    9: ("mountains", dict(lit=P["carshade"], shade=P["cardark"], rim=(240, 110, 30), lava=P["carbody"], seed=91,
                          peaks=4, rough=0.7)),
    10: ("dunes", dict(lit=(235, 195, 110), shade=(210, 160, 80), deep=P["wood"], seed=101)),
    11: ("mountains", dict(lit=P["white"], shade=(150, 170, 200), snow=P["white"], snowshade=P["carglass"],
                           seed=111, peaks=5, rough=0.55, snowline=0.55)),
    12: ("city", dict(back=(30, 30, 60), front=P["cardark"], window=(250, 80, 200), window2=P["carglass"],
                      seed=121, tall=True)),
    13: ("mountains", dict(lit=(200, 120, 80), shade=(150, 70, 45), base=P["carshade"], seed=131, peaks=4,
                           rough=0.2, mesa=True)),
    14: ("hills", dict(back=(70, 90, 90), front=P["cardark"], shade=P["cardark"], foam=(220, 230, 230), seed=141,
                       amp=(8, 4))),
    15: ("hills", dict(back=(50, 80, 90), front=P["cardark"], shade=P["cardark"], rim=P["leaf"], seed=151,
                       amp=(10, 6))),
}


def dith(x, y, f):
    """True where a 2x2 ordered dither of density f (0..1) is set."""
    return f > (BAYER[y & 1][x & 1] + 0.5) / 4


def wave(rng, base, amp, freqs):
    """A periodic (W-pixel) height profile: base + sum of sines."""
    comps = [(k, rng.uniform(0, 2 * math.pi), rng.uniform(0.4, 1.0) / (1 + i)) for i, k in enumerate(freqs)]
    norm = sum(a for _, _, a in comps)
    return [base + amp * sum(a * math.sin(2 * math.pi * k * x / W + p) for k, p, a in comps) / norm for x in range(W)]


def put(px, x, y, c):
    px[x % W, y] = tuple(c) + (255,)


# ---------------------------------------------------------------- mountains
def mountains(h, seed, lit, shade, peaks=4, rough=0.4, snow=None, snowshade=None, snowline=0.4, base=None,
              forest=None, rim=None, lava=None, mesa=False, low=0.0):
    rng = random.Random(seed)
    im = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    px = im.load()
    top = 1 + int(low * h)
    prof = wave(rng, 0, 1, [peaks, peaks * 2 + 1, peaks * 3 + 2])
    jag = wave(rng, 0, 1, [W // 9, W // 6, W // 4])
    lo, hi = min(prof), max(prof)
    ridge = []
    for x in range(W):
        t = (prof[x] - lo) / (hi - lo)                  # 0 valley .. 1 peak
        if mesa:
            t = min(1.0, t * 1.6) ** 0.6                # flat tops, steep sides
        y = h - 6 - t * (h - 6 - top) + rough * 3 * jag[x] * (0.3 + t)
        ridge.append(max(top, min(h - 4, y)))
    ridge = [round(v) for v in ridge]

    def slope(x):
        return ridge[(x + 2) % W] - ridge[(x - 2) % W]  # < 0: rises to the right, lit from the left

    for x in range(W):
        for y in range(ridge[x], h):
            d = y - ridge[x]
            s = slope(round(x - d * 0.6))               # facets run down and to the left of a peak
            f = min(1.0, max(0.0, (0.5 - s / 6 - 0.35) / 0.3))   # 1 = fully lit; dithered only near the edge
            c = lit if dith(x, y, f) else shade
            if base is not None and y >= h - 4 and dith(x, y, (y - (h - 5)) / 4):
                c = base                                # haze at the foot
            if snow is not None:
                alt = 1 - (ridge[x] - top) / max(1, h - top)     # how high this column's ridge is
                deep = (alt - (1 - snowline)) * h * 0.9 + 2 * jag[(x * 3) % W]
                if alt > 1 - snowline and d < deep:
                    c = snow if f > 0.45 else (snowshade or shade)
            put(px, x, y, c)
        if rim is not None:
            put(px, x, ridge[x], rim)
            if slope(x) < 0:
                put(px, x, ridge[x] + 1, rim)
        elif snow is None and slope(x) < -1:
            put(px, x, ridge[x], lit)
    if forest is not None:                              # a band of forest along the foot
        fp = wave(rng, h - 7, 3, [W // 20, W // 11])
        for x in range(W):
            for y in range(int(fp[x]) - (2 if (x * 7) % 5 == 0 else 0), h):
                put(px, x, y, forest)
    if lava is not None:                                # glowing streams down the slopes
        for _ in range(5):
            x = rng.randrange(W)
            y = ridge[x]
            while y < h - 1:
                put(px, x, y, lava)
                y += 1
                x += rng.choice((-1, 0, 0, 1))
    return im


# ---------------------------------------------------------------- hills
def hills(h, seed, back, front, shade, amp=(8, 5), trees=None, foam=None, rim=None):
    rng = random.Random(seed)
    im = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    px = im.load()
    rows = ((back, wave(rng, h * 0.35, amp[0], [2, 3, 5])), (front, wave(rng, h * 0.62, amp[1], [3, 4, 7])))
    for k, (col, prof) in enumerate(rows):
        for x in range(W):
            y0 = max(0, int(prof[x]))
            for y in range(y0, h):
                d = y - y0
                s = prof[(x + 3) % W] - prof[(x - 3) % W]
                c = col
                if s > 0.8 and d < 3 + s and dith(x, y, min(1, (s - 0.8) / 1.5)):   # the far side of a hill
                    c = shade
                if k == 1 and y > h - 4 and dith(x, y, (y - (h - 4)) / 4):
                    c = shade
                put(px, x, y, c)
            if rim is not None and k == 0:
                put(px, x, y0, rim)
                if s < 0 or (x % 4 == 0):
                    put(px, x, y0 + 1, rim)
            elif foam is not None and k == 1 and x % 3:
                put(px, x, y0, foam)
            elif s < 0:
                put(px, x, y0, foam or (back if k else front) if foam else col)
        if trees is not None and k == 1:                # rows of round trees on the near hills
            x = rng.randrange(6)
            while x < W:
                r = rng.choice((2, 2, 3))
                yb = int(prof[x % W]) + 1
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        if dx * dx + dy * dy <= r * r + 1 and 0 <= yb + dy - r < h:
                            put(px, x + dx, yb + dy - r, trees)
                x += 2 * r + 1 + rng.randrange(3)
    return im


def dunes(h, seed, lit, shade, deep):
    """Sand dunes: sharp crests, a sunlit windward face and a shaded lee."""
    rng = random.Random(seed)
    im = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    px = im.load()
    for k, (base, amp, fr) in enumerate(((h * 0.35, 7, [3, 5]), (h * 0.62, 5, [4, 7]))):
        prof = wave(rng, base, amp, fr)
        saw = [abs(((x * fr[1] * 2 / W) % 1) - 0.5) * 2 for x in range(W)]  # periodic crests
        crest = [prof[x] + saw[x] * 4 for x in range(W)]
        for x in range(W):
            y0 = max(0, int(crest[x]))
            leeward = crest[(x + 1) % W] < crest[x]
            for y in range(y0, h):
                d = y - y0
                c = lit
                if not leeward and d < 7 and dith(x, y, 1 - d / 7):
                    c = shade
                if k == 0 and y > crest[x] + 10 and dith(x, y, 0.5):
                    c = shade
                if k == 1 and y > h - 4 and dith(x, y, (y - (h - 4)) / 4):
                    c = deep
                put(px, x, y, c)
            if not leeward:
                put(px, x, y0, deep)
    return im


# ---------------------------------------------------------------- city
def city(h, seed, back, front, window, window2=None, bridge=None, tall=False):
    rng = random.Random(seed)
    im = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    px = im.load()
    for row, col, hmin, hmax in ((0, back, 0.35, 0.9 if tall else 0.75), (1, front, 0.2, 0.6 if tall else 0.45)):
        x = rng.randrange(8)
        while x < W:
            bw = rng.randrange(8, 20)
            bh = int(h * rng.uniform(hmin, hmax))
            y0 = h - bh
            for xx in range(x, x + bw):
                for y in range(y0, h):
                    c = col
                    if row == 0 and xx - x >= bw - 3 and dith(xx, y, 0.5):      # the shaded side
                        c = front
                    put(px, xx, y, c)
            if row == 0:
                for y in range(y0 + 2, h - 2, 3):
                    for xx in range(x + 2, x + bw - 3, 3):
                        if rng.random() < 0.55:
                            put(px, xx, y, window2 if window2 is not None and rng.random() < 0.3 else window)
                if rng.random() < 0.35:
                    for y in range(y0 - 4, y0):
                        put(px, x + bw // 2, y, front)
            else:
                for y in range(y0 + 2, h - 1, 3):
                    for xx in range(x + 1, x + bw - 1, 2):
                        if rng.random() < 0.25:
                            put(px, xx, y, window)
            x += bw + (rng.randrange(0, 6) if row == 0 else rng.randrange(6, 20))
    if bridge is not None:                              # a suspension bridge across the bay
        towers = (60, 150)
        deck = h - 9
        for tx in towers:
            for y in range(4, h):
                put(px, tx, y, bridge)
                put(px, tx + 1, y, bridge)
            put(px, tx - 1, 4, bridge)
            put(px, tx + 2, 4, bridge)
        for x in range(0, 220):
            put(px, x, deck, bridge)
            a, b = (towers[0], towers[1]) if towers[0] <= x <= towers[1] else (None, None)
            if a is not None:
                t = (x - a) / (b - a)
                y = int(4 + (deck - 6) * 4 * t * (1 - t) * 0.9)
                put(px, x, y, bridge)
                if x % 4 == 0:
                    for yy in range(y, deck):
                        put(px, x, yy, bridge)
    return im


def draw(n, h):
    kind, spec = STAGES[n]
    fn = {"mountains": mountains, "hills": hills, "dunes": dunes, "city": city}[kind]
    return fn(h, **spec)


def main():
    stages = [int(a) for a in sys.argv[1:]] or sorted(STAGES)
    for n in stages:
        path = os.path.join(ROOT, "sprites", "bg", f"stage{n:02d}-0.png")
        h = Image.open(path).height
        im = draw(n, h)
        cols = {p[:3] for p in im.get_flattened_data() if p[3]}
        im.save(path)
        print(f"sprites/bg/stage{n:02d}-0.png: {W}x{h}, {len(cols)} colours")
    print("now run: python3 tools/make_stages.py")


if __name__ == "__main__":
    main()
