"""Every short sound in Tidewake, synthesized: small objects on a wooden table at night.
Writes assets/audio/<cue>_a.wav, _b, _c. Pass cue names to render only those.
Pitched cues use E dorian, the scale of the music (see make_music.py)."""
import os
import sys
import time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *

CUES = {}


def cue(name, count, level):
    """level: loudest 200 ms, K weighted, in dB. This is what balances the set."""
    def add(f):
        CUES[name] = (f, count, level)
        return f
    return add


# ------------------------------------------------------------------ interface: paper, pegs, latches

@cue("ui_hover", 3, -38)
def _(r, v):
    x = wood(0.07, [1650, 1820, 1510][v], r, 0.35, 0.5) * 0.7
    x += filt(r.standard_normal(len(x)), hp=2200, lp=6000) * strike_env(0.07, 0.0008, 0.016) * 0.35
    return in_room(x, "cabin", 0.10)


@cue("ui_click", 3, -29)
def _(r, v):
    out = blank(0.16)
    place(out, wood(0.15, [610, 655, 580][v], r, 0.75, 1.1), 0)
    place(out, brass(0.12, [3150, 3420, 2980][v], r, 0.09, 0.9), 0.006, 0.16, 0.2)
    return in_room(out, "cabin", 0.16)


@cue("ui_open", 1, -30)
def _(r, v):
    # A chart is unrolled and its brass weight set down.
    d = 0.42
    e = curve(d, [(0, 0), (0.05, 0.5), (0.2, 1), (0.34, 0.25), (d, 0)])
    n = moving_band(paper(d, e, r, 900, 6500, 700), 1100 * 2.4 ** (secs(d) / d), 2.8)
    out = blank(0.62)
    place(out, n / np.max(np.abs(n)), 0, 0.8, -0.15)
    place(out, wood(0.2, 440, r, 0.4, 1.3), 0.335, 0.5, 0.15)
    place(out, brass(0.25, note("B6"), r, 0.22, 0.7), 0.338, 0.10, 0.2)
    return in_room(out, "cabin", 0.18)


@cue("ui_close", 1, -30)
def _(r, v):
    d = 0.3
    e = curve(d, [(0, 0), (0.03, 0.8), (0.1, 1), (0.24, 0.2), (d, 0)])
    n = moving_band(paper(d, e, r, 900, 6000, 700), 2600 * 0.42 ** (secs(d) / d), 2.8)
    out = blank(0.5)
    place(out, n / np.max(np.abs(n)), 0, 0.75, 0.15)
    place(out, wood(0.22, 330, r, 0.35, 1.4), 0.225, 0.8, -0.1)
    return in_room(out, "cabin", 0.18)


# ------------------------------------------------------------------ cards

@cue("card_lift", 3, -32)
def _(r, v):
    # Dry tick of a corner leaving the table, then a breath of card stock.
    d = 0.15
    e = curve(d, [(0, 0), (0.004, 1), (0.02, 0.22), (0.07, 0.4), (d, 0)])
    x = paper(d, e, r, [1500, 1700, 1350][v], 7800, 1500)
    x /= np.max(np.abs(x))
    snap = filt(r.standard_normal(len(x)), hp=1800, lp=7000) * strike_env(d, 0.0002, 0.012)
    return in_room(x * 0.8 + snap * 0.35, "cabin", 0.10)


@cue("card_drop", 2, -31)
def _(r, v):
    d = 0.2
    e = curve(d, [(0, 0), (0.05, 0.6), (0.075, 1), (0.1, 0.3), (d, 0)])
    x = paper(d, e, r, 1000, 5200, 700)
    x /= np.max(np.abs(x))
    out = blank(0.26)
    place(out, x, 0, 0.6)
    place(out, contact(modes(0.2, [172, 295, 460], [1, 0.5, 0.25], [0.1, 0.07, 0.05]), 3.5), 0.07, 0.9)
    return in_room(out, "cabin", 0.14)


def flick(r, d, bright, snap_at):
    """A card thrown from the fingers: rising hiss, then the snap of the edge."""
    e = curve(d, [(0, 0), (snap_at * 0.6, 0.45), (snap_at, 1), (snap_at + 0.03, 0.25), (d, 0)])
    n = moving_band(paper(d, e, r, 1100, 7500, 900), bright * 0.55 * 1.9 ** np.minimum(secs(d) / snap_at, 1.2), 2.2)
    n /= np.max(np.abs(n))
    i = int(snap_at * SR)
    s = filt(r.standard_normal(len(n) - i), hp=1300, lp=8000) * strike_env((len(n) - i) / SR, 0.0002, 0.02)
    n[i:] += s * 0.4
    return n


