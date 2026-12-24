"""Small synthesis toolkit for Tidewake: filters, strings, struck bodies, water, paper, rooms.
Everything is computed from numpy; there are no samples. Needs numpy only, so either works:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python art/audio/make_cues.py
  /Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13 art/audio/make_cues.py
"""
import os
import wave
import zlib
import numpy as np

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "audio"))
TAU = 2 * np.pi


def rng_for(name):
    """One random stream per sound, so editing one never changes another."""
    return np.random.default_rng(zlib.crc32(name.encode()))


def secs(d):
    return np.arange(int(round(SR * d))) / SR


def note(name):
    """'F#4' -> Hz, equal temperament, A4 = 440."""
    step = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}[name[0]]
    rest = name[1:]
    if rest[0] in "#b":
        step += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return 440.0 * 2 ** ((step + 12 * (int(rest) - 4)) / 12)


def db(x):
    return 10 ** (x / 20)


# ------------------------------------------------------------------ buffers

def stereo(x):
    return x if x.ndim == 2 else np.stack([x, x], 1)


def place(buf, x, at, gain=1.0, pan=0.0):
    """Mix x into a stereo buffer at a time in seconds, equal power pan. Extra length is cut."""
    x = stereo(x) * gain
    a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    x = x * np.array([np.cos(a), np.sin(a)]) * np.sqrt(2)
    i = int(round(at * SR))
    n = min(len(x), len(buf) - i)
    if n > 0:
        buf[i:i + n] += x[:n]


def place_loop(buf, x, at, gain=1.0, pan=0.0):
    """Same, but wrapping round the end: the tail of the last bar rings into the first."""
    x = stereo(x) * gain
    a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    x = x * np.array([np.cos(a), np.sin(a)]) * np.sqrt(2)
    i = int(round(at * SR)) % len(buf)
    while len(x):
        n = min(len(x), len(buf) - i)
        buf[i:i + n] += x[:n]
        x = x[n:]
        i = 0


def blank(d):
    return np.zeros((int(round(SR * d)), 2))


# ------------------------------------------------------------------ envelopes

def curve(d, points, power=1.0):
    """Piecewise envelope through (time, value), cosine eased so there are no corners."""
    t = secs(d)
    ts = np.array([p[0] for p in points], float)
    vs = np.array([p[1] for p in points], float)
    i = np.clip(np.searchsorted(ts, t, side="right") - 1, 0, len(ts) - 2)
    u = np.clip((t - ts[i]) / np.maximum(ts[i + 1] - ts[i], 1e-9), 0, 1)
    u = (1 - np.cos(np.pi * u)) / 2
    return (vs[i] + (vs[i + 1] - vs[i]) * u) ** power


def strike_env(d, attack, t60):
    t = secs(d)
    return (1 - np.exp(-t / max(attack, 1e-5))) * np.exp(-6.908 * t / t60)


def drift(n, rate, r, circular=False):
    """Smooth random wander, about -1..1, with energy below `rate` Hz."""
    m = n if circular else n + int(SR / rate)
    X = np.fft.rfft(r.standard_normal(m))
    f = np.fft.rfftfreq(m, 1 / SR)
    x = np.fft.irfft(X * np.exp(-(f / rate) ** 2) * (f > 0), m)[:n]
    return x / (np.std(x) * 2 + 1e-12)


# ------------------------------------------------------------------ filters
# Causal responses of the usual analogue sections through the bilinear transform, applied by FFT.
# `circular` keeps a loop a loop.

def _s(f, fc):
    f = np.minimum(f, SR * 0.49999)
    return 1j * np.tan(np.pi * f / SR) / np.tan(np.pi * min(fc, SR * 0.49) / SR)


