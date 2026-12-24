# Pacific Run

**An 80s-style arcade cruiser for the Pico Computer 3**, written in MMBasic.

Drive a red convertible down a coast highway, through city traffic, pine forests, lava fields and snow. Pick a road at every fork and beat the clock to one of five goals.

![Sunset Shore, the first stage](docs/screenshots/sunset-shore.png)

- **15 stages on a branching route.** Every stage ends in a fork, and each road leads to a different stage. A run covers 5 stages, and there are 5 different goals.
- **Checkpoint timer.** You start with 75 seconds, and every fork you pass adds time.
- **Traffic.** Sedans, vans, trucks and hatchbacks drive in their own lanes, queue behind each other and follow their own road through the forks.
- **A car that moves.** The convertible leans as you steer, and its nose rises on climbs and dips on descents: 15 frames in all.
- **16-bit style art** in 16 colours: shaded, dithered scenery, layered backdrops and dithered skies, with a new look for each stage.
- **Records on the SD card.** The top 10 scores and the fastest run to each goal are saved with your initials.
- **A car radio with 5 stations.** Tune an old-style dial to synth-pop, funk, surf rock, a beach groove or a slow cruise, with static in between. All the music is original and synthesised by a script.
- **Sound effects:** the engine follows your speed, tyres squeal in fast curves, plus crashes, gear changes, low-time beeps and jingles for checkpoints, the goal and game over.
- **Two gears.** LOW pulls hard from a standstill but tops out early; HIGH is slow off the line but reaches full speed.

All the screenshots in this file come from the engine's PC preview tool, which draws a view exactly as the game does on the device. They show the scene only; on the device the HUD (score, time, speed, gear and a route map) is drawn over it.

---

## The route

The 15 stages form a pyramid. You start at the top, and at the end of each stage the road splits in two: stay on the left road or the right one to choose the next stage. The bottom row holds the five goals.

![The route: 15 stages, 5 goals](docs/screenshots/route.png)

| Row | Stages | Time added at its fork | Traffic |
|---|---|---|---|
| 1 | Sunset Shore | +45 s | 4 cars |
| 2 | Redwood Pass, Salt Flats | +42 s | 5 cars |
| 3 | Harbor Lights, Vineyard Hills, Mesa Highway | +40 s | 5 cars |
| 4 | Cliffside, Fog Bay, Lava Fields, Dune Sea | +38 s | 6 cars |
| 5 | Snowline, Neon City, Canyon Run, Storm Coast, Aurora Plain | goal | 6 cars |

<table>
  <tr>
    <td><img src="docs/screenshots/fork.png" alt="A fork at the end of Sunset Shore"></td>
    <td><img src="docs/screenshots/goal.png" alt="The goal arch at Aurora Camp"></td>
  </tr>
  <tr>
    <td align="center"><em>The end of a stage: a fork sign, then the road splits.</em></td>
    <td align="center"><em>The goal arch at the end of Aurora Plain.</em></td>
  </tr>
</table>

## Stages

<table>
  <tr>
    <td><img src="docs/screenshots/redwood-pass.png" alt="Redwood Pass"></td>
    <td><img src="docs/screenshots/harbor-lights.png" alt="Harbor Lights"></td>
  </tr>
  <tr>
    <td align="center"><em>Redwood Pass</em></td>
    <td align="center"><em>Harbor Lights</em></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/lava-fields.png" alt="Lava Fields"></td>
    <td><img src="docs/screenshots/snowline.png" alt="Snowline"></td>
  </tr>
  <tr>
    <td align="center"><em>Lava Fields</em></td>
    <td align="center"><em>Snowline</em></td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/screenshots/neon-city.png" alt="Neon City" width="100%"></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><em>Neon City</em></td>
  </tr>
</table>

## The car

The player's car is a 5 x 3 grid of frames. The column follows the steering, from hard left to hard right. The row follows the slope of the road under the car: uphill, level, downhill.

