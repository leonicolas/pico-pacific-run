' ============================================================================
' PACIFIC RUN - an original 80s-style arcade cruiser for the Pico Computer 3.
'   CHDIR "pacific" : CMM2 RUN "pacific.bas"
' Drive down a coastal highway, pick a road at every fork and beat the clock;
' each checkpoint adds time. Up/Space = accelerate, Down/Z = brake,
' arrows = steer, C = gear (LOW/HIGH), P = pause, Esc = quit.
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
' the game
#INCLUDE "game.inc"
#INCLUDE "hud.inc"
#INCLUDE "scores.inc"
#INCLUDE "radio.inc"

Main
END
