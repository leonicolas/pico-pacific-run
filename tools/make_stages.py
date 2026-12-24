#!/usr/bin/env python3
"""Write Pacific Run's 15 stages (tracks/stageNN.trk) and tracks/route.dat,
and code each stage's backdrop PNGs for its palette.

Each stage is an original theme from the design spec (section 5.3/5.6): its
own sky, ground, road edge accent, horizon layers and roadside scenery (one
scenery sheet from tools/make_art.py). The road itself is laid out from a
seeded random sequence of curves and hills, so the files are the same every
run; tune a stage by changing its row in STAGES (or edit the .trk by hand and
stop regenerating it).

Backdrops: every BG layer of a stage is sprites/bg/stageNN-K.png, the file
the game loads. It is "coded" (each pixel on its colour's palette index for
that stage), so it looks off-colour on a PC. To replace one, save a
normal-colour PNG over it (320 wide, alpha = see-through, any height: its
bottom row stays where the table puts the layer) and run this script. It
declares the art's colours in the stage (COLOR, bgKcI, ...; up to
MAX_BG_COLOURS a layer, more are reduced), works out the stage's palette as
the engine will (the port's PalBuild) and codes the file in place. A coded
file is decoded first, so the script can always be run again; a missing file
is drawn from the table's procedural layer. --export N K out.png writes
stage N's layer K in normal colour, to edit. Run the script after editing the
table, too.

usage: python3 tools/make_stages.py [--export N K out.png]
"""
import math
import os
import random
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine", "tools"))
import engine as H  # noqa: E402
import pngcode  # noqa: E402

BG_DIR = os.path.join("sprites", "bg")
MAX_BG_COLOURS = 4
MAX_VISIBLE = 10               # roadside objects in any 60-segment stretch (the draw distance)
ROWS = 5
LENGTH = 1500                  # segments of road per stage before the fork / goal
FORK_LEN = 40
WHITE = (250, 250, 250)        # the pinned white: lane and rumble share its index
STONE = (150, 150, 160)        # the pinned grey: the lighter road band
RED = (170, 10, 24)            # the pinned car red (carbody)
WINE = (100, 4, 8)             # the pinned dark red (carshade)
DARKLEAF = (24, 92, 48)        # the pinned dark green

