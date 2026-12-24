"""The Tidewake night piece, its three locked layers, the sea outside and the three endings.
Original music in E dorian, 6/8, 50 dotted beats a minute, 32 bars = 76.8 s = 3,386,880 samples.

  base     bowed strings and a plucked lute. Complete on its own.
  melody   a small music box with a glass edge. The "lantern" figure: short, long, longer; leap up, step back.
  pulse    frame drum, fingers, seeds and a low string. Added when the board is contested.

Everything is mixed into circular buffers and circular reverb, so the last bar already rings into the first."""
import os
import subprocess
import sys
import tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *

EIGHTH = 0.4
BAR = 6 * EIGHTH
BARS = 32
LENGTH = int(round(BAR * BARS * SR))
SEA = 57.6
LEAD = 0.06
JOIN = 256
FFMPEG = "/opt/homebrew/bin/ffmpeg"

# Pad voicing low to high, then the root for the bass and the tones the lute may use.
CHORDS = {
    "Em9": (["E2", "B2", "G3", "D4", "F#4"], "E2", ["E3", "B3", "F#4", "G4", "D4", "B4"]),
    "A/E": (["E2", "A2", "E3", "C#4", "F#4"], "E2", ["E3", "A3", "E4", "C#4", "F#4", "A4"]),
    "Gmaj7": (["G2", "D3", "B3", "D4", "F#4"], "G2", ["G3", "D4", "F#4", "B3", "D4", "G4"]),
    "Bm7": (["B2", "F#3", "A3", "D4", "E4"], "B2", ["B2", "F#3", "D4", "A3", "E4", "F#4"]),
    "D69": (["D3", "A3", "B3", "E4", "F#4"], "D3", ["D3", "A3", "E4", "F#3", "B3", "A4"]),
    "Clyd": (["C3", "G3", "B3", "E4", "F#4"], "C3", ["C3", "G3", "E4", "B3", "F#4", "G4"]),
    "Bsus": (["B2", "F#3", "A3", "E4", "F#4"], "B2", ["B2", "F#3", "E4", "A3", "E4", "B4"]),
    "D/F#": (["F#2", "D3", "A3", "D4", "E4"], "F#2", ["F#3", "D4", "E4", "A3", "D4", "A4"]),
    "Em7": (["E2", "B2", "G3", "D4", "E4"], "E2", ["E3", "B3", "D4", "G3", "E4", "B4"]),
    "A9": (["A2", "E3", "C#4", "E4", "G4"], "A2", ["A2", "E3", "C#4", "G3", "E4", "B4"]),
    "G/B": (["B2", "G3", "B3", "D4", "G4"], "B2", ["B2", "G3", "D4", "B3", "G4", "D4"]),
    "Am9": (["A2", "E3", "G3", "C4", "E4"], "A2", ["A2", "E3", "C4", "G3", "E4", "B4"]),
}
FORM = [("Em9", 2), ("A/E", 2), ("Gmaj7", 2), ("Bm7", 1), ("D69", 1),
        ("Em9", 2), ("A/E", 2), ("Clyd", 2), ("Bm7", 1), ("Bsus", 1),
        ("Gmaj7", 1), ("D/F#", 1), ("Em7", 1), ("A9", 1), ("Clyd", 1), ("G/B", 1), ("Am9", 1), ("Bm7", 1),
        ("Em9", 2), ("A/E", 2), ("Gmaj7", 1), ("D/F#", 1), ("Em9", 2)]
