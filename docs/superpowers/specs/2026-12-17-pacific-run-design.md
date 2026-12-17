# Pacific Run — design

Date: 2026-12-17

## 1. Goal

Pacific Run is an original 80s-style arcade cruiser for the Pico Computer 3. It uses the shared `pico-race-engine`, the same engine as Hyperlane.

You drive a convertible down a coastal highway. At the end of each stage the road splits, and you choose left or right. Each stage you clear adds time to a countdown. There are five rows of stages laid out as a pyramid, and each final stage ends at a different goal.

Every part of the game is our own work: the name, the car, the stages, the scenery, the palettes and the music. The genre mechanics are all included: branching route, checkpoint timer, civilian traffic, gears, and crash spin-outs. It does not reproduce any existing game's map, stage layouts, vehicle, art or music, and it uses no real car brand.

## 2. Constraints

- Platform: MMBasic on the Pico Computer 3, `MODE 2`, 320x240, 16 colours. This is the same target as Hyperlane.
- The engine is a git submodule at `engine/`. Engine changes are shared with Hyperlane and must not change its behaviour. A lap circuit must still work as a route with no forks.
- Coding rules come from `engine/CLAUDE.md`:
  - Variables in SUBs and FUNCTIONs are LOCAL.
  - No name hiding.
  - Use firmware built-ins instead of BASIC loops, including whole-array `MATH`, `MEMORY COPY`/`SET`, `SORT`, `INC`, `MIN`/`MAX` and `TRIM$`.
  - Float CONSTs take float values.
  - Strings are cut to their `LENGTH`.
- Memory: only one stage is in memory at a time. The engine limits apply: `MAX_SEG%` = 2000 and `MAX_OBJ%` = 900.

## 3. Repository layout

```
pico-pacific-run/
  pacific.bas        entry point (OPTION EXPLICIT, includes engine + game)
  game.inc           run state machine: stage, timer, checkpoint, goal, game over
  hud.inc            timer, speed, gear, score, stage-map overlay
  menu.inc           title, music select, high scores
  shapes.dat         our convertible, traffic vehicles, palms, rocks, signs, goal arches
  tracks/route.dat   the stage pyramid
  tracks/*.trk       15 stage files
  music/             original tracks
  engine/            submodule: pico-race-engine
  CLAUDE.md, README.md
```

## 4. Engine additions

All of these are opt-in. A `.trk` file without the new directives behaves exactly as it does today.

### 4.1 Route file

`tracks/route.dat` lists the stages in the order of the pyramid:

```
STAGE, 1, <file>.trk      ' row 1
STAGE, 2, ...             ' row 2 (2 stages)
...                       ' rows 3-5, 15 stages in total
```

- Stage `n` in row `r` forks to stage `n+r` on the left and `n+r+1` on the right.
- The engine works out the next stages from this numbering. The stage files themselves never name their successors.
- `LoadRoute f$` reads the file into a `routeFile$()` array of 15 strings. Each string is cut to its `LENGTH`.

### 4.2 New `.trk` directives

| Directive | Meaning |
|---|---|
| `FORK, len` | The last `len` segments of the stage form the fork. Only stages in rows 1 to 4 use it. |
| `GOAL, name` | The stage ends at a goal arch. Only stages in row 5 use it. |
| `TIME, s` | Seconds added when the player clears this stage. |
| `START_SPLIT, len` | Added automatically on load: the first `len` segments start at full split width and narrow back to one road. |

### 4.3 Fork geometry: one ribbon with a median

- A new array `sSplit!(MAX_SEG%)` stores the half-width of the median for each segment. It is 0 almost everywhere.
- Over the `len` fork segments:
  - The road width ramps from `ROAD_W!` up to `2 * ROAD_W!`.
  - `sSplit!` ramps from 0 up to `0.8 * ROAD_W!`.
  - Both ramps are filled with `MATH` on slices of the arrays, not with BASIC loops.
- Curvature is the same for both sides, so the projection still runs only once.
- `RoadRows` removes a centred band of half-width `sSplit` times the row scale from the road mask. This takes one extra `MATH C_SUB` / `MATH CLAMP` pass, and only on rows whose segment has a split. Each half keeps its own rumble strips.
- A sign object at the start of the fork shows the names of both destinations.

### 4.4 Commit and stage swap

When the player passes the last fork segment:

1. Set `side% = SGN(playerX!)`.
   - If the player is on the median (`|playerX!| < sSplit!`), they crash. The spin-out uses the existing crash code, then the player is put on the nearer side.
2. Show a banner, `CHECKPOINT +<TIME>s`, and add the stage's time to the timer.
3. Call `LoadStage routeFile$(next%)`, which:
   - reuses the parsing in `LoadTrack`;
   - leaves the car state, the traffic and the timer alone;
   - starts the new stage with a `START_SPLIT` section that matches the fork width;
   - calls `BuildProjTables`.
4. Rebase the player's Z and every traffic car's Z to the new stage.

The time `LoadStage` takes on the device is unknown. If it is more than about 0.5 s, each stage will start with a short tunnel or bridge to hide the pause. The tunnel code already exists. The first milestone measures this.

### 4.5 Traffic mode

- A new `CarMode%` value, `CAR_TRAFFIC%`, uses the existing AI slots, up to `MAX_CAR%`.
- Traffic cars drive at a constant 40–60 % of top speed and keep a fixed lane. They change lane only rarely, and they blink before they do.
- A car more than 10 segments behind the player is moved 30 or more segments ahead of the player.
- Hitting a traffic car uses the existing collision bounce plus a loss of speed.
- In traffic mode the cars are not ranked and `SortResults` is skipped.

### 4.6 No regressions in Hyperlane

- Hyperlane's tracks have no `FORK` or `GOAL` directives, so `sSplit!` stays all zeros and `RoadRows` skips the median pass.
- After the engine changes, `check.py` and `preview.py` must still pass on Hyperlane, and the Hyperlane submodule is bumped.

## 5. Game

### 5.1 Run flow

Title → music select → stage 1 → (fork → next stage) × 4 → goal stage → GOAL → score → high-score entry.

If the timer reaches 0, the car coasts to a stop and the game shows GAME OVER with the distance driven and the score.

### 5.2 Rules

- The timer starts at 75 s. Each stage's `TIME` value is added at its checkpoint.
- Score goes up with speed every frame. At the goal, a bonus is added for the seconds left.
- Gears are LOW and HIGH. LOW accelerates faster and HIGH has the higher top speed.
- Leaving the road onto the verge slows the car down. Hitting a roadside object causes a spin-out.

### 5.3 Stages (original themes)

| Row | Stages |
|---|---|
| 1 | 1 Sunset Shore |
| 2 | 2 Redwood Pass · 3 Salt Flats |
| 3 | 4 Harbor Lights · 5 Vineyard Hills · 6 Mesa Highway |
| 4 | 7 Cliffside · 8 Fog Bay · 9 Lava Fields · 10 Dune Sea |
| 5 | 11 Snowline · 12 Neon City · 13 Canyon Run · 14 Storm Coast · 15 Aurora Plain (each a goal) |

- Each stage gets its own sky, ground, road and background palette, and roadside objects from `shapes.dat`.
- A stage is 400–700 segments long, which takes about 60–90 s to drive.

### 5.4 Car and sprites

- The player's car is our own design of a mid-engine convertible with a wedge nose, side strakes, two seats with occupants and a selectable body colour. It has no brand, badge or real-model outline.
- It has three views: straight, turning left and turning right. Each turn view is mirrored from the other where possible.
- The traffic is a sedan, a van, a truck and a beetle-like compact.
- All sprites are drawn as polygon shapes in `shapes.dat`, the same way as Hyperlane.

### 5.5 HUD and audio

- HUD:
  - timer at the top centre;
  - score at the top left;
  - stage number and a small pyramid map at the top right;
  - speed and gear at the bottom.
- The pyramid map highlights the route taken so far.
- Music: 3 original tracks, chosen on the radio-style select screen. They use the engine's `audio.inc`.

### 5.6 Aesthetics: sunny 80s postcard

The look is bright, saturated daytime arcade colour. Every screen should read like a holiday postcard: clean shapes, strong contrast and no muddy tones. The style is our own and does not copy any existing game's art.

**Palette rules (16 physical colours, set per stage through `COLOR` in the `.trk` file):**
- **Sky:** a two-step gradient from deep cobalt at the top to pale cyan at the horizon. Clouds are flat white shapes with one light-grey shadow tone, drawn as a slow parallax `BG` layer.
- **Ground:** two alternating bands per stage, such as sand yellow/orange, grass green or red rock, stepped clearly so the speed reads well.
- **Road:**
  - Mid grey with a lighter alternate band.
  - Rumble strips are white and red on coastal stages, and white and the stage's accent colour elsewhere.
  - Lane dashes are white.
