"""Original roadside scenery for Pacific Run, drawn as small pixel art.

Every function takes the pinned colour table C (name -> RGBA) and returns
(image, px): the RGBA image with the ground on its bottom row, and its
pixels per lateral unit (the engine scales it to the road at draw time).
Only pinned colours are used, so every sprite looks the same on every stage.
"""
import math

from PIL import Image, ImageDraw


def canvas(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


# ---------------------------------------------------------------- coast
def umbrella(C):
    """A striped beach umbrella on a pole."""
    im, d = canvas(32, 30)
    d.rectangle([15, 8, 16, 29], fill=C["wood"])
    for k in range(6):
        a0, a1 = 180 + k * 30, 180 + (k + 1) * 30
        d.pieslice([1, 1, 30, 22], a0, a1, fill=C["white"] if k % 2 else C["carshade"])
    d.rectangle([1, 12, 30, 13], fill=(0, 0, 0, 0))
    return im, 32


def lighthouse(C):
    """A white tapered tower with red bands, a glass lamp room and a red cap."""
    im, d = canvas(18, 58)
    lx = lambda y: 6 - 2 * (y - 14) / 43
    rx = lambda y: 11 + 2 * (y - 14) / 43
    d.polygon([(lx(57), 57), (rx(57), 57), (rx(14), 14), (lx(14), 14)], fill=C["white"])
    for y in (22, 36, 50):
        d.polygon([(lx(y), y), (rx(y), y), (rx(y + 5), y + 5), (lx(y + 5), y + 5)], fill=C["carshade"])
    d.rectangle([5, 8, 12, 13], fill=C["cardark"])
    d.rectangle([7, 9, 10, 12], fill=C["carglass"])
    d.polygon([(4, 8), (13, 8), (8, 2)], fill=C["carshade"])
    d.rectangle([3, 13, 14, 14], fill=C["cardark"])
    return im, 24


# ---------------------------------------------------------------- forest
def pine(C, snow=False):
    """A tall conifer of three stacked tiers on a short trunk."""
    im, d = canvas(26, 52)
    d.rectangle([11, 40, 14, 51], fill=C["wood"])
    for k, (top, bot, hw) in enumerate(((0, 18, 6), (9, 30, 9), (19, 43, 12))):
        d.polygon([(12.5, top), (12.5 + hw, bot), (12.5 - hw, bot)], fill=C["leaf"])
        if snow:
            d.polygon([(12.5, top), (12.5 + hw * 0.4, top + (bot - top) * 0.4), (12.5 - hw * 0.4, top + (bot - top) * 0.4)],
                      fill=C["white"])
        d.line([(12.5 - hw, bot), (12.5 + hw, bot)], fill=C["cardark"])
    return im, 32


def logs(C):
    """A stack of cut logs, ends towards the road."""
    im, d = canvas(30, 16)
    for cx, cy in ((5, 11), (13, 11), (21, 11), (9, 5), (17, 5), (25, 11)):
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=C["wood"], outline=C["cardark"])
        d.point((cx, cy), fill=C["cardark"])
    return im, 36


def chalet(C):
    """A wooden cabin with a steep snowy roof."""
    im, d = canvas(38, 34)
    d.rectangle([5, 16, 32, 33], fill=C["wood"])
    for y in range(18, 33, 3):
        d.line([(5, y), (32, y)], fill=C["cardark"])
    d.polygon([(0, 18), (19, 1), (37, 18)], fill=C["white"])
    d.polygon([(3, 18), (19, 5), (34, 18)], fill=C["carshade"])
    d.rectangle([16, 23, 21, 33], fill=C["cardark"])
    d.rectangle([8, 21, 12, 25], fill=C["carglass"])
    d.rectangle([25, 21, 29, 25], fill=C["carglass"])
    return im, 32


# ---------------------------------------------------------------- plain
def pole(C):
    """A marker pole in red and white bands."""
    im, d = canvas(4, 30)
    for y in range(0, 30, 6):
        d.rectangle([0, y, 3, y + 2], fill=C["carshade"])
        d.rectangle([0, y + 3, 3, y + 5], fill=C["white"])
    return im, 40


def stone(C):
    """A tall standing stone."""
    im, d = canvas(16, 28)
    d.polygon([(2, 27), (14, 27), (13, 6), (9, 0), (4, 3)], fill=C["stone"])
    d.polygon([(10, 27), (14, 27), (13, 6), (10, 2)], fill=C["cardark"])
    return im, 36


