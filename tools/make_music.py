#!/usr/bin/env python3
"""Generate Pacific Run's radio stations and sound effects as ProTracker MODs.

usage: make_music.py [OUT_DIR]          (default: music)

Writes one MOD per radio station (station1.mod .. station5.mod) and sfx.mod
(no song, only the effect samples: it plays while the radio is off or being
tuned, so that PLAY MODSAMPLE still works). Every tune is an original
composition written out below, and every sound is synthesised here; there
is no external audio.

Sample numbers (engine/audio.inc and radio.inc depend on them; every file
has the same effects in the same places):
   5 engine (looped)  6 crash  7 boost  8 beep  9 go          (the engine's)
  10 static (looped)  11 dial click  12 gear shift  13 tyre squeal (looped)
  14 checkpoint jingle  15 goal fanfare  16 game over         (the game's)
   1-4 and 18-31: the station's own instruments.
"""
import math
import os
import struct
import sys

import numpy as np

RATE = 16574          # Amiga PAL C-3 (period 214) playback rate
JRATE = 8287          # the jingles are stored at half rate (radio.inc plays them at 8287)
PERIODS = [           # ProTracker periods, C-1 .. B-3
    856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 453,
    428, 404, 381, 360, 339, 320, 302, 285, 269, 254, 240, 226,
    214, 202, 190, 180, 170, 160, 151, 143, 135, 127, 120, 113,
]
NAMES = "C C# D D# E F F# G G# A A# B".split()
FLATS = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}
DRUM_IDX = 24         # drums play at C-3: their own rate


def midi(name):
    """'F#4' -> 66 (C4 = 60)."""
    n, o = name[:-1], int(name[-1])
    n = FLATS.get(n, n)
    return 12 * (o + 1) + NAMES.index(n)


# ---------------------------------------------------------------- synthesis

def t_axis(sec, rate=RATE):
    return np.arange(int(rate * sec)) / rate


def decay(n, k):
    return np.exp(-np.arange(n) / (RATE * k))


def attack(n, sec, rate=RATE):
    a = np.ones(n)
    m = min(n, max(1, int(rate * sec)))
    a[:m] = np.linspace(0, 1, m)
    return a


def norm(x, peak=0.95):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


def lowpass(x, k):
    """One-pole low-pass, k = 0..1 (smaller = darker)."""
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += k * (v - acc)
        y[i] = acc
    return y


def to8(x):
    x = np.clip(np.round(np.asarray(x) * 127), -128, 127).astype(np.int8)
    b = x.tobytes()
    return b + b"\0" if len(b) & 1 else b


def phase(f, n, rate=RATE):
    """Phase (in cycles) of a tone f (Hz, scalar or array) over n samples."""
    f = np.broadcast_to(np.asarray(f, dtype=float), (n,))
    return np.cumsum(f) / rate


def saw(ph):
    return 2 * (ph % 1) - 1


def square(ph, duty=0.5):
    return np.where((ph % 1) < duty, 1.0, -1.0)


def tri(ph):
    return 4 * np.abs((ph % 1) - 0.5) - 1


class Smp:
    """A sample: 8-bit data, default volume, loop (start, length) in samples
    or None, and base = the MIDI note it sounds at MOD note C-1 (drums: None)."""

    def __init__(self, name, data, vol=64, loop=None, base=None):
        self.name, self.data, self.vol, self.loop, self.base = name, data, vol, loop, base


def pitched(cyc):
    """Base MIDI note of a sample whose cycle is cyc samples: C2 for 64."""
    return {128: 24, 64: 36, 32: 48, 16: 60}[cyc]


# --- drums (played at their own rate)

def kick(punch=1.0):
    n = int(RATE * 0.28)
    f = 45 + 110 * punch * np.exp(-np.arange(n) / (RATE * 0.025))
    x = np.sin(2 * np.pi * phase(f, n)) * decay(n, 0.09)
    x[:40] += np.random.default_rng(1).uniform(-0.4, 0.4, 40) * np.linspace(1, 0, 40)
    return norm(x)


def snare(seed=2, tone=190, noise=0.75, length=0.2):
    rng = np.random.default_rng(seed)
    n = int(RATE * length)
    nz = lowpass(rng.uniform(-1, 1, n), 0.6) * decay(n, 0.05)
    body = np.sin(2 * np.pi * phase(tone, n)) * decay(n, 0.03)
    return norm(noise * nz + (1 - noise) * body)


def clap():
    rng = np.random.default_rng(3)
    n = int(RATE * 0.22)
    env = np.zeros(n)
    for k, d in ((0, 0.004), (int(RATE * 0.011), 0.004), (int(RATE * 0.022), 0.05)):
        e = decay(n - k, d)
        env[k:] = np.maximum(env[k:], e)
    nz = rng.uniform(-1, 1, n)
    nz = nz - lowpass(nz, 0.15)                 # high-pass: a dry, bright clap
    return norm(nz * env)


