# CLAUDE.md

This file guides Claude Code (claude.ai/code) when it works on code in this repository.

## Project

Pacific Run is an original 80s-style arcade cruiser written in MMBasic for the Pico Computer 3 (`MODE 2`, 320x240, 16 colours). It has:

- a branching route of 15 stages arranged as a pyramid;
- a checkpoint timer;
- civilian traffic;
- a convertible of our own design.

It runs on the shared `pico-race-engine`, which is the `engine/` git submodule and is also used by Hyperlane. The design is in `docs/superpowers/specs/2026-12-17-pacific-run-design.md`.

Everything is original: the name, the car, the stages, the art and the music. Do not reproduce any existing game's map, stage layouts, vehicle, sprites or music, and do not use real car brands or model outlines.

## Engine changes

- Branching support lives in the engine: route file, `FORK`/`GOAL`/`TIME`, `sSplit!`, the median pass in `RoadRows`, `LoadStage`, and traffic mode.
- Engine changes are committed in the submodule first. Then the game bumps the submodule.
- Every engine change must leave Hyperlane working. A track without `FORK`/`GOAL` behaves exactly as before. Run `check.py`/`preview.py` against Hyperlane before you bump it.

## Game code

- `pacific.bas` includes the engine, then `game.inc` (title over the start line, the run loop, the checkpoint timer, LOW/HIGH gears, score, distance, run time and stage times, TIME UP / GOAL results), `hud.inc` (layer L HUD, redrawn only on change, and the route pyramid map) and `scores.inc` (records).
- Records live in `scores.dat` in the game folder on the SD card, written by the game (gitignored): the top 10 scores (initials, score, run time, goal) and the fastest run to each goal stage, plus the last initials. `ScoreLoad` (after `LoadRoute`; it also reads the goal names from the last row's stage files) and `ScoreSave` read and write it; `ScoreRecord` asks for 3 initials when a run makes the top 10 or beats a goal's best time. All SD access there goes through `ON ERROR SKIP` (`ScOpenR%`/`ScGet%`/`ScClose` for reading, `ScLine` for writing) and failures show `ScFailed` instead of stopping; a `scores.dat` that fails to read sets `scNoSave%` so it is never written over that session, and the load error is shown once on the title (`ScoreLoadNote`). The title takes turns with the two tables. The run time counts only `RS_RACE%` frames, so stage loads are not timed. The score/record logic can be tested off-device with MMB4L (`~/Tools/mmb4l`), stubbing the drawing SUBs.
- `radio.inc`: the car radio and the game's sounds. Five stations, one MOD each (`music/station1..5.mod`), and `music/sfx.mod` (effect samples, no song) for radio off and while tuning: PLAY MODSAMPLE needs a MOD playing. `RadioWait%` is the dial screen (after Start on the title, and the pause screen); one press of Left/Right sets the next station as the target and the needle slides there by itself (sfx.mod with static on the way), loading the station's MOD only on arrival (a short SD hitch); leaving mid-slide jumps to the target, so the game never runs on static. All MODs share the effect samples 5-16 at fixed numbers (5-9 the engine's, 10 static, 11 click, 12 gear, 13 squeal, 14-16 jingles stored at 8287 Hz); effect channels: 1 engine/static, 2 crash/gear, 3 squeal, 4 beeps/jingles. `AudioQuiet` stops the effect channels (before results, the radio, a new run); `SoundUpdate` runs after `EngineStep` (squeal, low-time beeps). `tools/make_music.py` composes and synthesises everything (needs NumPy); `ffmpeg -i music/station1.mod out.wav` renders one for listening on a PC. The engine pauses the MOD (`AudioHold`) during a stage load.
- The game sets `trafficOn% = 1`, so each stage's `CARS, n` cars are traffic. The engine's countdown (`RS_COUNT%`) starts every run; the clock only runs in `RS_RACE%`.
- Gears are game-side: `Drive` sets `accelRate!` per gear each frame and cuts the throttle above `LO_TOP!` in LOW.

## Art

- Vehicles and scenery are PNG sprites, not polygons. `tools/make_art.py` draws the original placeholder art (scenery drawings in `tools/scenery.py`) as several sprite sheets:
  - `vehicles`: the 5 x 3 player car frames (steering left to right; `car_<col>0` uphill, `car_<col>1` level, `car_<col>2` downhill, picked from the road slope under the car) at half their on-screen size (the engine doubles them), the four traffic vehicles (`TRAFFIC, sedan, van, truck, hatch`, each with turned frames `_l`/`_r` that the engine shows from the road's heading on screen), the fork sign and the goal arch;
  - one sheet per scenery theme: `coast`, `forest`, `plain`, `harbour`, `farm`, `desert`, `lava`.
- It writes only the files the game loads: `sprites/<sheet>.png` and `sprites/clouds.png`, and the generated block of `shapes.dat` (pinned colours, `PLAYER`, `VEHICLES`, `TRAFFIC`, one `SHEET` per sheet followed by its `SPRITE` lines). They are **coded** (`engine/tools/pngcode.py`): `LOAD PNG` keeps one of 16 colour codes per pixel, so each pixel is written as its pinned colour's code, and the files look off-colour on a PC.
- All art uses the 9 pinned colours listed in `make_art.py` (`COLOURS`; GIMP palette `sprites/pacific-sprites.gpl`, regenerate it if they change). Their palette indices are fixed in `PIN_SLOTS`, because the coded sheets store indices: to change a colour, edit `COLOURS` and the matching `COLOR` line in `shapes.dat`, then rerun `make_stages.py`. Each one owns a palette index in every stage; the stage's own colours share the other 6 (stage colours equal to a pinned one cost nothing: `make_stages.py` uses `RED`, `WINE`, `DARKLEAF`, `STONE`, `WHITE` for that). To edit a sheet: `python3 tools/make_art.py --export coast out.png` gives it in normal colour; paint it (same size and cell layout), save it over `sprites/coast.png` and run `python3 tools/make_art.py --recode`, which codes in place every sheet that is a normal-colour PNG (`pngcode.is_coded` tells them apart). `--scenery` redraws only the scenery sheets and the two signs (`tools/scenery.py`: 16-bit style, each part shaded from a ramp of pinned colours lit from the upper left, with a 2x2 ordered dither only in the middle of each colour step, and a dark outline), pasting the signs into the vehicles sheet and keeping the hand-made vehicles and clouds; every sprite keeps its size so the layout stands. Running it with no option redraws all the art from scratch, the vehicles and clouds included: don't.
- A stage loads only the sheets it uses (engine `PlaceSheets`): the vehicles sheet plus its theme's sheet. Those, the 24-row clouds and the stage's BG layers must fit in 236 atlas rows; `check.py` reports a stage that does not fit. Do not mix two themes' scenery in one stage unless the rows allow it.

## Stages

- `tools/make_stages.py` writes the 15 stages (`tracks/stage01.trk` .. `stage15.trk`) and `tracks/route.dat` from its `STAGES` table: name, sky, ground, rumble accent, BG layers, scenery `DECO`s, curviness, hilliness, and the goal name for row 5. Roads are seeded random curves and hills (deterministic), about 1,500 segments plus the fork or goal.
- Backdrops are PNGs you can replace: `sprites/bg/stageNN-K.png`, the file the game loads, coded to that stage's palette. Save a normal-colour PNG over it (320 wide, alpha see-through, any height; its bottom row stays where the table's layer ends) and run `python3 tools/make_stages.py`: it declares the art's colours in the stage (`COLOR, bgKcI`; up to 4 per layer, more are reduced), computes the stage palette with the engine port and codes the file in place. Coded files are decoded first, from the `' BGCODE` comment the script appends to the stage file (which code is which colour; the palette's numbering moves when colours change), so the script can always be rerun; a missing file is drawn from the table's procedural layer. `--export N K out.png` gives a backdrop in normal colour. **Run the script after editing any backdrop or the table**: a stale coded file shows wrong colours. On VGA (fixed palette) these backdrops show approximate colours.
- `python3 tools/backdrops.py [N ...]` redraws stage backdrops as 16-bit pixel art (per-stage art direction in its `STAGES` table: mountains with lit/shaded facets, snow, forest, lava; hills; dunes; cities), at each file's current size, tiling, in normal colour; then run `make_stages.py`. It overwrites hand-edited backdrops of the stages it is given. Prefer pinned colours (and the HUD yellow 250,220,40) for shading: they cost no palette index; a stage colour may be shown as a nearby substitute when the stage's 6 free indices run out.
- Atlas budget per stage: vehicles sheet 116 + clouds (as tall as `sprites/clouds.png`, 29 now) + theme sheet + backdrops <= 236 rows; `check.py` rejects a stage that does not fit.
- Scenery density: the script thins a stage's `DECO`s evenly (raising their `every`) until no 60-segment stretch (the draw distance) shows more than `MAX_VISIBLE` (10) objects, for frame rate. Lower it if a stage is still slow on the device. Each `DECO` row in the table is `(shapes, x, every, spread)`: `shapes` may list up to 4 sprites joined by `|` (a random pick each time), and `spread` (0-1) randomises the gaps and pushes objects out from the road (the engine's optional `DECO` fields, seeded per stage and slot, so the stages are the same every run).
- Road colours reuse pinned colours on purpose (white lane and rumble, grey `road2`) so they cost no palette index.
- Rows 1-4 end with fork signs and `FORK, 40`; row 5 ends with the goal arch and `GOAL`. `TIME` per row and `CARS` per row are in the script.

## MMBasic guidelines

Game code follows the engine's rules. See "MMBasic conventions", "Prefer firmware built-ins to BASIC loops" and "Firmware strictness" in `engine/CLAUDE.md`. In short:

- **Built-ins first.** Firmware commands run far faster than interpreted BASIC. Before you write a loop, check the manual for a built-in that does the job:
  - `INC` instead of `a = a + n`;
  - `MIN`/`MAX`, `SORT` and `TRIM$`/`LEFT$`;
  - whole-array `MATH` (`SET`, `ADD`, `SCALE`, `C_ADD`/`C_SUB`/`C_MUL`/`C_DIV`, `CLAMP`) for per-segment and per-row work;
  - `MEMORY COPY`/`SET INTEGER|FLOAT` for slices and fills (`PEEK(VARADDR a())`, 8 bytes per element).
- **Locals and names.** Variables in SUBs/FUNCTIONs are LOCAL. No name may reuse an engine or built-in name, because MMBasic ignores case and the type suffix. Nothing is declared twice.
- **CONST types.** A `CONST` takes its type from its value, so float constants need a float value (`200.0`).
- **Strings.** Cut strings to their `LENGTH` with `LEFT$` before you assign them.
- **SORT.** Guard `SORT` against a count of 0.
- **Checks.** Run `check.py` after every change, because it enforces most of these rules. Anything it cannot see must be confirmed on the device. Error line numbers from `CMM2 RUN` count from the start of the expanded `#INCLUDE` file.

## Commits

Never add `Co-Authored-By` or any other Claude attribution to commit messages or PRs.