# name, sky top, sky horizon, far ground, ground 1, ground 2, rumble accent,
# BG layers [(kind, top, height, parallax, seed, body, rim)], scenery
# [(shape, x, every)], curviness (max |curve|), hilliness (max |hill|), goal
STAGES = [
    ("Sunset Shore", (30, 80, 200), (150, 220, 250), (40, 170, 190), (230, 200, 120), (218, 186, 104), RED,
     [("HILLS", 92, 28, 0.25, 11, (150, 190, 210), (185, 215, 228))],
     [("palm|palm2", -1.9, 16, 0.6), ("palm2|palm|shrub", 2.0, 19, 0.6), ("umbrella|shrub", 2.8, 31, 0.5), ("lighthouse", -3.4, 211, 0.3), ("lifeguard", 3.2, 157, 0.3)], 3, 3, None),
    ("Redwood Pass", (30, 80, 200), (170, 210, 240), (40, 90, 60), (30, 110, 50), (24, 96, 42), (170, 80, 40),
     [("MOUNTAINS", 76, 44, 0.2, 21, (90, 120, 140), (130, 160, 180))],
     [("pine|youngpine|pine|oak", -1.8, 9, 0.7), ("pine|youngpine|fern", 1.9, 11, 0.7), ("logs|fern", 2.6, 61, 0.5), ("oak|pine", -3.0, 23, 0.6)], 5, 6, None),
    ("Salt Flats", (110, 160, 230), (240, 245, 250), (235, 230, 225), (240, 238, 232), (228, 226, 220), (230, 120, 150),
     [("MOUNTAINS", 96, 24, 0.15, 31, (190, 190, 210), (215, 215, 230))],
     [("telepole", -2.2, 37, 0), ("post", 1.5, 21, 0), ("stone|drybush", 3.0, 71, 0.6), ("drybush", -2.8, 43, 0.7)], 2, 1, None),
    ("Harbor Lights", (40, 90, 200), (250, 200, 160), (40, 110, 170), STONE, (138, 138, 144), (250, 140, 30),
     [("CITY", 88, 32, 0.3, 41, (90, 100, 130), (240, 220, 140))],
     [("lamp", -1.6, 24, 0), ("lamp", 1.6, 24, 0), ("crane", -2.8, 53, 0.3), ("buoy|citytree", 2.0, 29, 0.6), ("billboard|citytree", 3.0, 89, 0.4)], 4, 2, None),
    ("Vineyard Hills", (30, 80, 200), (150, 220, 250), (120, 140, 60), (130, 140, 60), (118, 128, 52), WINE,
     [("HILLS", 84, 36, 0.3, 51, (100, 130, 70), (130, 150, 80))],
     [("vines", -1.9, 9, 0.3), ("vines|cypress", 1.9, 11, 0.5), ("farmhouse|orchard", -3.2, 113, 0.4), ("cypress|orchard|haybale", 3.0, 37, 0.6)], 4, 5, None),
    ("Mesa Highway", (30, 80, 200), (230, 200, 150), (190, 110, 70), (180, 90, 50), (166, 80, 44), (210, 150, 40),
     [("MOUNTAINS", 84, 36, 0.2, 61, (170, 90, 60), (200, 140, 90))],
     [("cactus|cactus2|barrel", -1.8, 17, 0.7), ("cactus2|cactus|sage", 2.1, 21, 0.7), ("butte", 3.4, 109, 0.3), ("joshua|sage|boulder", -2.9, 43, 0.6)], 3, 3, None),
    ("Cliffside", (30, 80, 200), (150, 220, 250), (40, 150, 190), (70, 160, 70), (60, 146, 62), RED,
     [("MOUNTAINS", 86, 34, 0.25, 71, (235, 235, 225), (200, 200, 190))],
     [("fence", 1.6, 4, 0), ("farmhouse", -3.0, 131, 0.3), ("cypress|orchard", -2.0, 27, 0.6), ("haybale", 2.6, 53, 0.5)], 6, 4, None),
    ("Fog Bay", (140, 150, 160), (230, 232, 235), (130, 150, 170), (110, 125, 140), (100, 115, 130), (200, 60, 50),
     [("CITY", 92, 28, 0.2, 81, (150, 160, 175), (200, 60, 50))],
     [("tower", -2.8, 41, 0.4), ("buoy", 1.9, 19, 0.6), ("buoy|lamp", -1.9, 23, 0.6), ("citytree|lamp", 2.8, 47, 0.5)], 3, 2, None),
    ("Lava Fields", (40, 80, 180), (250, 150, 60), (40, 35, 40), (45, 40, 45), (58, 52, 56), (250, 110, 20),
     [("MOUNTAINS", 80, 40, 0.2, 91, (70, 50, 50), (240, 110, 30))],
     [("lavarock|spire", -1.9, 13, 0.7), ("lavarock|deadtree|spire", 2.1, 15, 0.7), ("vent", 3.2, 47, 0.4), ("deadtree", -3.0, 37, 0.6)], 4, 4, None),
    ("Dune Sea", (40, 90, 200), (240, 210, 120), (220, 180, 90), (225, 185, 95), (212, 172, 86), RED,
     [("HILLS", 88, 32, 0.25, 101, (210, 160, 80), (235, 195, 110))],
     [("palm|palm2", -2.3, 41, 0.7), ("palm2|shrub", 2.5, 53, 0.7), ("shrub", -3.2, 67, 0.6)], 3, 6, None),
    ("Snowline", (40, 100, 220), (240, 245, 255), (225, 235, 245), (240, 245, 250), (225, 232, 240), DARKLEAF,
     [("MOUNTAINS", 78, 42, 0.2, 111, (150, 170, 200), WHITE)],
     [("snowpine|snowyoung", -1.8, 9, 0.7), ("snowpine|snowyoung|snowrock", 1.9, 11, 0.7), ("chalet", 3.2, 113, 0.3), ("snowrock|snowyoung", -3.0, 29, 0.6)], 5, 6, "Snowline Lodge"),
    ("Neon City", (20, 20, 70), (200, 60, 160), (40, 40, 60), (60, 60, 70), (52, 52, 62), (250, 60, 180),
     [("CITY", 80, 40, 0.3, 121, (30, 30, 60), (250, 80, 200))],
     [("tower", -2.1, 11, 0.4), ("tower", 2.2, 13, 0.4), ("billboard", -3.2, 37, 0.3), ("lamp", 1.6, 17, 0)], 4, 1, "Neon Plaza"),
    ("Canyon Run", (30, 80, 200), (250, 200, 160), (170, 80, 50), (170, 80, 50), (156, 72, 44), (140, 170, 120),
     [("MOUNTAINS", 80, 40, 0.2, 131, (150, 70, 45), (200, 120, 80))],
     [("boulder|sage", -1.8, 13, 0.7), ("boulder|cactus2", 2.0, 17, 0.7), ("rockarch|butte", 3.3, 97, 0.3)], 6, 4, "Canyon Gate"),
    ("Storm Coast", (80, 90, 110), (170, 175, 180), (60, 90, 100), (40, 90, 55), (34, 80, 48), WHITE,
     [("HILLS", 90, 30, 0.25, 141, (70, 90, 90), (220, 230, 230))],
     [("lighthouse", -3.2, 151, 0.3), ("palm|palm2|shrub", 2.3, 29, 0.7), ("palm2|shrub", -2.1, 37, 0.7)], 5, 3, "Storm Point"),
    ("Aurora Plain", (20, 30, 80), (60, 170, 160), (90, 110, 90), (110, 120, 90), (100, 110, 82), (80, 220, 140),
     [("HILLS", 86, 34, 0.2, 151, (50, 80, 90), (80, 220, 140))],
     [("stone|drybush", -2.2, 29, 0.7), ("stone", 2.5, 37, 0.6), ("telepole", 1.7, 31, 0), ("post", -1.5, 25, 0)], 2, 2, "Aurora Camp"),
]
# time added at each row's checkpoints (rows 1-4); the run starts with 75 s
TIME = {1: 45, 2: 42, 3: 40, 4: 38}
CARS = {1: 4, 2: 5, 3: 5, 4: 6, 5: 6}


