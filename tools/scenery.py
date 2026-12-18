"""Original roadside scenery for Pacific Run, drawn as small pixel art.

Every function takes the pinned colour table C (name -> RGBA) and returns
(image, px): the RGBA image with the ground on its bottom row, and its
pixels per lateral unit (the engine scales it to the road at draw time).
Only pinned colours are used, so every sprite looks the same on every stage.

The look is 16-bit console style: each part is filled from a ramp of pinned
colours (light to dark) by how it faces a light at the upper left, with an
ordered 2x2 dither between neighbouring ramp colours for the in-between
tones, and a dark outline around the whole object. The sizes are fixed: the
sheets' layout (shapes.dat) depends on them.
"""
import math

from PIL import Image, ImageDraw

BAYER = ((0, 2), (3, 1))
DITHER = 0.4                               # share of each colour step that is dithered

# ramps, light to dark
GREEN = ("leaf", "darkleaf", "cardark")
WOOD = ("wood", "cardark")
TAN = ("wood", "carshade", "cardark")     # desert rock
GREY = ("white", "stone", "cardark")
SNOW = ("white", "carglass", "stone")
RED = ("carbody", "carshade", "cardark")
WHITEWALL = ("white", "stone")
GLASS = ("white", "carglass", "stone")
DARK = ("stone", "cardark")