# One list per bar: (note or None, length in eighths).
TUNE = [
    [("B4", 1), ("F#5", 2), ("E5", 3)], [(None, 3), ("D5", 1), ("E5", 2)], [("C#5", 4), ("B4", 1), ("A4", 1)], [("E5", 6)],
    [("D5", 1), ("B5", 2), ("A5", 3)], [(None, 2), ("F#5", 1), ("G5", 1), ("F#5", 2)], [("D5", 3), ("F#5", 3)], [("E5", 4), (None, 2)],
    [("B4", 1), ("F#5", 2), ("E5", 3)], [(None, 3), ("G5", 1), ("A5", 2)], [("B5", 1), ("C#6", 2), ("A5", 3)], [(None, 3), ("E5", 1), ("F#5", 2)],
    [("B5", 4), ("F#5", 2)], [("G5", 1), ("F#5", 2), ("E5", 3)], [("D5", 3), ("F#5", 3)], [("B4", 5), (None, 1)],
    [("D6", 3), ("B5", 2), ("A5", 1)], [("A5", 4), ("F#5", 2)], [("G5", 1), ("E6", 2), ("D6", 3)], [("C#6", 3), ("A5", 3)],
    [("B5", 1), ("G5", 1), ("F#5", 1), ("E5", 3)], [("D5", 1), ("B5", 2), ("G5", 3)], [("C5", 1), ("B5", 2), ("A5", 3)], [("F#5", 4), ("D5", 2)],
    [("B4", 1), ("F#5", 2), ("E5", 3)], [(None, 3), ("D5", 1), ("E5", 2)], [("C#5", 1), ("A5", 2), ("F#5", 3)], [("E5", 6)],
    [("D5", 1), ("B5", 2), ("A5", 3)], [("F#5", 1), ("G5", 1), ("F#5", 2), ("D5", 2)], [("E5", 6)], [(None, 6)],
]


def bars():
    """(first bar, bars, chord) in order."""
    at = 0
    for name, n in FORM:
        yield at, n, name
        at += n


def silence():
    return np.zeros((LENGTH, 2))


# ------------------------------------------------------------------ instruments

def body(x):
    """The wooden box of the lute: a few broad resonances added to the bare string."""
    return 0.62 * x + filt(x, res=[(118, 5, 0.5), (232, 6, 0.42), (410, 6, 0.30), (690, 5, 0.2), (1250, 3, 0.14), (2300, 2.5, 0.07)])


def lute(r, name, d, vel):
    f = note(name)
    x = body(pluck(f, d, r, np.interp(f, [80, 500], [3.4, 1.9]), 0.36 + 0.34 * vel, r.uniform(0.16, 0.24), 0.4))
    n = len(x)
    # Fingertip on the string just before it speaks.
    x += np.pad(filt(r.standard_normal(700), hp=600, lp=3200) * np.hanning(700) * 0.018, (0, n - 700))
    return x * vel


def bow_table(slope, top):
    """One cycle of a bowed string, 4096 points, rounded off for a felt-muted section."""
    x = np.arange(4097) / 4096
    y = np.zeros(4097)
    for k in range(1, top + 1):
        y += np.sin(TAU * k * x + 0.6 * k * k * 0.02) / k ** slope * (0.7 + 0.3 * np.cos(k * 1.9))
    return y