def row_of(n):
    r = 1
    while r * (r + 1) // 2 < n:
        r += 1
    return r


def col(name, c):
    return f"COLOR, {name}, {c[0]}, {c[1]}, {c[2]}"


def road(rng, curvy, hilly):
    """SEG lines worth about LENGTH segments: sweeping curves and hills with
    a straight now and then."""
    out, n = [], 0
    while n < LENGTH:
        if rng.random() < 0.15:
            k = rng.randrange(30, 70)
            out.append(f"STRAIGHT, {k}")
        else:
            e, h, l = rng.randrange(15, 40), rng.randrange(20, 90), rng.randrange(15, 40)
            k = e + h + l
            cv = rng.choice([-1, 1]) * rng.randint(1, curvy) if rng.random() < 0.8 else 0
            hl = rng.randint(-hilly, hilly) * 2 if hilly else 0
            out.append(f"SEG, {e}, {h}, {l}, {cv}, {hl}")
        n += k
    return out


def cloud_h():
    """Rows of sprites/clouds.png: the clouds layer is as tall as its art."""
    return Image.open(os.path.join(ROOT, "sprites", "clouds.png")).height


def stage(n, bg_png=None, thin=1.0):
    """The stage file's text. bg_png: per BG layer (top, height, [colours]) of
    its PNG; None writes the table's procedural layers instead."""
    (name, top, hor, far, g1, g2, acc, bgs, deco, curvy, hilly, goal) = STAGES[n - 1]
    r = row_of(n)
    rng = random.Random(1000 + n)
    L = [f"' Pacific Run stage {n} (row {r}) - generated by tools/make_stages.py",
         f"NAME, {name}", f"CARS, {CARS[r]}", "LANES, 3"]
    if goal is None:
        L.append(f"TIME, {TIME[r]}")
    L += [col("skytop", top), col("skybot", hor), "SKY, skytop, skybot, DITHER",
          f"BG, PNG, 12, {cloud_h()}, 0.15, sprites/clouds.png"]
    for k, (kind, t, h, par, seed, a, b) in enumerate(bgs):
        if bg_png is None:
            L += [col(f"bg{k}a", a), col(f"bg{k}b", b), f"BG, {kind}, {t}, {h}, {par}, {seed}, bg{k}a, bg{k}b"]
        else:
            pt, ph, cols = bg_png[k]
            L += [col(f"bg{k}c{i}", c) for i, c in enumerate(cols)]
            L.append(f"BG, PNG, {pt}, {ph}, {par}, {bg_file(n, k)}")
    L += [col("far", far), col("grass1", g1), col("grass2", g2),
          col("road1", (128, 128, 136)), col("road2", STONE),
          col("rumble1", WHITE), col("rumble2", acc), col("lane", WHITE)]
    for k, (shapes, x, every, spread) in enumerate(deco):
        # shapes "a|b": a random pick each time; spread: random gaps and
        # distances from the road (engine DECO), seeded per stage and slot
        L.append(f"DECO, {k}, {shapes}, {x}, {math.ceil(every * thin)}, {spread}, {n * 10 + k}")
    L.append("STRAIGHT, 60")
    L += road(rng, curvy, hilly)
    if goal is None:
        L += ["STRAIGHT, 30", "OBJ, forksign, -1.6", "OBJ, forksign, 1.6", "STRAIGHT, 10", f"FORK, {FORK_LEN}"]
    else:
        L += ["STRAIGHT, 40", "OBJ, goalarch, 0", "STRAIGHT, 6", f"GOAL, {goal}"]
    return "\n".join(L) + "\n"