![The car's 15 frames: steering across, slope down](docs/screenshots/car-frames.png)

---

## How to play

Press **Start** on the title screen. After the countdown the clock starts.

- Keep moving: the clock runs all the time, and each fork you pass adds the time shown for its row.
- At a fork, be on the left or the right road when it splits. If you are on the grass in the middle, you crash onto the nearer road.
- When the clock reaches zero the car coasts. If it reaches a fork before it stops, the added time saves the run; if it stops first, the game is over.
- Reach a goal to finish. Every whole second still on the clock adds 500 points.

**Score:** you earn points for every metre you drive, so going fast pays. The result screen shows the distance, the run time (to the hundredth of a second, stage loads not counted), each stage's time, the time bonus and the score.

**Records:** the game keeps the **top 10 scores** and the **fastest run to each of the 5 goals** in `scores.dat` on the SD card, so they survive power-off. A run that makes either table asks for your 3 initials (Up/Down picks a letter, OK moves on; your last initials are filled in). The title screen takes turns showing the title, the top 10 and the best times; Left/Right flips to the next page.

If saving fails (no card, a full or write-protected card, or another SD error), the game shows a **COULD NOT SAVE RECORDS** box with the reason and carries on after you press Start. The new records still count until you switch off, and the next save that works writes them to the card. A missing `scores.dat` is fine (the tables start empty). If `scores.dat` is there but can't be read when the game starts, the title shows a **COULD NOT READ RECORDS** box and the game is played without the old records; it then won't save for the rest of the session, so the old file is never written over. Restart once the card is fixed.

**Radio:** after Start on the title, and on the pause screen, the car radio comes up. Press Left or Right once to go to the next station that way: the needle slides across the dial by itself, through the static, and the station's music starts when it arrives. Up/Down switches the radio off (sound effects only) and on again. Start goes (or resumes); Back returns to the title (or ends the run). The station keeps playing between runs.

| Dial | Station | Music |
|---|---|---|
| 88.9 | WAVE FM | Synth-pop |
| 92.7 | FUNK 92 | Slow funk |
| 97.3 | SURF 97 | Surf rock |
| 101.9 | SOL Y MAR | Beach groove |
| 106.1 | CRUISE 106 | Coastal cruise |

### Controls

| Action | Keyboard | Gamepad |
|---|---|---|
| Steer | Left / Right | D-pad or left stick |
| Accelerate | Up, Space or X | A or R2 |
| Brake | Down or Z | B or L2 |
| Change gear (LOW / HIGH) | C | L1 or R1 |
| Pause | P or Esc | Start |
| Start / confirm | Enter or Space | A |
| Next page on the title screen | Left / Right | D-pad |
| Tune the radio / radio on or off | Left / Right, Up / Down | D-pad |
| End the run (on the pause screen) | Esc | B |
| Quit the game (on the title screen) | Esc | B |

A gamepad plugged in during the game is picked up within 2 seconds.

**Gears:** a run starts in LOW. LOW accelerates hard but stops pulling at about 60 % of top speed. Shift to HIGH once you are moving: it reaches the full 288 km/h. Shift back to LOW to recover after a crash.

---

## Running it

You need a **Pico Computer 3** with the `PicoMitePC3` firmware, the default `OPTION RESOLUTION 640x480`, and HDMI or VGA output. On VGA builds the colours are close but not exact.

1. Clone the repository with its engine:

   ```sh
   git clone --recurse-submodules https://github.com/leonicolas/pico-pacific-run.git
   ```

   In an existing clone, run `git submodule update --init` to fetch the engine.

2. Copy the files to a folder named `pacific` on the SD card. The game needs:

   ```
   pacific/
     pacific.bas  game.inc  hud.inc  scores.inc  radio.inc  shapes.dat
     engine/      (the .inc files; tools/ and docs/ are optional)
     music/       (station1.mod ... station5.mod, sfx.mod)
     tracks/      (stage01.trk ... stage15.trk, route.dat)
     sprites/     (the sheet PNGs and bg/)
   ```

3. On the Pico:

   ```
   CHDIR "pacific"
   CMM2 RUN "pacific.bas"
   ```

   `CMM2 RUN` is required, because it expands the `#INCLUDE` lines. `OPTION COMPILE ON`, set once at the prompt, makes the game run faster.

### On a PC

[pc3host](https://github.com/UKTailwind/pc3host) runs the Pico Computer 3's BASIC on a PC. It translates the program to C and runs it in a window, with the board's own graphics and sound code, the MOD player included. Releases are at <https://github.com/UKTailwind/pc3host/releases>.

In every case, first clone the game with its engine (step 1 above). GitHub's "Download ZIP" leaves out the `engine/` submodule, so use git.

#### Linux (and WSL on Windows)

1. Download `pc3host_<version>_amd64.deb` from the latest release and install it:

   ```sh
   sudo dpkg -i pc3host_<version>_amd64.deb
   ```

   It installs under `/opt/pc3`. The PC3's compiler is called `cc`, as on the board, so it is not put on the system PATH, where it would clash with the PC's own compiler. The `pc3` command opens a shell with the PC3 tools first.

2. Open that shell and run the game from its folder:

   ```sh
   pc3
   cd pico-pacific-run
   cc -r pacific.bas
   ```

   Next time, `bcrun pacific.bc` starts the compiled game directly.

#### Windows

1. Download `pc3host-<version>-win64.zip` from the latest release. Before unpacking it, right-click it, choose **Properties** and tick **Unblock**. The programs are not signed, so Windows asks about them less this way. Smart App Control refuses them outright.
2. Unpack the zip anywhere and run its `install.cmd`. It puts the tools on your account's PATH and teaches Windows to run `.bc` files, without administrator rights. It also replaces an older pc3host; `uninstall.cmd` takes it all out again. To try it without installing anything, run `pc3.cmd` instead: it opens a command prompt with the tools on the PATH.
3. Open a **new** command prompt and run the game from its folder:

   ```bat
   cd pico-pacific-run
   cc -r pacific.bas
   ```

   Next time, `pacific.bc` starts the compiled game by its name.

#### macOS

pc3host has no macOS release, and its README covers only Linux, WSL and Windows. To play on a Mac, run Linux in a virtual machine (for example [UTM](https://mac.getutm.app/)) and follow the Linux steps there:

- **Intel Mac:** an x86-64 Linux VM runs the `.deb` as it is.
- **Apple Silicon:** the `.deb` is x86-64 only. Either emulate an x86-64 VM in UTM (it works, but slowly), or build pc3host from source in an ARM Linux VM (`cmake`, as its README describes). Neither is supported by pc3host or has been tested with this game.

#### In the window

`-r` translates, compiles and runs the game. `#INCLUDE` lines are expanded, so `CMM2 RUN` is not needed. The translation leaves `pacific.c` and `pacific.bc` beside the game; git ignores them.

- **Window size:** the window opens at twice the board's size. Set `PC3_SCALE=1` before the first run for 640x480 (`export PC3_SCALE=1` on Linux, `set PC3_SCALE=1` on Windows).
- **Volume:** the sound starts quiet. **Ctrl+Alt+Up** and **Ctrl+Alt+Down** change it.
- **Upgrading:** the display server stays up after the game ends. Close the window, or run `pkill pc3d` on Linux, so the next run starts the new one.

How the PC differs from the board:

- **Controls:** play with the keyboard (see Controls); gamepads are not read on the PC.
- **Speed:** the frame rate on the PC says nothing about the board's.
- **Records:** `scores.dat` is written in the game's folder on the PC.

---

## Making changes

The game runs on [pico-race-engine](https://github.com/leonicolas/pico-race-engine), a data-driven pseudo-3D racing engine, included as the `engine/` submodule. The engine's manual is `engine/docs/pico-race-engine-manual.pdf` (also `engine/README.md`). [Hyperlane](https://github.com/leonicolas/pico-hyperland), a hover racer, uses the same engine.

| Path | What it is |
|---|---|
| `pacific.bas` | The main program: includes the engine, then the game |
| `game.inc` | Title, the run loop, checkpoint timer, gears, score, results |
| `hud.inc` | The HUD and the route map, drawn on a layer over the scene |
| `scores.inc` | Records: top 10 and best times, saved to `scores.dat`, initials entry |
| `radio.inc` | The radio screen and dial, station switching, the game's sound effects |
| `music/` | The 5 stations and the effects, as MOD files (generated) |
| `shapes.dat` | Pinned colours, the car frames, traffic and scenery sprites (partly generated) |
| `tracks/` | The 15 stages and `route.dat` (generated) |
| `sprites/` | Sprite sheets, clouds and stage backdrops (`bg/`) |
| `sprites/vehicles.xcf` | GIMP source of the vehicles sheet |
| `tools/` | Python scripts that make the art, the stages and the music |

All the tools need Python 3 and Pillow (`make_music.py` needs NumPy), and run on a PC:

```sh
# rebuild the 15 stages and route.dat from the table in the script
python3 tools/make_stages.py

# rebuild the 5 radio stations and the sound effects (music/*.mod)
python3 tools/make_music.py

# check the program and all its data, as the device would see it
python3 engine/tools/check.py pacific.bas

# render a view of a stage (segment 300) as the device draws it
python3 engine/tools/preview.py tracks/stage09.trk 300 out.png --cars --traffic
```

**Editing the art.** The PNG files under `sprites/` are stored in a coded form the device loads directly, so they look off-colour on a PC. To edit one, export it in normal colour, paint it, then code it again:

```sh
python3 tools/make_art.py --export vehicles out.png   # a sprite sheet in normal colour
# ... paint out.png in GIMP (palette: sprites/pacific-sprites.gpl), save it over sprites/vehicles.png
python3 tools/make_art.py --recode                    # code it again

python3 tools/make_stages.py --export 9 0 out.png     # a stage backdrop in normal colour
# ... save it over sprites/bg/stage09-0.png
python3 tools/make_stages.py                          # recode backdrops and rebuild the stages
```

Sprites are drawn with the 9 pinned colours in the GIMP palette, which look the same on every stage. `CLAUDE.md` has the full details: the colour rules, the atlas budget and how the stages are generated.

---

Pacific Run is an original game: its name, car, stages, art and music are its own and do not reproduce any existing game.
