# Engine Branching Route (Milestone 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Teach `pico-race-engine` to run a branching, point-to-point route of stages (fork → commit → load next stage → goal) without changing Hyperlane's lap circuits. Prove it with a tiny placeholder Pacific Run route.

**Architecture:**
- A stage file ends with `FORK, n` or `GOAL, name`. Both directives append the fork or finish geometry, then a straight "tail" of `MAX_DD% + 1` segments, so the lookahead never wraps.
- The fork is a single road ribbon. A per-segment median half-width `sSplit!()` widens the road (half-width = `1 + FORK_K! * sSplit!`) and cuts a grass median out of its middle. The AFFINE road draws at the wider width, and the median is drawn as quads on top.
- The commit happens when the camera passes the end of the fork:
  - the side is taken from `SGN(pX!)`;
  - the next stage file is loaded;
  - the player and camera are moved sideways by `FORK_X!` so the chosen road becomes the new centred road.
- Every stage starts with `STAGE_IN%` flat straight segments, so the far road swaps without a visible pop.
- New engine file `route.inc` holds the route state machine. `tools/engine.py` mirrors every loader and renderer change so `check.py`/`preview.py` and the new unit tests can verify it on the PC.

**Tech Stack:**
- MMBasic (PicoMite PC3 firmware, `MODE 2`, 320x240x16).
- Python 3 standard library `unittest` (no pytest on this machine) plus Pillow, for the engine's PC port.
- `~/Tools/pc3/bin/mmbc --strict` for static compilation checks.

**Spec:** `docs/superpowers/specs/2026-12-17-pacific-run-design.md` (sections 2, 4 and 6; this plan is Milestone 1 of section 7).

### Deviations from the spec (decided while planning; call them out to the reviewer)

1. **Median drawn as quads, not as a mask in `RoadRows` (spec §4.3).** The fast renderer draws the road with one `FRAMEBUFFER AFFINE` over a texture row, so a per-row mask cannot cut a hole in the middle of a row. Instead:
   - `RoadRows` widens each row (one extra `MATH` pass in `ProjectTrack`);
   - `DrawThings` paints the median and its inner rumble strips as quads, only on runs that have a split. It costs nothing on Hyperlane, where `sSplit!` is always 0.
2. **No `START_SPLIT` directive (spec §4.2/§4.4).** The fork opens to a wide median (`FORK_SPLIT! = 2.5`, so each road has half-width 1 and centre ±`FORK_X! = 3.5`). The unchosen road is then off-screen except for a few pixels near the horizon. At commit, the player and camera X are shifted by `side * FORK_X!`, and the new stage starts as a plain centred road. There is nothing to narrow, so `START_SPLIT` is not needed.
3. **Commit happens when the camera, not the player, passes the end of the fork.** The camera trails the player by `playerZ!`. Committing at the camera keeps `camZ!` ≥ 0 after the swap, so the view never wraps to the end of the new stage.
4. **Only `sSplit!` is stored, not a separate width array.** The road half-width is computed as `1 + FORK_K! * sSplit!`, which saves about 33 KB of RAM.
5. **The time bonus goes to the game.** The engine stores `stageTime!` (from `TIME`) and reports `lastBonus!` and `stageEvt%`. The countdown itself belongs to the game (Milestone 2), as do traffic mode and the real sprites.

## Global Constraints

- Platform: `MODE 2` 320x240, 16 colours. Do not change `MAX_SEG%` (2000), `MAX_OBJ%` (900) or `MAX_DD%` (100).
- Hyperlane must behave exactly as before. A `.trk` without `FORK`/`GOAL` gives `stageEnd% = 0` and `sSplit!()` all 0. Every new branch in hot code is behind `stageEnd% > 0` or a split > 0.
- MMBasic rules from `engine/CLAUDE.md`:
  - variables in SUBs and FUNCTIONs are LOCAL;
  - no new name may reuse an engine or built-in name (case and suffix are ignored);
  - nothing is declared twice;
  - float CONSTs have float values (`2.5`, `3.5`, `1.0`);
  - strings are cut with `LEFT$` to their `LENGTH`;
  - built-ins (`MATH`, `MEMORY COPY/SET`, `INC`, `MIN`/`MAX`) replace BASIC loops over arrays.
- Commits: never add `Co-Authored-By` or any Claude attribution.
- Pacific Run content is original. Placeholder shapes and stages are simple boxes and colours, not copies of any existing game.

## Review Focus

1. **Player on the median at the commit point.** They crash (speed capped at 20 %), land on the nearer road and the stage still advances. Covered by a Task 6 test (`next_after_commit` with `px=0.3`) and the Task 9 device check.
2. **A stage file that does not start with `STAGE_IN%` flat straight segments, or has geometry after `FORK`/`GOAL`.** The load must fail with a clear `DataError` naming the file and line, not run and pop. Covered by Task 2 tests.
3. **Hyperlane tracks render byte-identical, and lap timing is unchanged.** Covered by the Task 1 baseline hash test, re-run in Tasks 4 and 9.
4. **A route file with missing stage numbers, too many rows, or a missing `.trk` file.** `LoadRoute` must fail with a clear error. Covered by Task 3 tests.
5. **Load hitch at commit.** A long `LoadTrack` + `BuildAtlas` must not turn into a huge `dt!` that throws the car forward. The engine sets `stageEvt%` so the game resets its frame clock. Covered by the Task 8 harness and the Task 9 device timing.

---

## File Structure

All engine paths are inside the `pico-pacific-run/engine` submodule (repo `leonicolas/pico-race-engine`), on branch `branching`.

| File | Change | Responsibility |
|---|---|---|
| `engine/globals.inc` | modify | new CONSTs, `sSplit!`, `xSp!`, `qSp!`, `qRW%`, stage and route state |
| `engine/track.inc` | modify | `FORK`, `GOAL`, `TIME` directives, the tail, stage checks, `stageY0!` start height |
| `engine/render.inc` | modify | `BuildProjTables` → `xSp!`; `ProjectTrack` → `qSp!`, `qRW%`; `RenderTrack` uses the road width and draws the median |
| `engine/fast.inc` | modify | `RoadRows` uses `qRW%`; `DrawThings` draws the median |
| `engine/physics.inc` | modify | off-road test with split and width, lateral clamp, stage-end commit flag, camera clamp |
| `engine/race.inc` | modify | `RaceSetup` stage start, `RaceUpdate` dispatch, goal autopilot brakes |
| `engine/route.inc` | **create** | `LoadRoute`, `StageRow%`, `NextStage%`, `StartRoute`, `StageCrossed` |
| `engine/tools/engine.py` | modify | port of all of the above (loader, route, both renderers) |
| `engine/tools/check.py` | modify | validate `tracks/route.dat` when present |
| `engine/tools/tests/` | **create** | `data/` fixtures, `test_route.py` (unittest) |
| `engine/diag.bas` | modify | include `route.inc` |
| `engine/README.md`, `engine/CLAUDE.md` | modify | document the directives, route file and `route.inc` |
| `pacific.bas`, `shapes.dat`, `tracks/*` | **create** (game) | the Milestone 1 test harness and placeholder route |

---

### Task 0: Repo and submodule setup

**Files:**
- Create: `/home/leo/Projects/pico-pacific-run/.gitmodules` (by `git submodule add`)
- Create: `/home/leo/Projects/pico-pacific-run/.gitignore`

**Interfaces:**
- Produces: `engine/` checked out on a new branch `branching`, used by every later task.

- [ ] **Step 1: Add the engine submodule**

```bash
cd /home/leo/Projects/pico-pacific-run
git submodule add https://github.com/leonicolas/pico-race-engine.git engine
git -C engine remote set-url --push origin git@github.com:leonicolas/pico-race-engine.git
git -C engine checkout -b branching
printf '__pycache__/\n*.bc\n*.c\n/out*.png\n' > .gitignore
```

- [ ] **Step 2: Check the engine's own checker runs**

Run: `cd /home/leo/Projects/pico-pacific-run/engine && python3 tools/check.py`
Expected: ends with `OK` (diag.bas + bench.bas) and exit status 0.

- [ ] **Step 3: Commit (game repo)**

```bash
cd /home/leo/Projects/pico-pacific-run
git add .gitmodules engine .gitignore
git commit -m "Add pico-race-engine submodule"
```

---

### Task 1: Test fixtures and the Hyperlane-style baseline

**Files:**
- Create: `engine/tools/tests/__init__.py` (empty)
- Create: `engine/tools/tests/data/shapes.dat`
- Create: `engine/tools/tests/data/tracks/loop.trk`
- Create: `engine/tools/tests/test_route.py`

**Interfaces:**
- Produces:
  - `tools/tests/test_route.py` with helper `load(name)` → `engine.Track` and the constant `DATA` (fixture folder);
  - the test `BaselineTest.test_loop_render_unchanged`, which every later task keeps green.

- [ ] **Step 1: Write the fixtures**