def windmill(C):
    """A farm wind pump: a lattice tower with a bladed wheel and a tail."""
    im, d = canvas(24, 52)
    for x0, x1 in ((4, 10), (19, 13)):
        d.line([(x0, 51), (x1, 12)], fill=C["stone"], width=2)
    for y in (22, 32, 42):
        d.line([(5, y + 8), (18, y)], fill=C["stone"])
        d.line([(5, y), (18, y + 8)], fill=C["stone"])
    for k in range(12):
        a = k * math.pi / 6
        d.line([(12, 10), (12 + 10 * math.cos(a), 10 + 10 * math.sin(a))], fill=C["white"], width=2)
    d.ellipse([10, 8, 14, 12], fill=C["cardark"])
    return im, 30


# ---------------------------------------------------------------- harbour / city
def crane(C):
    """A harbour container crane: two legs, a beam and a jib."""
    im, d = canvas(40, 48)
    for x in (6, 22):
        d.rectangle([x, 12, x + 2, 47], fill=C["carbody"])
    d.rectangle([0, 10, 39, 13], fill=C["carbody"])
    for x in range(2, 38, 4):
        d.line([(x, 10), (x + 2, 13)], fill=C["carshade"])
    d.rectangle([4, 14, 26, 15], fill=C["carshade"])
    d.line([(14, 0), (2, 10)], fill=C["cardark"])
    d.line([(14, 0), (38, 10)], fill=C["cardark"])
    d.rectangle([13, 0, 15, 10], fill=C["carbody"])
    d.rectangle([28, 14, 33, 20], fill=C["cardark"])
    return im, 20


def buoy(C):
    """An orange channel buoy with a white band and a top mark."""
    im, d = canvas(12, 18)
    d.polygon([(1, 17), (10, 17), (8, 5), (3, 5)], fill=C["carbody"])
    d.rectangle([2, 10, 9, 12], fill=C["white"])
    d.rectangle([5, 0, 6, 5], fill=C["cardark"])
    d.ellipse([3, 0, 8, 3], fill=C["carbody"])
    return im, 40


def tower(C):
    """An office tower: grey walls and rows of glass."""
    im, d = canvas(22, 56)
    d.rectangle([0, 4, 21, 55], fill=C["stone"])
    d.rectangle([15, 4, 21, 55], fill=C["cardark"])
    for y in range(7, 53, 4):
        for x in range(2, 14, 4):
            d.rectangle([x, y, x + 2, y + 1], fill=C["carglass"])
    d.rectangle([4, 0, 6, 4], fill=C["cardark"])
    return im, 18


def billboard(C):
    """A roadside billboard with a made-up sun-and-stripes poster."""
    im, d = canvas(44, 34)
    for x in (8, 34):
        d.rectangle([x, 20, x + 2, 33], fill=C["cardark"])
    d.rectangle([0, 0, 43, 21], fill=C["cardark"])
    d.rectangle([2, 2, 41, 19], fill=C["white"])
    d.ellipse([5, 4, 19, 18], fill=C["carbody"])
    for k, y in enumerate((5, 10, 15)):
        d.rectangle([23, y, 39 - k * 4, y + 2], fill=C["carglass"] if k == 1 else C["carshade"])
    return im, 30


# ---------------------------------------------------------------- farm / cliffs
def vines(C):
    """A short row of vines on stakes."""
    im, d = canvas(34, 20)
    d.line([(0, 8), (33, 8)], fill=C["wood"])
    for x in range(2, 34, 8):
        d.rectangle([x, 6, x + 1, 19], fill=C["wood"])
        d.ellipse([x - 3, 3, x + 5, 15], fill=C["leaf"])
        d.point([(x, 9), (x + 2, 11)], fill=C["carshade"])
    return im, 40


def farmhouse(C):
    """A white farmhouse with a red roof."""
    im, d = canvas(44, 32)
    d.rectangle([4, 14, 39, 31], fill=C["white"])
    d.polygon([(0, 15), (10, 3), (34, 3), (43, 15)], fill=C["carshade"])
    d.rectangle([19, 21, 24, 31], fill=C["wood"])
    for x in (8, 30):
        d.rectangle([x, 18, x + 5, 23], fill=C["carglass"])
    d.rectangle([30, 0, 33, 4], fill=C["stone"])
    return im, 30