@cue("card_play", 3, -27)
def _(r, v):
    out = blank(0.42)
    place(out, flick(r, 0.26, [3400, 3800, 3100][v], 0.13), 0, 0.9, -0.1)
    place(out, wood(0.2, [285, 305, 268][v], r, 0.3, 1.5), 0.215, 0.35, 0.1)
    return in_room(out, "cabin", 0.16)


@cue("deal", 3, -31)
def _(r, v):
    x = flick(r, 0.16, [3000, 3500, 2700][v], [0.07, 0.06, 0.08][v])
    out = blank(0.2)
    place(out, x, 0, 0.9, [-0.1, 0.1, 0][v])
    place(out, contact(modes(0.1, [210, 350], [1, 0.4], [0.06, 0.04]), 3), 0.085, 0.35)
    return in_room(out, "cabin", 0.12)


# ------------------------------------------------------------------ crew arriving

@cue("summon", 3, -24)
def _(r, v):
    # Paper flick at 0, light trace, the base lands at 0.40 s with the clip and settles once at 0.50 s.
    out = blank(0.8)
    place(out, flick(r, 0.2, 3300, 0.07), 0, 0.7, -0.1)
    t = secs(0.38)
    trace = sum(np.sin(TAU * f * t + p) * a for f, p, a in [(note("E6"), 0, 1), (note("B6"), 1, 0.5), (note("F#7"), 2, 0.25)])
    place(out, trace * curve(0.38, [(0, 0), (0.26, 1), (0.38, 0)], 1.6), 0.04, 0.035, 0.15)
    p = [262, 280, 246][v]
    place(out, wood(0.3, p, r, 0.5, 1.7), 0.40, 0.85)
    place(out, ceramic(0.2, 1480 * p / 262, r, 0.10, 0.6), 0.401, 0.13)
    place(out, wood(0.2, p * 1.09, r, 0.35, 1.2), 0.50, 0.26, 0.05)
    return in_room(out, "cabin", 0.22)


def formants(x, table):
    return filt(x, res=table)


@cue("call_ray", 2, -27)
def _(r, v):
    # Soft whistle with a flutter, like something calling from under a wave.
    d = 0.52
    if v == 0:
        f = curve(d, [(0, 1180), (0.09, 1960), (0.16, 1720), (0.2, 1500), (0.31, 2380), (0.42, 2150), (d, 1900)])
        a = curve(d, [(0, 0), (0.05, 0.8), (0.15, 0.5), (0.185, 0.05), (0.25, 1), (0.36, 0.55), (d, 0)])
    else:
        f = curve(d, [(0, 1500), (0.08, 2200), (0.17, 1650), (0.21, 1400), (0.27, 1900), (0.38, 2480), (d, 2050)])
        a = curve(d, [(0, 0), (0.04, 0.9), (0.14, 0.5), (0.19, 0.04), (0.27, 0.8), (0.36, 0.8), (d, 0)])
    t = secs(d)
    flutter = np.clip((t - 0.2) / 0.1, 0, 1)
    f = f * (1 + 0.022 * flutter * np.sin(TAU * 24 * t))
    x = tone(f) + 0.10 * tone(2 * f) + 0.03 * tone(3 * f)
    air = moving_band(r.standard_normal(len(t)), f, 0.35) * 0.5
    x = (x + air) * a * (1 - 0.35 * flutter * (0.5 + 0.5 * np.sin(TAU * 24 * t + 1)))
    out = blank(0.6)
    place(out, x, 0, 0.8)
    for k in range(4):
        b = bubble(r.uniform(1.6, 2.6), r, 0.2)
        place(out, b, 0.02 + 0.13 * k + r.uniform(0, 0.05), 0.16, r.uniform(-0.5, 0.5))
    return in_room(out, "night", 0.28, 1.3)


@cue("call_ram", 2, -26)
def _(r, v):
    # Two puffs through a broad nose over a very low grunt.
    d = 0.5
    a = curve(d, [(0, 0), (0.03, 1), (0.1, 0.35), (0.15, 0.12), (0.2, 0.9), (0.27, 0.5), (d, 0)]) if v == 0 else \
        curve(d, [(0, 0), (0.05, 0.55), (0.1, 0.15), (0.16, 1), (0.28, 0.55), (d, 0)])
    t = secs(d)
    lip = 0.62 + 0.38 * np.sin(TAU * np.cumsum(31 - 14 * t / d + 2 * drift(len(t), 12, r)) / SR)
    breath = formants(r.standard_normal(len(t)), [(310, 2.2, 1.0), (820, 2.6, 0.75), (1750, 2.4, 0.4), (3100, 2, 0.16)]) * lip
    f0 = curve(d, [(0, 98), (0.12, 84), (0.2, 104), (d, 66)]) * (1 + 0.03 * drift(len(t), 30, r))
    grunt = formants(voiced(f0, 0.8, 4000), [(250, 3, 1), (560, 4, 0.6), (1350, 5, 0.15)]) * lip ** 2
    x = breath / np.std(breath) * 0.5 + grunt / np.std(grunt) * 0.75
    return in_room(filt(x * a, lp=5200), "cabin", 0.22)