def bg_file(n, k):
    return os.path.join(BG_DIR, f"stage{n:02d}-{k}.png").replace(os.sep, "/")


def load_shapes():
    pal = H.Palette()
    return pal, H.Shapes(os.path.join(ROOT, "shapes.dat"), pal)


def default_art(n, path):
    """Stage n's procedural BG layers (as the engine draws them) in normal
    colour: {layer: image}. Leaves the procedural stage file at path."""
    pal, shapes = load_shapes()
    with open(path, "w") as fh:
        fh.write(stage(n))
    tr = H.Track(path, pal, shapes, game_dir=ROOT)
    at = H.build_atlas(tr)
    out = {}
    for k, b in enumerate(tr.bg[1:]):          # [0] is the clouds
        im = Image.new("RGBA", (320, b["h"]), (0, 0, 0, 0))
        src, px = at.load(), im.load()
        for y in range(b["h"]):
            for x in range(320):
                l = src[x, b["src"] + y]
                if l:
                    px[x, y] = H.rgb_tuple(tr.pal.rgb[l]) + (255,)
        out[k] = im
    return out


CODE_TAG = "' BGCODE"


def recorded_codes(path, k):
    """{code: (r, g, b)} the stage file records for layer k's coded PNG.
    The record, not the palette, is the truth: the palette's numbering moves
    when the pinned colours change."""
    if not os.path.exists(path):
        return {}
    for line in open(path):
        f = [x.strip() for x in line.split(",")]
        if f[0] == CODE_TAG and int(f[1]) == k:
            return {int(c): tuple(int(v) for v in rgb.split(":")) for c, rgb in (x.split("=") for x in f[2:])}
    return {}


def decode_bg(path, k, im):
    """A coded backdrop back to normal colour, from the stage file it was
    coded for (its bgKcI colours and their palette indices)."""
    colours = recorded_codes(path, k)
    if colours:
        return pngcode.decode(im, colours)
    pal, shapes = load_shapes()      # older files: work the codes out again
    tr = H.Track(path, pal, shapes, game_dir=ROOT)
    asg = tr.phys_palette(shapes)[0]
    i = 0
    while tr.pal.find(f"bg{k}c{i}") >= 0:
        l = tr.pal.find(f"bg{k}c{i}")
        colours.setdefault(asg[l], H.rgb_tuple(tr.pal.rgb[l]))
        i += 1
    if not colours:
        raise SystemExit(f"{os.path.relpath(path, ROOT)}: no bg{k}c colours to decode its backdrop with")
    return pngcode.decode(im, colours)


def art_colours(im):
    """The art's opaque colours (at most MAX_BG_COLOURS: more are reduced) and
    the art with them."""
    im = im.convert("RGBA")
    cols = sorted({p[:3] for p in im.convert("RGBA").get_flattened_data() if p[3] >= 20})
    if len(cols) > MAX_BG_COLOURS:
        alpha = im.getchannel("A")
        q = im.convert("RGB").quantize(MAX_BG_COLOURS, dither=Image.Dither.NONE).convert("RGB")
        im = q.convert("RGBA")
        im.putalpha(alpha)
        cols = sorted({p[:3] for p in im.convert("RGBA").get_flattened_data() if p[3] >= 20})
    return cols, im


