' ============================================================================
' scores.inc - the records kept on the SD card in scores.dat (in the game
' folder): the 10 best scores, and the fastest run to each goal. A new
' record asks for 3 initials. The title screen shows both tables.
'
' scores.dat is plain text, one record per line:
'   NAME, ABC                                   the last initials entered
'   TOP, ABC, 123456, 222.45, Snowline Lodge    initials, score, run time, goal
'                                               (time 0 and goal "-" = not finished)
'   BEST, 11, ABC, 222.45, 123456               goal stage, initials, time, score
' ============================================================================

CONST SC_FILE$ = "scores.dat"
CONST NTOP% = 10
CONST NGOAL% = 5                ' goals = the stages of the route's last row
CONST INI_CH$ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"

DIM topIni$(NTOP% - 1) LENGTH 3, topPts%(NTOP% - 1), topRun!(NTOP% - 1)
DIM topGoal$(NTOP% - 1) LENGTH 16, topN%
DIM bestIni$(NGOAL% - 1) LENGTH 3, bestRun!(NGOAL% - 1), bestPts%(NGOAL% - 1)
DIM bestGoal$(NGOAL% - 1) LENGTH 16
DIM lastIni$ LENGTH 3
DIM scErr$ LENGTH 64            ' the first SD error while reading or saving ("" = none)
DIM scLoadErr$ LENGTH 64        ' the error from ScoreLoad, shown on the title once
DIM scNoSave%                   ' 1 = scores.dat could not be read: never write over it
DIM newTop%, newBest%           ' rows to highlight after a record (-1 = none)

' First stage of the last row (the first goal stage).
FUNCTION GoalBase%()
  GoalBase% = routeRows% * (routeRows% - 1) \ 2 + 1
END FUNCTION

' Read scores.dat (if there is one) and the goal names from the goal stages.
' Call after LoadRoute.
SUB ScoreLoad
  LOCAL l$, k%, n%, x%
  topN% = 0
  lastIni$ = "AAA"
  newTop% = -1
  newBest% = -1
  scErr$ = ""
  scLoadErr$ = ""
  scNoSave% = 0
  FOR k% = 0 TO NGOAL% - 1
    bestIni$(k%) = ""
    bestRun!(k%) = 0
    bestPts%(k%) = 0
    bestGoal$(k%) = "GOAL " + STR$(k% + 1)
    n% = GoalBase%() + k%
    IF n% <= MAX_STAGE% THEN
      IF routeFile$(n%) <> "" THEN
        IF ScOpenR%(routeFile$(n%)) THEN
          DO WHILE ScGet%(l$)
            SetLine l$
            IF UCASE$(Fld$(1)) = "GOAL" THEN bestGoal$(k%) = LEFT$(Fld$(2), 16)
          LOOP
          ScClose
        END IF
        IF scErr$ <> "" AND scLoadErr$ = "" THEN scLoadErr$ = scErr$
        scErr$ = ""
      END IF
    END IF
  NEXT k%
  ON ERROR SKIP 1
  x% = MM.INFO(EXISTS FILE SC_FILE$)
  IF MM.ERRNO THEN
    scErr$ = ErrText$()
  ELSEIF x% = 1 THEN
    IF ScOpenR%(SC_FILE$) THEN
      DO WHILE ScGet%(l$)
        SetLine l$
        SELECT CASE UCASE$(Fld$(1))
          CASE "NAME"
            IF Fld$(2) <> "" THEN lastIni$ = LEFT$(UCASE$(Fld$(2)), 3)
          CASE "TOP"
            IF topN% < NTOP% AND curN% >= 5 THEN
              topIni$(topN%) = LEFT$(UCASE$(Fld$(2)), 3)
              topPts%(topN%) = FldI%(3)
              topRun!(topN%) = FldF!(4)
              topGoal$(topN%) = LEFT$(Fld$(5), 16)
              INC topN%
            END IF
          CASE "BEST"
            k% = FldI%(2) - GoalBase%()
            IF k% >= 0 AND k% < NGOAL% AND curN% >= 5 THEN
              bestIni$(k%) = LEFT$(UCASE$(Fld$(3)), 3)
              bestRun!(k%) = FldF!(4)
              bestPts%(k%) = FldI%(5)
            END IF
        END SELECT
      LOOP
      ScClose
    END IF
  END IF
  ' scores.dat could not be read: keep it as it is (no saves this session)
  IF scErr$ <> "" THEN
    scLoadErr$ = scErr$
    scNoSave% = 1
  END IF
  scErr$ = ""