@cue("call_turtle", 2, -26)
def _(r, v):
    # A slow croak made from knocks inside a hollow shell.
    d = 0.78
    rate = curve(d, [(0, 17), (0.2, 34), (0.45, 27), (d, 12)] if v == 0 else [(0, 26), (0.12, 20), (0.4, 38), (d, 14)])
    a = curve(d, [(0, 0.25), (0.22, 1), (0.42, 0.75), (d - 0.06, 0.15), (d, 0)])
    ph = np.cumsum(rate) / SR
    out = blank(d + 0.15)
    glide = curve(d, [(0, 0.92), (0.25, 1.06), (d, 0.84)])
    for i in np.nonzero(np.diff(np.floor(ph)) > 0)[0]:
        g = glide[i] * r.uniform(0.985, 1.015)
        k = modes(0.12, np.array([196, 392, 668, 1040, 1590]) * g, [0.75, 1, 0.65, 0.35, 0.14], [0.085, 0.06, 0.045, 0.03, 0.02])
        place(out, contact(k, 0.9), i / SR, a[i] * r.uniform(0.85, 1.1), 0.05 * r.uniform(-1, 1))
    return in_room(out, "cabin", 0.26)


@cue("call_fox", 2, -27)
def _(r, v):
    # A quick yip and a smaller one after it.
    out = blank(0.5)
    yips = [(0, 0.15, 1.0, 1.0), (0.185, 0.11, 0.5, 1.13)] if v == 0 else [(0, 0.09, 0.55, 0.92), (0.125, 0.17, 1.0, 1.06)]
    for at, d, g, p in yips:
        t = secs(d)
        f0 = curve(d, [(0, 520), (d * 0.3, 1010), (d * 0.55, 900), (d, 520)]) * p
        src = voiced(f0, 1.25, 11000, 0.10, r)
        y = formants(src, [(980, 2.6, 1.0), (2100, 4, 0.55), (3500, 5, 0.22)]) + 0.12 * src
        a = curve(d, [(0, 0), (0.012, 1), (d * 0.55, 0.75), (d, 0)])
        place(out, y / np.std(y) * a * 0.25, at, g)
    return in_room(filt(out, lp=6800), "cabin", 0.24)


@cue("call_owl", 2, -26)
def _(r, v):
    # Rounded double hoot, second one longer and leaning down.
    out = blank(0.95)
    base = note("G4") if v == 0 else note("F#4")
    for at, d, g, bend in [(0.0, 0.19, 0.7, 1.012), (0.29, 0.5, 1.0, 1.0)]:
        t = secs(d)
        f = base * bend * curve(d, [(0, 0.9), (0.05, 1.0), (d * 0.7, 1.0), (d, 0.95)])
        f = f * (1 + 0.006 * np.sin(TAU * 5.5 * t) * np.clip(t / 0.25, 0, 1))
        a = curve(d, [(0, 0), (0.055, 1), (d * 0.6, 0.8), (d, 0)])
        x = tone(f) + 0.16 * tone(2 * f) + 0.07 * tone(3 * f)
        x += moving_band(r.standard_normal(len(t)), f * 1.05, 0.6) * 0.55
        place(out, x * a, at, g * 0.8)
    return in_room(out, "night", 0.24, 1.8)


@cue("call_beetle", 2, -28)
def _(r, v):
    # A purr of tiny shell clicks that ends in two ticks, like pottery cooling.
    d = 0.5
    rate = curve(d, [(0, 34), (0.16, 72), (0.34, 64), (d, 30)] if v == 0 else [(0, 58), (0.12, 44), (0.3, 80), (d, 36)])
    a = curve(d, [(0, 0.1), (0.14, 1), (0.34, 0.8), (d, 0.05)])
    ph = np.cumsum(rate) / SR
    out = blank(0.78)
    for i in np.nonzero(np.diff(np.floor(ph)) > 0)[0]:
        g = r.uniform(0.96, 1.04) * (1.0 if int(ph[i]) % 2 else 1.12)
        k = modes(0.05, np.array([430, 1950, 3150, 4800]) * g, [0.7, 0.8, 0.6, 0.25], [0.028, 0.016, 0.012, 0.008])
        place(out, contact(k, 0.25), i / SR, a[i] * r.uniform(0.8, 1.1), r.uniform(-0.15, 0.15))
    for at, p in [(0.585, 2350), (0.675, 2020)]:
        place(out, ceramic(0.12, p, r, 0.06, 0.9), at, 0.65, 0.1)
    return in_room(out, "cabin", 0.2)


