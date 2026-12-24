"""Measures every cue and draws spectrogram sheets. Nobody's ears are involved; this only catches what numbers can.
  python3.13 art/audio/check.py [folder for PNGs]    exits 1 when a limit is broken."""
import glob
import os
import struct
import subprocess
import sys
import zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import SR, OUT, load_wav, loudness, note, small, true_peak, weigh

SHOTS = os.path.normpath(os.path.join(OUT, "..", "..", "_shots", "audio"))
FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-. ", (
    "25755 65656 34443 65556 74647 74644 34553 55755 72227 11152 55655 44447 57755 65555 25552 65644 25563 65655 34216 72222 "
    "55557 55552 55775 55255 55222 71247 25552 26227 61247 61216 55711 74616 34652 71222 25252 25316 00007 00700 00002 00000").split()))
# Strongest partial expected from each pitched cue, with the moment to listen.
PITCH = {"pulse_0": ("B4", 0.1), "pulse_1": ("E5", 0.1), "pulse_2": ("A5", 0.1), "stat_up": ("E6", 0.2),
         "stat_down": ("E4", 0.18), "mote_1": ("E5", 0.05), "mote_2": ("B5", 0.25), "round": ("E5", 0.5),
         "beacon": ("E3", 0.7), "rival": ("B3", 0.55), "heal": ("E5", 0.85), "call_owl_a": ("G4", 0.5), "call_owl_b": ("F#4", 0.5)}
# The moment a cue must peak, so the picture and the sound meet.
SYNC = {"summon": 0.40, "lunge": 0.27, "bolt_fall": 0.33, "impact": 0.01, "impact_heavy": 0.01, "guard": 0.01, "flood": 0.58}


def text(img, x, y, s, c=(235, 225, 200), k=2):
    for ch in s.upper():
        g = FONT.get(ch, "00000")
        for j in range(5):
            for i in range(3):
                if int(g[j]) >> (2 - i) & 1:
                    img[y + j * k:y + j * k + k, x + i * k:x + i * k + k] = c
        x += 4 * k


def png(path, img):
    h, w, _ = img.shape
    raw = b"".join(b"\0" + img[y].astype(np.uint8).tobytes() for y in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 6)) + ch(b"IEND", b""))


def heat(v):
    v = np.clip(v, 0, 1)[..., None]
    stops = np.array([[9, 14, 28], [28, 52, 92], [42, 130, 140], [226, 178, 92], [255, 248, 226]], float)
    i = np.minimum((v * 4).astype(int), 3)
    return (stops[i[..., 0]] * (1 - (v * 4 - i)) + stops[i[..., 0] + 1] * (v * 4 - i))


