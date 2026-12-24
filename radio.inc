' ============================================================================
' radio.inc - the car radio and the game's sound effects.
'
' Five stations, one MOD file each (music/station1..5.mod, made by
' tools/make_music.py), on an old-style dial: a press of Left/Right picks
' the next station, the needle slides there and its music starts;
' between stations there is static. Up/Down switch the radio off and on
' (off = music/sfx.mod: the effect samples with no song). The radio comes
' up after Start on the title and on the pause screen.
'
' Effect samples (in every MOD, see make_music.py): 10 static (looped),
' 11 dial click, 12 gear, 13 tyre squeal (looped), 14 checkpoint, 15 goal,
' 16 game over; the engine's are 5-9 (audio.inc).
' Effect channels: 1 engine or static, 2 crash and gear, 3 squeal, 4 beeps
' and jingles.
' ============================================================================

CONST N_ST% = 5
CONST RAD_LO! = 87.5            ' the dial's ends (MHz)
CONST RAD_HI! = 108.5
CONST RAD_X% = 40               ' the scale's left end and width on screen
CONST RAD_W% = 240
CONST J_RATE% = 8287            ' the jingles' sample rate
CONST SFX_FILE$ = "music/sfx.mod"

DIM stFreq!(N_ST%), stName$(N_ST%) LENGTH 12, stTag$(N_ST%) LENGTH 8
DIM stKind$(N_ST%) LENGTH 16
DIM radF!, radOn%, radSt%, radFile$ LENGTH 32, radStatic%
DIM sqOn%, sndBeep%

' The stations, and station 1 playing (call after EngineInit).
SUB RadioInit
  SetSt 1, 88.9, "WAVE FM", "WAVE", "SYNTH POP"
  SetSt 2, 92.7, "FUNK 92", "FUNK", "SLOW FUNK"
  SetSt 3, 97.3, "SURF 97", "SURF", "SURF ROCK"
  SetSt 4, 101.9, "SOL Y MAR", "SOL", "BEACH GROOVE"
  SetSt 5, 106.1, "CRUISE 106", "CRUISE", "COASTAL CRUISE"
  sfxFile$ = SFX_FILE$
  radOn% = 1
  radF! = stFreq!(1)
  radFile$ = ""
  RadioTune 1
END SUB

SUB SetSt(k%, f!, n$, t$, d$)
  stFreq!(k%) = f!
  stName$(k%) = n$
  stTag$(k%) = t$
  stKind$(k%) = d$
END SUB

' Play station k% (0 = no music: the effects file).
SUB RadioTune(k%)
  LOCAL f$
  IF k% > 0 THEN f$ = "music/station" + STR$(k%) + ".mod" ELSE f$ = SFX_FILE$
  radSt% = k%
  IF f$ = radFile$ AND audOn% THEN EXIT SUB
  AudioStop
  radStatic% = 0
  sqOn% = 0
  musicFile$ = f$
  optMusic% = (k% > 0)
  AudioStart
  radFile$ = f$
END SUB

' Static on channel 1 at volume v% (0 = off).
SUB RadioStatic(v%)
  IF audOn% = 0 THEN EXIT SUB
  IF v% = 0 THEN
    IF radStatic% THEN PLAY MODSAMPLE STOP 1
  ELSEIF radStatic% THEN
    PLAY MODSAMPLE CHANGE 1, v%
  ELSE
    PLAY MODSAMPLE 10, 1, v%, 16574, 0, LOOP
  END IF
  radStatic% = v%
END SUB

' The station nearest to frequency f!.
FUNCTION NearSt%(f!)
  LOCAL k%, b%
  b% = 1
  FOR k% = 2 TO N_ST%
    IF ABS(f! - stFreq!(k%)) < ABS(f! - stFreq!(b%)) THEN b% = k%
  NEXT k%
  NearSt% = b%
END FUNCTION

' Screen x of frequency f! on the scale.
FUNCTION DialX%(f!)
  DialX% = RAD_X% + INT((f! - RAD_LO!) / (RAD_HI! - RAD_LO!) * RAD_W% + 0.5)
END FUNCTION