class Art:
    """A sprite being drawn: parts are shaded masks laid over each other."""

    def __init__(self, C, w, h):
        self.C, self.w, self.h = C, w, h
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.px = self.im.load()

    def mask(self, draw):
        m = Image.new("L", (self.w, self.h), 0)
        draw(ImageDraw.Draw(m))
        return m

    def part(self, draw, ramp, mode="blob", bias=0.0, light=(0.25, 0.2), spread=1.0):
        """Fill the shape draw(d) paints (fill=255) from ramp. mode: 'blob'
        (lit at the light point of its box), 'cyl' (lit on the left of each
        row), 'vert' (lit at the top), 'flat' (bias only)."""
        m = self.mask(draw)
        box = m.getbbox()
        if not box:
            return m
        mp = m.load()
        x0, y0, x1, y1 = box
        bw, bh = max(1, x1 - x0 - 1), max(1, y1 - y0 - 1)
        spans = {}
        if mode == "cyl":
            for y in range(y0, y1):
                xs = [x for x in range(x0, x1) if mp[x, y]]
                if xs:
                    spans[y] = (xs[0], max(1, xs[-1] - xs[0]))
        lx, ly = x0 + light[0] * bw, y0 + light[1] * bh
        far = math.hypot(max(lx - x0, x1 - 1 - lx), max(ly - y0, y1 - 1 - ly)) or 1
        n = len(ramp) - 1
        for y in range(y0, y1):
            for x in range(x0, x1):
                if not mp[x, y]:
                    continue
                if mode == "blob":
                    v = math.hypot(x - lx, y - ly) / far
                elif mode == "cyl":
                    a, s = spans[y]
                    v = (x - a) / s
                elif mode == "vert":
                    v = (y - y0) / bh
                else:
                    v = 0.0
                v = min(1.0, max(0.0, v * spread + bias))
                self.set(x, y, ramp, v * n)
        return m

    def set(self, x, y, ramp, level):
        """Solid colour for most of each step between ramp colours; dithered
        only in the middle of the step (DITHER wide)."""
        lo = int(level)
        f = min(1.0, max(0.0, (level - lo - (1 - DITHER) / 2) / DITHER))
        if lo < len(ramp) - 1 and f > (BAYER[y & 1][x & 1] + 0.5) / 4:
            lo += 1
        self.px[x, y] = self.C[ramp[min(lo, len(ramp) - 1)]]

    def dot(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y] = self.C[colour]

    def line(self, pts, colour, width=1):
        ImageDraw.Draw(self.im).line(pts, fill=self.C[colour], width=width)

    def rect(self, box, colour):
        ImageDraw.Draw(self.im).rectangle(box, fill=self.C[colour])

    def outline(self, colour="cardark"):
        """A 1-pixel outline on the transparent pixels around the drawing."""
        a = self.im.getchannel("A").load()
        edge = [(x, y) for y in range(self.h) for x in range(self.w) if a[x, y] == 0 and any(
            0 <= x + dx < self.w and 0 <= y + dy < self.h and a[x + dx, y + dy] > 0
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for x, y in edge:
            self.px[x, y] = self.C[colour]

    def done(self, px, outline=True):
        if outline:
            self.outline()
        return self.im, px


def ell(box):
    return lambda d: d.ellipse(box, fill=255)


def poly(pts):
    return lambda d: d.polygon(pts, fill=255)


def rect(box):
    return lambda d: d.rectangle(box, fill=255)


# ---------------------------------------------------------------- coast
def palm(C):
    """A leaning palm: a ringed, curving trunk and a crown of drooping fronds."""
    a = Art(C, 24, 40)
    top = (14, 11)

    def trunk(d):
        for i in range(30):
            t = i / 29
            x = 9 + 5 * t * t
            y = 39 - t * 27
            r = 2.2 - t * 0.9
            d.ellipse([x - r, y - 1, x + r, y + 1], fill=255)
    a.part(trunk, WOOD, "cyl", bias=-0.1)
    for i in range(3, 28, 3):                      # trunk rings
        t = i / 29
        x, y = 9 + 5 * t * t, round(39 - t * 27)
        a.line([(x - 1, y), (x + 1, y)], "cardark")
    fronds = ((-165, 11), (-135, 10), (-100, 7), (-70, 9), (-30, 11), (5, 10), (150, 8))
    for ang, ln in fronds:
        def frond(d, ang=ang, ln=ln):
            pts = []
            for s in range(9):
                t = s / 8
                q = math.radians(ang)
                pts.append((top[0] + math.cos(q) * ln * t, top[1] + math.sin(q) * ln * t * 0.7 + 6 * t * t))
            for (x0, y0), (x1, y1), s in zip(pts, pts[1:], range(8)):
                d.line([x0, y0, x1, y1], fill=255, width=3 if s < 5 else 2)
        a.part(frond, GREEN, "vert", bias=-0.15, spread=1.3)
    a.part(ell([top[0] - 2, top[1] - 1, top[0] + 2, top[1] + 3]), ("wood", "carshade", "cardark"), "blob")
    for x, y in ((12, 13), (15, 14)):              # coconuts
        a.dot(x, y, "cardark")
    return a.done(36)


def umbrella(C):
    """A striped beach umbrella with a scalloped edge, on a pole."""
    a = Art(C, 32, 30)
    a.part(rect([15, 11, 16, 29]), WOOD, "cyl")
    for k in range(6):
        a0, a1 = 180 + k * 30, 180 + (k + 1) * 30
        ramp = ("white", "stone") if k % 2 else ("carbody", "carshade")
        a.part(lambda d, a0=a0, a1=a1: d.pieslice([1, 1, 30, 24], a0, a1, fill=255), ramp, "blob",
               light=(0.25, 0.0), spread=0.8, bias=-0.1)
    clear = a.mask(lambda d: d.rectangle([0, 13, 31, 29], fill=255)).load()
    for y in range(13, 30):
        for x in range(32):
            if clear[x, y] and not (15 <= x <= 16):
                a.px[x, y] = (0, 0, 0, 0)
    for k in range(6):                             # scallops under each panel
        cx = 3.5 + k * 5
        a.part(ell([cx - 2.5, 11, cx + 2.5, 15]), ("white", "stone") if k % 2 else ("carbody", "carshade"), "flat",
               bias=0.6 if k > 2 else 0.2)
    a.part(ell([14, 0, 17, 2]), RED, "blob")
    return a.done(32)


def lighthouse(C):
    """A tapered white tower with red bands, a gallery, a lit lamp room and a red dome."""
    a = Art(C, 18, 58)
    lx = lambda y: 5 - 2 * (y - 16) / 41
    rx = lambda y: 12 + 2 * (y - 16) / 41
    a.part(poly([(lx(57), 57), (rx(57), 57), (rx(16), 16), (lx(16), 16)]), ("white", "stone", "cardark"),
           "cyl", spread=1.1)
    for y in (24, 38, 50):
        a.part(poly([(lx(y), y), (rx(y), y), (rx(y + 5), y + 5), (lx(y + 5), y + 5)]), RED, "cyl")
    a.part(rect([7, 52, 10, 57]), ("wood", "cardark"), "cyl")          # door
    a.part(rect([2, 14, 15, 15]), DARK, "vert")                       # gallery
    for x in range(3, 15, 2):
        a.dot(x, 13, "cardark")
    a.part(rect([5, 8, 12, 13]), ("carglass", "white", "carglass"), "cyl")
    a.line([(8, 8), (8, 13)], "cardark")
    a.part(poly([(4, 8), (13, 8), (8.5, 2)]), RED, "blob")
    a.dot(8, 1, "cardark")
    return a.done(24)


# ---------------------------------------------------------------- forest
def pine(C, snow=False):
    """A tall conifer of four ragged tiers on a short trunk (snow-laden or not)."""
    a = Art(C, 26, 52)
    a.part(rect([11, 42, 14, 51]), WOOD, "cyl")
    tiers = ((0, 14, 5), (7, 24, 8), (15, 34, 10), (24, 45, 12))
    for top, bot, hw in tiers:
        pts = [(12.5, top)]
        n = int(hw * 2 // 3) + 2
        for i in range(n + 1):                     # a sawtooth lower edge
            x = 12.5 + hw - 2 * hw * i / n
            pts.append((x, bot - (2 if i % 2 else 0)))
        a.part(poly(pts), GREEN, "cyl", bias=-0.1, spread=0.85)
        if snow:
            sh = (bot - top) * 0.45

            def cap(d, top=top, hw=hw, sh=sh):
                w = hw * 0.75
                pts = [(12.5, top), (12.5 + w, top + sh)]
                for i in range(5):
                    x = 12.5 + w - 2 * w * (i + 1) / 5
                    pts.append((x, top + sh + (2 if i % 2 == 0 else -1)))
                d.polygon(pts, fill=255)
            a.part(cap, SNOW, "cyl", spread=1.2)
    a.dot(12, 0, "white" if snow else "leaf")
    return a.done(32)


def logs(C):
    """A stack of cut logs, end grain with growth rings towards the road."""
    a = Art(C, 30, 16)
    for cx, cy in ((5, 11), (13, 11), (21, 11), (9, 5), (17, 5), (25, 10)):
        a.part(ell([cx - 4, cy - 4, cx + 4, cy + 4]), ("cardark",), "flat")
        a.part(ell([cx - 3, cy - 3, cx + 3, cy + 3]), ("wood", "carshade"), "blob", spread=0.9)
        a.part(lambda d, cx=cx, cy=cy: d.ellipse([cx - 2, cy - 2, cx + 1, cy + 1], outline=255), ("carshade",), "flat")
        a.dot(cx - 1, cy - 1, "cardark")
    return a.done(36)


def chalet(C):
    """A log cabin with a steep, snow-covered roof, a chimney and lit windows."""
    a = Art(C, 38, 34)
    a.part(rect([5, 17, 32, 33]), WOOD, "cyl", bias=-0.1, spread=0.9)
    for y in range(19, 33, 3):                     # log seams
        a.line([(5, y), (32, y)], "cardark")
    a.part(rect([26, 2, 29, 12]), GREY, "cyl")                       # chimney
    a.part(poly([(0, 19), (19, 0), (37, 19)]), SNOW, "cyl", spread=1.1)
    a.part(rect([2, 19, 35, 20]), RED, "vert")                       # red eaves
    a.part(rect([16, 24, 21, 33]), ("carshade", "cardark"), "cyl")    # door
    a.dot(20, 29, "white")
    for x in (8, 25):
        a.part(rect([x, 22, x + 4, 26]), ("white", "carglass"), "blob")
        a.line([(x + 2, 22), (x + 2, 26)], "cardark")
        a.line([(x, 24), (x + 4, 24)], "cardark")
    return a.done(32)


# ---------------------------------------------------------------- plain
def pole(C):
    """A marker pole in red and white bands."""
    a = Art(C, 4, 30)
    for y in range(0, 30, 6):
        a.part(rect([0, y, 3, y + 2]), ("carbody", "carshade"), "cyl")
        a.part(rect([0, y + 3, 3, y + 5]), ("white", "stone"), "cyl")
    return a.done(40, outline=False)


def stone(C):
    """A tall weathered standing stone with moss at its foot."""
    a = Art(C, 16, 28)
    a.part(poly([(2, 27), (14, 27), (13, 7), (10, 1), (5, 2), (3, 8)]), GREY, "cyl", bias=0.1, spread=0.9)
    for pts in (((6, 8), (8, 12), (7, 16)), ((11, 18), (12, 22))):
        a.line(list(pts), "cardark")
    a.part(poly([(2, 27), (14, 27), (13, 23), (9, 25), (4, 22)]), GREEN, "cyl")
    return a.done(36)


def windmill(C):
    """A farm wind pump: a lattice tower, a many-bladed wheel and a red tail vane."""
    a = Art(C, 24, 52)
    for x0, x1 in ((4, 10), (19, 13)):
        a.line([(x0, 51), (x1, 12)], "stone", width=2)
        a.line([(x0 + 1, 51), (x1 + 1, 12)], "cardark")
    for y in (20, 30, 40):
        a.line([(6, y + 9), (17, y)], "stone")
        a.line([(6, y), (17, y + 9)], "stone")
    a.part(poly([(14, 8), (23, 6), (23, 12), (14, 11)]), RED, "cyl")
    for k in range(12):
        q = k * math.pi / 6
        ex, ey = 11 + 10 * math.cos(q), 10 + 10 * math.sin(q)
        a.line([(11, 10), (ex, ey)], "white", width=2)
        a.line([(11 + 4 * math.cos(q + 0.2), 10 + 4 * math.sin(q + 0.2)),
                (11 + 10 * math.cos(q + 0.12), 10 + 10 * math.sin(q + 0.12))], "stone")
    a.part(ell([9, 8, 13, 12]), DARK, "blob")
    return a.done(30)


# ---------------------------------------------------------------- harbour / city
def crane(C):
    """A harbour container crane: two legs, a trussed beam, a jib and a cab."""
    a = Art(C, 40, 48)
    for x in (6, 22):
        a.part(rect([x, 14, x + 2, 47]), RED, "cyl")
    a.part(rect([0, 10, 39, 13]), RED, "vert")
    for x in range(1, 39, 4):
        a.line([(x, 13), (x + 2, 10)], "carshade")
    a.part(rect([4, 15, 26, 16]), ("carshade", "cardark"), "vert")
    a.line([(14, 0), (1, 10)], "cardark")
    a.line([(14, 0), (38, 10)], "cardark")
    a.part(rect([13, 1, 15, 9]), RED, "cyl")
    a.part(rect([28, 14, 34, 21]), ("white", "stone", "cardark"), "cyl")
    a.part(rect([29, 16, 33, 18]), ("carglass", "stone"), "flat")
    a.line([(31, 22), (31, 30)], "cardark")
    a.part(rect([28, 31, 34, 35]), ("carglass", "stone", "cardark"), "cyl")   # a container
    return a.done(20)


def buoy(C):
    """A red channel buoy with a white band, a lamp and a top mark."""
    a = Art(C, 12, 18)
    a.part(poly([(1, 17), (10, 17), (8, 6), (3, 6)]), RED, "cyl")
    a.part(rect([2, 10, 9, 12]), ("white", "stone"), "cyl")
    a.line([(5, 1), (5, 6)], "cardark")
    a.line([(6, 1), (6, 6)], "stone")
    a.part(ell([3, 0, 8, 3]), RED, "blob")
    a.part(rect([0, 16, 11, 17]), ("carglass", "white"), "flat", bias=0.4)
    return a.done(40)


def tower(C):
    """An office tower: a lit face, a shaded side and rows of glass with a glint."""
    a = Art(C, 22, 56)
    a.part(rect([0, 5, 14, 55]), ("white", "stone"), "cyl", bias=0.45, spread=0.4)
    a.part(rect([15, 5, 21, 55]), DARK, "flat", bias=0.7)
    for y in range(8, 53, 4):
        a.part(rect([2, y, 12, y + 1]), ("carglass", "stone"), "flat", bias=0.2 if y % 8 else 0.5)
        a.line([(16, y), (20, y)], "stone")
    for k, y in enumerate(range(8, 53, 4)):         # a sky glint running down the glass
        a.dot(3 + (k * 2) % 9, y, "white")
    a.part(rect([0, 3, 21, 4]), DARK, "vert")
    a.line([(5, 0), (5, 3)], "cardark")
    a.dot(5, 0, "carbody")
    return a.done(18)


def billboard(C):
    """A roadside billboard: an original sunset-over-the-sea poster."""
    a = Art(C, 44, 34)
    for x in (8, 34):
        a.part(rect([x, 21, x + 2, 33]), DARK, "cyl")
    a.part(rect([0, 0, 43, 21]), ("stone", "cardark"), "vert")
    a.part(rect([2, 2, 41, 12]), ("carglass", "white"), "vert", bias=0.0)          # sky, pale near the sea
    a.part(ell([14, 5, 28, 19]), ("white", "carbody", "carshade"), "blob", light=(0.4, 0.3))
    a.part(rect([2, 13, 41, 19]), ("carglass", "stone", "cardark"), "vert", spread=0.8)
    for y in (14, 16, 18):
        a.line([(18 - (y - 14), y), (24 + (y - 14), y)], "white")
    a.part(poly([(33, 19), (34, 7), (35, 19)]), WOOD, "cyl")                       # a palm on the poster
    for dx, dy in ((-4, 2), (4, 2), (-3, -1), (3, -1)):
        a.line([(34, 7), (34 + dx, 7 + dy)], "darkleaf", width=2)
    for x in (6, 20, 37):                                                          # lamps over it
        a.dot(x, 0, "white")
    return a.done(30)


# ---------------------------------------------------------------- farm / cliffs
def vines(C):
    """A short row of vines on stakes and a wire, heavy with dark grapes."""
    a = Art(C, 34, 20)
    a.line([(0, 8), (33, 8)], "stone")
    for x in range(2, 34, 8):
        a.part(rect([x, 6, x + 1, 19]), WOOD, "cyl")
        a.part(ell([x - 4, 2, x + 5, 16]), GREEN, "blob", spread=1.1)
        for gx, gy in ((x - 1, 10), (x + 2, 12), (x, 13)):
            a.part(ell([gx - 1, gy - 1, gx + 1, gy + 1]), ("carshade", "cardark"), "blob")
    return a.done(40)


def farmhouse(C):
    """A whitewashed farmhouse with a tiled red roof, shutters and a chimney."""
    a = Art(C, 44, 32)
    a.part(rect([4, 15, 39, 31]), WHITEWALL, "cyl", spread=1.1)
    a.part(rect([30, 0, 33, 6]), GREY, "cyl")
    a.part(poly([(0, 16), (10, 3), (34, 3), (43, 16)]), RED, "cyl", bias=-0.1)
    for y in range(6, 16, 3):                         # tile rows
        for x in range(1, 43):
            if (x // 2 + y) % 2 and a.px[x, y][3]:
                a.dot(x, y, "carshade")
    a.part(rect([19, 21, 24, 31]), ("wood", "cardark"), "cyl")
    for x in (8, 30):
        a.part(rect([x, 19, x + 5, 24]), ("white", "carglass", "stone"), "blob")
        a.line([(x + 2, 19), (x + 2, 24)], "cardark")
        a.part(rect([x - 2, 19, x - 1, 24]), GREEN, "cyl")
        a.part(rect([x + 6, 19, x + 7, 24]), GREEN, "cyl")
    return a.done(30)


def fence(C):
    """A white rail fence section."""
    a = Art(C, 40, 12)
    for y in (2, 6):
        a.part(rect([0, y, 39, y + 1]), WHITEWALL, "vert")
    for x in range(0, 40, 9):
        a.part(rect([x, 0, x + 1, 11]), WHITEWALL, "cyl")
    return a.done(40, outline=False)


# ---------------------------------------------------------------- desert
def cactus(C):
    """A ribbed saguaro-style cactus with two arms and a red flower."""
    a = Art(C, 18, 36)
    parts = (
        lambda d: d.rounded_rectangle([7, 1, 11, 35], 2, fill=255),
        lambda d: (d.rounded_rectangle([1, 10, 4, 22], 2, fill=255), d.rectangle([3, 19, 8, 22], fill=255)),
        lambda d: (d.rounded_rectangle([14, 6, 17, 18], 2, fill=255), d.rectangle([10, 15, 15, 18], fill=255)),
    )
    for p in parts:
        a.part(p, GREEN, "cyl", bias=-0.05)
    for x, y0, y1 in ((9, 3, 34), (2, 12, 20), (15, 8, 16)):
        for y in range(y0, y1, 2):
            a.dot(x, y, "darkleaf")
    for x, y in ((7, 6), (11, 13), (7, 25), (11, 30), (1, 14), (17, 10)):
        a.dot(x, y, "white")
    a.part(ell([8, 0, 10, 2]), ("carbody", "carshade"), "blob")
    return a.done(36)


def butte(C):
    """A small flat-topped butte: sunlit face, shaded side and rock strata."""
    a = Art(C, 40, 26)
    a.part(poly([(0, 25), (6, 6), (9, 3), (30, 3), (34, 8), (39, 25)]), TAN, "cyl", bias=-0.15, spread=0.95)
    for y in (9, 14, 19):
        for x in range(2, 38):
            if a.px[x, y][3] and (x + y) % 3:
                a.dot(x, y, "carshade")
    a.part(poly([(9, 3), (30, 3), (31, 5), (8, 5)]), ("white", "wood"), "cyl", bias=0.3, spread=0.6)
    return a.done(24)


def rockarch(C):
    """A natural rock arch, lit on the left."""
    a = Art(C, 40, 30)
    a.part(poly([(0, 29), (3, 8), (12, 1), (28, 1), (37, 8), (39, 29), (30, 29), (29, 15), (24, 10), (16, 10),
                 (11, 15), (10, 29)]), TAN, "cyl", bias=-0.15, spread=0.95)
    a.part(poly([(12, 1), (28, 1), (30, 3), (10, 3)]), ("white", "wood"), "cyl", bias=0.3, spread=0.6)
    a.part(poly([(30, 29), (29, 15), (24, 10), (26, 10), (31, 14), (32, 29)]), ("carshade", "cardark"), "flat")
    for y in (6, 12, 20):
        for x in range(1, 39):
            if a.px[x, y][3] and (x + y) % 3 == 0:
                a.dot(x, y, "carshade")
    return a.done(20)


def boulder(C, dark=False):
    """A rounded grey boulder, or a black lava rock with glowing cracks."""
    a = Art(C, 24, 13)
    ramp = ("stone", "cardark") if dark else GREY
    a.part(ell([1, 2, 22, 24]), ramp, "blob", bias=0.25 if dark else 0.0)
    if dark:
        for pts in (((5, 8), (9, 10), (13, 8)), ((15, 6), (18, 9))):
            a.line(list(pts), "carbody")
        a.dot(9, 10, "white")
    else:
        a.line([(14, 4), (16, 7), (15, 10)], "cardark")
    return a.done(40)


def vent(C):
    """A small volcanic vent: a dark cone, a glowing mouth, lava runs and smoke."""
    a = Art(C, 28, 30)
    a.part(poly([(0, 29), (10, 14), (18, 14), (27, 29)]), ("stone", "cardark"), "cyl", bias=0.35)
    a.part(ell([10, 12, 18, 16]), ("white", "carbody", "carshade"), "blob", light=(0.5, 0.6))
    for pts in (((12, 16), (11, 22), (9, 29)), ((17, 16), (19, 23))):
        a.line(list(pts), "carbody", width=2)
        a.line(list(pts), "carshade")
    for cx, cy, r in ((14, 9, 4), (11, 4, 3), (17, 2, 2)):
        a.part(ell([cx - r, cy - r, cx + r, cy + r]), ("white", "stone", "cardark"), "blob")
    return a.done(36)


# ---------------------------------------------------------------- common
def forksign(C):
    """A route-choice board on a post: two white arrows, left and right."""
    a = Art(C, 30, 44)
    a.part(rect([13, 21, 16, 43]), GREY, "cyl")
    a.part(rect([0, 0, 29, 21]), GREEN, "blob", spread=0.7)
    a.part(lambda d: d.rectangle([1, 1, 28, 20], outline=255), ("white", "stone"), "cyl")
    for pts in ([(3, 10), (9, 4), (9, 8), (13, 8), (13, 12), (9, 12), (9, 16)],
                [(26, 10), (20, 4), (20, 8), (16, 8), (16, 12), (20, 12), (20, 16)]):
        a.part(poly(pts), ("white", "carglass"), "vert", spread=0.8)
    for x, y in ((3, 3), (26, 3), (3, 18), (26, 18)):
        a.dot(x, y, "stone")
    return a.done(36)


def goalarch(C):
    """The goal: two pillars with red caps and a chequered banner across the road."""
    w, h = 48, 34
    a = Art(C, w, h)
    for x in (2, w - 6):
        a.part(rect([x, 9, x + 3, h - 1]), ("white", "stone", "cardark"), "cyl")
        a.part(rect([x - 1, 8, x + 4, 9]), RED, "vert")
    for y in range(0, 8, 2):
        for x in range(0, w, 2):
            on = (x // 2 + y // 2) % 2
            a.rect([x, y, x + 1, y + 1], ("white" if y < 6 else "stone") if on else "cardark")
    return a.done(16, outline=False)