def panel(x, w, h, span=None, lo=60, hi=17000, floor=-78):
    """Waveform strip over a log-frequency spectrogram."""
    N = 1024 if len(x) < SR * 6 else 4096
    m = x.mean(1)
    span = span or len(m) / SR
    img = np.zeros((h, w, 3))
    img[:] = (9, 14, 28)
    wh = h // 5
    xs = (np.arange(w) * span / w * SR).astype(int)
    step = max(1, int(span / w * SR))
    pad = np.pad(m, (N // 2, N + step))
    win = np.hanning(N)
    fr = np.geomspace(lo, hi, h - wh) * N / SR
    a, b = np.floor(fr).astype(int), fr - np.floor(fr)
    top = max(np.max(np.abs(x)), 1e-6)
    for c, s in enumerate(xs):
        if s >= len(m):
            break
        seg = m[s:s + step]
        k = int(np.max(np.abs(seg)) / top * wh / 2) if len(seg) else 0
        img[wh // 2 - k:wh // 2 + k + 1, c] = (201, 151, 74)
        X = 20 * np.log10(np.abs(np.fft.rfft(pad[s:s + N] * win)) / (N / 4) + 1e-9)
        col = X[a] * (1 - b) + X[a + 1] * b
        img[wh:, c] = heat((col[::-1] - floor) / -floor * 1.15)
    for f in (100, 1000, 10000):
        y = wh + int((h - wh) * (1 - np.log(f / lo) / np.log(hi / lo)))
        img[y, ::6] = (90, 100, 120)
    return img


def sheet(path, items, cols=7, w=226, h=170):
    rows = -(-len(items) // cols)
    img = np.zeros((rows * (h + 26) + 6, cols * (w + 8) + 8, 3))
    img[:] = (18, 26, 46)
    for i, (name, x) in enumerate(items):
        X, Y = 8 + (i % cols) * (w + 8), 6 + (i // cols) * (h + 26)
        text(img, X, Y + 3, "%s %.2f" % (name, len(x) / SR))
        img[Y + 18:Y + 18 + h, X:X + w] = panel(x, w, h)
    png(path, img)


def pitch(x, at, near):
    s = x.mean(1)[int(at * SR):int(at * SR) + 16384]
    s = np.pad(s * np.hanning(len(s)), (0, 131072 - len(s)))
    X = np.abs(np.fft.rfft(s))
    f = np.fft.rfftfreq(131072, 1 / SR)
    band = (f > near * 0.5) & (f < near * 2.2)
    return f[band][np.argmax(X[band])]


def measure(name, x):
    m = x.mean(1)
    X = np.abs(np.fft.rfft(m * 1.0)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    e = np.sqrt(np.convolve(m ** 2, np.ones(220) / 220, "same"))
    side = (x[:, 0] - x[:, 1]) / 2
    return {
        "len": len(x) / SR, "peak": 20 * np.log10(true_peak(x)), "rms": 10 * np.log10(np.mean(x ** 2)), "loud": loudness(x), "lap": loudness(small(x)),
        "cent": np.sum(X * f) / np.sum(X), "dc": abs(m.mean()), "top": np.argmax(e) / SR, "air": 10 * np.log10(X[f > 15000].sum() / X.sum() + 1e-12),
        "edge": max(np.abs(x[0]).max(), np.abs(x[-1]).max()), "width": 10 * np.log10(np.mean(side ** 2) / np.mean(m ** 2) + 1e-9),
        "mono": 10 * np.log10(2 * np.mean(m ** 2) / np.mean(x[:, 0] ** 2 + x[:, 1] ** 2) + 1e-9)}


LONG = {"music_base": 76.8, "music_melody": 76.8, "music_pulse": 76.8, "ambience": 57.6, "victory": 0, "defeat": 0, "draw": 0}


def long_files(where, bad):
    """The compressed files, decoded: level, balance, and one tall picture. The joins are checked in the engine."""
    w, h = 1500, 190
    img = np.zeros((len(LONG) * (h + 24) + 6, w + 16, 3))
    img[:] = (18, 26, 46)
    for i, (name, loop) in enumerate(LONG.items()):
        raw = subprocess.run(["/opt/homebrew/bin/ffmpeg", "-loglevel", "error", "-i", os.path.join(OUT, name + ".mp3"), "-f", "f32le", "-ac", "2", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, "<f4").reshape(-1, 2).astype(float)
        if loop and len(x) < (loop + 0.1) * SR:
            bad.append("%s is shorter than its loop" % name)
        left, right = x.std(0)
        peak, side = 20 * np.log10(true_peak(x)), 20 * np.log10(left / right)
        if peak > -1.0:
            bad.append("%s true peak %.2f dBFS" % (name, peak))
        if abs(side) > 2.5:
            bad.append("%s leans %.1f dB to one side" % (name, side))
        print("%-16s %5.2f %6.1f dBFS  %6.1f LUFS approx  balance %+.1f dB" % (name, len(x) / SR, peak, 10 * np.log10(np.mean(weigh(x) ** 2)), side))
        y = 6 + i * (h + 24)
        text(img, 8, y + 2, "%s %.1f" % (name, len(x) / SR))
        img[y + 18:y + 18 + h, 8:8 + w] = panel(x / np.max(np.abs(x)) * 0.7, w, h, lo=40, hi=16000, floor=-90)
    png(os.path.join(where, "music.png"), img)


def main():
    where = sys.argv[1] if len(sys.argv) > 1 else SHOTS
    files = sorted(glob.glob(os.path.join(OUT, "*.wav")))
    bad, items = [], []
    print("%-16s %5s %6s %6s %6s %6s %6s %5s %6s %6s %6s" % ("cue", "sec", "tpeak", "loud", "laptop", "rms", "centr", "crest", "width", "mono", "air"))
    for p in files:
        name = os.path.basename(p)[:-4]
        base = name[:-2] if name[-2:] in ("_a", "_b", "_c") else name
        x = load_wav(p)
        m = measure(name, x)
        note_ = ""
        key = name if name in PITCH else base
        if key in PITCH:
            want = note(PITCH[key][0])
            cents = 1200 * np.log2(pitch(x, PITCH[key][1], want) / want)
            note_ = "%s %+.0f cents" % (PITCH[key][0], cents)
            if abs(cents) > (25 if "owl" in name else 9):
                bad.append("%s is off pitch: %s" % (name, note_))
        if base in SYNC and abs(m["top"] - SYNC[base]) > 0.06:
            bad.append("%s peaks at %.3f s, wanted %.2f" % (name, m["top"], SYNC[base]))
        if m["peak"] > -1.0:
            bad.append("%s true peak %.2f dBFS" % (name, m["peak"]))
        if m["loud"] - m["lap"] > 7:
            bad.append("%s loses %.1f dB on small speakers" % (name, m["loud"] - m["lap"]))
        if m["dc"] > 5e-4:
            bad.append("%s DC %.5f" % (name, m["dc"]))
        if m["edge"] > 0.0012:
            bad.append("%s starts or ends away from zero: %.4f" % (name, m["edge"]))
        if m["mono"] < -3:
            bad.append("%s loses %.1f dB in mono" % (name, m["mono"]))
        print("%-16s %5.2f %6.1f %6.1f %6.1f %6.1f %6.0f %5.2f %6.1f %6.1f %6.0f  %s" % (name, m["len"], m["peak"], m["loud"], m["lap"], m["rms"], m["cent"], m["top"], m["width"], m["mono"], m["air"], note_))
        if not name.endswith(("_b", "_c")) or name in ("mote_b",):
            items.append((base, x))
    half = (len(items) + 1) // 2
    sheet(os.path.join(where, "cues_1.png"), items[:half])
    sheet(os.path.join(where, "cues_2.png"), items[half:])
    long_files(where, bad)
    size = sum(os.path.getsize(f) for f in glob.glob(os.path.join(OUT, "*")))
    print("%d cue files, folder %.1f MB" % (len(files), size / 1e6))
    print("PROBLEMS:\n  " + "\n  ".join(bad) if bad else "all limits hold")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