- **Accent:** one bold colour per stage that is used nowhere else on the screen, such as turquoise sea, magenta bougainvillea or orange cliffs.
- **Budget:** at most about 10 of the 16 colours go to scenery. The rest are kept for the car, traffic, HUD and text, so sprites never shift colour between stages.

**Background layers (`BG`), back to front:**
1. Sky gradient.
2. Far horizon silhouette (sea line, mountains, skyline), in a pale tone close to the sky.
3. Mid layer of hills, cliffs or buildings, in a stronger tone.
4. Parallax clouds.

**Sprites (`shapes.dat` polygons):**
- Chunky, readable silhouettes with 2–3 flat tones each: a base, a shadow, and a highlight where it helps. No outlines, no dithering.
- Roadside set:
  - fan palms;
  - rounded boulders;
  - beach umbrellas;
  - lighthouse;
  - windmills;
  - pines;
  - billboard frames with our own made-up logos;
  - arrow signs on corners;
  - the split sign at forks;
  - a goal arch with a chequered banner.
- Objects are spaced so the road stays readable: dense groves for rhythm, with gaps that show off the background.

**Player car:**
- An original wedge convertible in bright red by default. Other body colours (white, yellow, blue) can be picked on the title screen.
- Two occupants with simple hair and shirt colours. The passenger's hair moves in the turn views.
- Puffs of tyre smoke when skidding, and a small shadow ellipse under the car.

**Stage palettes:**

| Stage | Sky | Ground | Accent | Signature objects |
|---|---|---|---|---|
| Sunset Shore | cobalt → cyan | sand | turquoise sea | palms, umbrellas |
| Redwood Pass | cobalt → pale | deep green | rust bark | tall pines, logs |
| Salt Flats | pale blue → white | off-white | heat-haze pink | marker poles |
| Harbor Lights | blue → peach | grey quay | buoy orange | cranes, lighthouse |
| Vineyard Hills | cobalt → cyan | olive rows | wine purple | vines, farmhouses |
| Mesa Highway | cobalt → sand | red earth | ochre | mesas, cacti |
| Cliffside | cobalt → cyan | grass | white chalk | cliffs, fences |
| Fog Bay | grey → white | blue-grey | bridge red | towers, buoys |
| Lava Fields | blue → orange | black rock | lava orange | vents, boulders |
| Dune Sea | blue → gold | dune gold | sky teal | dunes, palms |
| Snowline | blue → white | snow | pine green | pines, chalets |
| Neon City | navy → magenta | asphalt | neon pink | towers, billboards |
| Canyon Run | cobalt → peach | red rock | sage | arches, rocks |
| Storm Coast | slate → grey | dark green | foam white | lighthouse, waves |
| Aurora Plain | navy → teal | tundra | aurora green | stones, aurora band |

**Screens:**
- **Title:** the car parked against a sunset sea, drawn with flat bands.
- **Music select:** a car-radio dial.
- **Goal:** a short celebration scene unique to each of the five goals.
- **HUD and text:** a bold blocky font, white with a dark drop shadow. The timer turns yellow below 10 s and flashes red below 5 s.

## 6. Testing

- `engine/tools/check.py pacific.bas` must pass after every change.
- `mmbc --strict` must show no errors beyond the known baseline.
- `preview.py` gets fork rendering and route stepping, so the median and the stage swap can be checked off the device.
- A Python check of the route makes sure:
  - all 15 files exist;
  - rows 1–4 have a `FORK` and row 5 has a `GOAL`;
  - every stage fits within `MAX_SEG%` and `MAX_OBJ%`.
- On the device:
  - `diag.bas Profile` shows how much the median pass costs per frame;
  - `LoadStage` is timed.
- Hyperlane is run again to confirm nothing has changed.

## 7. Milestones

1. Engine: route file, `FORK` and `GOAL`, `sSplit!` and the median pass, `LoadStage`, and checks on Hyperlane. Two placeholder stages plus a goal.
2. Game shell: run flow, timer, HUD, traffic mode, and the player car sprite.
3. Content: all 15 stages, roadside objects and palettes.
4. Audio, menus, high scores and polish.