' The radio screen over the start line or the paused race; t$ the title,
' mode% 0 before a run (Start: go, 1), 1 paused (Start or Pause: resume, 1).
' Back returns 0. One press of Left/Right picks the next station that way:
' the needle slides there by itself through the static (another press on
' the way moves the target on) and the station plays when it arrives.
FUNCTION RadioWait%(t$, mode%)
  LOCAL k%, d%, dt!, t0!, t1!, det%, det0%, tgt%, dist!, v!
  AudioQuiet
  RadioPanel t$, mode%
  RadioDial
  tgt% = NearSt%(radF!)
  det0% = INT(radF! * 5)
  t0! = TIMER
  DO
    PAUSE 15
    t1! = TIMER
    dt! = MIN(0.1, (t1! - t0!) / 1000)
    t0! = t1!
    ReadInput
    IF inUpP% OR inDownP% THEN
      radOn% = 1 - radOn%
      RadioStatic 0
      IF radOn% THEN
        radF! = stFreq!(tgt%)
        RadioTune tgt%
      ELSE
        RadioTune 0
      END IF
      Click
      RadioDial
    END IF
    d% = inRightP% - inLeftP%
    IF d% <> 0 THEN
      IF radOn% = 0 THEN
        ' a turn of the dial switches the radio back on
        radOn% = 1
        RadioTune 0
        t0! = TIMER
      END IF
      k% = MAX(1, MIN(N_ST%, tgt% + d%))
      IF k% <> tgt% OR radSt% = 0 THEN
        tgt% = k%
        IF radSt% > 0 AND ABS(radF! - stFreq!(tgt%)) > 0.01 THEN
          RadioTune 0
          t0! = TIMER
        END IF
      END IF
      Click
    END IF
    IF radOn% AND radSt% = 0 THEN
      ' sliding: fast across the band, slowing down as it nears the station
      dist! = stFreq!(tgt%) - radF!
      IF ABS(dist!) < 0.02 THEN
        radF! = stFreq!(tgt%)
        RadioStatic 0
        RadioTune tgt%
        t0! = TIMER
      ELSE
        v! = MIN(9, 0.6 + ABS(dist!) * 5) * dt!
        IF v! >= ABS(dist!) THEN radF! = stFreq!(tgt%) ELSE INC radF!, SGN(dist!) * v!
        k% = NearSt%(radF!)
        RadioStatic 12 + 24 * MIN(1, ABS(radF! - stFreq!(k%)) / 0.8)
        det% = INT(radF! * 5)
        IF det% <> det0% THEN
          Click
          det0% = det%
        END IF
      END IF
      RadioDial
    END IF
    IF inBackP% THEN EXIT DO
    IF inOKP% OR (mode% = 1 AND inPauseP%) THEN
      RadioWait% = 1
      EXIT DO
    END IF
  LOOP
  ' leaving while the needle slides: jump to its station
  IF radOn% AND radSt% = 0 THEN
    radF! = stFreq!(tgt%)
    RadioStatic 0
    RadioTune tgt%
  END IF
  RadioStatic 0
END FUNCTION

' The wooden case, the knobs' labels and the key help (layer L).
SUB RadioPanel(t$, mode%)
  LOCAL cw%, cd%, cs%
  cw% = Col%("wood")
  cd% = Col%("cardark")
  cs% = Col%("stone")
  FRAMEBUFFER WRITE L
  CLS 0
  ShadowText HW%, 36, t$, 2, kHudHi%
  BOX 16, 56, SW% - 32, 132, 2, cd%, cw%
  BOX 20, 60, SW% - 40, 124, 1, cs%
  BOX 30, 66, SW% - 60, 54, 2, cs%, kMenuBg%
  TEXT 44, 182, "POWER", "CB", 7, 1, kHud%, cw%
  TEXT SW% - 44, 182, "TUNING", "CB", 7, 1, kHud%, cw%
  TEXT HW%, 162, "LEFT/RIGHT STATION  UP/DOWN ON/OFF", "CM", 7, 1, kHud%, cw%
  IF mode% THEN
    TEXT HW%, 174, "START RESUME  BACK QUIT", "CM", 7, 1, kHud%, cw%
  ELSE
    TEXT HW%, 174, "START GO  BACK TITLE", "CM", 7, 1, kHud%, cw%
  END IF
  FRAMEBUFFER WRITE F
END SUB