def filt(x, hp=None, lp=None, order=2, bells=(), res=None, circular=False):
    """hp / lp corner Hz. bells: (Hz, Q, dB). res: list of (Hz, Q, gain) band passes that replace the signal."""
    n = len(x)
    m = n if circular else _fast(n + int(SR * 0.12))
    f = np.fft.rfftfreq(m, 1 / SR)
    H = np.ones(len(f), complex)
    for _ in range(max(1, order // 2)):
        if hp:
            s = _s(f, hp)
            H *= s * s / (s * s + np.sqrt(2) * s + 1)
        if lp:
            s = _s(f, lp)
            H *= 1 / (s * s + np.sqrt(2) * s + 1)
    for fc, q, g in bells:
        a = 10 ** (g / 40)
        s = _s(f, fc)
        H *= (s * s + s * a / q + 1) / (s * s + s / (a * q) + 1)
    if res:
        R = np.zeros(len(f), complex)
        for fc, q, g in res:
            s = _s(f, fc)
            R += g * (s / q) / (s * s + s / q + 1)
        H *= R
    if x.ndim == 2:
        H = H[:, None]
    return np.fft.irfft(np.fft.rfft(x, m, axis=0) * H, m, axis=0)[:n]


def _fast(n):
    """Next length with small factors, so the FFT stays quick."""
    best = 1 << int(np.ceil(np.log2(n)))
    for k in (3, 5, 9, 15):
        p = k * (1 << max(0, int(np.ceil(np.log2(n / k)))))
        if n <= p < best:
            best = p
    return best


def moving_band(x, centre, width, tilt=0.0, circular=False):
    """Band pass whose centre (Hz) and width (octaves) follow curves. For noise: overlap-add of frames."""
    N, hop = 1024, 256
    n = len(x)
    y = np.pad(x, (N, N), mode="wrap" if circular else "constant")
    c = np.broadcast_to(centre, n)
    w = np.broadcast_to(width, n)
    win = np.sqrt(np.hanning(N + 1)[:N])
    f = np.maximum(np.fft.rfftfreq(N, 1 / SR), 1.0)
    out = np.zeros(len(y))
    for i in range(0, len(y) - N, hop):
        j = min(max(i + N // 2 - N, 0), n - 1)
        H = np.exp(-0.5 * (np.log2(f / c[j]) / (w[j] * 0.5)) ** 2)
        if tilt:
            H = H * (f / c[j]) ** tilt
        out[i:i + N] += np.fft.irfft(np.fft.rfft(y[i:i + N] * win) * H, N) * win
    return out[N:N + n] * 0.5


# ------------------------------------------------------------------ sources

def tone(freq, d=None):
    """Sine that follows a frequency curve."""
    if np.isscalar(freq):
        return np.sin(TAU * freq * secs(d))
    return np.sin(TAU * np.cumsum(freq) / SR)


def voiced(freq, slope=1.0, top=15000.0, breath=0.0, r=None):
    """Band-limited harmonic source for voices and bows: harmonics fall as 1/k^slope and fade before `top`."""
    ph = TAU * np.cumsum(freq) / SR
    out = np.zeros(len(freq))
    for k in range(1, min(int(top / np.min(freq)), 90) + 1):
        guard = np.clip((top - k * freq) / (top * 0.15), 0, 1)
        out += np.sin(k * ph) * guard / k ** slope
    if breath and r is not None:
        out += breath * r.standard_normal(len(freq)) * (0.6 + 0.4 * np.sin(ph))
    return out


def modes(d, freqs, amps, t60s, attack=0.0002):
    """A struck body: damped partials that start at zero."""
    t = secs(d)
    out = np.zeros(len(t))
    for f, a, q in zip(freqs, amps, t60s):
        if f < 18000:
            out += a * np.sin(TAU * f * t) * np.exp(-6.908 * t / q)
    return out * (1 - np.exp(-t / attack))


def contact(x, ms):
    """Soften a strike: convolve with a half-sine contact of the given length."""
    n = max(3, int(SR * ms / 1000))
    p = np.sin(np.pi * (np.arange(n) + 0.5) / n)
    return conv(x, p / p.sum())[:len(x)]


def wood(d, pitch, r, hard=0.5, ring=1.0):
    """Small wooden object. Pitch is the lowest clear mode."""
    ratio = np.array([1, 1.72, 2.41, 3.36, 4.62, 6.3]) * r.uniform(0.985, 1.015, 6)
    amp = np.array([1, 0.6, 0.5, 0.3, 0.2, 0.12]) * r.uniform(0.8, 1.2, 6)
    t60 = np.array([0.085, 0.06, 0.05, 0.035, 0.026, 0.02]) * ring
    x = modes(d, pitch * ratio, amp, t60)
    tick = filt(r.standard_normal(len(x)), hp=900, lp=5200) * strike_env(d, 0.0003, 0.012)
    return contact(x, 1.6 - 1.2 * hard) + tick * 0.22 * hard


def ceramic(d, pitch, r, ring=0.5, hard=0.8):
    """Glazed clay: inharmonic, each mode split into a slowly beating pair."""
    ratio = np.array([1, 1.53, 2.29, 3.17, 4.41, 5.83, 7.6])
    amp = np.array([1, 0.25, 0.7, 0.35, 0.35, 0.2, 0.12])
    f, a, q = [], [], []
    for k in range(7):
        slow = r.uniform(0.8, 2.6)
        base = pitch * ratio[k] * r.uniform(0.992, 1.008) if k else pitch
        f += [base, base + slow]
        a += [amp[k], amp[k] * r.uniform(0.25, 0.5)]
        q += [ring / (1 + 0.55 * k)] * 2
    return contact(modes(d, f, a, q), 0.9 - 0.7 * hard)


def brass(d, pitch, r, ring=1.0, hard=0.5):
    """A small brass fitting or bell with a clean octave and fifth."""
    ratio = np.array([0.5, 1, 1.2, 1.5, 2.0, 2.67, 3.02, 4.1, 5.4])
    amp = np.array([0.14, 1, 0.22, 0.16, 0.5, 0.2, 0.16, 0.12, 0.08])
    t60 = np.array([0.9, 1.1, 0.7, 0.5, 0.6, 0.3, 0.25, 0.16, 0.1]) * ring
    f = np.concatenate([pitch * ratio, pitch * ratio * 1.0012])
    x = modes(d, f, np.concatenate([amp, amp * 0.5]), np.concatenate([t60, t60]))
    return contact(x, 1.4 - 1.1 * hard)


def bubble(radius_mm, r, rise=0.1):
    """One air bubble (Minnaert pitch, damping after van den Doel)."""
    rad = radius_mm / 1000
    f0 = 3.0 / rad
    damp = 0.13 / rad + 0.0072 * rad ** -1.5
    d = min(6.0 / damp, 0.3)
    t = secs(d)
    f = f0 * (1 + rise * damp * t)
    return np.sin(TAU * np.cumsum(f) / SR) * np.exp(-damp * t) * (1 - np.exp(-t * f0 * 0.8)) * (1 - t / d)


def grains(d, density, r, sharp=2.2):
    """Sparse random ticks. `density` (per second) may be a curve. Sizes follow a power law, as in paper and sand."""
    n = int(round(SR * d))
    p = np.broadcast_to(density, n) / SR
    hit = r.random(n) < p
    x = np.zeros(n)
    x[hit] = r.random(hit.sum()) ** sharp * r.choice([-1, 1], hit.sum())
    return x


def paper(d, env, r, low=1100, high=7500, crackle=900):
    """Card stock: sliding hiss made of tiny snaps, coloured by a stiff sheet."""
    raw = r.standard_normal(len(env)) * 0.16 + grains(d, crackle * (0.15 + env), r, 3.0)[:len(env)] * 2.0
    sheet = filt(raw, res=[(low * 1.3, 1.6, 0.9), (low * 2.6, 2.0, 1.0), (low * 4.3, 1.8, 0.8), (high, 1.2, 0.5)])
    return filt(sheet, hp=low * 0.55, lp=high * 1.35) * env


def pluck(freq, d, r, t60=2.4, bright=0.5, pos=0.19, noise=0.45):
    """Karplus-Strong string with fractional tuning and a pluck position."""
    period = SR / freq
    N = int(period - 2)
    frac = period - 2 - N
    D = 1 + frac
    lag = np.array([np.prod([(D - m) / (k - m) for m in range(4) if m != k]) for k in range(4)])
    soft = 0.03 + 0.24 * (1 - bright) * min(1.0, 330 / freq + 0.25)
    loop = np.convolve([soft / 2, 1 - soft, soft / 2], lag) * 10 ** (-3 * period / (SR * t60))
    n = int(round(SR * d))
    P = int(np.ceil(period))
    # Half a finger-shaped displacement (strong fundamental), half noise with the pluck point combed out.
    shape = np.interp(np.arange(P), [0, pos * P, P - 1], [0, 1, 0])
    shape = (shape - shape.mean()) / shape.std()
    comb = max(1, int(round(pos * period)))
    hiss = r.uniform(-1, 1, P)
    hiss = hiss - np.roll(hiss, comb)
    hiss = (hiss - hiss.mean()) / hiss.std()
    ex = np.zeros(n)
    ex[:P] = (1 - noise) * shape + noise * hiss
    ex = filt(ex, lp=min(900 + 7000 * bright ** 1.5 + freq * 1.5, 14000))
    pad = N + 6
    y = np.zeros(n + pad)
    for s in range(0, n, N):
        e = min(s + N, n)
        past = y[pad + s - N - 5:pad + e - N]
        y[pad + s:pad + e] = ex[s:e] + np.convolve(past, loop, "valid")
    y = y[pad:]
    fade = min(int(SR * 0.08), n // 3)
    y[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade)) ** 2
    return y / (np.max(np.abs(y)) + 1e-9)


def conv(x, h):
    n = len(x) + len(h) - 1
    m = _fast(n)
    if x.ndim == 2 or h.ndim == 2:
        x, h = stereo(x), stereo(h)
    return np.fft.irfft(np.fft.rfft(x, m, axis=0) * np.fft.rfft(h, m, axis=0), m, axis=0)[:n]


def conv_loop(x, h):
    """Circular convolution: the reverb of the end is already present at the start."""
    n = len(x)
    folded = np.zeros((n, 2))
    place_loop(folded, h, 0, 1.0)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * np.fft.rfft(folded, axis=0), n, axis=0)


# ------------------------------------------------------------------ rooms

def room(name, t60, pre=0.004, warm=5200, build=0.004, early=8, spread=0.02):
    """Stereo impulse response: a few early taps, then noise that decays faster the higher it is."""
    r = rng_for("room-" + name)
    d = t60 * 1.25 + pre
    n = int(SR * d)
    t = np.arange(n) / SR
    noise = r.standard_normal((n, 2))
    shared = r.standard_normal(n)
    out = np.zeros((n, 2))
    edges = [90, 250, 700, 1800, 4200, 9000]
    decay = [0.95, 1.05, 1.0, 0.8, 0.55, 0.34, 0.2]
    agree = [0.95, 0.7, 0.35, 0.1, 0.0, 0.0, 0.0]
    for b in range(7):
        lo = edges[b - 1] if b else None
        hi = edges[b] if b < 6 else None
        mix = noise * np.sqrt(1 - agree[b]) + shared[:, None] * np.sqrt(agree[b])
        band = filt(mix, hp=lo, lp=hi)
        out += band * np.exp(-6.908 * t / (t60 * decay[b]))[:, None]
    out *= (1 - np.exp(-t / build))[:, None]
    out = np.roll(out, int(pre * SR), axis=0)
    out[:int(pre * SR)] = 0
    out /= np.sqrt(np.sum(out ** 2) / 2)
    taps = np.zeros((n, 2))
    for k in range(early):
        at = pre + spread * (k + r.uniform(0.2, 1)) / early * 1.6
        side = r.uniform(0.25, 1)
        g = 0.5 * 0.8 ** k * r.choice([-1, 1])
        i = int(at * SR)
        taps[i, k % 2] += g
        taps[min(i + int(r.uniform(8, 26)), n - 1), 1 - k % 2] += g * side
    out = out + filt(taps, hp=200, lp=warm)
    out = filt(out, hp=110, lp=warm * 1.6)
    fade = int(n * 0.2)
    out[-fade:] *= (np.cos(np.linspace(0, np.pi / 2, fade)) ** 2)[:, None]
    # Same energy in both ears, or every tail would lean the same way.
    return out / np.sqrt(np.sum(out ** 2, axis=0))


_rooms = {}


def in_room(x, name, wet, tail=None):
    """Dry plus reverb. `wet` is the energy ratio of the room to the direct sound."""
    if name not in _rooms:
        _rooms[name] = {
            "cabin": lambda: room("cabin", 0.42, 0.003, 4200, 0.003, 9, 0.016),
            "night": lambda: room("night", 1.5, 0.012, 4800, 0.012, 7, 0.03),
            "hall": lambda: room("hall", 3.0, 0.022, 4400, 0.03, 6, 0.045),
        }[name]()
    x = stereo(x)
    out = conv(x, _rooms[name]) * wet
    out[:len(x)] += x
    return out if tail is None else out[:int(SR * tail)]


# ------------------------------------------------------------------ level and output

def drive(x, amount):
    """Gentle saturation at four times the rate, so no partial folds back."""
    n = len(x)
    m = _fast(n + 512)
    X = np.fft.rfft(x, m, axis=0)
    up = np.zeros((m * 2 + 1,) + X.shape[1:], complex)
    up[:len(X)] = X
    y = np.tanh(np.fft.irfft(up, m * 4, axis=0) * 4 * amount) / amount
    return np.fft.irfft(np.fft.rfft(y, axis=0)[:len(X)], m, axis=0)[:n] / 4


def true_peak(x):
    x = stereo(x)
    m = _fast(len(x) + 64)
    X = np.fft.rfft(x, m, axis=0)
    up = np.zeros((m * 2 + 1, 2), complex)
    up[:len(X)] = X
    return float(np.max(np.abs(np.fft.irfft(up, m * 4, axis=0)))) * 4


def weigh(x, circular=False):
    """Approximate K weighting: ears care less for rumble and more above 1.5 kHz."""
    n = len(x)
    m = n if circular else _fast(n + 4096)
    f = np.fft.rfftfreq(m, 1 / SR)
    s = _s(f, 38)
    H = s * s / (s * s + 2 * s + 1)
    s = _s(f, 1500)
    H = H * (1.585 * s * s + 1.78 * s + 1) / (s * s + np.sqrt(2) * s + 1)
    return np.fft.irfft(np.fft.rfft(stereo(x), m, axis=0) * H[:, None], m, axis=0)[:n]


def loudness(x, window=0.2):
    """Loudest 200 ms in dB. Short ticks count as quieter than long notes, as they do to the ear."""
    p = np.mean(weigh(x) ** 2, axis=1)
    w = int(SR * window)
    c = np.cumsum(np.concatenate([[0], p, np.zeros(w)]))
    return 10 * np.log10(np.max(c[w:] - c[:-w]) / w + 1e-20)


def small(x):
    """What a laptop speaker keeps: next to nothing below 200 Hz."""
    return filt(stereo(x), hp=210, order=4)


def finish(x, level, ceiling=-1.5, hp=32, floor=-66):
    """Remove DC, set the level, keep the true peak under the ceiling, trim and fade the tail."""
    x = filt(stereo(x), hp=hp)
    x = x * db(level - loudness(x))
    over = true_peak(x) / db(ceiling)
    held = 0.0
    if over > 1:
        # Round the peak off a little before turning the whole cue down.
        k = min(over, 1.7)
        x = drive(x / db(ceiling), 0.55 * k) * db(ceiling)
        x = x * min(1.0, db(level - loudness(x)))
        over = max(true_peak(x) / db(ceiling), 1.0)
        x = x / over
        held = 20 * np.log10(over)
    e = np.max(np.abs(x), axis=1)
    live = np.nonzero(e > max(db(floor), e.max() * db(-58)))[0]
    end = min(len(x), live[-1] + int(SR * 0.02))
    x = x[:end].copy()
    fade = min(int(SR * 0.05), end // 3)
    x[-fade:] *= (np.cos(np.linspace(0, np.pi / 2, fade)) ** 2)[:, None]
    x[:24] *= np.linspace(0, 1, 24)[:, None]
    return x, held


def save_wav(path, x, seed=1):
    r = np.random.default_rng(seed)
    x = stereo(x)
    # Triangular dither keeps the quiet reverb tails smooth at 16 bits.
    lsb = (r.random(x.shape) - r.random(x.shape)) * (np.abs(x) > 0)
    q = np.clip(np.round(x * 32767 + lsb), -32768, 32767).astype("<i2")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(q.tobytes())


def load_wav(path):
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
        return stereo(x.reshape(-1, ch) if ch == 2 else x)