def hat(open_=False, seed=4):
    rng = np.random.default_rng(seed)
    n = int(RATE * (0.32 if open_ else 0.06))
    nz = rng.uniform(-1, 1, n)
    nz = nz - lowpass(nz, 0.35)
    return norm(nz * decay(n, 0.12 if open_ else 0.015)) * 0.8


def shaker():
    rng = np.random.default_rng(5)
    n = int(RATE * 0.09)
    nz = rng.uniform(-1, 1, n)
    nz = nz - lowpass(nz, 0.25)
    env = attack(n, 0.025) * decay(n, 0.03)
    return norm(nz * env) * 0.7


def conga(f0):
    n = int(RATE * 0.25)
    f = f0 * (1 + 0.25 * np.exp(-np.arange(n) / (RATE * 0.01)))
    x = np.sin(2 * np.pi * phase(f, n)) * decay(n, 0.07)
    x[:30] += np.random.default_rng(6).uniform(-0.3, 0.3, 30)
    return norm(x)


def clave():
    n = int(RATE * 0.08)
    x = np.sin(2 * np.pi * phase(2500, n)) * decay(n, 0.012)
    return norm(x) * 0.9


def tom(f0):
    n = int(RATE * 0.35)
    f = f0 * (1 + 0.5 * np.exp(-np.arange(n) / (RATE * 0.03)))
    return norm(np.sin(2 * np.pi * phase(f, n)) * decay(n, 0.12))


# --- pitched instruments (cycle samples: base note at C-1, see pitched())

def tone_of(cyc):
    return RATE / cyc


def synth_bass(cyc=64, sec=0.4):
    n = int(RATE * sec)
    f = tone_of(cyc)
    x = 0.7 * saw(phase(f, n)) + 0.4 * square(phase(f / 2, n))
    # a filter that closes as the note dies (the classic synth-bass "pew")
    out = np.empty(n)
    acc, k0 = 0.0, 0.5
    for i in range(n):
        k = 0.06 + k0 * math.exp(-i / (RATE * 0.06))
        acc += k * (x[i] - acc)
        out[i] = acc
    return norm(out * decay(n, 0.25) * attack(n, 0.002))


def slap_bass(cyc=64, sec=0.45):
    n = int(RATE * sec)
    f = tone_of(cyc)
    ph = phase(f, n)
    body = np.sin(2 * np.pi * ph) + 0.35 * np.sin(4 * np.pi * ph) + 0.2 * saw(ph)
    pop = (np.sin(2 * np.pi * 3 * ph) + 0.6 * np.sin(2 * np.pi * 5 * ph)) * decay(n, 0.02)
    return norm((body * decay(n, 0.22) + 0.9 * pop) * attack(n, 0.001))


def round_bass(cyc=64, sec=0.9):
    n = int(RATE * sec)
    ph = phase(tone_of(cyc), n)
    x = np.sin(2 * np.pi * ph) + 0.25 * np.sin(4 * np.pi * ph) + 0.1 * tri(ph * 3)
    return norm(x * decay(n, 0.6) * attack(n, 0.004))


def walk_bass(cyc=64, sec=0.35):
    n = int(RATE * sec)
    ph = phase(tone_of(cyc), n)
    x = lowpass(0.8 * saw(ph) + 0.5 * np.sin(2 * np.pi * ph), 0.25)
    return norm(x * decay(n, 0.2) * attack(n, 0.002))


def looped(name, cyc, wave, vol, att_sec=0.02, cycles=8):
    """A sustained tone: an attack, then a loop of whole cycles."""
    att = max(cyc, int(RATE * att_sec) // cyc * cyc)
    n = att + cyc * cycles
    ph = np.arange(n) / cyc
    x = wave(ph) * attack(n, att_sec)
    return Smp(name, to8(norm(x) * 0.8), vol, (att, cyc * cycles), pitched(cyc))


def pluck_synth(cyc=32, sec=0.22):
    n = int(RATE * sec)
    ph = phase(tone_of(cyc), n)
    x = 0.6 * saw(ph) + 0.6 * saw(ph * 1.004 + 0.3)
    return norm(lowpass(x, 0.45) * decay(n, 0.08) * attack(n, 0.002))


def surf_guitar(cyc=32, sec=0.55):
    """Karplus-Strong pluck: a bright, twangy single-coil guitar."""
    rng = np.random.default_rng(8)
    n = int(RATE * sec)
    buf = rng.uniform(-1, 1, cyc)
    out = np.empty(n)
    for i in range(n):
        v = buf[i % cyc]
        out[i] = v
        buf[i % cyc] = 0.4985 * (v + buf[(i + 1) % cyc])
    # a little "spring": a quiet echo 23 ms later
    d = int(RATE * 0.023)
    out[d:] += 0.35 * out[:-d]
    return norm(out * attack(n, 0.001))


def clav(cyc=32, sec=0.25):
    n = int(RATE * sec)
    ph = phase(tone_of(cyc), n)
    x = square(ph, 0.2) + 0.5 * saw(ph * 2)
    return norm(lowpass(x, 0.5) * decay(n, 0.07) * attack(n, 0.001))


def brass(cyc=32, sec=0.4):
    n = int(RATE * sec)
    ph = phase(tone_of(cyc), n)
    x = saw(ph) + 0.5 * saw(ph * 1.006)
    out = np.empty(n)
    acc = 0.0
    for i in range(n):
        k = 0.12 + 0.35 * min(1.0, i / (RATE * 0.04))
        acc += k * (x[i] - acc)
        out[i] = acc
    env = attack(n, 0.015) * (0.75 + 0.25 * decay(n, 0.05)) * np.minimum(1, (n - np.arange(n)) / (RATE * 0.08))
    return norm(out * env)


def steel_drum(cyc=16, sec=0.6):
    n = int(RATE * sec)
    f = tone_of(cyc)
    t = np.arange(n) / RATE
    x = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.15)
         + 0.3 * np.sin(2 * np.pi * 3.0 * f * t) * np.exp(-t / 0.06)
         + 0.2 * np.sin(2 * np.pi * 4.2 * f * t) * np.exp(-t / 0.03))
    return norm(x * decay(n, 0.3) * attack(n, 0.003))


