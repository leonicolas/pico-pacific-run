' ============================================================================
' game.inc - one run: title over the start line, countdown, the checkpoint
' timer, gears, score, distance and run time, then TIME UP or GOAL, the
' result and any new record (scores.inc). Sound: radio.inc.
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
DIM gRun!, gSplit!(5), gNSplit%, gSplitAt!   ' run time, stage times

' Title, then runs until Back is pressed on the title.
SUB Main
  EngineInit "shapes.dat"
  LoadRoute "tracks/route.dat"
  ScoreLoad
  RadioInit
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
  AudioQuiet
  AudioHold 1
  StartRoute
  AudioHold 0
  HudReset
  RenderFrame
  ScoreLoadNote
  ' the title, then the radio (Back on the radio: the title again)
  DO
    IF TitleWait%() = 0 THEN EXIT FUNCTION
  LOOP UNTIL RadioWait%("RADIO", 0)
  RunGame% = 1
  gTime! = START_TIME!
  gScore! = 0
  gDist! = 0
  gOver! = 0
  gGoal% = 0
  gRun! = 0
  gNSplit% = 0
  gSplitAt! = 0
  gNPath% = 1
  gPath%(0) = 1
  sndBeep% = 0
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
      AudioQuiet
      Result "GAME OVER"
      ScoreRecord INT(gScore!), gRun!, 0, ""
      EXIT FUNCTION
    END IF
    EngineStep dt!
    SoundUpdate
    IF stageEvt% = 1 THEN
      ' checkpoint: the new stage is loaded (do not count the load time)
      stageEvt% = 0
      INC gTime!, lastBonus!
      gOver! = 0
      gPath%(gNPath%) = curStage%
      INC gNPath%
      AddSplit
      GameSfx 2
      ShowMsg "CHECKPOINT +" + STR$(lastBonus!) + "S", 2
      HudReset
      t0! = TIMER
    ELSEIF stageEvt% = 2 THEN
      stageEvt% = 0
      gGoal% = INT(gTime!) * BONUS_K%
      INC gScore!, gGoal%
      AddSplit
      GameSfx 3
      ShowMsg "GOAL!", 4
    END IF
    IF raceState% = RS_DONE% AND doneT! > 4 THEN
      AudioQuiet
      Result "GOAL - " + goalName$
      ScoreRecord INT(gScore!), gRun!, curStage%, goalName$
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
      GameSfx 4
      ShowMsg "TIME UP", 3
    END IF
  END IF
  IF gTime! = 0 THEN
    ' out of time: the car coasts to a stop (a checkpoint still saves it)
    inAcc% = 0
    inBrk% = 0
    IF pSpd! < 1 THEN INC gOver!, dt!
  END IF
  INC gRun!, dt!
  INC gDist!, pSpd! * dt!
  INC gScore!, pSpd! * dt! * SCORE_K!
END SUB

SUB SetGear(g%)
  gGear% = g%
  IF g% THEN ShowMsg "HIGH", 0.6 ELSE ShowMsg "LOW", 0.6
  IF raceState% <> RS_RACE% THEN msgT! = 0 ELSE GameSfx 1
END SUB

' The title over the start line, taking turns with the top 10 and the best
' times every 6 s (Left/Right: next page). Returns 0 for Back (quit).
FUNCTION TitleWait%()
  LOCAL pg%, t!
  pg% = -1
  t! = TIMER
  DO
    IF pg% < 0 OR TIMER - t! > 6000 THEN
      pg% = (pg% + 1) MOD 3
      t! = TIMER
      IF pg% = 0 THEN
        FRAMEBUFFER WRITE L
        CLS 0
        ShadowText HW%, 70, "PACIFIC RUN", 3, kHudHi%
        ShadowText HW%, 120, "PRESS START", 1, kHud%
        ShadowText HW%, 140, "C = GEAR   ESC = QUIT", 1, kHudDim%
        FRAMEBUFFER WRITE F
      ELSE
        ShowTable pg% - 1, 0
      END IF
    END IF
    PAUSE 20
    ReadInput
    IF inBackP% THEN EXIT FUNCTION
    IF inLeftP% OR inRightP% THEN t! = 0
  LOOP UNTIL inOKP%
  TitleWait% = 1
END FUNCTION

' Paused: the radio, until Start or Pause (1) or Back (0: end the run).
FUNCTION PauseWait%()
  PauseWait% = RadioWait%("PAUSED", 1)
  HudReset
END FUNCTION

' The end of a run: title t$, distance, run time, stage times and score,
' until OK.
SUB Result(t$)
  LOCAL a$, k%
  FRAMEBUFFER WRITE L
  CLS 0
  BOX 24, 36, SW% - 48, 160, 1, kHud%, kMenuBg%
  TEXT HW%, 52, LEFT$(t$, 24), "CM", 1, 2, kHudHi%, kMenuBg%
  TEXT HW%, 76, "DISTANCE " + STR$(gDist! * spdKmh! / 3600, 0, 2) + " KM", "CM", 1, 1, kHud%, kMenuBg%
  TEXT HW%, 90, "RUN TIME " + RunTime$(gRun!), "CM", 1, 1, kHud%, kMenuBg%
  IF gNSplit% > 0 THEN
    TEXT HW%, 106, "STAGE TIMES", "CM", 7, 1, kHudDim%, kMenuBg%
    a$ = ""
    FOR k% = 0 TO gNSplit% - 1
      a$ = a$ + " " + STR$(gSplit!(k%), 0, 1)
    NEXT k%
    TEXT HW%, 119, MID$(a$, 2), "CM", 1, 1, kHud%, kMenuBg%
  END IF
  IF gGoal% > 0 THEN TEXT HW%, 138, "TIME BONUS " + STR$(gGoal%), "CM", 1, 1, kHud%, kMenuBg%
  TEXT HW%, 154, "SCORE " + STR$(INT(gScore!)), "CM", 1, 1, kHudHi%, kMenuBg%
  TEXT HW%, 180, "PRESS START", "CM", 1, 1, kHudDim%, kMenuBg%
  FRAMEBUFFER WRITE F
  DO
    PAUSE 20
    ReadInput
  LOOP UNTIL inOKP% OR inBackP%
END SUB

' Close the current stage's time (at a checkpoint or the goal).
SUB AddSplit
  IF gNSplit% > 5 THEN EXIT SUB
  gSplit!(gNSplit%) = gRun! - gSplitAt!
  gSplitAt! = gRun!
  INC gNSplit%
END SUB