END SUB

' Guarded reading: the first error goes to scErr$ and ends the reading.
' Open f$ as #3 for input; 0 if that failed.
FUNCTION ScOpenR%(f$)
  ON ERROR SKIP 1
  OPEN f$ FOR INPUT AS #3
  IF MM.ERRNO THEN
    scErr$ = ErrText$()
  ELSE
    ScOpenR% = 1
  END IF
END FUNCTION

' The next line of #3 into l$; 0 at the end of the file or after an error.
FUNCTION ScGet%(l$)
  LOCAL e%
  IF scErr$ <> "" THEN EXIT FUNCTION
  ON ERROR SKIP 1
  e% = EOF(#3)
  IF MM.ERRNO THEN
    scErr$ = ErrText$()
    EXIT FUNCTION
  END IF
  IF e% THEN EXIT FUNCTION
  ON ERROR SKIP 1
  LINE INPUT #3, l$
  IF MM.ERRNO THEN
    scErr$ = ErrText$()
    EXIT FUNCTION
  END IF
  ScGet% = 1
END FUNCTION

' Close #3, ignoring errors (it is only read).
SUB ScClose
  ON ERROR SKIP 1
  CLOSE #3
END SUB

' After the title is first drawn: tell the player if ScoreLoad failed.
SUB ScoreLoadNote
  IF scLoadErr$ = "" THEN EXIT SUB
  IF scNoSave% THEN
    ScFailed "COULD NOT READ RECORDS", scLoadErr$, "RECORDS WILL NOT BE SAVED"
  ELSE
    ScFailed "COULD NOT READ GOAL NAMES", scLoadErr$, "CHECK THE SD CARD"
  END IF
  scLoadErr$ = ""
END SUB

' Write every record to scores.dat. If the SD card fails (missing, locked,
' full), say so and go on: the records stay in memory for this session.
SUB ScoreSave
  LOCAL k%
  scErr$ = ""
  IF scNoSave% THEN
    ScFailed "RECORDS NOT SAVED", "SCORES.DAT COULD NOT BE READ AT START, SO IT IS LEFT AS IT WAS.", "RESTART TO TRY AGAIN"
    EXIT SUB
  END IF
  ON ERROR SKIP 1
  OPEN SC_FILE$ FOR OUTPUT AS #3
  IF MM.ERRNO THEN
    scErr$ = ErrText$()
  ELSE
    ScLine "' Pacific Run records (written by the game)"
    ScLine "NAME, " + lastIni$
    FOR k% = 0 TO topN% - 1
      ScLine "TOP, " + topIni$(k%) + ", " + STR$(topPts%(k%)) + ", " + STR$(topRun!(k%), 0, 2) + ", " + topGoal$(k%)
    NEXT k%
    FOR k% = 0 TO NGOAL% - 1
      IF bestRun!(k%) > 0 THEN
        ScLine "BEST, " + STR$(GoalBase%() + k%) + ", " + bestIni$(k%) + ", " + STR$(bestRun!(k%), 0, 2) + ", " + STR$(bestPts%(k%))
      END IF
    NEXT k%
    ON ERROR SKIP 1
    CLOSE #3
    IF MM.ERRNO AND scErr$ = "" THEN scErr$ = ErrText$()
  END IF
  IF scErr$ <> "" THEN ScFailed "COULD NOT SAVE RECORDS", scErr$, "CHECK THE SD CARD"
  scErr$ = ""
END SUB

' One line of scores.dat; the first error is kept in scErr$.
SUB ScLine(a$)
  IF scErr$ <> "" THEN EXIT SUB
  ON ERROR SKIP 1
  PRINT #3, a$
  IF MM.ERRNO THEN scErr$ = ErrText$()
END SUB

' The last skipped error's message without its "Error in line n: " prefix.
FUNCTION ErrText$()
  LOCAL e$, p%
  e$ = MM.ERRMSG$
  p% = INSTR(e$, ": ")
  IF LEFT$(e$, 6) = "Error " AND p% > 0 THEN e$ = MID$(e$, p% + 2)
  ErrText$ = LEFT$(e$, 64)
END FUNCTION

' An SD card problem box: title, the error (two lines), a hint; until OK.
SUB ScFailed(h$, e$, n$)
  FRAMEBUFFER WRITE L
  CLS 0
  BOX 16, 70, SW% - 32, 100, 1, kAlert%, kMenuBg%
  TEXT HW%, 86, h$, "CM", 1, 1, kHudHi%, kMenuBg%
  TEXT HW%, 104, LEFT$(e$, 37), "CM", 7, 1, kHud%, kMenuBg%
  TEXT HW%, 116, MID$(e$, 38, 37), "CM", 7, 1, kHud%, kMenuBg%
  TEXT HW%, 134, n$, "CM", 1, 1, kHud%, kMenuBg%
  TEXT HW%, 156, "PRESS START", "CM", 7, 1, kHudDim%, kMenuBg%
  FRAMEBUFFER WRITE F
  DO
    PAUSE 20
    ReadInput
  LOOP UNTIL inOKP% OR inBackP%
END SUB

' The place a score would take in the top table (0-based), or -1.
FUNCTION TopPlace%(pts%)
  LOCAL k%
  TopPlace% = -1
  IF pts% <= 0 THEN EXIT FUNCTION
  FOR k% = 0 TO topN% - 1
    IF pts% > topPts%(k%) THEN
      TopPlace% = k%
      EXIT FUNCTION
    END IF
  NEXT k%
  IF topN% < NTOP% THEN TopPlace% = topN%
END FUNCTION

' After a run: pts% score, rt! run time, goal% = goal stage (0 = not
' finished), g$ its name. Asks for initials and saves when it is a record,
' then shows the table it entered.
SUB ScoreRecord(pts%, rt!, goal%, g$)
  LOCAL p%, k%, i%
  newTop% = -1
  newBest% = -1
  p% = TopPlace%(pts%)
  k% = -1
  IF goal% > 0 THEN
    k% = goal% - GoalBase%()
    IF k% < 0 OR k% >= NGOAL% THEN
      k% = -1
    ELSEIF bestRun!(k%) > 0 AND rt! >= bestRun!(k%) THEN
      k% = -1
    END IF
  END IF
  IF p% < 0 AND k% < 0 THEN EXIT SUB
  lastIni$ = AskInitials$(p%, k%)
  IF p% >= 0 THEN
    FOR i% = MIN(topN%, NTOP% - 1) TO p% + 1 STEP -1
      topIni$(i%) = topIni$(i% - 1)
      topPts%(i%) = topPts%(i% - 1)
      topRun!(i%) = topRun!(i% - 1)
      topGoal$(i%) = topGoal$(i% - 1)
    NEXT i%
    topIni$(p%) = lastIni$
    topPts%(p%) = pts%
    IF goal% > 0 THEN
      topRun!(p%) = rt!
      topGoal$(p%) = LEFT$(g$, 16)
    ELSE
      topRun!(p%) = 0
      topGoal$(p%) = "-"
    END IF
    topN% = MIN(topN% + 1, NTOP%)
    newTop% = p%
  END IF
  IF k% >= 0 THEN
    bestIni$(k%) = lastIni$
    bestRun!(k%) = rt!
    bestPts%(k%) = pts%
    newBest% = k%
  END IF
  ScoreSave
  IF p% >= 0 THEN ShowTable 0, 1
  IF k% >= 0 THEN ShowTable 1, 1
END SUB

' Arcade initials: Up/Down change the letter, Left/Right or OK move, OK on
' the last letter ends. Starts from the last initials entered.
FUNCTION AskInitials$(p%, k%)
  LOCAL ini$, i%, c%, n%, j%, x%
  ini$ = LEFT$(lastIni$ + "AAA", 3)
  n% = LEN(INI_CH$)
  i% = 0
  DO
    FRAMEBUFFER WRITE L
    CLS 0
    BOX 30, 44, SW% - 60, 150, 1, kHud%, kMenuBg%
    IF p% >= 0 THEN
      TEXT HW%, 58, Ordinal$(p% + 1) + " PLACE!", "CM", 1, 2, kHudHi%, kMenuBg%
    ELSE
      TEXT HW%, 58, "FASTEST RUN!", "CM", 1, 2, kHudHi%, kMenuBg%
    END IF
    IF k% >= 0 THEN TEXT HW%, 80, "BEST TIME TO " + UCASE$(bestGoal$(k%)), "CM", 1, 1, kHud%, kMenuBg%
    TEXT HW%, 98, "ENTER YOUR INITIALS", "CM", 1, 1, kHud%, kMenuBg%
    FOR j% = 0 TO 2
      x% = HW% - 36 + j% * 36
      IF j% = i% THEN
        BOX x% - 13, 114, 26, 34, 0, kHudHi%, kHudHi%
        TEXT x%, 131, MID$(ini$, j% + 1, 1), "CM", 1, 3, kMenuBg%, kHudHi%
      ELSE
        TEXT x%, 131, MID$(ini$, j% + 1, 1), "CM", 1, 3, kHud%, kMenuBg%
      END IF
    NEXT j%
    TEXT HW%, 168, "UP/DOWN LETTER  OK NEXT", "CM", 7, 1, kHudDim%, kMenuBg%
    FRAMEBUFFER WRITE F
    DO
      PAUSE 20
      ReadInput
    LOOP UNTIL inUpP% OR inDownP% OR inLeftP% OR inRightP% OR inOKP%
    c% = INSTR(INI_CH$, MID$(ini$, i% + 1, 1))
    IF c% = 0 THEN c% = 1
    IF inUpP% THEN c% = c% MOD n% + 1
    IF inDownP% THEN c% = (c% + n% - 2) MOD n% + 1
    IF inUpP% OR inDownP% THEN ini$ = LEFT$(ini$, i%) + MID$(INI_CH$, c%, 1) + MID$(ini$, i% + 2)
    IF inLeftP% THEN i% = MAX(0, i% - 1)
    IF inRightP% THEN i% = MIN(2, i% + 1)
    IF inOKP% THEN
      IF i% = 2 THEN EXIT DO
      INC i%
    END IF
  LOOP
  AskInitials$ = ini$
END FUNCTION

' Draw a table on layer L: t% = 0 the top scores, 1 the best times.
' hold% = 1 waits for OK.
SUB ShowTable(t%, hold%)
  LOCAL k%, y%, c%, a$
  FRAMEBUFFER WRITE L
  CLS 0
  BOX 8, 26, SW% - 16, 188, 1, kHud%, kMenuBg%
  IF t% = 0 THEN
    TEXT HW%, 40, "TOP 10", "CM", 1, 2, kHudHi%, kMenuBg%
    FOR k% = 0 TO NTOP% - 1
      y% = 60 + k% * 13
      IF k% = newTop% THEN c% = kHudHi% ELSE c% = kHud%
      IF k% < topN% THEN
        a$ = STR$(k% + 1, 2) + " " + topIni$(k%) + STR$(topPts%(k%), 7) + " "
        IF topRun!(k%) > 0 THEN
          a$ = a$ + RunTime$(topRun!(k%)) + " " + LEFT$(UCASE$(topGoal$(k%)), 14)
        ELSE
          a$ = a$ + "-:--.-- NOT FINISHED"
        END IF
      ELSE
        a$ = STR$(k% + 1, 2) + " ---       ---"
      END IF
      TEXT 16, y%, a$, "LT", 1, 1, c%, kMenuBg%
    NEXT k%
  ELSE
    TEXT HW%, 40, "BEST TIMES", "CM", 1, 2, kHudHi%, kMenuBg%
    FOR k% = 0 TO NGOAL% - 1
      y% = 66 + k% * 26
      IF k% = newBest% THEN c% = kHudHi% ELSE c% = kHud%
      TEXT 24, y%, UCASE$(bestGoal$(k%)), "LT", 1, 1, c%, kMenuBg%
      IF bestRun!(k%) > 0 THEN
        a$ = RunTime$(bestRun!(k%)) + "  " + bestIni$(k%) + STR$(bestPts%(k%), 8) + " PTS"
      ELSE
        a$ = "-:--.--  ---"
      END IF
      TEXT 48, y% + 12, a$, "LT", 1, 1, c%, kMenuBg%
    NEXT k%
  END IF
  IF hold% THEN TEXT HW%, 204, "PRESS START", "CM", 7, 1, kHudDim%, kMenuBg%
  FRAMEBUFFER WRITE F
  IF hold% = 0 THEN EXIT SUB
  DO
    PAUSE 20
    ReadInput
  LOOP UNTIL inOKP% OR inBackP%
END SUB

' A run time as m:ss.hh (hundredths).
FUNCTION RunTime$(t!)
  LOCAL m%, c%
  c% = INT(t! * 100 + 0.5)
  m% = c% \ 6000
  RunTime$ = STR$(m%) + ":" + STR$((c% \ 100) MOD 60, 2, 0, "0") + "." + STR$(c% MOD 100, 2, 0, "0")
END FUNCTION