def marimba(cyc=32, sec=0.4):
    n = int(RATE * sec)
    f = tone_of(cyc)
    t = np.arange(n) / RATE
    x = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.02)
    return norm(x * decay(n, 0.18) * attack(n, 0.001))


def epiano(cyc=32, sec=0.8):
    """Two-operator FM: a soft electric piano with a bell-like attack."""
    n = int(RATE * sec)
    f = tone_of(cyc)
    t = np.arange(n) / RATE
    idx = 1.8 * np.exp(-t / 0.12) + 0.3
    x = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    x += 0.25 * np.sin(2 * np.pi * 14 * f * t) * np.exp(-t / 0.01)   # the tine "tick"
    return norm(x * decay(n, 0.5) * attack(n, 0.002))


# ---------------------------------------------------------------- effects

def engine_loop():
    """A car engine: low firing pulses with an exhaust rasp (looped)."""
    cyc = 150
    rng = np.random.default_rng(9)
    ph = np.arange(cyc * 4) / cyc
    x = 0.55 * saw(ph) + 0.35 * np.sin(4 * np.pi * ph) + 0.25 * square(ph * 0.5)
    x += 0.15 * rng.uniform(-1, 1, len(ph))
    return to8(norm(lowpass(x, 0.5)) * 0.8)


def crash_sfx():
    rng = np.random.default_rng(10)
    n = int(RATE * 0.5)
    x = lowpass(rng.uniform(-1, 1, n), 0.35) * decay(n, 0.12)
    x += 0.6 * np.sin(2 * np.pi * phase(70 * np.exp(-np.arange(n) / (RATE * 0.2)), n)) * decay(n, 0.1)
    return to8(norm(x) * 0.95)


def sweep_sfx(f0, f1, sec, shape=square, rate=RATE):
    n = int(rate * sec)
    f = np.linspace(f0, f1, n)
    x = shape(phase(f, n, rate)) * np.sqrt(np.maximum(0, 1 - np.arange(n) / n)) * attack(n, 0.003, rate)
    return to8(x * 0.7)


def static_loop():
    """Radio static between stations: hiss with crackles (loops cleanly)."""
    rng = np.random.default_rng(11)
    n = int(RATE * 0.35)
    hiss = rng.uniform(-1, 1, n)
    hiss = 0.6 * hiss + 0.4 * lowpass(hiss, 0.3)
    for _ in range(18):                         # crackles
        p = rng.integers(0, n - 60)
        hiss[p:p + 40] += rng.uniform(-2, 2) * decay(40, 0.0008)
    hiss *= 1 + 0.15 * np.sin(2 * np.pi * 50 * np.arange(n) / RATE)   # mains hum ripple
    return to8(norm(hiss) * 0.7)


def click_sfx():
    n = int(RATE * 0.025)
    x = np.sin(2 * np.pi * phase(1800, n)) * decay(n, 0.002)
    x[:6] += 0.8
    return to8(norm(x) * 0.8)


def gear_sfx():
    """Gear change: a metallic clunk."""
    rng = np.random.default_rng(12)
    n = int(RATE * 0.12)
    x = lowpass(rng.uniform(-1, 1, n), 0.5) * decay(n, 0.01)
    x += 0.6 * np.sin(2 * np.pi * phase(320, n)) * decay(n, 0.03)
    return to8(norm(x) * 0.9)


def squeal_loop():
    """Tyre squeal: a rough, wavering screech (looped)."""
    rng = np.random.default_rng(13)
    n = 1200
    f = 1100 + 60 * np.sin(2 * np.pi * np.arange(n) / n * 3)
    x = tri(phase(f, n)) + 0.6 * square(phase(f * 1.5, n), 0.3)
    x += 0.5 * rng.uniform(-1, 1, n)
    return to8(norm(lowpass(x, 0.6)) * 0.7)