# ------------------------------------------------------------------ weather

@cue("flood", 2, -23)
def _(r, v):
    # Water rises for 0.6 s, crests, and a few drops settle after it.
    d = 1.5
    t = secs(d)
    level = curve(d, [(0, 0), (0.25, 0.45), (0.55, 1), (0.8, 0.42), (1.2, 0.08), (d, 0)])
    out = blank(d)
    for side in (-1, 1):
        rush = moving_band(r.standard_normal(len(t)), curve(d, [(0, 260), (0.58, 1150), (1.0, 620), (d, 420)]), 1.9)
        spray = moving_band(r.standard_normal(len(t)), curve(d, [(0, 1500), (0.6, 4300), (d, 2500)]), 1.4)
        churn = 0.72 + 0.28 * drift(len(t), 16, r)
        place(out, (rush / np.std(rush) + 0.32 * spray / np.std(spray) * level) * level * churn, 0, 0.17, 0.75 * side)
    # Bubbles shrink as the basin fills, so their pitch climbs with the water.
    for _k in range(230 if v == 0 else 200):
        at = min(r.beta(2.2, 2.4) * 1.05, 1.25)
        size = np.interp(at, [0, 0.6, 1.3], [7.5, 3.0, 3.6]) * r.lognormal(0, 0.28)
        g = np.interp(at, [0, 0.3, 0.6, 0.9, 1.3], [0.3, 0.75, 1, 0.5, 0.2]) * r.uniform(0.15, 1) ** 1.6
        place(out, bubble(size, r, r.uniform(0.04, 0.22)), at, 0.36 * g, r.uniform(-0.8, 0.8))
    swell = np.sin(TAU * np.cumsum(curve(d, [(0, 118), (0.6, 208), (d, 150)])) / SR) * level ** 1.5
    place(out, swell, 0, 0.16)
    for _k in range(5):
        place(out, bubble(r.uniform(2.0, 3.2), r, 0.3), r.uniform(0.9, 1.35), 0.24, r.uniform(-0.6, 0.6))
    return in_room(out, "night", 0.16, 2.1)


@cue("dry", 2, -25)
def _(r, v):
    # The basin drains, then warm sand and clay crackle as they dry.
    d = 1.25
    t = secs(d)
    out = blank(d)
    heat = curve(d, [(0, 0), (0.1, 0.8), (0.3, 1), (0.7, 0.32), (d, 0)])
    for side in (-1, 1):
        sand = grains(d, 900 * heat ** 1.5 + 14, r, 3.4)
        sand = filt(sand, res=[(1700, 1.4, 1), (3600, 1.6, 0.9), (6800, 1.4, 0.4)], hp=450, lp=7600)
        hiss = moving_band(r.standard_normal(len(t)), curve(d, [(0, 2600), (0.35, 1500), (d, 900)]), 1.7)
        place(out, sand / np.std(sand) * (0.4 + 0.6 * heat) * 0.6 + hiss / np.std(hiss) * heat * 0.22, 0, 0.13, 0.7 * side)
    for _k in range(34 if v == 0 else 30):
        at = 0.08 + r.beta(1.4, 2.6) * 1.0
        k = ceramic(0.07, r.uniform(1300, 3300), r, r.uniform(0.02, 0.05), 0.95)
        place(out, k, at, 0.55 * r.uniform(0.15, 1) ** 1.5 * np.interp(at, [0, 0.4, 1.1], [1, 0.9, 0.35]), r.uniform(-0.75, 0.75))
    ember = filt(r.standard_normal(len(t)), hp=180, lp=520) * curve(d, [(0, 0), (0.16, 1), (0.6, 0.2), (d, 0)])
    place(out, ember / np.std(ember), 0, 0.05)
    return in_room(out, "cabin", 0.14)


def chime(name, d=1.3, ring=1.0, soft=0.0):
    """The bell voice of the board: a small bar with a felt hammer. Same body at every pitch."""
    f = note(name)
    x = modes(d, [f, f + 0.5, f * 2.0, f * 2.756, f * 5.404], [1, 0.35, 0.20, 0.17 * (1 - soft), 0.09 * (1 - soft)],
              [1.25 * ring, 1.1 * ring, 0.6 * ring, 0.3 * ring, 0.09 * ring], 0.0012)
    return contact(x, 0.35 + 1.6 * soft)


def pulse(name):
    def f(r, v):
        out = blank(1.3)
        place(out, chime(name), 0, 0.8)
        place(out, wood(0.05, 1300, r, 0.4, 0.4), 0, 0.05)
        return in_room(out, "night", 0.14, 1.9)
    return f