' The dial glass, the needle, the station readout and the knobs.
SUB RadioDial
  LOCAL f%, x%, k%, c%, a!, cw%, cd%, cs%, r$
  cw% = Col%("wood")
  cd% = Col%("cardark")
  cs% = Col%("stone")
  FRAMEBUFFER WRITE L
  BOX 32, 68, SW% - 64, 50, 0, kMenuBg%, kMenuBg%
  FOR f% = 88 TO 108
    x% = DialX%(f%)
    IF f% MOD 4 = 0 THEN
      LINE x%, 80, x%, 88, 1, kHud%
      TEXT x%, 71, STR$(f%), "CT", 7, 1, kHudHi%, -1
    ELSE
      LINE x%, 84, x%, 88, 1, kHudDim%
    END IF
  NEXT f%
  LINE RAD_X%, 88, RAD_X% + RAD_W%, 88, 1, kHudDim%
  FOR k% = 1 TO N_ST%
    x% = DialX%(stFreq!(k%))
    IF k% = radSt% THEN c% = kHudHi% ELSE c% = kHudDim%
    BOX x% - 1, 91, 3, 3, 0, c%, c%
    TEXT x%, 97, stTag$(k%), "CT", 7, 1, c%, -1
  NEXT k%
  TEXT SW% - 36, 110, "MHZ", "RT", 7, 1, kHudDim%, -1
  ' the needle (dim when the radio is off)
  IF radOn% THEN c% = kAlert% ELSE c% = kHudDim%
  BOX DialX%(radF!) - 1, 69, 2, 47, 0, c%, c%
  ' the readout under the glass
  BOX 30, 124, SW% - 60, 30, 0, cw%, cw%
  IF radOn% = 0 THEN
    r$ = "RADIO OFF"
  ELSEIF radSt% > 0 THEN
    r$ = STR$(stFreq!(radSt%), 0, 1) + "  " + stName$(radSt%)
  ELSE
    r$ = STR$(radF!, 0, 1) + "  ..."
  END IF
  TEXT HW%, 132, r$, "CM", 1, 1, kHudHi%, cw%
  IF radOn% AND radSt% > 0 THEN TEXT HW%, 146, stKind$(radSt%), "CM", 7, 1, kHud%, cw%
  ' knobs: power (pointer up = on) and tuning (turns with the dial)
  Knob 44, 156, radOn% * 0.5 + 0.75, cd%, cs%
  a! = (radF! - RAD_LO!) / (RAD_HI! - RAD_LO!) * 1.5 + 0.25
  Knob SW% - 44, 156, a!, cd%, cs%
  FRAMEBUFFER WRITE F
END SUB

' A round knob at (x%, y%), its pointer at a! turns (0 = right, 0.25 = up).
SUB Knob(x%, y%, a!, c%, rim%)
  CIRCLE x%, y%, 13, 2, 1, rim%, c%
  LINE x%, y%, x% + INT(10 * COS(a! * 2 * PI)), y% - INT(10 * SIN(a! * 2 * PI)), 2, kHud%
END SUB

SUB Click
  IF audOn% THEN PLAY MODSAMPLE 11, 4, 40
END SUB

' ---------------------------------------------------------------- effects

' Silence the effect channels (the song plays on); the engine restarts
' itself on the next AudioUpdate.
SUB AudioQuiet
  IF audOn% THEN PLAY MODSAMPLE STOP
  audEngine% = 0
  radStatic% = 0
  sqOn% = 0
END SUB

' The game's effects: 1 gear, 2 checkpoint, 3 goal, 4 game over.
SUB GameSfx(n%)
  IF audOn% = 0 THEN EXIT SUB
  SELECT CASE n%
    CASE 1
      PLAY MODSAMPLE 12, 2, 44
    CASE 2
      PLAY MODSAMPLE 14, 4, 50, J_RATE%
    CASE 3
      PLAY MODSAMPLE 15, 4, 56, J_RATE%
    CASE 4
      PLAY MODSAMPLE 16, 4, 56, J_RATE%
  END SELECT
END SUB

' Each frame of a run, after EngineStep: tyre squeal in fast curves, and a
' beep each second when the clock is low.
SUB SoundUpdate
  LOCAL q!, v%, s%
  IF audOn% = 0 THEN EXIT SUB
  q! = 0
  IF raceState% = RS_RACE% THEN q! = (pSpd! / maxSpd!) ^ 2 * ABS(sCurve!(pSeg%))
  IF q! > 2 AND ABS(inSteer!) > 0.3 THEN
    v% = MIN(40, 12 + (q! - 2) * 12)
    IF sqOn% THEN
      PLAY MODSAMPLE CHANGE 3, v%
    ELSE
      PLAY MODSAMPLE 13, 3, v%, 16574, 0, LOOP
      sqOn% = 1
    END IF
  ELSEIF sqOn% THEN
    PLAY MODSAMPLE STOP 3
    sqOn% = 0
  END IF
  s% = INT(gTime! + 0.99)
  IF raceState% = RS_RACE% AND s% < 10 AND s% > 0 AND s% <> sndBeep% THEN
    IF s% <= 3 THEN PLAY MODSAMPLE 8, 4, 40, 22000 ELSE PLAY MODSAMPLE 8, 4, 30, 14000
  END IF
  sndBeep% = s%
END SUB