def jingle(notes, step, rate=JRATE, wave="square", tail=0.25):
    """A short tune: [(MIDI note or None, length in steps)], step seconds each."""
    parts = []
    for m, ln in notes:
        n = int(rate * step * ln)
        if m is None:
            parts.append(np.zeros(n))
            continue
        f = 440 * 2 ** ((m - 69) / 12)
        ph = phase(f, n, rate)
        x = (square(ph, 0.25) if wave == "square" else tri(ph)) * 0.6 + 0.4 * np.sin(2 * np.pi * ph * 2)
        env = attack(n, 0.004, rate) * np.exp(-np.arange(n) / (rate * step * ln * 0.8))
        parts.append(x * env)
    x = np.concatenate(parts + [np.zeros(int(rate * tail))])
    return to8(norm(x) * 0.8)


def effects():
    """The shared effect samples 5-17 (index = sample number)."""
    c = lambda m: midi(m)
    fx = {
        5: Smp("engine", engine_loop(), 64, "all"),
        6: Smp("crash", crash_sfx()),
        7: Smp("boost", sweep_sfx(250, 1300, 0.3)),
        8: Smp("beep", sweep_sfx(880, 880, 0.14)),
        9: Smp("go", sweep_sfx(1760, 1760, 0.35)),
        10: Smp("static", static_loop(), 64, "all"),
        11: Smp("click", click_sfx()),
        12: Smp("gear", gear_sfx()),
        13: Smp("squeal", squeal_loop(), 64, "all"),
        14: Smp("checkpoint", jingle([(c("C5"), 1), (c("E5"), 1), (c("G5"), 1), (c("C6"), 3)], 0.09, tail=0.1)),
        15: Smp("goal", jingle([(c("G4"), 1), (c("C5"), 1), (c("E5"), 1), (c("G5"), 2), (c("E5"), 1),
                                (c("G5"), 4), (None, 1), (c("A5"), 1), (c("B5"), 1), (c("C6"), 6)], 0.085, tail=0.1)),
        16: Smp("gameover", jingle([(c("G4"), 2), (c("F#4"), 2), (c("F4"), 2), (c("E4"), 6)], 0.12, wave="tri", tail=0.1)),
    }
    return fx


# ---------------------------------------------------------------- composing

QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11),
        "m7": (0, 3, 7, 10), "sus": (0, 5, 7)}


def chord(sym):
    """'F#m7' -> (root pitch class, intervals)."""
    r = sym[:2] if len(sym) > 1 and sym[1] in "#b" else sym[:1]
    q = sym[len(r):]
    return NAMES.index(FLATS.get(r, r)), QUAL[q]


def tokens(s):
    """'E5:4 r:2 ...' -> [(midi or None, steps)]."""
    out = []
    for tok in s.split():
        n, d = tok.split(":")
        out.append((None if n == "r" else midi(n), int(d)))
    return out