# Stacked fourths, left to right: open over every chord in the piece.
PULSE = ["B4", "E5", "A5"]
for _i, _n in enumerate(PULSE):
    cue("pulse_%d" % _i, 1, -24)(pulse(_n))


@cue("stat_up", 1, -25)
def _(r, v):
    # Fifth to tonic, upward: closes the open fourths of the pulses.
    out = blank(1.1)
    place(out, chime("B5", 0.7, 0.45), 0, 0.6, -0.08)
    place(out, chime("E6", 1.0, 0.6), 0.085, 0.85, 0.08)
    return in_room(out, "night", 0.2, 1.5)


@cue("stat_down", 1, -25)
def _(r, v):
    # Third to tonic, downward, on damped wood bars.
    out = blank(0.9)
    for n, at, g in [("G4", 0, 0.75), ("E4", 0.105, 1.0)]:
        f = note(n)
        x = modes(0.6, [f, f * 3.93, f * 9.4], [1, 0.16, 0.03], [0.34, 0.09, 0.03], 0.0015)
        place(out, contact(x, 1.8), at, g * 0.8)
    return in_room(out, "cabin", 0.2)


@cue("shape", 2, -26)
def _(r, v):
    # Breath in while the crew crouches, let go at 0.42 s with a muted chime.
    d = 1.0
    t = secs(d)
    out = blank(d + 0.5)
    inn = moving_band(r.standard_normal(len(t)), curve(d, [(0, 700), (0.36, 1700), (d, 1700)]), 1.5)
    inn = inn / np.std(inn) * curve(d, [(0, 0), (0.3, 1), (0.4, 0), (d, 0)], 1.4)
    off = moving_band(r.standard_normal(len(t)), curve(d, [(0, 1300), (0.42, 1250), (0.8, 480), (d, 420)]), 1.8)
    off = off / np.std(off) * curve(d, [(0, 0), (0.4, 0), (0.45, 1), (0.56, 0.35), (0.8, 0), (d, 0)])
    place(out, inn, 0, 0.042, -0.15)
    place(out, off, 0, 0.055, 0.1)
    for n, g in [("E5" if v == 0 else "B4", 1.0), ("A5" if v == 0 else "E5", 0.45)]:
        place(out, chime(n, 0.9, 0.42, 0.85), 0.425, 0.62 * g)
    return in_room(out, "night", 0.2, 1.7)


# ------------------------------------------------------------------ cards that act

@cue("spire", 1, -23)
def _(r, v):
    # A brass mast is set into its socket, then its lamp catches.
    out = blank(1.7)
    place(out, wood(0.3, 215, r, 0.45, 2.0), 0.0, 0.9)
    place(out, brass(0.9, note("E5") * 0.998, r, 0.42, 0.8), 0.004, 0.22)
    place(out, wood(0.1, 900, r, 0.8, 0.8), 0.085, 0.22, 0.1)
    place(out, chime("E5", 1.0, 0.7), 0.24, 0.36, -0.1)
    place(out, chime("B5", 1.0, 0.7), 0.36, 0.42, 0.1)
    place(out, chime("E6", 1.0, 0.7), 0.48, 0.30, 0)
    return in_room(out, "night", 0.22, 2.2)


@cue("bolt_fall", 1, -27)
def _(r, v):
    # A thin falling star, loudest as it lands: the ribbon takes 0.34 s, then bolt_hit.
    d = 0.42
    t = secs(d)
    f = 3300 * 0.29 ** (np.minimum(t / 0.36, 1) ** 1.25)
    a = curve(d, [(0, 0), (0.1, 0.35), (0.32, 1), (0.37, 0.4), (d, 0)])
    x = (tone(f) + 0.3 * tone(f * 1.503)) * (0.8 + 0.2 * np.sin(TAU * 37 * t))
    out = blank(0.6)
    place(out, x * a, 0, 0.16, 0)
    for up, g, p in [(1.7, 0.13, -0.2), (2.1, 0.10, 0.4)]:
        air = moving_band(r.standard_normal(len(t)), f * up, 1.15)
        place(out, air / np.std(air) * a, 0, g, p)
    for k in range(16):
        at = r.uniform(0.02, 0.34)
        place(out, ceramic(0.1, r.uniform(3200, 5200), r, 0.07, 1), at, 0.07 * (0.4 + at), r.uniform(-0.6, 0.6))
    return in_room(out, "night", 0.22, 1.2)


def knock(r, low, table, d=0.5):
    """The heavy part of a blow: a falling thump, and the table top answering.
    The thump is driven so its harmonics carry the weight on speakers with no bass."""
    t = secs(d)
    f = low * (0.66 + 0.60 * np.exp(-t / 0.022))
    x = drive(tone(f) * strike_env(d, 0.0014, 0.2), 1.9)
    x += 0.95 * contact(modes(d, np.array([1, 1.63, 2.2, 3.05, 4.3]) * table, [1, 0.85, 0.7, 0.45, 0.25], [0.2, 0.16, 0.12, 0.09, 0.06]), 1.5)
    return x * 0.7