`engine/tools/tests/data/shapes.dat`:
```
' test shapes: plain boxes
COLOR, boxa, 200, 40, 40
COLOR, boxb, 40, 40, 200
SHIPS, car, car, car, car
SHAPE, car, SOLID, 0.15
POLY, boxa, -0.15, 0, 0.15, 0, 0.15, 0.12, -0.15, 0.12
END
SHAPE, post, SOLID, 0.05
POLY, boxb, -0.05, 0, 0.05, 0, 0.05, 0.6, -0.05, 0.6
END
```

`engine/tools/tests/data/tracks/loop.trk`:
```
' lap circuit fixture: must render exactly as before the branching work
NAME, Loop
LAPS, 2
CARS, 0
DECO, 0, post, -1.4, 4
STRAIGHT, 60
SEG, 10, 20, 10, 3, 4
SEG, 10, 20, 10, -2, -4
STRAIGHT, 40
```

- [ ] **Step 2: Write the baseline test with a placeholder hash**

`engine/tools/tests/test_route.py`:
```python
"""Unit tests for the branching-route engine port (tools/engine.py).
Run from the engine folder:  python3 -m unittest discover -s tools/tests -v
"""
import hashlib
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import engine as H  # noqa: E402

DATA = os.path.join(HERE, "data")


def load(name):
    pal = H.Palette()
    shapes = H.Shapes(os.path.join(DATA, "shapes.dat"), pal)
    return H.Track(os.path.join(DATA, "tracks", name), pal, shapes), shapes


def render_hash(name, seg, fast=True, px=0.0):
    tr, shapes = load(name)
    atlas = H.build_atlas(tr)
    v = H.View(tr, seg, px=px)
    if fast:
        tab = H.build_fast(tr, shapes, atlas)
        img, _ = H.render_fast(tr, shapes, v, atlas, tab)
    else:
        img, _ = H.render(tr, shapes, v, atlas=atlas)
    return hashlib.md5(img.tobytes()).hexdigest()


# Recorded in Task 1 before any engine change. Never update these to make a
# test pass: a change means lap circuits no longer render as before.
BASE_FAST = "RECORD_ME"
BASE_POLY = "RECORD_ME"


class BaselineTest(unittest.TestCase):
    def test_loop_render_unchanged(self):
        self.assertEqual(render_hash("loop.trk", 50), BASE_FAST)
        self.assertEqual(render_hash("loop.trk", 50, fast=False), BASE_POLY)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run it to see it fail and print the hashes**

Run: `cd /home/leo/Projects/pico-pacific-run/engine && python3 -m unittest discover -s tools/tests -v`
Expected: FAIL in `test_loop_render_unchanged`, with `AssertionError: '<32 hex chars>' != 'RECORD_ME'`.

Then print both hashes:
```bash
cd /home/leo/Projects/pico-pacific-run/engine && python3 -c "
import sys; sys.path.insert(0,'tools/tests'); import test_route as T
print(T.render_hash('loop.trk',50)); print(T.render_hash('loop.trk',50,fast=False))"
```

- [ ] **Step 4: Paste the two printed hashes into `BASE_FAST` / `BASE_POLY`, then re-run**

Run: `python3 -m unittest discover -s tools/tests -v`
Expected: `OK` (1 test).

- [ ] **Step 5: Commit (engine)**

```bash
cd /home/leo/Projects/pico-pacific-run/engine
git add tools/tests
git commit -m "tests: fixtures and lap-circuit render baseline"
```

---

### Task 2: Python port, `FORK`, `GOAL`, `TIME` and the tail

**Files:**
- Modify: `engine/globals.inc` (CONSTs only in this task; `engine.py` reads them from there)
- Modify: `engine/tools/engine.py` (`Track.__init__`)
- Create: `engine/tools/tests/data/tracks/fork.trk`, `goal.trk`, `bad_start.trk`, `bad_after.trk`
- Test: `engine/tools/tests/test_route.py`

**Interfaces:**
- Consumes: `load(name)` from Task 1.
- Produces:
  - In `globals.inc`:
    - `CONST F_TAIL% = 8`
    - `CONST FORK_SPLIT! = 2.5`, `CONST FORK_K! = 1.4`, `CONST FORK_X! = 3.5`
    - `CONST STAGE_IN% = 60`
  - On `engine.Track`:
    - `split` (list of floats, one per segment);
    - `stage_end` (int; 0 for a lap circuit);
    - `goal` (str or `""`);
    - `time` (float);
    - `y0` keyword argument (start height, default 0.0).

- [ ] **Step 1: Add the CONSTs to `globals.inc`** (after the `F_TUNNEL%` line)

```
CONST F_TAIL% = 8                ' segment after a stage's commit point (never driven to the end)
' ---- branching route: a FORK widens the road and opens a grass median ----
CONST FORK_SPLIT! = 2.5          ' median half-width at the end of a fork (lateral units)
CONST FORK_K! = 1.4              ' road half-width = 1 + FORK_K! * split (each road stays 1 wide)
CONST FORK_X! = 3.5              ' centre of each road at the end of a fork = (1 + (FORK_K!+1)*FORK_SPLIT!)/2
CONST STAGE_IN% = 60             ' a stage starts with at least this many flat straight segments
```

- [ ] **Step 2: Write the fixtures**

`fork.trk`:
```
NAME, Fork Stage
CARS, 0
TIME, 40
STRAIGHT, 60
SEG, 10, 20, 10, 2, 3
OBJ, post, 0
FORK, 30
```

`goal.trk`:
```
NAME, Goal Stage
CARS, 0
STRAIGHT, 70
GOAL, Bay Finish
```

`bad_start.trk` (curves before `STAGE_IN%` segments):
```
NAME, Bad Start
SEG, 10, 20, 10, 2, 0
STRAIGHT, 60
FORK, 30
```

`bad_after.trk` (geometry after `FORK`):
```
NAME, Bad After
STRAIGHT, 70
FORK, 30
STRAIGHT, 5
```

- [ ] **Step 3: Write the failing tests** (add them to `test_route.py`, above `if __name__`)

```python
K = H.K


class LoaderTest(unittest.TestCase):
    def test_loop_has_no_stage(self):
        tr, _ = load("loop.trk")
        self.assertEqual(tr.stage_end, 0)
        self.assertTrue(all(s == 0 for s in tr.split))

    def test_fork_geometry(self):
        tr, _ = load("fork.trk")
        end = 60 + 40 + 30
        self.assertEqual(tr.stage_end, end)
        self.assertEqual(tr.n, end + K["MAX_DD"] + 1)
        self.assertEqual(tr.time, 40)
        self.assertEqual(tr.split[end - 31], 0)              # before the fork
        self.assertAlmostEqual(tr.split[end - 30], 0.0)      # fork starts closed
        self.assertAlmostEqual(tr.split[end - 1], K["FORK_SPLIT"] * H.ease_in_out(0, 1, 29 / 30))
        self.assertAlmostEqual(tr.split[end], K["FORK_SPLIT"])   # tail: fully open
        self.assertTrue(tr.flag[end] & K["F_TAIL"])
        self.assertFalse(tr.flag[end - 1] & K["F_TAIL"])
        self.assertFalse(tr.flag[0] & K["F_START"])          # no start line on a stage
        self.assertTrue(all(c == 0 for c in tr.curve[end:]))

    def test_stage_heights_do_not_wrap(self):
        tr, _ = load("fork.trk")
        self.assertAlmostEqual(tr.y[0], 0.0)
        self.assertAlmostEqual(tr.y[-1], 3 * K["SEG_LEN"])   # sY(nSeg) = last height
        tr2, _ = load_y0("fork.trk", 500.0)
        self.assertAlmostEqual(tr2.y[0], 500.0)

    def test_goal(self):
        tr, _ = load("goal.trk")
        self.assertEqual(tr.goal, "Bay Finish")
        self.assertEqual(tr.stage_end, 70)
        self.assertTrue(all(s == 0 for s in tr.split))
        self.assertTrue(tr.flag[70] & K["F_TAIL"])

    def test_bad_start(self):
        with self.assertRaisesRegex(H.DataError, "bad_start.trk.*must start with"):
            load("bad_start.trk")

    def test_bad_after(self):
        with self.assertRaisesRegex(H.DataError, "bad_after.trk:4.*after FORK"):
            load("bad_after.trk")


def load_y0(name, y0):
    pal = H.Palette()
    shapes = H.Shapes(os.path.join(DATA, "shapes.dat"), pal)
    return H.Track(os.path.join(DATA, "tracks", name), pal, shapes, y0=y0), shapes
```

- [ ] **Step 4: Run them to see them fail**

Run: `python3 -m unittest discover -s tools/tests -v`
Expected: `LoaderTest` errors with `AttributeError: 'Track' object has no attribute 'stage_end'` and `unknown directive TIME`. `BaselineTest` still passes.

- [ ] **Step 5: Implement in `engine.py`**

1. Change the signature to `def __init__(self, path, base_pal, shapes, game_dir=None, y0=0.0):`.
2. Next to `self.curve, self.y, ...`, add `self.split = []`, `self.stage_end, self.goal, self.time = 0, "", 0.0` and `ended = None`.
3. Set `cur_y = y0` instead of `0.0`.
4. In `add_seg`, add a `sp=0.0` parameter and append it: `def add_seg(cv, y, sp=0.0, f=0):`. Merge the passed flag `f` into the tunnel flags (`f |= ...`), and run `self.split.append(sp)` beside `self.curve.append(cv)`.
5. At the top of the `for f in L:` loop body, right after `cmd = f[0].upper()`, add:

```python
            if ended and cmd in ("SEG", "STRAIGHT", "FORK", "GOAL", "OBJ"):
                L.err(f"{cmd} after {ended}: FORK/GOAL must end the stage")