class Song:
    """A tune built bar by bar: 16 rows (16th notes) per bar, 4 channels."""

    def __init__(self, title, speed, insts):
        self.title, self.speed = title, speed
        self.insts = insts                 # name -> (sample number, Smp)
        self.bars = []                     # each: 16 rows x 4 cells

    def new_bars(self, n):
        first = len(self.bars)
        for _ in range(n):
            self.bars.append([[None] * 4 for _ in range(16)])
        return first

    def put(self, bar, step, ch, inst, note=None, vol=None, fx=0, arg=0, keep=False):
        """One note. note = MIDI (None for a drum); vol 0-64."""
        bar += step // 16
        step %= 16
        if bar >= len(self.bars):
            return
        if keep and self.bars[bar][step][ch] is not None:
            return
        num, s = self.insts[inst]
        if note is None:
            idx = DRUM_IDX
        else:
            idx = note - s.base
            while idx < 0:
                idx += 12
            while idx > 35:
                idx -= 12
        if vol is not None:
            fx, arg = 0xC, vol
        self.bars[bar][step][ch] = (num, PERIODS[idx], fx, arg)

    def cut(self, bar, step, ch):
        """Silence a sustained note (volume 0) if nothing starts there."""
        bar += step // 16
        step %= 16
        if bar < len(self.bars) and self.bars[bar][step][ch] is None:
            self.bars[bar][step][ch] = (0, 0, 0xC, 0)

    # ---- parts

    def melody(self, first, ch, inst, text, vol=48, sustain=False, tremolo=False, echo=None):
        step = 0
        for m, d in tokens(text):
            if m is not None:
                if tremolo:
                    for k in range(d):
                        self.put(first, step + k, ch, inst, m, vol if k % 2 == 0 else vol * 2 // 3)
                else:
                    self.put(first, step, ch, inst, m, vol)
                    if sustain:
                        self.cut(first, step + d, ch)
                if echo is not None and d >= 3:
                    self.put(first, step + 2, echo[0], inst, m, echo[1], keep=True)
            step += d
        return step

    def bass(self, first, chords, pattern, inst, vol=56, octave=2):
        """pattern tokens per bar: R O 3 5 6 b7 (chord degrees) or r, with :steps."""
        for b, sym in enumerate(chords):
            root, q = chord(sym)
            r0 = 12 * (octave + 1) + root
            step = 0
            for tok in pattern.split():
                deg, d = tok.split(":")
                d = int(d)
                if deg != "r":
                    iv = {"R": 0, "O": 12, "3": q[1], "5": 7, "6": 9, "b7": 10, "4": 5, "2": 2}[deg]
                    self.put(first + b, step, 1, inst, r0 + iv, vol)
                step += d

    def drums(self, first, nbars, ch, lanes):
        """lanes: [(inst, 16-char pattern, vol)]; 'x' hit, 'o' soft hit; the
        first lane wins a step."""
        for b in range(nbars):
            for s in range(16):
                for inst, pat, vol in lanes:
                    c = pat[s % len(pat)]
                    if c in "xo":
                        self.put(first + b, s, ch, inst, None, vol if c == "x" else vol // 2, keep=True)
                        break

    def stabs(self, first, chords, pattern, inst, vol=36, ch=3, octave=4, arp=True):
        """Chord stabs on a 16-step pattern: the root with an arpeggio of the
        chord's third and fifth (one channel plays the whole chord)."""
        for b, sym in enumerate(chords):
            root, q = chord(sym)
            m = 12 * (octave + 1) + root
            for s, c in enumerate(pattern):
                if c in "xo":
                    v = vol if c == "x" else vol * 2 // 3
                    if arp:
                        # the effect slot holds the arpeggio: the volume is the sample's
                        self.put(first + b, s, ch, inst, m, None, 0x0, (q[1] << 4) | q[2])
                    else:
                        self.put(first + b, s, ch, inst, m, v)

    def broken(self, first, chords, ch, inst, order, vol=34, octave=4):
        """A broken chord on 8ths: order = chord-tone indexes (0 root, 1 third,
        2 fifth, 3 seventh, +4 an octave up)."""
        for b, sym in enumerate(chords):
            root, q = chord(sym)
            m = 12 * (octave + 1) + root
            for k, o in enumerate(order):
                iv = q[o % 4 if o % 4 < len(q) else 0] + 12 * (o // 4)
                self.put(first + b, k * 2, ch, inst, m + iv, vol if k % 4 == 0 else vol - 6)

    # ---- output

    def patterns(self):
        """Bars to 64-row patterns (4 bars), identical patterns shared."""
        rows = [r for bar in self.bars for r in bar]
        while len(rows) % 64:
            rows.append([None] * 4)
        # the song speed goes in the first row, in a free effect slot
        r0 = rows[0]
        free = [c for c in (3, 2, 1, 0) if r0[c] is None or r0[c][2:] == (0, 0)]
        c = free[0] if free else 0
        smp, per = (r0[c] or (0, 0, 0, 0))[:2]
        r0[c] = (smp, per, 0xF, self.speed)
        pats, order = [], []
        for p in range(0, len(rows), 64):
            data = bytearray()
            for i, r in enumerate(rows[p:p + 64]):
                for c, cellv in enumerate(r):
                    smp, per, fx, arg = cellv if cellv else (0, 0, 0, 0)
                    data += bytes([(smp & 0xF0) | (per >> 8), per & 0xFF, ((smp & 0x0F) << 4) | fx, arg])
            data = bytes(data)
            if data in pats:
                order.append(pats.index(data))
            else:
                pats.append(data)
                order.append(len(pats) - 1)
        return pats, order


def write_mod(path, title, smps, pats, order):
    out = bytearray(title.encode()[:20].ljust(20, b"\0"))
    datas = []
    for i in range(1, 32):
        s = smps.get(i)
        if s is None:
            out += b"\0" * 22 + struct.pack(">HBBHH", 0, 0, 0, 0, 1)
            datas.append(b"")
            continue
        words = len(s.data) // 2
        if s.loop == "all":
            rs, rl = 0, words
        elif s.loop:
            rs, rl = s.loop[0] // 2, s.loop[1] // 2
        else:
            rs, rl = 0, 1
        out += s.name.encode()[:22].ljust(22, b"\0") + struct.pack(">HBBHH", words, 0, s.vol, rs, rl)
        datas.append(s.data)
    out += bytes([len(order), 127]) + bytes(order).ljust(128, b"\0") + b"M.K."
    for p in pats:
        out += p
    for d in datas:
        out += d
    with open(path, "wb") as f:
        f.write(out)
    return len(out)


# ---------------------------------------------------------------- the stations

def kit(*names):
    """Drum samples by name."""
    make = {
        "kick": lambda: Smp("kick", to8(kick()), 64),
        "softkick": lambda: Smp("softkick", to8(kick(0.5) * 0.8), 64),
        "snare": lambda: Smp("snare", to8(snare()), 56),
        "rocksnare": lambda: Smp("rocksnare", to8(snare(7, 170, 0.85, 0.26)), 60),
        "clap": lambda: Smp("clap", to8(clap()), 56),
        "chh": lambda: Smp("hat", to8(hat()), 40),
        "ohh": lambda: Smp("openhat", to8(hat(True)), 36),
        "shaker": lambda: Smp("shaker", to8(shaker()), 40),
        "conga": lambda: Smp("conga", to8(conga(330)), 50),
        "congalo": lambda: Smp("congalo", to8(conga(220)), 50),
        "clave": lambda: Smp("clave", to8(clave()), 44),
        "rim": lambda: Smp("rim", to8(snare(14, 400, 0.4, 0.07)), 44),
        "tom": lambda: Smp("tom", to8(tom(140)), 56),
    }
    return {n: make[n]() for n in names}


def assign(parts):
    """name -> (sample number, Smp): slots 1-4, then 18-31."""
    slots = [1, 2, 3, 4] + list(range(18, 32))
    out = {}
    for (name, s), num in zip(parts.items(), slots):
        out[name] = (num, s)
    return out


def station1():
    """WAVE FM - synth-pop in D major, 125 BPM."""
    parts = kit("kick", "clap", "chh")
    parts["bass"] = Smp("synthbass", to8(synth_bass()), 60, None, pitched(64))
    parts["lead"] = looped("lead", 32, lambda p: 0.7 * square(p, 0.5) + 0.3 * saw(p * 2), 48)
    parts["pluck"] = Smp("pluck", to8(pluck_synth()), 40, None, pitched(32))
    s = Song("wave fm", 6, assign(parts))
    intro = ["D", "A", "Bm", "G"]
    a = ["D", "A", "Bm", "G", "D", "A", "G", "A"]
    b = ["Bm", "G", "D", "A", "Bm", "G", "E", "A"]
    mel_a = ("F#5:4 E5:2 D5:2 A4:4 D5:4  E5:6 C#5:2 A4:8  D5:4 F#5:4 B5:4 A5:2 F#5:2  G5:6 F#5:2 E5:4 D5:4 "
             "F#5:4 E5:2 D5:2 A4:4 D5:2 E5:2  E5:4 A5:4 G5:2 F#5:2 E5:4  D5:4 B4:4 D5:4 G5:4  F#5:4 E5:4 C#5:4 A4:4")
    mel_b = ("r:2 B4:2 D5:2 F#5:4 E5:2 D5:4  B4:4 D5:2 G5:6 F#5:4  F#5:2 A5:6 F#5:4 E5:4  E5:2 C#5:2 E5:4 A5:8 "
             "B5:4 A5:2 F#5:2 D5:4 B4:4  D5:4 G5:4 B5:6 A5:2  G#5:4 B5:4 E5:4 G#5:4  A5:8 r:4 E5:2 F#5:2")
    bass = "R:2 O:2 R:2 O:2 R:2 O:2 R:2 O:2"
    drum = [("kick", "x.......x.x.....", 64), ("clap", "....x.......x...", 52), ("chh", "..x...x.......x.", 36)]
    stab = "x..x..x...x..x.."
    f = s.new_bars(4)
    s.drums(f, 4, 0, drum[:1] + drum[2:])
    s.bass(f, intro, bass, "bass")
    s.stabs(f, intro, stab, "pluck", octave=4)
    for sec_chords, mel in ((a, mel_a), (b, mel_b), (a, mel_a), (b, mel_b)):
        f = s.new_bars(8)
        s.drums(f, 8, 0, drum)
        s.bass(f, sec_chords, bass, "bass")
        s.stabs(f, sec_chords, stab, "pluck", octave=4)
        s.melody(f, 2, "lead", mel, 44, sustain=True)
    return s


def station2():
    """FUNK 92 - slow funk in E minor, 94 BPM."""
    parts = kit("kick", "snare", "chh", "ohh")
    parts["bass"] = Smp("slapbass", to8(slap_bass()), 62, None, pitched(64))
    parts["clav"] = Smp("clav", to8(clav()), 44, None, pitched(32))
    parts["brass"] = Smp("brass", to8(brass()), 50, None, pitched(32))
    s = Song("funk 92", 8, assign(parts))
    em = ("E2:1 r:1 E3:1 r:1 r:2 E2:1 G2:1 r:2 A2:1 B2:1 D3:2 E3:2")
    a7 = ("A2:1 r:1 A3:1 r:1 r:2 A2:1 C#3:1 r:2 E3:1 G3:1 A3:2 G3:2")
    clav_em = "r:2 D5:1 E5:1 r:2 B4:1 D5:1 r:3 G4:1 A4:1 B4:1 r:2"
    clav_a7 = "r:2 C#5:1 E5:1 r:2 G4:1 A4:1 r:3 E5:1 G5:1 E5:1 r:2"
    horns = "E5:3 G5:3 B5:2 A5:4 G5:4  F#5:6 D5:2 A4:4 B4:4  C5:3 E5:3 G5:2 E5:4 C5:4  D#5:4 F#5:4 A5:4 B5:4"
    drum = [("kick", "x......x..x.....", 64), ("snare", "....x.......x..o", 56)]
    hats = [("ohh", "..............x.", 30), ("chh", "xoxoxoxoxoxoxo.o", 36)]

    def vamp(n, with_clav):
        f = s.new_bars(n)
        s.drums(f, n, 0, drum)
        s.drums(f, n, 3, hats)
        for b in range(n):
            s.melody(f + b, 1, "bass", em if b % 2 == 0 else a7, 60)
            if with_clav:
                s.melody(f + b, 2, "clav", clav_em if b % 2 == 0 else clav_a7, 46)

    vamp(4, False)
    for _ in range(2):
        vamp(8, True)
        f = s.new_bars(8)
        s.drums(f, 8, 0, drum)
        s.drums(f, 8, 3, hats)
        bch = ["Cmaj7", "Bm7", "Am7", "B7"] * 2
        s.bass(f, bch, "R:2 r:1 R:1 O:2 r:2 5:1 r:1 R:2 b7:2 O:2", "bass", 58)
        s.melody(f, 2, "brass", horns + "  " + horns, 50)
    return s


def station3():
    """SURF 97 - surf rock in E, 150 BPM."""
    parts = kit("kick", "rocksnare", "ohh", "tom")
    parts["bass"] = Smp("walkbass", to8(walk_bass()), 58, None, pitched(64))
    parts["guitar"] = Smp("surfgtr", to8(surf_guitar()), 52, None, pitched(32))
    s = Song("surf 97", 5, assign(parts))
    ch = ["E", "E", "A", "E", "B", "A", "E", "B"]
    lead = ("E4:4 G4:4 B4:4 E5:4  D5:2 E5:2 D5:2 B4:2 G4:8  A4:4 C#5:4 E5:4 A5:4  G5:4 E5:4 B4:4 G4:4 "
            "F#5:4 D#5:4 B4:4 F#4:4  E5:4 C#5:4 A4:8  B4:2 E5:2 G5:2 B5:2 G5:2 E5:2 B4:4  B4:8 D#5:4 F#5:4")
    drum = [("kick", "x.....x.x.......", 64), ("rocksnare", "....x.......x...", 58)]
    ride = [("ohh", "x.x.x.x.x.x.x.x.", 26)]
    boogie = "R:2 3:2 5:2 6:2 b7:2 6:2 5:2 3:2"

    def riff(f, chords):
        for b, sym in enumerate(chords):
            root, _ = chord(sym)
            r = 48 + root                                  # E3, A3, B3
            notes = [(r, 2), (r, 2), (r + 3, 2), (r, 2), (r + 5, 2), (r + 3, 2), (r, 4)]
            step = 0
            for m, d in notes:
                s.put(f + b, step, 2, "guitar", m, 54)
                step += d

    f = s.new_bars(4)                                   # intro: drum roll and the riff
    s.drums(f, 4, 0, drum)
    s.drums(f + 3, 1, 0, [("tom", "x.x.x.x.xxxxxxxx", 56)])
    s.drums(f, 4, 3, ride)
    riff(f, ["E", "E", "E", "E"])
    for _ in range(2):
        f = s.new_bars(8)
        s.drums(f, 8, 0, drum)
        s.drums(f, 8, 3, ride)
        s.bass(f, ch, boogie, "bass")
        s.melody(f, 2, "guitar", lead, 50, tremolo=True)
        f = s.new_bars(8)
        s.drums(f, 8, 0, drum)
        s.drums(f, 8, 3, ride)
        s.bass(f, ch, boogie, "bass")
        riff(f, ch)
    return s


def station4():
    """SOL Y MAR - a beach groove in F major, 107 BPM."""
    parts = kit("kick", "conga", "congalo", "clave", "shaker")
    parts["bass"] = Smp("bass", to8(round_bass(64, 0.5)), 60, None, pitched(64))
    parts["steel"] = Smp("steeldrum", to8(steel_drum()), 52, None, pitched(16))
    parts["marimba"] = Smp("marimba", to8(marimba()), 40, None, pitched(32))
    s = Song("sol y mar", 7, assign(parts))
    a = ["F", "C7", "Bb", "C", "F", "C7", "Bb", "C"]
    b = ["Dm", "Bb", "F", "C", "Dm", "Bb", "F", "C"]
    mel_a = ("C5:2 F5:2 A5:3 G5:1 F5:2 A5:2 C6:4  E5:2 G5:2 C6:3 Bb5:1 A5:2 G5:2 E5:4 "
             "D5:2 F5:2 Bb5:3 A5:1 G5:2 F5:2 D5:4  E5:3 F5:1 G5:4 r:4 C5:4 "
             "A5:2 G5:2 F5:2 A5:2 C6:4 A5:4  G5:2 F5:2 E5:2 G5:2 C6:4 G5:4 "
             "F5:2 D5:2 Bb4:2 D5:2 F5:3 G5:1 A5:4  G5:4 E5:4 F5:8")
    mel_b = ("D5:3 E5:1 F5:4 A5:4 F5:4  D5:3 F5:1 Bb5:4 A5:2 G5:2 F5:4  C5:3 F5:1 A5:4 G5:2 F5:2 C5:4 "
             "E5:2 G5:2 C6:4 Bb5:4 G5:4  A5:4 F5:2 D5:2 E5:2 F5:2 A5:4  Bb5:4 A5:2 G5:2 F5:4 D5:4 "
             "C6:3 A5:1 F5:4 A5:2 C6:2 A5:4  G5:4 Bb5:4 C6:4 E5:4")
    perc = [("kick", "x...x...x...x...", 60), ("conga", "..x...x.....x...", 44), ("congalo", ".......x.x....x.", 44)]
    clave = [("clave", "x..x..x...x.x...", 40), ("shaker", "..o.o...o.o..o.o", 36)]
    bass = "R:4 r:2 R:1 5:1 R:4 6:2 5:2"
    f = s.new_bars(4)
    s.drums(f, 4, 0, perc)
    s.drums(f, 4, 3, clave)
    s.bass(f, ["F", "C7", "Bb", "C"], bass, "bass")
    s.broken(f, ["F", "C7", "Bb", "C"], 2, "marimba", [0, 1, 2, 4, 2, 1, 2, 1], 38)
    for chs, mel in ((a, mel_a), (b, mel_b), (a, mel_a)):
        f = s.new_bars(8)
        s.drums(f, 8, 0, perc)
        s.drums(f, 8, 3, clave)
        s.bass(f, chs, bass, "bass")
        s.melody(f, 2, "steel", mel, 52)
    return s


def station5():
    """CRUISE 106 - a slow coastal cruise in C major, 83 BPM."""
    parts = kit("softkick", "rim", "shaker")
    parts["bass"] = Smp("roundbass", to8(round_bass()), 60, None, pitched(64))
    parts["ep"] = Smp("epiano", to8(epiano()), 44, None, pitched(32))
    parts["flute"] = looped("softlead", 32, lambda p: np.sin(2 * np.pi * p) + 0.2 * tri(p * 2), 46, 0.06)
    s = Song("cruise 106", 9, assign(parts))
    a = ["Cmaj7", "Am7", "Fmaj7", "G", "Cmaj7", "Am7", "Fmaj7", "G"]
    b = ["Dm7", "Em7", "Fmaj7", "G", "Dm7", "Em7", "Fmaj7", "G7"]
    mel_a = ("E5:6 D5:2 C5:4 G4:4  A4:6 C5:2 E5:8  F5:6 E5:2 C5:4 A4:4  B4:6 C5:2 D5:8 "
             "E5:4 G5:4 B5:4 G5:4  A5:6 G5:2 E5:8  F5:4 A5:4 G5:2 F5:2 E5:4  D5:8 r:8")
    mel_b = ("F5:4 E5:2 D5:2 A4:8  G5:4 F5:2 E5:2 B4:8  A5:4 G5:2 F5:2 C5:4 E5:4  D5:12 r:4 "
             "A5:4 F5:4 D5:4 F5:4  G5:4 E5:4 B4:4 E5:4  A5:6 G5:2 F5:4 E5:4  D5:4 B4:4 G4:4 D5:4")
    drum = [("softkick", "x.........x.....", 56), ("rim", "....x.......x...", 40)]
    shk = [("shaker", "..x...x...x...x.", 30)]
    bass = "R:6 R:2 5:4 O:2 5:2"
    epo = [0, 2, 3, 6, 4, 2, 3, 2]

    def section(chs, mel):
        f = s.new_bars(8)
        s.drums(f, 8, 0, drum)
        s.bass(f, chs, bass, "bass")
        s.broken(f, chs, 3, "ep", epo, 36)
        if mel:
            s.melody(f, 2, "flute", mel, 44, sustain=True)

    f = s.new_bars(4)
    s.drums(f, 4, 0, drum)
    s.bass(f, a[:4], bass, "bass")
    s.broken(f, a[:4], 3, "ep", epo, 36)
    section(a, mel_a)
    section(b, mel_b)
    section(a, mel_a)
    return s


STATIONS = [station1, station2, station3, station4, station5]


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "music")
    os.makedirs(out_dir, exist_ok=True)
    fx = effects()
    for k, make in enumerate(STATIONS, 1):
        song = make()
        smps = dict(fx)
        for num, smp in song.insts.values():
            smps[num] = smp
        pats, order = song.patterns()
        n = write_mod(os.path.join(out_dir, f"station{k}.mod"), song.title, smps, pats, order)
        secs = len(order) * 64 * song.speed / 50
        print(f"station{k}.mod  {song.title:12s} {n:6d} bytes, {len(pats)} patterns, {secs:.0f} s loop")
    silent = Song("sfx", 6, {})
    silent.new_bars(4)
    pats, order = silent.patterns()
    n = write_mod(os.path.join(out_dir, "sfx.mod"), "pacific run sfx", fx, pats, order)
    print(f"sfx.mod      {'(effects)':12s} {n:6d} bytes")


if __name__ == "__main__":
    main()
