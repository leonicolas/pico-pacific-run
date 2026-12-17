' ============================================================================
' game.inc - one run: title over the start line, countdown, the checkpoint
' timer, gears, score and distance, then TIME UP or GOAL and the result.
' ============================================================================

CONST START_TIME! = 75.0        ' seconds on the clock at the start
CONST LO_ACC! = 3400.0          ' LOW gear: strong pull ...
CONST LO_TOP! = 0.62            ' ... up to this fraction of maxSpd!
CONST HI_ACC! = 2800.0          ' HIGH gear: weak from rest, full top speed
CONST SCORE_K! = 0.01           ' points per world unit driven
CONST BONUS_K% = 500            ' points per whole second left at the goal
CONST OVER_T! = 1.5             ' seconds stopped after TIME UP before GAME OVER

DIM gTime!, gScore!, gDist!, gGear%, gOver!, gGoal%
DIM gPath%(5), gNPath%

' Title, then runs until Back is pressed on the title.
SUB Main
  EngineInit "shapes.dat"
  LoadRoute "tracks/route.dat"
  trafficOn% = 1
  spdKmh! = 0.024                ' top speed shows as 288 km/h
  DO
    IF RunGame%() = 0 THEN EXIT DO
  LOOP
  EngineClose
END SUB

' One run from the title. Returns 0 if the player quit from the title.
FUNCTION RunGame%()
  LOCAL t0!, t1!, dt!
  StartRoute
  HudReset
  RenderFrame
  IF TitleWait%() = 0 THEN EXIT FUNCTION
  RunGame% = 1
  gTime! = START_TIME!
  gScore! = 0
  gDist! = 0
  gOver! = 0
  gGoal% = 0
  gNPath% = 1
  gPath%(0) = 1
  SetGear 0
  HudReset
  t0! = TIMER
  DO
    t1! = TIMER
    dt! = MIN(0.1, (t1! - t0!) / 1000)
    t0! = t1!
    ReadInput
    IF inPauseP% THEN
      IF PauseWait%() = 0 THEN EXIT FUNCTION
      t0! = TIMER
    END IF
    Drive dt!
    IF gOver! > OVER_T! THEN
      Result "GAME OVER"
      EXIT FUNCTION
    END IF
    EngineStep dt!
    IF stageEvt% = 1 THEN
      ' checkpoint: the new stage is loaded (do not count the load time)
      stageEvt% = 0
      INC gTime!, lastBonus!
      gOver! = 0
      gPath%(gNPath%) = curStage%
      INC gNPath%
      ShowMsg "CHECKPOINT +" + STR$(lastBonus!) + "S", 2
      HudReset
      t0! = TIMER
    ELSEIF stageEvt% = 2 THEN
      stageEvt% = 0
      gGoal% = INT(gTime!) * BONUS_K%
      INC gScore!, gGoal%
      ShowMsg "GOAL!", 4
    END IF
    IF raceState% = RS_DONE% AND doneT! > 4 THEN
      Result "GOAL - " + goalName$
      EXIT FUNCTION
    END IF
    HudDraw
  LOOP
END FUNCTION

' The game's side of a frame, between ReadInput and EngineStep: gears, the
' clock and the score.
SUB Drive(dt!)
  IF raceState% <> RS_RACE% THEN EXIT SUB
  IF inGearP% THEN SetGear 1 - gGear%
  IF gGear% = 0 THEN
    accelRate! = LO_ACC!
    IF pSpd! > maxSpd! * LO_TOP! THEN inAcc% = 0
  ELSE
    accelRate! = HI_ACC! * MIN(1, 0.4 + pSpd! / maxSpd!)
  END IF
  IF gTime! > 0 THEN
    INC gTime!, -dt!
    IF gTime! <= 0 THEN
      gTime! = 0
      ShowMsg "TIME UP", 3
    END IF
  END IF
  IF gTime! = 0 THEN
    ' out of time: the car coasts to a stop (a checkpoint still saves it)
    inAcc% = 0
    inBrk% = 0
    IF pSpd! < 1 THEN INC gOver!, dt!
  END IF
  INC gDist!, pSpd! * dt!
  INC gScore!, pSpd! * dt! * SCORE_K!
END SUB

SUB SetGear(g%)
  gGear% = g%
  IF g% THEN ShowMsg "HIGH", 0.6 ELSE ShowMsg "LOW", 0.6
  IF raceState% <> RS_RACE% THEN msgT! = 0
END SUB

' The title over the start line. Returns 0 for Back (quit).
FUNCTION TitleWait%()
  FRAMEBUFFER WRITE L
  CLS 0
  ShadowText HW%, 70, "PACIFIC RUN", 3, kHudHi%
  ShadowText HW%, 120, "PRESS START", 1, kHud%
  ShadowText HW%, 140, "C = GEAR   ESC = QUIT", 1, kHudDim%
  FRAMEBUFFER WRITE F
  DO
    PAUSE 20
    ReadInput
    IF inBackP% THEN EXIT FUNCTION
  LOOP UNTIL inOKP%
  TitleWait% = 1
END FUNCTION

' Paused until Pause again (1) or Back (0: end the run).
FUNCTION PauseWait%()
  FRAMEBUFFER WRITE L
  BOX 0, 70, SW%, 44, 0, 0, 0
  ShadowText HW%, 92, "PAUSED", 3, kHudHi%
  FRAMEBUFFER WRITE F
  DO
    PAUSE 20
    ReadInput
    IF inBackP% THEN EXIT FUNCTION
  LOOP UNTIL inPauseP%
  hudMsg$ = "?"
  PauseWait% = 1
END FUNCTION

' The end of a run: title t$, distance and score, until OK.
SUB Result(t$)
  FRAMEBUFFER WRITE L
  CLS 0
  BOX 40, 60, SW% - 80, 110, 1, kHud%, kMenuBg%
  TEXT HW%, 80, LEFT$(t$, 24), "CM", 1, 2, kHudHi%, kMenuBg%
  TEXT HW%, 108, "DISTANCE " + STR$(gDist! * spdKmh! / 3600, 0, 2) + " KM", "CM", 1, 1, kHud%, kMenuBg%
  IF gGoal% > 0 THEN TEXT HW%, 124, "TIME BONUS " + STR$(gGoal%), "CM", 1, 1, kHud%, kMenuBg%
  TEXT HW%, 140, "SCORE " + STR$(INT(gScore!)), "CM", 1, 1, kHudHi%, kMenuBg%
  TEXT HW%, 158, "PRESS START", "CM", 1, 1, kHudDim%, kMenuBg%
  FRAMEBUFFER WRITE F
  DO
    PAUSE 20
    ReadInput
  LOOP UNTIL inOKP% OR inBackP%
END SUB