def bowed(r, name, d, attack, release):
    """Five players a few cents apart, spread across the room, each with a slow uneven vibrato."""
    f = note(name)
    t = secs(d)
    n = len(t)
    out = np.zeros((n, 2))
    grid = np.arange(4097) / 4096
    top = int(min(16, 3600 / f))
    dark, light = bow_table(2.1, max(2, top // 3)), bow_table(1.25, top)
    env = np.clip(t / attack, 0, 1) * np.clip((d - t) / release, 0, 1)
    env = np.sin(env * np.pi / 2) ** 2
    for k in range(5):
        cents = [-7, -3, 0.5, 4, 7.5][k] + r.uniform(-1, 1)
        wob = 0.0016 * np.sin(TAU * r.uniform(4.2, 5.4) * t + r.uniform(0, 6)) * np.clip(t / 1.6 - 0.4, 0, 1)
        wander = np.interp(t, np.linspace(0, d, 9), r.normal(0, 0.0007, 9))
        ph = (np.cumsum(f * 2 ** (cents / 1200) * (1 + wob + wander)) / SR + r.random()) % 1.0
        lean = np.interp(t, np.linspace(0, d, 7), r.uniform(0.35, 1.0, 7)) * env
        y = np.interp(ph, grid, dark) * (1 - 0.5 * lean) + np.interp(ph, grid, light) * 0.5 * lean
        a = (r.uniform(-0.15, 0.15) + [-0.7, 0.45, 0, -0.4, 0.7][k] + 1) * np.pi / 4
        out += y[:, None] * np.array([np.cos(a), np.sin(a)])
    hair = filt(r.standard_normal((n, 2)), hp=f * 2, lp=2600) * 0.018
    return (out / 5 + hair) * env[:, None]


def box(r, name, d, vel):
    """Music box tine with a wet-glass edge that blooms under longer notes."""
    f = note(name)
    d_ring = min(4.5, d + 2.6)
    q = np.interp(f, [400, 1300], [3.6, 2.2])
    x = modes(d_ring, [f, f + 0.45, f * 2.003, f * 3.01, f * 6.27, f * 9.1],
              [1, 0.32, 0.2 + 0.14 * vel, 0.10, 0.22 * vel, 0.09 * vel], [q, q * 0.9, q * 0.5, q * 0.3, 0.42, 0.16], 0.0006)
    x = contact(x, 0.22)
    n = len(x)
    pin = wood(0.05, 1900, r, 0.4, 0.4) * 0.05
    x[:len(pin)] += pin
    if d > 0.7:
        t = np.arange(n) / SR
        bloom = np.sin(np.clip(t / (d * 0.55), 0, 1) * np.pi / 2) ** 2 * np.clip((d_ring - t) / (d_ring - d * 0.8), 0, 1) ** 2
        trem = 1 + 0.18 * np.sin(TAU * 4.6 * t + r.uniform(0, 6))
        x += (np.sin(TAU * f * t) + 0.28 * np.sin(TAU * f * 2 * t) + 0.12 * np.sin(TAU * f * 3 * t)) * bloom * trem * 0.10
    fade = int(SR * 0.3)
    x[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade)) ** 2
    return x * vel


def frame_drum(r, vel, low=True):
    """A hand on goatskin: soft contact, membrane partials, a little skin noise."""
    d = 1.1 if low else 0.45
    t = secs(d)
    p = (82 if low else 128) * r.uniform(0.99, 1.01)
    bend = 1 + 0.12 * vel * np.exp(-t / 0.05)
    x = np.zeros(len(t))
    for k, a, q in [(1, 1, 0.75), (1.594, 0.6, 0.42), (2.136, 0.42, 0.3), (2.653, 0.28, 0.22), (3.6, 0.16, 0.14)]:
        x += a * np.sin(TAU * np.cumsum(p * k * bend) / SR) * np.exp(-6.908 * t / (q if low else q * 0.4))
    x = contact(x, 6 if low else 3)
    x += filt(r.standard_normal(len(t)), hp=250, lp=1400) * strike_env(d, 0.003, 0.09) * 0.16
    return x * vel


def finger(r, vel):
    """Fingertip near the rim."""
    d = 0.22
    x = contact(modes(d, np.array([305, 505, 742, 1110, 1630]) * r.uniform(0.97, 1.03), [0.8, 0.8, 0.6, 0.4, 0.2], [0.09, 0.07, 0.05, 0.04, 0.03]), 0.8)
    x += filt(r.standard_normal(len(x)), hp=1200, lp=5000) * strike_env(d, 0.0006, 0.03) * 0.2
    return x * vel


def seeds(r, vel, d=0.13):
    """A pod of seeds: grains inside a soft push."""
    e = curve(d, [(0, 0), (d * 0.45, 1), (d, 0)], 1.5)
    x = grains(d, 5200 * e, r, 1.5)
    x = filt(x, res=[(4300, 2.5, 1), (6900, 3, 0.7)], lp=9500)
    return x / (np.std(x) + 1e-9) * vel * 0.2 * (0.4 + 0.6 * e)


def deep(r, name, d, vel):
    """Low gut string, thumb close to the neck, damped by the palm."""
    f = note(name)
    x = pluck(f, d + 0.25, r, 1.5, 0.22, 0.3, 0.25)
    t = np.arange(len(x)) / SR
    x = body(x) + 0.35 * np.sin(TAU * 2 * f * t) * np.exp(-t * 5) * (1 - np.exp(-t / 0.004))
    x *= np.clip((d + 0.22 - t) / 0.2, 0, 1) ** 2
    return x * vel


# ------------------------------------------------------------------ layers

def layer_base():
    r = rng_for("base")
    pad, strings = silence(), silence()
    for at, n, name in bars():
        d = n * BAR
        for k, p in enumerate(CHORDS[name][0]):
            g = [0.50, 0.52, 0.44, 0.36, 0.28][k] * [0.8, 0.95, 1.15, 0.85][at // 8]
            place_loop(pad, bowed(r, p, d + 1.5, 1.35, 1.5), at * BAR - 0.55, g)
    # Four ways to break a chord over one bar, never the same one twice running.
    shapes = [
        [(0, 0, 0.9), (2, 1, 0.5), (3, 2, 0.65), (5, 3, 0.45)],
        [(0, 0, 0.8), (1, 3, 0.4), (3, 4, 0.6), (4, 2, 0.42)],
        [(1, 1, 0.55), (2, 3, 0.45), (4, 2, 0.6)],
        [(0, 0, 0.85), (3, 1, 0.5), (4, 3, 0.45), (5, 5, 0.5)],
    ]
    last = -1
    for at, n, name in bars():
        tones = CHORDS[name][2]
        for b in range(n):
            pick = 0 if b == 0 and (at % 8) == 0 else int(r.choice([k for k in range(4) if k != last and not (b == 0 and k == 2)]))
            last = pick
            if at + b == BARS - 1:
                pick_list = [(0, 0, 0.6), (3, 1, 0.4)]
            else:
                pick_list = shapes[pick]
            for e, i, v in pick_list:
                when = (at + b) * BAR + e * EIGHTH + r.normal(0.004, 0.007)
                place_loop(strings, lute(r, tones[i], 3.4, v * r.uniform(0.88, 1.08)), when, 0.5, [-0.15, -0.3, 0.25, 0.05, 0.35, 0.4][i])
    pad = filt(pad, hp=62, lp=3200, bells=[(320, 0.9, -2.0), (190, 1.0, 1.0)], circular=True)
    strings = filt(strings, hp=80, bells=[(2400, 0.7, 4.0), (240, 0.9, -1.5)], circular=True)
    pad *= 0.075 / np.sqrt(np.mean(pad ** 2))
    strings *= 0.100 / np.sqrt(np.mean(strings ** 2))
    hall = room("hall", 3.0, 0.022, 4400, 0.03, 6, 0.045)
    return pad + strings + conv_loop(pad, hall) * 0.38 + conv_loop(strings, hall) * 0.42


def layer_melody():
    r = rng_for("melody")
    buf = silence()
    for b, line in enumerate(TUNE):
        at = 0
        for name, n in line:
            if name:
                accent = 0.95 if at == 0 else (0.8 if n >= 2 else 0.62)
                # The box runs down a hair before each long note, like a spring.
                lean = 0.012 if n >= 3 else 0.0
                place_loop(buf, box(r, name, n * EIGHTH, accent * r.uniform(0.92, 1.05)), b * BAR + at * EIGHTH + lean + r.normal(0, 0.004), 1.0, r.uniform(-0.12, 0.12))
            at += n
        assert at == 6, "bar %d has %d eighths" % (b + 1, at)
    echo = np.zeros_like(buf)
    for k, (g, p) in enumerate([(0.26, -0.45), (0.15, 0.6), (0.06, -0.3)]):
        far = filt(np.roll(buf, int((k + 1) * 3 * EIGHTH * SR), axis=0), lp=3000 - 700 * k, circular=True)
        place_loop(echo, far, 0, g, p)
    dry = filt(buf + echo, hp=180, circular=True)
    dry *= 0.07 / np.sqrt(np.mean(dry ** 2))
    return dry + conv_loop(dry, room("hall", 3.0, 0.022, 4400, 0.03, 6, 0.045)) * 0.55


def layer_pulse():
    r = rng_for("pulse")
    skin, low, air = silence(), silence(), silence()
    j = lambda: r.normal(0.002, 0.004)
    for at, n, name in bars():
        root = CHORDS[name][1]
        fifth = CHORDS[name][0][1] if name != "D69" else "A2"
        root = {"D3": "D2", "C3": "C2"}.get(root, root)
        for b in range(n):
            bar = at + b
            t0 = bar * BAR
            turn = bar % 8 == 7
            place_loop(skin, frame_drum(r, 0.95), t0 + j(), 0.9)
            place_loop(skin, frame_drum(r, 0.5), t0 + 5 * EIGHTH + j(), 0.7)
            place_loop(skin, frame_drum(r, 0.6, False), t0 + 3 * EIGHTH + j(), 0.8, 0.1)
            for e, v in ([(1.5, 0.22), (2, 0.42), (4, 0.36), (4.5, 0.2)] if bar % 2 == 0 else [(2, 0.4), (2.5, 0.2), (3.5, 0.24), (4, 0.42)]):
                place_loop(skin, finger(r, v * r.uniform(0.8, 1.1)), t0 + e * EIGHTH + j(), 0.8, r.uniform(0.15, 0.4))
            if turn:
                for k in range(6):
                    place_loop(skin, finger(r, 0.16 + 0.07 * k), t0 + (4.5 + k * 0.25) * EIGHTH + j(), 0.8, 0.35 - 0.12 * k)
            for e in range(6):
                place_loop(air, seeds(r, [0.55, 0.2, 0.32, 0.5, 0.2, 0.38][e] * r.uniform(0.85, 1.1)), t0 + e * EIGHTH - 0.05 + j(), 0.5, -0.4)
            # The low string breathes with the drum and walks on the last eighth.
            steps = [(0, root, 1.0, 1.7), (2, root, 0.5, 0.8), (3, root, 0.75, 1.5), (5, fifth, 0.55, 0.9)]
            for e, p, v, ln in steps:
                place_loop(low, deep(r, p, ln * EIGHTH, v * r.uniform(0.93, 1.05)), t0 + e * EIGHTH + j(), 0.8)
    low = filt(low, hp=48, bells=[(170, 0.8, 2.5), (700, 0.8, 2.0)], circular=True)
    skin = filt(skin, hp=52, bells=[(180, 0.9, 2.0)], circular=True)
    skin *= 0.075 / np.sqrt(np.mean(skin ** 2))
    low *= 0.065 / np.sqrt(np.mean(low ** 2))
    air *= 0.006 / np.sqrt(np.mean(air ** 2))
    dry = skin + low + air
    night = room("night", 1.5, 0.012, 4800, 0.012, 7, 0.03)
    return dry + conv_loop(filt(skin + air, hp=150, circular=True), night) * 0.26 + conv_loop(filt(low, hp=120, circular=True), night) * 0.1


# ------------------------------------------------------------------ the sea outside the cabin

def ambience():
    r = rng_for("sea")
    n = int(round(SEA * SR))
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    # Far surf: each swell is its own burst with a slow rise and a longer hiss back down the shingle.
    at = 0.0
    while at < SEA - 4:
        d = r.uniform(7.5, 10.5)
        s = secs(d)
        rise = r.uniform(0.32, 0.42) * d
        e = np.where(s < rise, np.sin(np.minimum(s / rise, 1) * np.pi / 2) ** 2.4, np.cos(np.clip((s - rise) / (d - rise), 0, 1) * np.pi / 2) ** 2.2)
        pan = r.uniform(-0.5, 0.5)
        gust = r.uniform(0.45, 1.15)
        for side in (-1, 1):
            c = curve(d, [(0, 170), (rise, r.uniform(330, 470)), (d, 240)])
            w = moving_band(r.standard_normal(len(s)), c, 2.6)
            h = moving_band(r.standard_normal(len(s)), curve(d, [(0, 1500), (rise + 0.5, 2700), (d, 1900)]), 1.6)
            late = np.roll(e, int(0.45 * SR)) * (s > 0.45)
            place_loop(out, w / np.std(w) * e + 0.10 * h / np.std(h) * late ** 1.6, at, 0.050 * gust, pan * 0.5 + 0.6 * side)
        at += d * r.uniform(0.56, 0.72)
    # Air round the hull, always there, wandering.
    for side in (-1, 1):
        g = drift(n, 0.16, r, True)
        low = filt(r.standard_normal(n), hp=110, lp=420, circular=True)
        whistle = moving_band(r.standard_normal(n), 640 * 2 ** (0.35 * drift(n, 0.12, r, True)), 0.5, circular=True)
        x = low / np.std(low) * (0.7 + 0.3 * g) + 0.22 * whistle / np.std(whistle) * np.clip(0.4 + 0.6 * g, 0, 2)
        place_loop(out, x, 0, 0.014, 0.8 * side)
    # The lamp: a faint close hiss with a flutter of flame.
    lamp = filt(r.standard_normal(n), hp=3000, lp=7500, circular=True)
    lamp *= (1 + 0.25 * drift(n, 7, r, True)) * (1 + 0.15 * drift(n, 0.4, r, True))
    place_loop(out, lamp / np.std(lamp), 0, 0.0022, 0.35)
    # Rope on a cleat: slips and catches, a slow run of ticks through a wooden post.
    for when, d, pitch, pan in [(9.3, 1.5, 1.0, -0.5), (27.8, 1.1, 1.13, 0.55), (31.1, 0.7, 1.08, 0.5), (46.4, 1.8, 0.93, -0.3)]:
        rate = curve(d, [(0, 14), (d * 0.35, 44), (d * 0.7, 30), (d, 9)]) * (1 + 0.12 * drift(int(round(d * SR)), 6, r))
        a = curve(d, [(0, 0), (d * 0.4, 1), (d * 0.75, 0.6), (d, 0)])
        ph = np.cumsum(rate) / SR
        c = blank(d + 0.3)
        for i in np.nonzero(np.diff(np.floor(ph)) > 0)[0]:
            g = pitch * (1 + 0.16 * a[i]) * r.uniform(0.985, 1.015)
            k = modes(0.12, np.array([268, 455, 790, 1240, 1900]) * g, [0.7, 1, 0.7, 0.35, 0.15], [0.07, 0.055, 0.035, 0.025, 0.015])
            place(c, contact(k, 0.7), i / SR, a[i] * r.uniform(0.6, 1.1))
        place_loop(out, in_room(c, "night", 0.5), when, 0.16, pan)
    return filt(out, hp=60, circular=True)


# ------------------------------------------------------------------ endings

def ending(r, d, pads, plucks, tune, drums=()):
    dry, wet = blank(d), blank(d)
    for names, at, ln, g in pads:
        for k, p in enumerate(names):
            place(dry, bowed(r, p, ln, min(0.7, ln * 0.3), ln * 0.55), at, g * 0.20 * [1, 0.9, 0.75, 0.6, 0.5, 0.45][k])
    for p, at, v, pan in plucks:
        place(dry, lute(r, p, 3.2, v), at, 0.34, pan)
    for p, at, ln, v in tune:
        place(dry, box(r, p, ln, v), at, 0.30, r.uniform(-0.1, 0.2))
    for at, v in drums:
        place(dry, frame_drum(r, v), at, 0.30)
    return in_room(dry, "hall", 0.42, d)


def stinger_victory():
    # The lantern figure climbs, then the minor third turns major: the light is lit.
    r = rng_for("victory")
    return ending(r, 7.2,
        [(["A2", "E3", "C#4", "E4", "F#4"], 0.0, 2.4, 0.9), (["E2", "B2", "E3", "G#3", "B3", "F#4"], 1.75, 4.8, 1.15)],
        [("A2", 0.0, 0.8, -0.2), ("E3", 0.2, 0.55, 0), ("C#4", 0.4, 0.55, 0.2), ("E4", 0.6, 0.6, 0.3), ("B3", 1.2, 0.5, -0.1), ("D4", 1.5, 0.5, 0.1),
         ("E2", 1.8, 1.0, -0.2), ("B2", 1.86, 0.8, -0.1), ("G#3", 1.93, 0.75, 0.05), ("E4", 2.0, 0.75, 0.2), ("F#4", 2.08, 0.7, 0.3), ("B4", 2.17, 0.7, 0.35)],
        [("B4", 0.0, 0.2, 0.75), ("F#5", 0.2, 0.4, 0.85), ("E5", 0.6, 0.6, 0.85), ("E5", 1.2, 0.2, 0.7), ("B5", 1.4, 0.4, 0.9), ("G#5", 1.8, 1.6, 1.0), ("E6", 2.2, 1.6, 0.8), ("B6", 2.6, 1.6, 0.45)],
        [(0.0, 0.6), (1.2, 0.4), (1.8, 1.0)])


def stinger_defeat():
    # The same figure falls instead, over C, and stops on a low open fifth.
    r = rng_for("defeat")
    return ending(r, 7.0,
        [(["C3", "G3", "B3", "E4", "F#4"], 0.0, 3.0, 1.0), (["E2", "B2", "E3", "B3"], 2.35, 4.2, 1.1)],
        [("C3", 0.0, 0.8, -0.1), ("G3", 0.3, 0.5, 0), ("E4", 0.6, 0.5, 0.2), ("A2", 1.5, 0.65, -0.1), ("E3", 1.8, 0.5, 0.1), ("E2", 2.5, 0.95, 0), ("B2", 2.62, 0.6, 0.1)],
        [("B5", 0.0, 0.3, 0.7), ("E5", 0.3, 0.6, 0.75), ("F#5", 0.9, 0.6, 0.65), ("D5", 1.5, 0.35, 0.6), ("C5", 1.85, 0.6, 0.65), ("B4", 2.55, 2.2, 0.75)],
        [(2.5, 0.6)])


def stinger_draw():
    # Asked twice, answered neither time: stacked fourths left hanging.
    r = rng_for("draw")
    return ending(r, 5.6,
        [(["E2", "B2", "A3", "B3", "E4"], 0.0, 4.6, 1.0)],
        [("E3", 0.0, 0.8, -0.2), ("A3", 0.3, 0.55, 0), ("B3", 0.6, 0.55, 0.2), ("E3", 1.4, 0.6, -0.1), ("A3", 1.6, 0.5, 0.1), ("E4", 1.8, 0.5, 0.25)],
        [("B4", 0.0, 0.25, 0.7), ("F#5", 0.25, 0.5, 0.8), ("E5", 0.75, 0.6, 0.75), ("B4", 1.4, 0.25, 0.6), ("A5", 1.65, 1.8, 0.75)])


# ------------------------------------------------------------------ files

def mp3(name, x, rate, loop, folder):
    """Loops carry half a second of their own beginning after the end. At the join the engine jumps back to the
    first sample and adds what came next, fading over JOIN samples. The file therefore opens with the
    opposite ramp: the two sum to the untouched music and the encoder's edges are never heard."""
    if loop:
        # Start a breath before the downbeat, so no note is cut by the first sample.
        x = np.roll(x, int(LEAD * SR), axis=0)
        x = np.concatenate([x, x[:SR // 2]])
        x[:JOIN] *= (np.arange(JOIN) / JOIN)[:, None]
    wav = os.path.join(folder, name + ".wav")
    save_wav(wav, x)
    path = os.path.join(OUT, name + ".mp3")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", wav, "-c:a", "libmp3lame", "-b:a", rate, "-joint_stereo", "1",
                    "-map_metadata", "-1", "-id3v2_version", "0", path], check=True)
    print("%-16s %6.2f s  %5.2f MB  peak %.1f dBFS  loud %.1f" % (name, len(x) / SR, os.path.getsize(path) / 1e6, 20 * np.log10(true_peak(x)), level(x)), flush=True)


def even(x):
    """Equal weight in both ears. A long reverb favours one side by a decibel or two on held notes."""
    side = x.std(0)
    return x * np.sqrt(side.prod()) / side


def level(x):
    return 10 * np.log10(np.mean(weigh(x) ** 2) + 1e-20)


def main():
    folder = os.environ.get("TIDEWAKE_MASTERS") or tempfile.mkdtemp(prefix="tidewake_")
    os.makedirs(folder, exist_ok=True)
    want = [a for a in sys.argv[1:] if not a.startswith("-") and not a.endswith(".py")]
    for name, make, target, rate in [("music_base", layer_base, -23.0, "256k"), ("music_melody", layer_melody, -25.0, "192k"),
                                     ("music_pulse", layer_pulse, -24.0, "192k"), ("ambience", ambience, -35.0, "128k")]:
        if want and name not in want:
            continue
        x = make()
        x = even(x - x.mean(0))
        x *= db(target - level(x))
        peak = true_peak(x)
        if peak > db(-3):
            x = drive(x / db(-3), 0.5) * db(-3)
        mp3(name, x, rate, True, folder)
    for name, make, target in [("victory", stinger_victory, -19.0), ("defeat", stinger_defeat, -20.0), ("draw", stinger_draw, -20.5)]:
        if want and name not in want:
            continue
        x, over = finish(even(make()), target)
        mp3(name, x, "160k", False, folder)


if __name__ == "__main__":
    main()
