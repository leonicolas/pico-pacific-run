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

DIM hudTop$ LENGTH 40, hudMid$ LENGTH 24

Main
END

SUB Main
  LOCAL t0!, t1!, dt!
  EngineInit "shapes.dat"
  LoadRoute "tracks/route.dat"
  StartRoute
  raceState% = RS_RACE%
  HudReset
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
      HudReset
      t0! = TIMER
    ELSEIF stageEvt% = 2 THEN
      PRINT "GOAL: " + goalName$ + "  time " + STR$(raceT!, 0, 1) + "s"
      stageEvt% = 0
    END IF
    HudDraw
  LOOP
  EngineClose
END SUB

' Clear layer L and force a full HUD redraw (after a stage load the palette
' and the HUD colours may have changed).
SUB HudReset
  FRAMEBUFFER WRITE L
  CLS 0
  FRAMEBUFFER WRITE F
  hudTop$ = ""
  hudMid$ = ""
END SUB

' Redraw the layer only when its text changes (as Hyperlane's HUD does).
SUB HudDraw
  LOCAL a$, m$
  a$ = LEFT$("STAGE " + STR$(curStage%) + "  " + STR$(INT(pSpd! * spdKmh!), 3) + " KM/H  X" + STR$(pX!, 2, 2), 40)
  IF msgT! > 0 THEN m$ = msg$ ELSE m$ = ""
  IF a$ = hudTop$ AND m$ = hudMid$ THEN EXIT SUB
  FRAMEBUFFER WRITE L
  IF a$ <> hudTop$ THEN TEXT 4, 3, a$ + " ", "LT", 1, 1, kHud%, 0
  IF m$ <> hudMid$ THEN
    BOX 0, 70, SW%, 44, 0, 0, 0
    IF m$ <> "" THEN TEXT HW%, 92, m$, "CM", 1, 3, kHudHi%, 0
  END IF
  FRAMEBUFFER WRITE F
  hudTop$ = a$
  hudMid$ = m$
END SUB