def max_visible(tr, dd=60):
    """Most objects on any dd consecutive segments."""
    c = [len(o) for o in tr.objs]
    run = sum(c[:dd])
    peak = run
    for i in range(dd, len(c)):
        run += c[i] - c[i - dd]
        peak = max(peak, run)
    return peak


def write_stage(n, tracks):
    path = os.path.join(tracks, f"stage{n:02d}.trk")
    os.makedirs(os.path.join(ROOT, BG_DIR), exist_ok=True)
    layers = STAGES[n - 1][7]
    # each layer's art in normal colour: a PNG you dropped in as it is, a
    # coded one decoded with the stage file it was made for, or a new drawing
    arts = {}
    for k in range(len(layers)):
        f = os.path.join(ROOT, bg_file(n, k))
        if os.path.exists(f):
            im = Image.open(f).convert("RGBA")
            arts[k] = decode_bg(path, k, im) if pngcode.is_coded(im) else im
    missing = [k for k in range(len(layers)) if k not in arts]
    if missing:
        drawn = default_art(n, path)
        for k in missing:
            arts[k] = drawn[k]
            print(f"{bg_file(n, k)}: drawn from the {layers[k][0]} layer")
    bg, coded = [], []
    for k, (kind, t, h, *_rest) in enumerate(layers):
        art = arts[k]
        if art.width != 320:
            raise SystemExit(f"{bg_file(n, k)}: must be 320 pixels wide")
        cols, art = art_colours(art)
        top = t + h - art.height                   # keep the bottom row in place
        if top < 0:
            raise SystemExit(f"{bg_file(n, k)}: too tall ({art.height} rows, at most {t + h})")
        bg.append((top, art.height, cols))
        coded.append(art)
        art.save(os.path.join(ROOT, bg_file(n, k)))   # a stand-in until it is coded below
    arts = coded
    # thin the scenery out evenly until no stretch of road shows too much
    thin = 1.0
    while True:
        with open(path, "w") as fh:
            fh.write(stage(n, bg, thin))
        pal, shapes = load_shapes()
        tr = H.Track(path, pal, shapes, game_dir=ROOT)
        peak = max_visible(tr)
        if peak <= MAX_VISIBLE:
            break
        thin *= peak / MAX_VISIBLE * 1.02
    if thin > 1:
        print(f"stage {n}: scenery thinned x{thin:.2f} (peak now {peak} objects in view)")
    asg = tr.phys_palette(shapes)[0]
    record = []
    for k, (art, (_, _, cols)) in enumerate(zip(arts, bg)):
        codes = {c: asg[tr.pal.find(f"bg{k}c{i}")] for i, c in enumerate(cols)}
        if 0 in codes.values():
            raise SystemExit(f"stage {n} layer {k}: a colour landed on index 0 (see-through)")
        pngcode.encode_codes(art, codes).save(os.path.join(ROOT, bg_file(n, k)))
        used = {}
        for c, code in codes.items():
            used.setdefault(code, c)
        record.append(f"{CODE_TAG}, {k}, " + ", ".join(f"{code}={r}:{g}:{b}" for code, (r, g, b) in sorted(used.items())))
    with open(path, "a") as fh:      # how the PNGs were coded, to decode them later
        fh.write("\n".join(record) + "\n")
    return os.path.basename(path)


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "--export":
        n, k, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        path = os.path.join(ROOT, "tracks", f"stage{n:02d}.trk")
        decode_bg(path, k, Image.open(os.path.join(ROOT, bg_file(n, k)))).save(out)
        print(f"{out}: {bg_file(n, k)} in normal colour")
        return
    tracks = os.path.join(ROOT, "tracks")
    route = ["' Pacific Run route - generated by tools/make_stages.py", f"ROWS, {ROWS}"]
    for n in range(1, len(STAGES) + 1):
        route.append(f"STAGE, {n}, tracks/{write_stage(n, tracks)}")
    with open(os.path.join(tracks, "route.dat"), "w") as fh:
        fh.write("\n".join(route) + "\n")
    print(f"{len(STAGES)} stages -> tracks/, backdrops -> {BG_DIR}/")


if __name__ == "__main__":
    main()