@cue("bolt_hit", 2, -20)
def _(r, v):
    out = blank(1.1)
    place(out, knock(r, 118, 190), 0, 0.75)
    crack = filt(r.standard_normal(int(SR * 0.16)), hp=1100, lp=6800) * strike_env(0.16, 0.0004, 0.05)
    place(out, crack, 0, 0.24)
    place(out, ceramic(0.7, [1180, 1290][v], r, 0.4, 0.95), 0.002, 0.30)
    for k in range(18):
        at = 0.02 + r.exponential(0.16)
        place(out, ceramic(0.25, r.uniform(2400, 5600), r, r.uniform(0.06, 0.2), 1), at, 0.12 * np.exp(-at * 4), r.uniform(-0.8, 0.8))
    return in_room(out, "night", 0.2, 1.7)


@cue("heal", 1, -25)
def _(r, v):
    # Wet kelp drawn round, with three bowed-glass notes opening upward.
    d = 1.5
    out = blank(d)
    t = secs(0.8)
    slip = moving_band(r.standard_normal(len(t)), curve(0.8, [(0, 500), (0.25, 1100), (0.45, 650), (0.8, 1300)]), 1.3)
    slip = slip / np.std(slip) * curve(0.8, [(0, 0), (0.14, 1), (0.3, 0.25), (0.48, 0.8), (0.8, 0)])
    place(out, slip, 0, 0.05, -0.2)
    for k in range(26):
        at = r.uniform(0.0, 0.75)
        place(out, bubble(r.uniform(2.4, 5.0), r, 0.15), at, 0.10 * r.uniform(0.3, 1), r.uniform(-0.6, 0.6))
    for n, at, p in [("G4", 0.05, -0.25), ("B4", 0.22, 0.2), ("E5", 0.40, 0.0)]:
        f = note(n)
        last = 1.05 if n == "E5" else 0.62
        tt = secs(last)
        a = curve(last, [(0, 0), (0.09, 1), (0.3, 0.6), (last, 0)])
        x = np.sin(TAU * f * tt + 0.15 * np.sin(TAU * 5 * tt)) + 0.22 * np.sin(TAU * 2 * f * tt) + 0.08 * np.sin(TAU * 3 * f * tt)
        place(out, x * a, at, 0.27, p)
    return in_room(out, "night", 0.26, 2.2)


@cue("wind", 2, -26)
def _(r, v):
    # Crosswind: passes from left to right, the way the crew moves.
    d = 1.15
    t = secs(d)
    a = curve(d, [(0, 0), (0.18, 0.45), (0.45, 1), (0.75, 0.55), (d, 0)])
    c = curve(d, [(0, 420), (0.42, 1250 if v == 0 else 1400), (d, 520)])
    gust = 0.8 + 0.2 * drift(len(t), 9, r)
    body = moving_band(r.standard_normal(len(t)), c * 0.7, 1.8)
    edge = moving_band(r.standard_normal(len(t)), c * 1.35, 0.16)
    x = (body / np.std(body) + 0.95 * edge / np.std(edge) * a) * a * gust
    p = curve(d, [(0, -0.75), (0.2, -0.6), (0.8, 0.6), (d, 0.75)])
    ang = (p + 1) * np.pi / 4
    out = np.stack([x * np.cos(ang), x * np.sin(ang)], 1) * 0.2
    leaf = paper(d, a ** 2 * 0.6, r, 1700, 7000, 160)
    place(out, leaf / np.max(np.abs(leaf)), 0, 0.07, 0.2)
    return in_room(out, "night", 0.16, 1.7)


# ------------------------------------------------------------------ the clash

@cue("lunge", 3, -28)
def _(r, v):
    # Starts with the attack clip: weight shifts, then air, cut off at contact (0.30 s).
    d = 0.36
    t = secs(d)
    a = curve(d, [(0, 0), (0.1, 0.12), (0.26, 1), (0.31, 0.35), (d, 0)], 1.2)
    c = curve(d, [(0, 330), (0.12, 380), (0.28, [1250, 1400, 1120][v]), (d, 700)])
    x = moving_band(r.standard_normal(len(t)), c, 1.7)
    out = blank(d)
    place(out, x / np.std(x) * a, 0, 0.2)
    creak = wood(0.1, [410, 450, 385][v], r, 0.25, 0.8)
    place(out, creak, 0.045, 0.16)
    return in_room(out, "cabin", 0.12)