```

6. Add these directive branches before the final `else`:

```python
            elif cmd == "TIME":
                L.need(2)
                self.time = L.num(1)
            elif cmd == "FORK":
                L.need(2)
                n = L.int(1)
                if n < 2:
                    L.err("FORK needs 2 or more segments")
                for i in range(n):
                    add_seg(0, cur_y, K["FORK_SPLIT"] * ease_in_out(0, 1, i / n))
                ended = "FORK"
                tail_split = K["FORK_SPLIT"]
            elif cmd == "GOAL":
                L.need(2)
                self.goal = f[1][:24]
                ended = "GOAL"
                tail_split = 0.0
```

7. Replace the block from `n = len(self.curve)` through `self.flag[1] |= K["F_START"]` with:

```python
        if ended:
            if pending:
                L.err("OBJ after the last segment")
            self.stage_end = len(self.curve)
            for _ in range(K["MAX_DD"] + 1):
                add_seg(0, cur_y, tail_split, K["F_TAIL"])
            for k in range(K["STAGE_IN"]):
                if self.curve[k] != 0 or self.y[k] != self.y[0]:
                    raise DataError(f"{os.path.relpath(path)}: a stage must start with "
                                    f"STRAIGHT, {K['STAGE_IN']} (flat)")
        n = len(self.curve)
        if n < K["MAX_DD"] + 2:
            L.err(f"track too short: {n} segments, needs {K['MAX_DD'] + 2}")
        if pending:
            L.err("OBJ after the last segment")
        nobj = sum(len(o) for o in self.objs)
        if nobj > K["MAX_OBJ"] + 1:
            L.err(f"too many objects ({nobj}, max {K['MAX_OBJ'] + 1})")
        if self.stage_end:
            self.y = self.y + [cur_y]
        else:
            drift = cur_y - self.y[0]
            self.y = [y - drift * i / n for i, y in enumerate(self.y)] + [self.y[0]]
            self.flag[0] |= K["F_START"]
            self.flag[1] |= K["F_START"]
```

Check that `L.err` formats as `<relpath>:<line>: <msg>`. Look at `Lines.err` (engine.py line ~90). If its format differs, adjust the `assertRaisesRegex` patterns to match it, but do not change `Lines.err`.

- [ ] **Step 6: Run the tests**

Run: `python3 -m unittest discover -s tools/tests -v`
Expected: `OK` (all `LoaderTest` and `BaselineTest`).

- [ ] **Step 7: Commit (engine)**

```bash
git add globals.inc tools/engine.py tools/tests
git commit -m "engine.py: FORK, GOAL, TIME stage directives with tail"
```

---

### Task 3: Python port, route file and pyramid numbering

**Files:**
- Modify: `engine/tools/engine.py` (add the `Route` class and the `stage_row`/`next_stage` functions after `class Track`)
- Create: `engine/tools/tests/data/tracks/route.dat`, `bad_route.dat`
- Test: `engine/tools/tests/test_route.py`

**Interfaces:**
- Produces:
  - `engine.stage_row(n) -> int`
  - `engine.next_stage(n, side) -> int` (`side` is -1 or 1)
  - `engine.Route(path)` with `.rows` (int) and `.files` (dict stage number → path relative to the game folder).
- Route file format:
  ```
  ROWS, r              ' 1..5
  STAGE, n, file       ' one line for each n in 1..r*(r+1)/2
  ```
  Stage numbers run row by row. Stages in the last row must be `GOAL` stages, and all others `FORK` stages (checked by `check.py` in Task 7).

- [ ] **Step 1: Write the fixtures**

`engine/tools/tests/data/tracks/route.dat`:
```
' 2-row test pyramid: 1 forks to 2 (left) or 3 (right)
ROWS, 2
STAGE, 1, tracks/fork.trk
STAGE, 2, tracks/goal.trk
STAGE, 3, tracks/goal.trk
```

`bad_route.dat`:
```
ROWS, 2
STAGE, 1, tracks/fork.trk
STAGE, 3, tracks/goal.trk
```

- [ ] **Step 2: Write the failing tests**

```python
class RouteTest(unittest.TestCase):
    def test_rows(self):
        self.assertEqual([H.stage_row(n) for n in range(1, 16)],
                         [1, 2, 2, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 5])

    def test_next(self):
        self.assertEqual((H.next_stage(1, -1), H.next_stage(1, 1)), (2, 3))
        self.assertEqual((H.next_stage(3, -1), H.next_stage(3, 1)), (5, 6))
        self.assertEqual((H.next_stage(6, -1), H.next_stage(6, 1)), (9, 10))
        self.assertEqual((H.next_stage(10, -1), H.next_stage(10, 1)), (14, 15))

    def test_load(self):
        r = H.Route(os.path.join(DATA, "tracks", "route.dat"))
        self.assertEqual(r.rows, 2)
        self.assertEqual(r.files, {1: "tracks/fork.trk", 2: "tracks/goal.trk", 3: "tracks/goal.trk"})

    def test_missing_stage(self):
        with self.assertRaisesRegex(H.DataError, "stage 2 missing"):
            H.Route(os.path.join(DATA, "tracks", "bad_route.dat"))
```

- [ ] **Step 3: Run them to see them fail**

Run: `python3 -m unittest discover -s tools/tests -v`
Expected: `AttributeError: module 'engine' has no attribute 'stage_row'`.

- [ ] **Step 4: Implement** (in `engine.py`, after the `Track` class)

```python
def stage_row(n):
    """Row (1-based) of stage n in the pyramid: row r holds r stages."""
    r = 1
    while r * (r + 1) // 2 < n:
        r += 1
    return r


def next_stage(n, side):
    """Stage reached from stage n by taking the left (-1) or right (1) road."""
    r = stage_row(n)
    return n + r if side < 0 else n + r + 1