def fence(C):
    """A white rail fence section."""
    im, d = canvas(40, 12)
    for x in range(0, 40, 9):
        d.rectangle([x, 0, x + 1, 11], fill=C["white"])
    for y in (2, 6):
        d.rectangle([0, y, 39, y + 1], fill=C["white"])
    return im, 40


# ---------------------------------------------------------------- desert
def cactus(C):
    """A saguaro-style cactus with two arms."""
    im, d = canvas(18, 36)
    d.rounded_rectangle([7, 0, 11, 35], 2, fill=C["leaf"])
    d.rounded_rectangle([1, 10, 4, 22], 2, fill=C["leaf"])
    d.rectangle([2, 20, 8, 23], fill=C["leaf"])
    d.rounded_rectangle([14, 6, 17, 18], 2, fill=C["leaf"])
    d.rectangle([10, 15, 16, 18], fill=C["leaf"])
    d.line([(9, 2), (9, 34)], fill=C["cardark"])
    return im, 36


def butte(C):
    """A small flat-topped rock butte with a shaded face."""
    im, d = canvas(40, 26)
    d.polygon([(0, 25), (6, 6), (9, 3), (30, 3), (34, 8), (39, 25)], fill=C["wood"])
    d.polygon([(24, 25), (28, 3), (30, 3), (34, 8), (39, 25)], fill=C["carshade"])
    for y in (9, 15):
        d.line([(5, y), (26, y)], fill=C["carbody"])
    return im, 24


def rockarch(C):
    """A natural rock arch."""
    im, d = canvas(40, 30)
    d.polygon([(0, 29), (3, 8), (12, 1), (28, 1), (37, 8), (39, 29), (30, 29), (29, 15), (24, 10), (16, 10), (11, 15),
               (10, 29)], fill=C["wood"])
    d.polygon([(30, 29), (29, 15), (33, 9), (37, 8), (39, 29)], fill=C["carshade"])
    d.line([(6, 4), (33, 4)], fill=C["carbody"])
    return im, 20


def boulder(C, dark=False):
    """A rounded boulder (grey), or a black lava rock with glowing cracks."""
    im, d = canvas(24, 16)
    body, shade = (C["cardark"], C["carshade"]) if dark else (C["stone"], C["cardark"])
    d.ellipse([0, 2, 23, 22], fill=body)
    d.chord([0, 2, 23, 22], -60, 100, fill=shade)
    if dark:
        d.line([(5, 8), (9, 11), (13, 9)], fill=C["carbody"])
    im = im.crop((0, 0, 24, 13))
    return im, 40


def vent(C):
    """A small volcanic vent: a dark cone with a glowing mouth and smoke."""
    im, d = canvas(28, 30)
    d.polygon([(0, 29), (10, 13), (18, 13), (27, 29)], fill=C["cardark"])
    d.polygon([(10, 13), (18, 13), (16, 17), (12, 17)], fill=C["carbody"])
    d.line([(12, 22), (10, 29)], fill=C["carshade"])
    for cx, cy, r in ((14, 9, 4), (11, 4, 3), (17, 2, 2)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=C["stone"])
    return im, 36


# ---------------------------------------------------------------- common
def forksign(C):
    """A route-choice board on a post: two white arrows, left and right."""
    im, d = canvas(30, 44)
    d.rectangle([14, 20, 15, 43], fill=C["wood"])
    d.rectangle([0, 0, 29, 21], fill=C["leaf"])
    d.rectangle([1, 1, 28, 20], outline=C["white"])
    d.polygon([(3, 10), (9, 4), (9, 8), (13, 8), (13, 12), (9, 12), (9, 16)], fill=C["white"])
    d.polygon([(26, 10), (20, 4), (20, 8), (16, 8), (16, 12), (20, 12), (20, 16)], fill=C["white"])
    return im, 36


def goalarch(C):
    """The goal: two white pillars and a chequered banner across the road."""
    w, h = 48, 34
    im, d = canvas(w, h)
    for x in (2, w - 6):
        d.rectangle([x, 8, x + 3, h - 1], fill=C["white"])
        d.rectangle([x + 3, 8, x + 3, h - 1], fill=C["stone"])
    for y in range(0, 8, 2):
        for x in range(0, w, 2):
            d.rectangle([x, y, x + 1, y + 1], fill=C["white"] if (x // 2 + y // 2) % 2 else C["cardark"])
    return im, 16