@cue("impact", 3, -19.5)
def _(r, v):
    # Two painted figures meet on a wooden table: weight first, a short clay clack, no crash.
    out = blank(0.6)
    place(out, knock(r, [118, 111, 126][v], [226, 212, 240][v]), 0, 0.95)
    place(out, ceramic(0.2, [980, 1090, 900][v], r, 0.075, 0.55), 0.0005, 0.36)
    place(out, ceramic(0.15, [1510, 1380, 1620][v], r, 0.05, 0.5), 0.007, 0.2)
    scuff = filt(r.standard_normal(int(SR * 0.09)), hp=500, lp=2600) * strike_env(0.09, 0.001, 0.05)
    place(out, scuff, 0, 0.16)
    return in_room(filt(out, lp=6500), "cabin", 0.24)


@cue("impact_heavy", 2, -17)
def _(r, v):
    out = blank(1.0)
    place(out, knock(r, [88, 83][v], [172, 162][v], 0.7), 0, 1.0)
    place(out, knock(r, 150, 285, 0.4), 0.004, 0.45)
    place(out, ceramic(0.3, [760, 820][v], r, 0.12, 0.55), 0.001, 0.34)
    place(out, ceramic(0.2, [1240, 1130][v], r, 0.07, 0.5), 0.011, 0.2)
    scuff = filt(r.standard_normal(int(SR * 0.16)), hp=350, lp=2200) * strike_env(0.16, 0.001, 0.09)
    place(out, scuff, 0, 0.17)
    # Brass dividers and loose pegs jump on the table afterwards.
    for k in range(7):
        at = 0.09 + 0.055 * k + r.uniform(0, 0.02)
        place(out, brass(0.12, r.uniform(1900, 3300), r, 0.07, 0.8), at, 0.055 * 0.75 ** k, r.uniform(-0.8, 0.8))
        place(out, wood(0.08, r.uniform(700, 1100), r, 0.6, 0.6), at + 0.013, 0.08 * 0.75 ** k, r.uniform(-0.8, 0.8))
    return in_room(filt(out, lp=6200), "cabin", 0.26)


@cue("guard", 3, -21)
def _(r, v):
    # A glazed plate turned into the blow. It rings where impact only thuds.
    out = blank(1.0)
    p = [note("B5"), note("B5") * 1.06, note("B5") * 0.945][v]
    place(out, ceramic(0.95, p, r, 0.75, 0.75), 0, 0.5)
    place(out, ceramic(0.4, p * 1.5, r, 0.25, 0.9), 0.0, 0.14, 0.2)
    place(out, contact(modes(0.2, [240, 410], [1, 0.6], [0.1, 0.07]), 2), 0, 0.3)
    grit = filt(r.standard_normal(int(SR * 0.05)), hp=1500, lp=6000) * strike_env(0.05, 0.0004, 0.03)
    place(out, grit, 0, 0.09)
    return in_room(out, "night", 0.16, 1.4)


@cue("ko", 2, -22)
def _(r, v):
    # Short descending chord while the figure comes apart in small shards.
    out = blank(1.9)
    chord = [("B4", 0.0, 0.1), ("G4", 0.11, -0.1), ("E4", 0.22, 0.05), ("C4", 0.36, 0)] if v == 0 else \
            [("D5", 0.0, 0.1), ("B4", 0.11, -0.1), ("F#4", 0.22, 0.05), ("E4", 0.36, 0)]
    for n, at, p in chord:
        place(out, pluck(note(n), 1.4, r, 1.1, 0.32, 0.22), at, 0.42, p)
        place(out, chime(n, 1.0, 0.4, 0.8), at, 0.14, p)
    place(out, pluck(note("E3"), 1.5, r, 1.4, 0.25, 0.25), 0.36, 0.45)
    for k in range(24):
        at = r.beta(1.2, 2.6) * 0.95
        fall = np.interp(at, [0, 0.95], [1.25, 0.75])
        place(out, ceramic(0.22, r.uniform(1500, 3700) * fall, r, r.uniform(0.04, 0.15), 0.9), at,
              0.34 * r.uniform(0.2, 1) ** 1.4 * np.exp(-at * 1.1), r.uniform(-0.8, 0.8))
    return in_room(out, "night", 0.2, 2.4)


# ------------------------------------------------------------------ scoring and turns

def lantern_note(r, name, d=1.4):
    f = note(name)
    p = pluck(f, d, r, 1.3, 0.55, 0.15)
    x = np.zeros(len(p))
    x += 0.75 * p + 0.35 * chime(name, d, 0.6)[:len(p)]
    return x


@cue("mote_1", 1, -25)
def _(r, v):
    out = blank(1.5)
    place(out, lantern_note(r, "E5"), 0, 0.6)
    return in_room(out, "night", 0.24, 1.9)