class Route:
    """route.dat: ROWS, r  then  STAGE, n, file  for n = 1 .. r*(r+1)/2."""

    def __init__(self, path):
        self.rows, self.files = 0, {}
        L = Lines(path)
        for f in L:
            cmd = f[0].upper()
            if cmd == "ROWS":
                L.need(2)
                self.rows = L.int(1)
                if not 1 <= self.rows <= 5:
                    L.err("ROWS must be 1 to 5")
            elif cmd == "STAGE":
                L.need(3)
                n = L.int(1)
                if not 1 <= n <= 15:
                    L.err("STAGE number must be 1 to 15")
                if len(f[2]) > 64:
                    L.err("file name longer than 64 characters")
                self.files[n] = f[2]
            else:
                L.err(f"unknown directive {cmd}")
        if self.rows == 0:
            raise DataError(f"{os.path.relpath(path)}: no ROWS line")
        for n in range(1, self.rows * (self.rows + 1) // 2 + 1):
            if n not in self.files:
                raise DataError(f"{os.path.relpath(path)}: stage {n} missing")
```

- [ ] **Step 5: Run the tests**

Run: `python3 -m unittest discover -s tools/tests -v`
Expected: `OK`.

- [ ] **Step 6: Commit (engine)**

```bash
git add tools/engine.py tools/tests
git commit -m "engine.py: route file and pyramid numbering"
```

---

### Task 4: Python port, road width and median in both renderers

**Files:**
- Modify: `engine/tools/engine.py` (`render`, `render_fast`)
- Test: `engine/tools/tests/test_route.py`

**Interfaces:**
- Consumes: `Track.split` (Task 2).
- Produces: renderer behaviour that the MMBasic code in Task 5 must match:
  - Road half-width in pixels: `qRW[i] = min(CLAMP, mmround(qS[i] * ROAD_W * (1 + FORK_K * split[qSeg[i]])))`.
  - For every run (`qRun[i] > 0`) where `split` at boundary `n0` or `i + 1` is > 0:
    - Median half-widths: `ma = split[qSeg[n0]] * qW[n0]` and `mb = split[qSeg[i+1]] * qW[i+1]`.
    - Rumble widths: `rwa = RUMBLE_W * qW[n0]` and `rwb = RUMBLE_W * qW[i+1]`.
    - Draw `quad(rum, xa-ma-rwa, ya, xa+ma+rwa, ya, xb+mb+rwb, yb, xb-mb-rwb, yb)` first.
    - Then draw `quad(gnd, xa-ma, ya, xa+ma, ya, xb+mb, yb, xb-mb, yb)` on top, where `gnd`/`rum` are the alternating grass and rumble colours of the run.

- [ ] **Step 1: Write the failing tests**

```python
class RenderTest(unittest.TestCase):
    def pixel_rgb(self, name, seg, x, y, fast=True, px=0.0):
        tr, shapes = load(name)
        atlas = H.build_atlas(tr)
        v = H.View(tr, seg, px=px)
        if fast:
            img, _ = H.render_fast(tr, shapes, v, atlas, H.build_fast(tr, shapes, atlas))
        else:
            img, _ = H.render(tr, shapes, v, atlas=atlas)
        return img.getpixel((x, y)), tr

    def grass_rgbs(self, tr):
        return {tr.pal.rgb[tr.pal.slot("grass1")], tr.pal.rgb[tr.pal.slot("grass2")]}

    def test_median_is_grass(self):
        # camera at the commit point: the median fills the screen centre near the bottom
        for fast in (True, False):
            tr, _ = load("fork.trk")
            rgb, tr = self.pixel_rgb("fork.trk", tr.stage_end - 2, 160, 200, fast=fast)
            packed = (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]
            self.assertIn(self.nearest(tr, packed), self.grass_rgbs(tr), f"fast={fast}")

    def test_road_either_side_of_median(self):
        tr, _ = load("fork.trk")
        rgb, tr = self.pixel_rgb("fork.trk", tr.stage_end - 2, 160, 200, px=K["FORK_X"])
        packed = (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]
        self.assertNotIn(self.nearest(tr, packed), self.grass_rgbs(tr))

    def test_no_median_before_fork(self):
        rgb, tr = self.pixel_rgb("fork.trk", 5, 160, 200)
        packed = (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]
        self.assertNotIn(self.nearest(tr, packed), self.grass_rgbs(tr))

    def nearest(self, tr, packed):
        """The logical grass RGBs are reduced to 16 physical colours; map the
        pixel back to the logical colour of the same physical index."""
        cands = self.grass_rgbs(tr) | {tr.pal.rgb[tr.pal.slot("road1")], tr.pal.rgb[tr.pal.slot("road2")]}
        return min(cands, key=lambda c: tr.pal.dist(c, packed))
```

- [ ] **Step 2: Run them to see them fail**

Run: `python3 -m unittest discover -s tools/tests -v`
Expected: `test_median_is_grass` FAILS (the pixel is road). The others may pass already. `BaselineTest` passes.

- [ ] **Step 3: Implement in `render_fast`**

1. In the projection loop, where `qW[i] = ...` is set, also set `qRW[i] = min(CLAMP, mmround(sc * K["ROAD_W"] * (1 + K["FORK_K"] * track.split[s])))`. Declare `qRW = [0] * N1` next to `qW`.
2. In pass 1 (the road rows), replace `qW[n0]`/`qW[i + 1]` in `dW` and `w` with `qRW[n0]`/`qRW[i + 1]`.
3. In pass 2, right after the tunnel `if qRun[i] and f & K["F_TUNNEL"]:` block and before `ya, xa, wa = qY[i], qX[i], qW[i]`, insert:

```python
        if qRun[i]:
            n0 = i - qRun[i] + 1
            spa, spb = track.split[qSeg[n0]], track.split[qSeg[i + 1]] if i + 1 < N1 else 0.0
            if spa > 0 or spb > 0:
                ya_, xa_, wa_ = qY[n0], qX[n0], qW[n0]
                ma, mb = spa * wa_, spb * wb
                rwa, rwb = K["RUMBLE_W"] * wa_, K["RUMBLE_W"] * wb
                alt = (s // K["RUMBLE_LEN"]) & 1
                quad(S("rumble1") if alt else S("rumble2"), xa_ - ma - rwa, ya_, xa_ + ma + rwa, ya_,
                     xb + mb + rwb, yb, xb - mb - rwb, yb)
                quad(S("grass1") if alt else S("grass2"), xa_ - ma, ya_, xa_ + ma, ya_, xb + mb, yb, xb - mb, yb)
```

(`qSeg` has `N1 = dd + 1` entries, so `i + 1 < N1` always holds for `i < dd`. The guard only documents it.)

- [ ] **Step 4: Implement in `render`** (the polygon renderer)

1. Declare `qRW = [0] * (dd + 1)` and fill it in the projection loop exactly as in `render_fast`.
2. In the run block, after `ya, xa, wa = qY[n0], qX[n0], qW[n0]`, add `rwa_, rwb_ = qRW[n0], qRW[i + 1]`. In the three road/rumble polygons, replace every `wa`/`wb` with `rwa_`/`rwb_`, and change `ra, rb` to `ra, rb = rwa_ * (1 + RW), rwb_ * (1 + RW)`.
3. Change the lane-mark condition to `elif alt == 0 and track.lanes > 1 and wa > 6 and track.split[s] == 0:`.
4. Right after the lane-mark `elif` block (still inside `if qRun[i]:`), add:

```python
            spa, spb = track.split[qSeg[n0]], track.split[qSeg[i + 1]]
            if spa > 0 or spb > 0:
                ma, mb = spa * wa, spb * wb
                rwa, rwb = RW * wa, RW * wb
                quad(rum, xa - ma - rwa, ya, xa + ma + rwa, ya, xb + mb + rwb, yb, xb - mb - rwb, yb)
                quad(gnd, xa - ma, ya, xa + ma, ya, xb + mb, yb, xb - mb, yb)
```

(`gnd` here must be the grass colour, not the tunnel floor. A fork in a tunnel is not supported. Task 2's loader leaves that unchecked and Task 7's `check.py` rejects it.)

- [ ] **Step 5: Run the tests**

Run: `python3 -m unittest discover -s tools/tests -v`
Expected: `OK`. **`BaselineTest` must still pass unchanged**. If it fails, a code path is not guarded by `split > 0`.

- [ ] **Step 6: Look at it**

Run: `python3 tools/preview.py tools/tests/data/tracks/fork.trk 95 /tmp/claude-1000/s/378437573507/scratchpad/fork.png --shapes tools/tests/data/shapes.dat`, then open the PNG with the Read tool.
Expected: the road widens and a grass median with rumble edges opens in the middle. Each side is about one normal road wide.

- [ ] **Step 7: Commit (engine)**

```bash
git add tools/engine.py tools/tests
git commit -m "engine.py: fork road width and median in both renderers"
```

---

### Task 5: MMBasic, loader and renderer (match the port)

**Files:**
- Modify: `engine/globals.inc`, `engine/track.inc`, `engine/render.inc`, `engine/fast.inc`

**Interfaces:**
- Consumes: the CONSTs from Task 2 and the formulas from Tasks 2 and 4. The MMBasic code must compute the same values as `engine.py`.
- Produces (globals):
  - Segment and projection arrays:
    - `DIM sSplit!(MAX_SEG%)`
    - `DIM xSp!(MAX_SEG% + MAX_DD% + 1)`
    - `DIM qSp!(MAX_DD% + 1)`
    - `DIM qRW%(MAX_DD% + 1)`
  - Stage state (variables):
    - `DIM stageEnd%` (0 = lap circuit, else the commit segment)
    - `DIM stageGoal%`
    - `DIM stageTime!`
    - `DIM stageY0!` (start height for the next `LoadTrack`; always reset to 0 afterwards)
  - `DIM goalName$ LENGTH 24`
  - Loader state: `DIM ldEnd%` (0, 1 = FORK, 2 = GOAL), `DIM ldSplit!`.

- [ ] **Step 1: Add the globals** (in `globals.inc`)

- Under `' ---- track (segments) ----`, after `DIM sObj%(MAX_SEG%)`:

```
DIM sSplit!(MAX_SEG%)           ' median half-width (lateral units); road half-width = 1 + FORK_K! * sSplit!
DIM stageEnd%, stageGoal%, stageTime!, stageY0!   ' stage: commit segment (0 = lap circuit), GOAL?, TIME bonus, start height
DIM goalName$ LENGTH 24
```

- After the `xSeg%`/`xY!` DIMs: `DIM xSp!(MAX_SEG% + MAX_DD% + 1)       ' sSplit! per boundary (like xY!)`
- After `DIM qClip%`: `DIM qSp!(MAX_DD% + 1), qRW%(MAX_DD% + 1)   ' split and road half-width (px) per boundary`
- In the track-loader state line: `DIM ldTun%, ldPortal%, ldEnd%, ldSplit!`

- [ ] **Step 2: Loader directives in `LoadTrack`** (`track.inc`)

1. After `ldPortal% = 0`, add:

```
  ldEnd% = 0
  stageEnd% = 0
  stageGoal% = 0
  stageTime! = 0
  goalName$ = ""
  MATH SET 0, sSplit!()
```

2. Change `curY! = 0` to `curY! = stageY0!`.
3. In the `DO WHILE` loop, before `SELECT CASE cmd$`, add:

```
      IF ldEnd% THEN
        IF cmd$ = "SEG" OR cmd$ = "STRAIGHT" OR cmd$ = "FORK" OR cmd$ = "GOAL" OR cmd$ = "OBJ" THEN DataError cmd$ + " after FORK/GOAL: FORK/GOAL must end the stage"
      END IF
```

4. Add these cases before `CASE ELSE`:

```
        CASE "TIME"
          NeedFields 2
          stageTime! = FldF!(2)
        CASE "FORK"
          NeedFields 2
          n% = FldI%(2)
          IF n% < 2 THEN DataError "FORK needs 2 or more segments"
          FOR i% = 0 TO n% - 1
            AddSeg 0, curY!
            sSplit!(nSeg% - 1) = FORK_SPLIT! * EaseInOut!(0, 1, i% / n%)
          NEXT i%
          ldEnd% = 1
          ldSplit! = FORK_SPLIT!
        CASE "GOAL"
          NeedFields 2
          goalName$ = LEFT$(Fld$(2), 24)
          stageGoal% = 1
          ldEnd% = 2
          ldSplit! = 0
```

5. Replace the block from `IF nSeg% < MAX_DD% + 2 THEN` through `sFlag%(1) = sFlag%(1) OR F_START%` with:

```
  IF (sObj%(nSeg%) >> 16) > 0 THEN DataError "OBJ after the last segment"
  IF ldEnd% THEN
    ' stage: a straight tail past the commit point, so the view never wraps
    stageEnd% = nSeg%
    FOR i% = 0 TO MAX_DD%
      AddSeg 0, curY!
      sFlag%(nSeg% - 1) = sFlag%(nSeg% - 1) OR F_TAIL%
    NEXT i%
    ' the tail keeps the fork fully open (or no median after a GOAL)
    MEMORY SET FLOAT PEEK(VARADDR sSplit!()) + stageEnd% * 8, ldSplit!, MAX_DD% + 1
    FOR i% = 0 TO STAGE_IN% - 1
      IF sCurve!(i%) <> 0 OR sY!(i%) <> sY!(0) THEN DataError "a stage must start with STRAIGHT, " + STR$(STAGE_IN%) + " (flat)"
    NEXT i%
  END IF
  IF nSeg% < MAX_DD% + 2 THEN DataError "track too short: " + STR$(nSeg%) + " segments, needs " + STR$(MAX_DD% + 2)
  IF ldEnd% THEN
    sY!(nSeg%) = curY!
  ELSE
    ' close the loop: spread any height difference over the whole lap
    drift! = curY! - sY!(0)
    FOR i% = 0 TO nSeg% - 1
      INC sY!(i%), -drift! * i% / nSeg%
    NEXT i%
    sY!(nSeg%) = sY!(0)
    sFlag%(0) = sFlag%(0) OR F_START%
    sFlag%(1) = sFlag%(1) OR F_START%
  END IF
```

(`DataError` reports `curFile$` and `curLineNo%`. After the loop, `curLineNo%` is the last line, which is fine for the stage-start error.)

- [ ] **Step 3: Projection tables** (`render.inc`)

- In `BuildProjTables`, after `xY!(e%) = sY!(s%)`, add `xSp!(e%) = sSplit!(s%)`.
- In `ProjectTrack`, replace the `' road half-width in pixels` block with:

```
  ' road half-width in pixels: qW% = one lateral unit, qRW% = the road
  ' itself, wider on a fork (1 + FORK_K! * split units)
  MATH SCALE qS!(), ROAD_W!, qT1!()
  MATH CLAMP qT1!(), 0, PIX_CLAMP%, qW%()
  MEMORY COPY FLOAT PEEK(VARADDR xSp!()) + b% * 8, PEEK(VARADDR qSp!()), NQ%
  MATH SCALE qSp!(), FORK_K!, qT2!()
  MATH ADD qT2!(), 1, qT2!()
  MATH C_MUL qT1!(), qT2!(), qT1!()
  MATH CLAMP qT1!(), 0, PIX_CLAMP%, qRW%()
```

- [ ] **Step 4: Fast renderer** (`fast.inc`)

1. In `RoadRows`, in the two lines computing `dW!` and `w!`, replace `qW%(n0%)` with `qRW%(n0%)` and `qW%(i% + 1)` with `qRW%(i% + 1)`.
2. In `DrawThings`, add `ma!, mb!, rwa!, rwb!, ca%, cg%` to the `LOCAL` lists.
3. After the tunnel `IF qRun%(i%) > 0 AND (f% AND F_TUNNEL%) <> 0 THEN ... END IF` block, insert:

```
      ' fork: grass median with rumble edges, over the widened road
      IF qRun%(i%) > 0 THEN
        n0% = i% - qRun%(i%) + 1
        IF qSp!(n0%) > 0 OR qSp!(i% + 1) > 0 THEN
          ma! = qSp!(n0%) * qW%(n0%)
          mb! = qSp!(i% + 1) * wb!
          rwa! = RUMBLE_W! * qW%(n0%)
          rwb! = RUMBLE_W! * wb!
          alt% = (s% \ RUMBLE_LEN%) AND 1
          IF alt% THEN
            ca% = kRumble1%
            cg% = kGrass1%
          ELSE
            ca% = kRumble2%
            cg% = kGrass2%
          END IF
          Quad ca%, qX%(n0%) - ma! - rwa!, qY%(n0%), qX%(n0%) + ma! + rwa!, qY%(n0%), xb! + mb! + rwb!, yb%, xb! - mb! - rwb!, yb%
          Quad cg%, qX%(n0%) - ma!, qY%(n0%), qX%(n0%) + ma!, qY%(n0%), xb! + mb!, yb%, xb! - mb!, yb%
        END IF
      END IF
```

- [ ] **Step 5: Polygon renderer** (`render.inc`, `RenderTrack`)

1. Add `rwa!, rwb!, ma!, mb!` to the `LOCAL` list.
2. Right after `wa! = qW%(n0%)` inside the run block, add `rwa! = qRW%(n0%)` and `rwb! = qRW%(i% + 1)`.
3. Replace `ra! = wa! * (1 + RUMBLE_W!)` / `rb! = wb! * (1 + RUMBLE_W!)` with `ra! = rwa! * (1 + RUMBLE_W!)` / `rb! = rwb! * (1 + RUMBLE_W!)`.
4. In the twelve inlined `vx%(nv% + k)` road and rumble assignments, replace every `wa!` with `rwa!` and every `wb!` with `rwb!` (the `ra!`/`rb!` ones stay).
5. Change `ELSEIF alt% = 0 AND lanes% > 1 AND wa! > 6 THEN` to `ELSEIF alt% = 0 AND lanes% > 1 AND wa! > 6 AND qSp!(n0%) = 0 THEN`.
6. Just before `' back to this segment's own near edge for objects and cars`, insert:

```
        IF qSp!(n0%) > 0 OR qSp!(i% + 1) > 0 THEN
          ma! = qSp!(n0%) * wa!
          mb! = qSp!(i% + 1) * wb!
          Quad cRum%, xa! - ma! - RUMBLE_W! * wa!, ya%, xa! + ma! + RUMBLE_W! * wa!, ya%, xb! + mb! + RUMBLE_W! * wb!, yb%, xb! - mb! - RUMBLE_W! * wb!, yb%
          Quad cGnd%, xa! - ma!, ya%, xa! + ma!, ya%, xb! + mb!, yb%, xb! - mb!, yb%
        END IF
```

- [ ] **Step 6: Static checks**

Run:
```bash
cd /home/leo/Projects/pico-pacific-run/engine
python3 tools/check.py
~/Tools/pc3/bin/mmbc diag.bas -o /tmp/claude-1000/s/378437573507/scratchpad/diag.c --strict 2>&1 | tail -15
python3 -m unittest discover -s tools/tests -v
```
Expected:
- `check.py` reports `OK`;
- `mmbc` shows only errors that also appear on the unchanged `main` (run the same command on `git stash` to compare if unsure);
- the unit tests report `OK`.

- [ ] **Step 7: Commit (engine)**

```bash
git add globals.inc track.inc render.inc fast.inc
git commit -m "Stage directives FORK/GOAL/TIME, fork road width and median"
```

---

### Task 6: MMBasic, `route.inc`, physics and race dispatch

**Files:**
- Create: `engine/route.inc`
- Modify: `engine/globals.inc`, `engine/physics.inc`, `engine/race.inc`, `engine/diag.bas` (add `#INCLUDE "route.inc"` after `race.inc`)
- Modify: `engine/tools/engine.py` (add `commit_side`, `next_after_commit` for tests)
- Test: `engine/tools/tests/test_route.py`

**Interfaces:**
- Consumes: `stageEnd%`, `stageGoal%`, `stageTime!`, `stageY0!`, `sSplit!` (Task 5), `UseTrack` and `BuildAtlas` (existing).
- Produces:
  - Globals:
    - `CONST MAX_STAGE% = 15`
    - `DIM routeFile$(MAX_STAGE%) LENGTH 64`
    - `DIM routeRows%, curStage%, stagesDone%, stageEvt%, lastBonus!, loadMs!`
  - `SUB LoadRoute(f$)`: reads `ROWS`/`STAGE`. File names are relative to the current folder.
  - `FUNCTION StageRow%(n%)` and `FUNCTION NextStage%(n%, side%)`.
  - `SUB StartRoute`: loads stage 1 and calls `RaceSetup`.
  - `SUB StageCrossed`: called by `RaceUpdate` when the camera passes `stageEnd%`.
  - `stageEvt%`:
    - 0 = nothing;
    - 1 = checkpoint passed this frame (`lastBonus!` = seconds earned);
    - 2 = goal reached.

    The **game** must read it and set it back to 0, and must reset its frame clock after a 1 (the load took `loadMs!` ms).
  - Python port helpers (for tests): `engine.commit_side(px) -> int` (-1 or 1) and `engine.next_after_commit(stage, px) -> (next_stage, crashed: bool, new_px)`.

- [ ] **Step 1: Write the failing tests** (commit logic, Python port)

```python
class CommitTest(unittest.TestCase):
    def test_side(self):
        self.assertEqual(H.commit_side(3.5), 1)
        self.assertEqual(H.commit_side(-2.9), -1)
        self.assertEqual(H.commit_side(0.0), 1)          # dead centre goes right

    def test_commit_on_road(self):
        self.assertEqual(H.next_after_commit(1, -3.4), (2, False, -3.4 + K["FORK_X"]))

    def test_commit_on_median_crashes(self):
        nxt, crashed, px = H.next_after_commit(3, 0.3)
        self.assertEqual((nxt, crashed), (6, True))
        self.assertAlmostEqual(px, 0.0)                   # put on the centre of the road taken
```

- [ ] **Step 2: Run them to see them fail**

Run: `python3 -m unittest discover -s tools/tests -v`
Expected: `AttributeError: ... 'commit_side'`.

- [ ] **Step 3: Implement the port helpers** (in `engine.py`, after `next_stage`)

```python
def commit_side(px):
    """Road taken at a fork: left if the player is left of centre, else right."""
    return -1 if px < 0 else 1


def next_after_commit(stage, px):
    """StageCrossed: (next stage, crashed on the median?, player x in the new
    stage, whose road is centred where the chosen fork road was)."""
    side = commit_side(px)
    crashed = abs(px) < K["FORK_SPLIT"]
    if crashed:
        px = side * K["FORK_X"]
    return next_stage(stage, side), crashed, px - side * K["FORK_X"]
```

Run the tests. Expected: `OK`.

- [ ] **Step 4: Globals** (`globals.inc`, new section before `' ---- audio ----`)

```
' ---- branching route (route.inc) ----
CONST MAX_STAGE% = 15
DIM routeFile$(MAX_STAGE%) LENGTH 64
DIM routeRows%, curStage%, stagesDone%
DIM stageEvt%                   ' 1 = checkpoint passed, 2 = goal reached (the game clears it)
DIM lastBonus!, loadMs!         ' TIME of the stage just cleared; ms the stage load took
```

- [ ] **Step 5: Create `engine/route.inc`**

```
' ============================================================================
' route.inc - a branching route of stages laid out as a pyramid.
' Row r holds r stages, numbered row by row from 1; stage n in row r forks
' to n + r (left road) and n + r + 1 (right road). A stage file ends with
' FORK (rows 1..ROWS-1) or GOAL (last row). When the camera passes the end
' of a fork the road the player is on is taken, the next stage is loaded,
' and the player and camera are moved sideways so that road becomes the
' new stage's centred road.
' ============================================================================

' ROWS, r  then  STAGE, n, file  for every n = 1 .. r * (r + 1) / 2
SUB LoadRoute(f$)
  LOCAL l$, cmd$, n%, k%
  curFile$ = LEFT$(f$, 64)
  curLineNo% = 0
  routeRows% = 0
  FOR k% = 0 TO MAX_STAGE%
    routeFile$(k%) = ""
  NEXT k%
  OPEN f$ FOR INPUT AS #2
  DO WHILE NOT EOF(#2)
    LINE INPUT #2, l$
    INC curLineNo%
    SetLine l$
    IF curN% > 0 THEN
      cmd$ = UCASE$(Fld$(1))
      SELECT CASE cmd$
        CASE "ROWS"
          NeedFields 2
          routeRows% = FldI%(2)
          IF routeRows% < 1 OR routeRows% > 5 THEN DataError "ROWS must be 1 to 5"
        CASE "STAGE"
          NeedFields 3
          n% = FldI%(2)
          IF n% < 1 OR n% > MAX_STAGE% THEN DataError "STAGE number must be 1 to " + STR$(MAX_STAGE%)
          IF LEN(Fld$(3)) > 64 THEN DataError "file name longer than 64 characters"
          routeFile$(n%) = Fld$(3)
        CASE ELSE
          DataError "unknown directive " + cmd$
      END SELECT
    END IF
  LOOP
  CLOSE #2
  IF routeRows% = 0 THEN DataError "no ROWS line"
  FOR k% = 1 TO routeRows% * (routeRows% + 1) \ 2
    IF routeFile$(k%) = "" THEN DataError "stage " + STR$(k%) + " missing"
    IF MM.INFO(EXISTS FILE routeFile$(k%)) <> 1 THEN DataError "file not found: " + routeFile$(k%)
  NEXT k%
END SUB

' Row (1-based) of stage n%.
FUNCTION StageRow%(n%)
  LOCAL r%
  r% = 1
  DO WHILE r% * (r% + 1) \ 2 < n%
    INC r%
  LOOP
  StageRow% = r%
END FUNCTION

' Stage reached from n% by the left (side% < 0) or right road.
FUNCTION NextStage%(n%, side%)
  IF side% < 0 THEN
    NextStage% = n% + StageRow%(n%)
  ELSE
    NextStage% = n% + StageRow%(n%) + 1
  END IF
END FUNCTION

' Start a run on stage 1.
SUB StartRoute
  curStage% = 1
  stagesDone% = 0
  stageEvt% = 0
  lastBonus! = 0
  stageY0! = 0
  UseTrack routeFile$(1)
END SUB

' The camera has passed the end of this stage (RaceUpdate).
SUB StageCrossed
  LOCAL side%, nxt%, c%, oldEnd%, t%, y!
  IF stageGoal% THEN
    pFin! = raceT!
    raceState% = RS_DONE%
    stageEvt% = 2
    ShowMsg "GOAL", 4
    EXIT SUB
  END IF
  IF pX! < 0 THEN side% = -1 ELSE side% = 1
  IF ABS(pX!) < FORK_SPLIT! THEN
    ' on the median when the roads part: crash onto the nearer road
    pSpd! = MIN(pSpd!, maxSpd! * 0.2)
    pX! = side% * FORK_X!
    pHit! = 0.6
    Sfx 2
  END IF
  nxt% = NextStage%(curStage%, side%)
  lastBonus! = stageTime!
  oldEnd% = stageEnd%
  y! = sY!(stageEnd%)
  t% = TIMER
  stageY0! = y!
  LoadTrack routeFile$(nxt%)
  stageY0! = 0
  BuildAtlas
  loadMs! = TIMER - t%
  curStage% = nxt%
  INC stagesDone%
  ' the new stage's segment 0 is where the old stage's commit point was
  INC pZ!, -oldEnd% * SEG_LEN!
  INC pX!, -side% * FORK_X!
  INC camX!, -side% * FORK_X!
  FOR c% = 0 TO nCar% - 1
    INC cZ!(c%), -oldEnd% * SEG_LEN!
    IF cZ!(c%) < 0 THEN cZ!(c%) = pZ! + SEG_LEN! * (20 + 5 * c%)
  NEXT c%
  nCar% = MIN(nCar%, trackCars%)
  UpdateCamera 0
  stageEvt% = 1
  ShowMsg "CHECKPOINT", 2
END SUB
```

(`TIMER` is in ms. `t%` holds an integer ms count, which is fine for a timing of a few seconds.)

- [ ] **Step 6: Physics** (`physics.inc`, `UpdatePlayer`)

1. Add `w!` to the `LOCAL` list.
2. Replace the line `IF ABS(pX!) > 1 AND pSpd! > offMaxSpd! THEN INC pSpd!, -offDrag! * dt!` with:

```
  ' off the road: outside it, or on a fork's median
  w! = 1 + FORK_K! * sSplit!(s%)
  IF (ABS(pX!) > w! OR ABS(pX!) < sSplit!(s%)) AND pSpd! > offMaxSpd! THEN INC pSpd!, -offDrag! * dt!
```

3. Replace `pX! = MAX(-3, MIN(3, pX!))` with `pX! = MAX(-w! - 2, MIN(w! + 2, pX!))`.
4. Replace the lap-wrap block (`IF pZ! >= trackLen! THEN ... END IF`) with:

```
  IF stageEnd% > 0 THEN
    ' stage: the camera passing the commit point ends it; never wrap
    IF pZ! - playerZ! >= stageEnd% * SEG_LEN! THEN pCrossed% = 1
    IF pZ! >= trackLen! - SEG_LEN! THEN
      pZ! = trackLen! - SEG_LEN!
      pSpd! = 0
    END IF
  ELSEIF pZ! >= trackLen! THEN
    INC pZ!, -trackLen!
    pCrossed% = 1
  END IF
```

5. In `HitObjects`, change the crash push `INC pX!, -SGN(oX!(k%)) * 0.25` so a centre-median object (`oX! = 0`) still pushes: `IF oX!(k%) = 0 THEN INC pX!, SGN(pX!) * 0.25 ELSE INC pX!, -SGN(oX!(k%)) * 0.25`. (The fork sign sits at `x = 0`. `SGN(0)` would leave the player stuck in it.)
6. In `UpdateCamera`, replace `IF camZ! < 0 THEN INC camZ!, trackLen!` with:

```
  IF camZ! < 0 THEN
    IF stageEnd% > 0 THEN camZ! = 0 ELSE INC camZ!, trackLen!
  END IF
```

- [ ] **Step 7: Race** (`race.inc`)

1. In `RaceSetup`, after the car `FOR` loop, insert:

```
  IF stageEnd% > 0 THEN
    ' a stage run starts from rest on the first straight; cars spread ahead
    FOR c% = 0 TO nCar% - 1
      cZ!(c%) = playerZ! + SEG_LEN! * (8 + 5 * c%)
    NEXT c%
  END IF
```

2. Replace `pZ! = trackLen! - SEG_LEN! * (2 + ((nCar% + 1) \ 2) * 3 + 2)` with:

```
  IF stageEnd% > 0 THEN
    pZ! = playerZ!
  ELSE
    pZ! = trackLen! - SEG_LEN! * (2 + ((nCar% + 1) \ 2) * 3 + 2)
  END IF
```

3. In `RaceUpdate`, `CASE RS_RACE%`, replace:

```
      IF pCrossed% THEN
        pCrossed% = 0
        LapCrossed
      END IF
```

with:

```
      IF pCrossed% THEN
        pCrossed% = 0
        IF stageEnd% > 0 THEN StageCrossed ELSE LapCrossed
      END IF
```

4. In `CASE RS_DONE%`, replace `inAcc% = pSpd! < maxSpd! * 0.5` and `inBrk% = 0` with:

```
      inAcc% = (pSpd! < maxSpd! * 0.5) AND (stageEnd% = 0)
      inBrk% = (stageEnd% > 0)
```

5. In `UpdateCars` (`ai.inc`), wrap the lap block `IF cZ!(c%) >= trackLen! THEN ... END IF` as `IF stageEnd% = 0 AND cZ!(c%) >= trackLen! THEN`. In a stage, make cars stop at the tail end with `IF stageEnd% > 0 THEN cZ!(c%) = MIN(cZ!(c%), trackLen! - SEG_LEN!)`. (Traffic proper is Milestone 2.)

- [ ] **Step 8: Includes and static checks**

1. In `diag.bas` add `#INCLUDE "route.inc"` after `#INCLUDE "race.inc"`.
2. Make sure `check.py`'s include list knows `route.inc`. It reads `#INCLUDE` lines, so nothing to change unless it hard-codes the file list; if it does, add it.
3. Run:

```bash
python3 tools/check.py
~/Tools/pc3/bin/mmbc diag.bas -o /tmp/claude-1000/s/378437573507/scratchpad/diag.c --strict 2>&1 | tail -15
python3 -m unittest discover -s tools/tests -v
```

Expected:
- `OK`;
- no new `mmbc` errors versus `main`;
- the tests report `OK`.

- [ ] **Step 9: Commit (engine)**

```bash
git add route.inc globals.inc physics.inc race.inc ai.inc diag.bas tools/engine.py tools/tests
git commit -m "route.inc: pyramid route, stage commit and swap; stage physics"
```

---

### Task 7: `check.py` validates a game's route

**Files:**
- Modify: `engine/tools/check.py`
- Create: `engine/tools/tests/data/tracks/tunnel_fork.trk`
- Test: `engine/tools/tests/test_route.py`

**Interfaces:**
- Consumes: `engine.Route`, `engine.stage_row`, `Track.stage_end`/`goal`.
- Produces: `check.check_route(game_dir, shapes, base_pal) -> list[str]` (error messages; empty = OK). `check.py` calls it whenever `game_dir/tracks/route.dat` exists.

- [ ] **Step 1: Fixture** `tunnel_fork.trk`:

```
NAME, Tunnel Fork
STRAIGHT, 70
TUNNEL, ON
FORK, 20
```

- [ ] **Step 2: Failing tests**

```python
sys.path.insert(0, os.path.dirname(HERE))
import check as C  # noqa: E402


class CheckRouteTest(unittest.TestCase):
    def errs(self):
        pal = H.Palette()
        shapes = H.Shapes(os.path.join(DATA, "shapes.dat"), pal)
        return C.check_route(DATA, shapes, pal)

    def test_fixture_route_ok(self):
        self.assertEqual(self.errs(), [])

    def test_wrong_end_kind(self):
        path = os.path.join(DATA, "tracks", "route.dat")
        orig = open(path).read()
        try:
            open(path, "w").write(orig.replace("STAGE, 3, tracks/goal.trk", "STAGE, 3, tracks/fork.trk"))
            self.assertTrue(any("stage 3" in e and "GOAL" in e for e in self.errs()))
        finally:
            open(path, "w").write(orig)

    def test_fork_in_tunnel_rejected(self):
        pal = H.Palette()
        shapes = H.Shapes(os.path.join(DATA, "shapes.dat"), pal)
        tr = H.Track(os.path.join(DATA, "tracks", "tunnel_fork.trk"), pal, shapes)
        self.assertTrue(C.fork_in_tunnel(tr))
```

- [ ] **Step 3: Run them.** Expected: `AttributeError: module 'check' has no attribute 'check_route'`.

- [ ] **Step 4: Implement** (in `check.py`, near the data checks)

```python
def fork_in_tunnel(tr):
    """A fork's median is drawn on grass; inside a tunnel it would be wrong."""
    return any(tr.split[i] > 0 and tr.flag[i] & H.K["F_TUNNEL"] for i in range(tr.n))


def check_route(game_dir, shapes, base_pal):
    """tracks/route.dat: every stage loads, the last row ends in GOAL, the
    others in FORK, no fork inside a tunnel."""
    errs = []
    path = os.path.join(game_dir, "tracks", "route.dat")
    try:
        r = H.Route(path)
    except H.DataError as e:
        return [str(e)]
    for n, f in sorted(r.files.items()):
        try:
            tr = H.Track(os.path.join(game_dir, f), base_pal, shapes, game_dir=game_dir)
        except (H.DataError, OSError) as e:
            errs.append(f"stage {n}: {e}")
            continue
        last = H.stage_row(n) == r.rows
        if last and not tr.goal:
            errs.append(f"stage {n} ({f}): the last row must end with GOAL")
        if not last and (not tr.stage_end or tr.goal):
            errs.append(f"stage {n} ({f}): must end with FORK (only the last row has a GOAL)")
        if fork_in_tunnel(tr):
            errs.append(f"stage {n} ({f}): a FORK may not be inside a TUNNEL")
    return errs
```

Then hook it into the place where `check.py` already loads a game's `shapes.dat` and `tracks/*.trk`. After the track loop, add:

```python
        if os.path.isfile(os.path.join(game_dir, "tracks", "route.dat")):
            for e in check_route(game_dir, shapes, pal):
                problems.append(e)
```

Use the real names of that function's variables (the game folder, the `Shapes` object, the base `Palette`, and its list of problems or its error printer). Read the function first.

- [ ] **Step 5: Run.** `python3 -m unittest discover -s tools/tests -v` → `OK`; `python3 tools/check.py` → `OK`.

- [ ] **Step 6: Commit (engine)**

```bash
git add tools/check.py tools/tests
git commit -m "check.py: validate tracks/route.dat"
```

---

### Task 8: Pacific Run test harness and placeholder route (game repo)

**Files (game repo `/home/leo/Projects/pico-pacific-run`):**
- Create: `pacific.bas`, `shapes.dat`, `tracks/route.dat`, `tracks/s1.trk`, `tracks/s2.trk`, `tracks/s3.trk`

**Interfaces:**
- Consumes: `EngineInit`, `LoadRoute`, `StartRoute`, `EngineStep`, `ReadInput`, `stageEvt%`, `loadMs!`, `lastBonus!`, `curStage%`, `goalName$`.
- Produces: a runnable device build of the two-row route, for Task 9.

- [ ] **Step 1: `shapes.dat`** (placeholder; real art is Milestone 2)

```
' Pacific Run shapes - Milestone 1 placeholders (flat boxes).
' The player's car is a simple red wedge until the real convertible is drawn.
COLOR, carbody, 220, 30, 30
COLOR, carglass, 120, 200, 240
COLOR, signbg, 30, 90, 40
COLOR, signfg, 250, 250, 250
COLOR, palm, 40, 140, 60
COLOR, trunk, 140, 90, 50
SHIPS, car, car, car, car
SHAPE, car, SOLID, 0.18
POLY, carbody, -0.18, 0, 0.18, 0, 0.15, 0.08, -0.15, 0.08
POLY, carglass, -0.09, 0.08, 0.09, 0.08, 0.06, 0.12, -0.06, 0.12
END
SHAPE, forksign, SOLID, 0.3
POLY, signbg, -0.3, 0.5, 0.3, 0.5, 0.3, 0.9, -0.3, 0.9
POLY, signfg, -0.25, 0.65, -0.05, 0.65, -0.05, 0.75, -0.25, 0.75
POLY, signfg, 0.05, 0.65, 0.25, 0.65, 0.25, 0.75, 0.05, 0.75
POLY, trunk, -0.02, 0, 0.02, 0, 0.02, 0.5, -0.02, 0.5
END
SHAPE, palm, DECO, 0.1
POLY, trunk, -0.03, 0, 0.03, 0, 0.02, 0.8, -0.02, 0.8
POLY, palm, -0.3, 0.75, 0.3, 0.75, 0, 0.95
END
```

- [ ] **Step 2: Stages and route**

`tracks/route.dat`:
```
' Milestone 1 placeholder route: 1 forks to 2 (left) or 3 (right)
ROWS, 2
STAGE, 1, tracks/s1.trk
STAGE, 2, tracks/s2.trk
STAGE, 3, tracks/s3.trk
```

`tracks/s1.trk`:
```
NAME, Test Shore
CARS, 0
LANES, 2
TIME, 45
COLOR, skytop, 30, 80, 200
COLOR, skybot, 150, 220, 250
SKY, skytop, skybot
COLOR, grass1, 230, 200, 120
COLOR, grass2, 215, 185, 105
DECO, 0, palm, -1.6, 6
DECO, 1, palm, 1.6, 6
STRAIGHT, 60
SEG, 20, 40, 20, 3, 2
SEG, 20, 40, 20, -4, -2
STRAIGHT, 30
OBJ, forksign, 0
FORK, 40
```

`tracks/s2.trk` and `tracks/s3.trk` (the same except for `NAME`, the colours and the goal name; s3 uses `grass1 80,170,80`, `grass2 70,150,70`, and `NAME, Test Hills`, `GOAL, Hill Top`):
```
NAME, Test Bay
CARS, 0
LANES, 2
COLOR, skytop, 30, 80, 200
COLOR, skybot, 150, 220, 250
SKY, skytop, skybot
COLOR, grass1, 120, 200, 210
COLOR, grass2, 100, 185, 195
DECO, 0, palm, -1.6, 8
STRAIGHT, 60
SEG, 20, 40, 20, 2, 1
STRAIGHT, 40
GOAL, Bay Finish
```

- [ ] **Step 3: `pacific.bas`** (the Milestone 1 harness; Milestone 2 replaces it with the real game)

```
' ============================================================================
' PACIFIC RUN - Milestone 1 route test harness (engine branching).
'   CHDIR "pacific" : CMM2 RUN "pacific.bas"
' Drive with the usual controls; at the fork steer left or right.
' The console log lists every stage change and how long the load took.
' ============================================================================
OPTION EXPLICIT
OPTION DEFAULT NONE

#INCLUDE "engine/globals.inc"
#INCLUDE "engine/util.inc"
#INCLUDE "engine/palette.inc"
#INCLUDE "engine/shapes.inc"
#INCLUDE "engine/track.inc"
#INCLUDE "engine/bg.inc"
#INCLUDE "engine/render.inc"
#INCLUDE "engine/fast.inc"
#INCLUDE "engine/input.inc"
#INCLUDE "engine/physics.inc"
#INCLUDE "engine/ai.inc"
#INCLUDE "engine/race.inc"
#INCLUDE "engine/route.inc"
#INCLUDE "engine/audio.inc"
#INCLUDE "engine/core.inc"

Main
END

SUB Main
  LOCAL t0!, t1!, dt!
  EngineInit "shapes.dat"
  LoadRoute "tracks/route.dat"
  StartRoute
  raceState% = RS_RACE%
  PRINT "stage 1: " + trackName$
  t0! = TIMER
  DO
    t1! = TIMER
    dt! = MIN(0.1, (t1! - t0!) / 1000)
    t0! = t1!
    ReadInput
    IF inBackP% THEN EXIT DO
    IF raceState% = RS_DONE% AND doneT! > 4 THEN EXIT DO
    EngineStep dt!
    IF stageEvt% = 1 THEN
      PRINT "checkpoint +" + STR$(lastBonus!) + "s -> stage " + STR$(curStage%) + ": " + trackName$ + "  load " + STR$(loadMs!) + " ms"
      stageEvt% = 0
      t0! = TIMER
    ELSEIF stageEvt% = 2 THEN
      PRINT "GOAL: " + goalName$ + "  time " + STR$(raceT!, 0, 1) + "s"
      stageEvt% = 0
    END IF
    FRAMEBUFFER WRITE L
    CLS 0
    TEXT 4, 4, "STAGE " + STR$(curStage%) + "  " + STR$(INT(pSpd! * spdKmh!)) + " KM/H  x" + STR$(pX!, 0, 2), "L", 1, 1, RGB(WHITE), 0
    IF msgT! > 0 THEN TEXT 160, 100, msg$, "C", 1, 2, RGB(YELLOW), 0
    FRAMEBUFFER WRITE F
  LOOP
  EngineClose
END SUB
```

Check `hud.inc` in Hyperlane for the right way to draw on layer L. If it differs, for example uses a transparent colour or does not `CLS` every frame, copy its pattern instead of the two `FRAMEBUFFER WRITE` lines.

- [ ] **Step 4: Static checks and preview**

```bash
cd /home/leo/Projects/pico-pacific-run
python3 engine/tools/check.py pacific.bas
~/Tools/pc3/bin/mmbc pacific.bas -o /tmp/claude-1000/s/378437573507/scratchpad/pacific.c --strict 2>&1 | tail -15
python3 engine/tools/preview.py tracks/s1.trk 165 /tmp/claude-1000/s/378437573507/scratchpad/s1_fork.png
python3 engine/tools/preview.py tracks/s1.trk 165 /tmp/claude-1000/s/378437573507/scratchpad/s1_right.png --px 3.5
```
Expected:
- `check.py`: `OK` (it validates `route.dat` too);
- `mmbc`: only the same kinds of baseline errors as Hyperlane (`PLAY`, `DEVICE`, `MM.INFO(USB)`, multi-polygon). List them in the commit message;
- PNGs: the fork median is visible. With `--px 3.5` the camera sits on the right-hand road.

- [ ] **Step 5: Commit (game)**

```bash
git add pacific.bas shapes.dat tracks engine
git commit -m "Milestone 1 harness: two-row placeholder route"
```

---

### Task 9: Hyperlane regression, docs, device verification, push

**Files:**
- Modify: `engine/README.md` (track format: `FORK`, `GOAL`, `TIME`; new section "Routes"), `engine/CLAUDE.md` (architecture: `route.inc`, `sSplit!`/`qRW%`, the stage-mode rules, the test command)
- Modify: Hyperlane `engine` submodule pointer (only after the device checks pass)

- [ ] **Step 1: Document.**
  - **README "Track files":** add the three directives with one example each.
  - **New README section "Routes":** the `route.dat` format, pyramid numbering, `StartRoute`/`stageEvt%`, the rule that a stage starts with `STRAIGHT, 60`, and that nothing may follow `FORK`/`GOAL`.
  - **CLAUDE.md Commands:** add `python3 -m unittest discover -s tools/tests -v`.
  - **CLAUDE.md Files:** add `route.inc`.

- [ ] **Step 2: Hyperlane on the new engine (PC)**

```bash
cd /home/leo/Projects/pico-hyperlane/engine
git fetch /home/leo/Projects/pico-pacific-run/engine branching
git checkout FETCH_HEAD
cd .. && python3 engine/tools/check.py racer.bas engine/diag.bas
python3 engine/tools/preview.py tracks/canyon.trk 0 /tmp/claude-1000/s/378437573507/scratchpad/canyon_sheet.png --sheet 12 --cars --scale 1
```
Expected: `check.py` `OK`, and the contact sheet looks like before (no median anywhere). Leave the submodule at `FETCH_HEAD` for the device run.

- [ ] **Step 3: Engine unit tests one last time**

Run: `cd /home/leo/Projects/pico-pacific-run/engine && python3 -m unittest discover -s tools/tests -v`
Expected: `OK`, including `BaselineTest`.

- [ ] **Step 4: Device checks (ask the user; there is no emulator)**

Ask the user to copy both games to the SD card and report back on each item:
1. `CMM2 RUN "pacific.bas"`:
   - The fork widens and the median opens.
   - Steer right: the console shows `-> stage 3` and the `load NNN ms` value.
   - Steer onto the median: crash, then the stage still changes.
   - The goal stops the car and prints `GOAL`.
2. `CMM2 RUN "engine/diag.bas"` in **Hyperlane**: send the `PROFILE ms/frame` lines. `project` must not have grown by more than about 0.3 ms over the last profile.
3. `CMM2 RUN "racer.bas"` (Hyperlane): one full race, checking that laps, finishing and results work.

If `load` is over 500 ms, open a follow-up: start every stage with a short `TUNNEL` that hides the swap. That is game content (Milestone 3), not an engine change.

- [ ] **Step 5: Commit and push (only after the device checks pass)**

```bash
cd /home/leo/Projects/pico-pacific-run/engine
git add README.md CLAUDE.md
git commit -m "Docs: stage directives and routes"
git checkout main && git merge --ff-only branching && git push origin main
cd /home/leo/Projects/pico-pacific-run && git add engine && git commit -m "Bump engine (branching routes)"
cd /home/leo/Projects/pico-hyperlane/engine && git checkout main && git pull --ff-only
cd .. && git add engine && git commit -m "Bump engine (branching routes; lap circuits unchanged)"
```

Push the two game repos only if the user asks. `pico-pacific-run` has no remote yet. Ask the user for one before the first push.
