' ============================================================================
' hud.inc - the race HUD on layer L (index 0 is see-through): score top
' left, time top centre, stage and route map top right, speed and gear
' bottom left, messages in the middle. Each part is redrawn only when its
' text or colour changes.
' ============================================================================

DIM hudScore$ LENGTH 16, hudTime$ LENGTH 16, hudSpd$ LENGTH 16, hudMsg$ LENGTH 24
DIM kAlert%                     ' the timer's red (the pinned car red)

' Clear the layer and force a full redraw (after a stage load the palette,
' and so the HUD colours, may have changed).
SUB HudReset
  kAlert% = Col%("carshade")
  FRAMEBUFFER WRITE L
  CLS 0
  TEXT 4, 3, "SCORE", "LT", 7, 1, kHudDim%, 0
  TEXT HW%, 3, "TIME", "CT", 7, 1, kHudDim%, 0
  HudMap
  FRAMEBUFFER WRITE F
  hudScore$ = ""
  hudTime$ = ""
  hudSpd$ = ""
  hudMsg$ = "?"
END SUB

SUB HudDraw
  LOCAL a$, c%
  FRAMEBUFFER WRITE L
  a$ = STR$(INT(gScore!))
  IF a$ <> hudScore$ THEN
    TEXT 4, 12, a$ + " ", "LT", 1, 1, kHud%, 0
    hudScore$ = a$
  END IF
  ' white, yellow below 10 s, flashing red below 5 s
  c% = kHud%
  IF gTime! < 10 THEN c% = kHudHi%
  IF gTime! < 5 AND (INT(gTime! * 4) AND 1) THEN c% = kAlert%
  a$ = STR$(INT(gTime! + 0.99)) + ":" + STR$(c%)
  IF a$ <> hudTime$ THEN
    BOX HW% - 24, 12, 48, 24, 0, 0, 0
    TEXT HW%, 12, STR$(INT(gTime! + 0.99)), "CT", 1, 2, c%, 0
    hudTime$ = a$
  END IF
  a$ = STR$(INT(pSpd! * spdKmh!), 3) + " KM/H " + MID$("LOHI", 1 + 2 * gGear%, 2)
  IF a$ <> hudSpd$ THEN
    TEXT 4, SH% - 4, a$, "LB", 1, 1, kHud%, 0
    hudSpd$ = a$
  END IF
  IF msgT! > 0 THEN a$ = msg$ ELSE a$ = ""
  IF a$ <> hudMsg$ THEN
    BOX 0, 70, SW%, 44, 0, 0, 0
    IF a$ <> "" THEN ShadowText HW%, 92, a$, 2, kHudHi%
    hudMsg$ = a$
  END IF
  FRAMEBUFFER WRITE F
END SUB

' The route pyramid, top right: one dot per stage, the stages driven so far
' bright, the current one boxed (draws on the current write target).
SUB HudMap
  LOCAL r%, k%, n%, x%, y%, c%, i%, on%
  TEXT SW% - 4, 3, "STAGE " + STR$(stagesDone% + 1), "RT", 7, 1, kHudDim%, 0
  n% = 1
  FOR r% = 1 TO routeRows%
    FOR k% = 0 TO r% - 1
      x% = SW% - 30 + (2 * k% - r% + 1) * 5
      y% = 14 + (r% - 1) * 7
      on% = 0
      FOR i% = 0 TO gNPath% - 1
        IF gPath%(i%) = n% THEN on% = 1
      NEXT i%
      IF on% THEN c% = kHudHi% ELSE c% = kHudDim%
      BOX x% - 1, y% - 1, 3, 3, 0, c%, c%
      IF n% = curStage% THEN BOX x% - 3, y% - 3, 7, 7, 1, kHud%
      INC n%
    NEXT k%
  NEXT r%
END SUB

' Text centred on (x%, y%) in font 1 at scale s%, with a dark drop shadow.
SUB ShadowText(x%, y%, t$, s%, c%)
  TEXT x% + s%, y% + s%, t$, "CM", 1, s%, kMenuBg%, -1
  TEXT x%, y%, t$, "CM", 1, s%, c%, -1
END SUB