@cue("mote_2", 1, -24)
def _(r, v):
    out = blank(1.7)
    place(out, lantern_note(r, "E5"), 0, 0.55, -0.15)
    place(out, lantern_note(r, "B5"), 0.13, 0.6, 0.15)
    return in_room(out, "night", 0.24, 2.1)


@cue("beacon", 1, -25)
def _(r, v):
    # Clockwork turns three teeth, then a far, warm horn on an open fifth.
    out = blank(2.0)
    for k in range(3):
        place(out, brass(0.1, [2100, 2250, 2400][k], r, 0.05, 0.9), 0.02 + 0.085 * k, 0.10, -0.2 + 0.2 * k)
        place(out, wood(0.1, 520 + 40 * k, r, 0.6, 0.8), 0.02 + 0.085 * k, 0.20, -0.2 + 0.2 * k)
    d = 1.5
    t = secs(d)
    a = curve(d, [(0, 0), (0.22, 1), (0.7, 0.75), (d, 0)])
    for n, g, p in [("E3", 1.0, -0.15), ("B3", 0.7, 0.15), ("E4", 0.28, 0)]:
        f = np.full(len(t), note(n)) * (1 + 0.002 * drift(len(t), 5, r))
        x = voiced(f, 1.0, 6000)
        dark, light = filt(x, lp=420), filt(x, lp=1500)
        place(out, (dark + (light - dark) * a ** 2) * a, 0.25, 0.17 * g, p)
    return in_room(out, "night", 0.34, 2.8)


@cue("round", 1, -25)
def _(r, v):
    # A small ship's bell, struck twice, close to the ear and quiet.
    out = blank(2.4)
    place(out, brass(1.6, note("E5"), r, 1.0, 0.35), 0, 0.42, -0.05)
    place(out, brass(2.1, note("E5"), r, 1.25, 0.4), 0.34, 0.5, 0.05)
    return in_room(out, "night", 0.24, 2.9)


@cue("commit", 1, -23)
def _(r, v):
    # A seal pressed into wax, a brass catch, and the order is given.
    out = blank(1.4)
    e = curve(0.16, [(0, 0), (0.06, 1), (0.16, 0)])
    x = paper(0.16, e, r, 700, 3600, 500)
    place(out, x / np.max(np.abs(x)), 0, 0.16)
    place(out, knock(r, 92, 168, 0.4), 0.10, 0.65)
    place(out, brass(0.2, 2650, r, 0.08, 0.9), 0.145, 0.12, 0.15)
    for n, g, p in [("E3", 0.55, -0.1), ("B3", 0.4, 0.1), ("E4", 0.25, 0)]:
        place(out, pluck(note(n), 1.2, r, 1.2, 0.3, 0.22), 0.145, g, p)
    return in_room(out, "cabin", 0.26)


@cue("refuse", 2, -28)
def _(r, v):
    # Two dead knocks on a closed lid. No buzz, no scolding.
    out = blank(0.36)
    p = [330, 312][v]
    place(out, contact(modes(0.2, np.array([1, 1.9, 2.8]) * p, [1, 0.45, 0.2], [0.075, 0.05, 0.03]), 2.2), 0, 0.8)
    place(out, contact(modes(0.2, np.array([1, 1.9, 2.8]) * p * 0.84, [1, 0.45, 0.2], [0.085, 0.05, 0.03]), 2.6), 0.105, 0.9)
    return in_room(out, "cabin", 0.16)


@cue("rival", 1, -25)
def _(r, v):
    # The music's opening figure turned upside down, low on the strings: the other keeper moves.
    out = blank(2.0)
    for n, at, g, p in [("E4", 0.0, 0.6, 0.12), ("A3", 0.19, 0.7, 0), ("B3", 0.44, 0.85, -0.12)]:
        place(out, pluck(note(n), 1.5, r, 1.5, 0.28, 0.24), at, g, p)
    place(out, pluck(note("E3"), 1.5, r, 1.6, 0.22, 0.3), 0.44, 0.4)
    return in_room(out, "night", 0.26, 2.4)


# ------------------------------------------------------------------

def render(only=()):
    held = {}
    for name, (f, count, level) in CUES.items():
        if only and name not in only:
            continue
        t0 = time.time()
        for v in range(count):
            r = rng_for("%s-%d" % (name, v))
            x, over = finish(f(r, v), level)
            tag = "" if count == 1 else "_" + "abc"[v]
            save_wav(os.path.join(OUT, name + tag + ".wav"), x)
            if over > 0.1:
                held[name + tag] = round(over, 1)
        print("%-14s x%d  %.2fs" % (name, count, time.time() - t0), flush=True)
    if held:
        print("held below their level by the peak ceiling (dB):", held)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [a for a in sys.argv[1:] if a in CUES]
    render(args)
