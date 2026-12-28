"""
PRESENCE - Procedural sound effect & music synthesizer.
Physically inspired synthesis (modal resonators, stick-slip friction, filtered noise, convolution reverb).
Outputs 16-bit 48 kHz WAV files.
"""
import os
import numpy as np
from scipy import signal
from scipy.io import wavfile

OUT = r"D:\Unreal\Presence\SourceArt\Audio"
os.makedirs(OUT, exist_ok=True)
SR = 48000
rng = np.random.default_rng(2026)


# ---------------------------------------------------------------- helpers
def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def norm(x, peak=0.89):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * peak


def save(name, x, peak=0.89):
    x = norm(x, peak)
    if x.ndim == 2:
        data = (x.T * 32767).astype(np.int16)
    else:
        data = (x * 32767).astype(np.int16)
    wavfile.write(os.path.join(OUT, name), SR, data)
    print("saved", name)


def env_ad(n, a, d):
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-6), np.exp(-(t - a) / max(d, 1e-6)))
    return e


def bandpass(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lowpass(x, f, order=2):
    sos = signal.butter(order, f, btype="low", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def highpass(x, f, order=2):
    sos = signal.butter(order, f, btype="high", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def resonator_bank(exc, modes):
    """modes: list of (freq, decay_seconds, gain)"""
    out = np.zeros_like(exc)
    for f, dec, g in modes:
        r = np.exp(-1.0 / (dec * SR))
        w = 2 * np.pi * f / SR
        b = [1 - r]
        a = [1, -2 * r * np.cos(w), r * r]
        out += signal.lfilter(b, a, exc) * g
    return out


def pink(n):
    w = rng.standard_normal(n)
    F = np.fft.rfft(w)
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = 1
    F /= np.sqrt(f)
    return norm(np.fft.irfft(F, n), 1.0)


def reverb(x, rt=1.2, mix=0.25, predelay=0.012, bright=6000, stereo=False):
    n = int(rt * SR)
    t = np.arange(n) / SR
    def ir_one(seed):
        r = np.random.default_rng(seed)
        ir = r.standard_normal(n) * np.exp(-6.9 * t / rt)
        ir = lowpass(ir, bright)
        pd = int(predelay * SR)
        ir = np.concatenate([np.zeros(pd), ir])
        return ir / np.sqrt(np.sum(ir ** 2))
    if stereo:
        if x.ndim == 1:
            x = np.stack([x, x])
        outs = []
        for ch, seed in zip(x, (11, 12)):
            wet = signal.fftconvolve(ch, ir_one(seed))[: len(ch) + n]
            dry = np.concatenate([ch, np.zeros(len(wet) - len(ch))])
            outs.append(dry * (1 - mix) + wet * mix * 0.6)
        return np.stack(outs)
    wet = signal.fftconvolve(x, ir_one(7))
    dry = np.concatenate([x, np.zeros(len(wet) - len(x))])
    return dry * (1 - mix) + wet * mix * 0.6


def make_loop(x, xfade):
    """Crossfade the tail into the head for a seamless loop (works for mono / stereo)."""
    nx = int(xfade * SR)
    if x.ndim == 1:
        head, body, tail = x[:nx], x[nx:-nx], x[-nx:]
        ramp = np.linspace(0, 1, nx)
        return np.concatenate([tail * (1 - ramp) + head * ramp, body])
    out = []
    for ch in x:
        out.append(make_loop(ch, xfade))
    return np.stack(out)


def fade(x, fin=0.005, fout=0.05):
    a, b = int(fin * SR), int(fout * SR)
    y = x.copy()
    if y.ndim == 1:
        y[:a] *= np.linspace(0, 1, a)
        y[-b:] *= np.linspace(1, 0, b)
    else:
        y[:, :a] *= np.linspace(0, 1, a)
        y[:, -b:] *= np.linspace(1, 0, b)
    return y


# ---------------------------------------------------------------- door creak (crisp realistic wooden hinge creak - "gicirti")
def door_creak(seed, dur=2.2, f_start=170, f_peak=520, f_end=240, intensity=1.0):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = np.interp(t, [0, dur * 0.14, dur * 0.42, dur * 0.72, dur],
                   [f_start, f_peak * 0.68, f_peak, f_peak * 0.82, f_end])
    # Stick-slip hinge rate wobble + creaky harmonic sawtooth
    wob = lowpass(r.standard_normal(n), 14.0) * 65.0
    freq = np.clip(f0 + wob, 95.0, 820.0)
    ph = np.cumsum(freq / SR)
    s = 2.0 * (ph - np.floor(ph + 0.5))
    # Shape with door wood resonances (warm mid-range creak, zero static hiss)
    creak = resonator_bank(s * 0.25, [(260, 0.025, 0.9), (540, 0.02, 1.0), (960, 0.014, 0.65), (1450, 0.01, 0.35)])
    creak = bandpass(creak, 180, 2200)
    # Slow stick-slip squeak bursts
    slip_rate = np.interp(t, [0, dur * 0.5, dur], [18.0, 32.0, 12.0])
    slip = 0.45 + 0.55 * np.maximum(0.0, np.sin(2 * np.pi * np.cumsum(slip_rate / SR)))
    amp = np.interp(t, [0, 0.08, dur * 0.45, dur * 0.85, dur], [0.0, 0.95, 1.0, 0.6, 0.0]) * intensity
    x = reverb(creak * amp * slip, rt=0.95, mix=0.22)
    return fade(x, 0.015, 0.22)


def footstep_wood(seed):
    r = np.random.default_rng(seed)
    n = int(0.38 * SR)
    t = np.arange(n) / SR
    heel = np.sin(2 * np.pi * (r.uniform(68, 84) * np.exp(-t * 14.0) + 42.0) * t) * np.exp(-t / 0.045)
    thump = lowpass(r.standard_normal(n), 320) * env_ad(n, 0.003, 0.028) * 0.45
    toe_i = int(0.06 * SR)
    toe = np.zeros(n)
    m = n - toe_i
    tt = np.arange(m) / SR
    toe[toe_i:] = np.sin(2 * np.pi * 62.0 * tt) * np.exp(-tt / 0.03) * 0.45
    x = lowpass(reverb(heel + thump + toe, rt=0.45, mix=0.15), 900)
    return fade(x, 0.003, 0.06)


def footstep_tile(seed):
    r = np.random.default_rng(seed)
    n = int(0.34 * SR)
    t = np.arange(n) / SR
    tap = np.sin(2 * np.pi * r.uniform(130, 165) * t) * np.exp(-t / 0.022) * 0.7
    thud = np.sin(2 * np.pi * 85.0 * t) * np.exp(-t / 0.03) * 0.5
    click = lowpass(r.standard_normal(n), 1100) * env_ad(n, 0.001, 0.010) * 0.22
    x = lowpass(reverb(tap + thud + click, rt=0.6, mix=0.22), 1800)
    return fade(x, 0.002, 0.05)


# ---------------------------------------------------------------- impacts
def impact(modes, dur, strike_noise=0.25, noise_band=(500, 6000)):
    n = int(dur * SR)
    exc = np.zeros(n)
    exc[0] = 1.0
    exc[1:200] += rng.standard_normal(199) * np.exp(-np.arange(199) / 30) * 0.4
    x = resonator_bank(exc, modes)
    nz = bandpass(rng.standard_normal(n), *noise_band) * env_ad(n, 0.0005, 0.018) * strike_noise
    return x + nz


def place(dst, src, at, gain=1.0):
    i = int(at * SR)
    end = min(len(dst), i + len(src))
    dst[i:end] += src[: end - i] * gain


def pan_drop():
    dur = 3.0
    out = np.zeros(int(dur * SR))
    pan_modes = [(318, 1.4, 1.0), (747, 1.1, 0.8), (1263, 0.9, 0.6), (1897, 0.7, 0.45),
                 (2716, 0.5, 0.35), (3633, 0.35, 0.25), (4851, 0.25, 0.15)]
    def hit(g, damp=1.0):
        m = [(f * rng.uniform(0.995, 1.005), d * damp, a) for f, d, a in pan_modes]
        return impact(m, 2.2, strike_noise=0.5) * g
    place(out, hit(1.0), 0.0)
    place(out, hit(0.55, 0.6), 0.21)
    place(out, hit(0.35, 0.45), 0.36)
    place(out, hit(0.22, 0.35), 0.47)
    # spinning rattle on the floor
    t0 = 0.55
    times = t0 + np.cumsum(np.geomspace(0.06, 0.012, 26))
    for k, tt in enumerate(times):
        place(out, hit(0.16 * (1 - k / 30), 0.12), tt)
    out = reverb(out, rt=0.9, mix=0.28)
    return fade(out, 0.001, 0.3)


def wood_fall():
    out = np.zeros(int(1.4 * SR))
    m = [(110, 0.09, 1.0), (240, 0.06, 0.7), (530, 0.04, 0.5), (1100, 0.025, 0.3)]
    place(out, impact(m, 1.0, 0.6, (200, 3000)), 0.0)
    place(out, impact(m, 1.0, 0.4, (200, 3000)) * 0.4, 0.14)
    place(out, impact(m, 1.0, 0.3, (200, 3000)) * 0.15, 0.24)
    return fade(reverb(out, 0.8, 0.25), 0.001, 0.2)


def ceramic_break():
    out = np.zeros(int(2.2 * SR))
    m = [(1450, 0.25, 1.0), (2900, 0.18, 0.7), (4300, 0.12, 0.5), (6100, 0.08, 0.3)]
    place(out, impact(m, 1.2, 1.2, (1500, 12000)), 0.0)
    for k in range(40):
        at = 0.01 + rng.exponential(0.18)
        mm = [(f * rng.uniform(1.2, 2.6), d * 0.3, a) for f, d, a in m]
        place(out, impact(mm, 0.3, 0.6, (3000, 14000)) * rng.uniform(0.05, 0.3) * np.exp(-at * 2), at)
    return fade(reverb(out, 0.9, 0.25), 0.001, 0.2)


def book_fall():
    out = np.zeros(int(1.0 * SR))
    n = len(out)
    thud = lowpass(rng.standard_normal(n), 900) * env_ad(n, 0.001, 0.05)
    flap = bandpass(rng.standard_normal(n), 1500, 7000) * env_ad(n, 0.002, 0.03) * 0.4
    out += thud + flap
    out += np.roll(thud, int(0.11 * SR)) * 0.25
    return fade(reverb(out, 0.7, 0.2), 0.001, 0.15)


def door_close():
    dur = 1.6
    n = int(dur * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * 62 * t) * np.exp(-t / 0.09) + np.sin(2 * np.pi * 118 * t) * np.exp(-t / 0.06) * 0.5
    body = lowpass(rng.standard_normal(n), 700) * env_ad(n, 0.001, 0.06) * 0.6
    latch = impact([(2300, 0.03, 1.0), (4100, 0.02, 0.6), (5600, 0.015, 0.4)], dur, 0.3) * 0.35
    out = thump + body
    place(out, latch, 0.012)
    return fade(reverb(out, 1.1, 0.3), 0.001, 0.25)


def door_locked():
    out = np.zeros(int(1.4 * SR))
    click = [(1800, 0.02, 1.0), (3200, 0.015, 0.7), (5200, 0.01, 0.4)]
    knock = [(140, 0.05, 1.0), (330, 0.035, 0.6)]
    for at, g in ((0.0, 1.0), (0.13, 0.8), (0.29, 0.9), (0.44, 0.6)):
        place(out, impact(click, 0.3, 0.3) * g * 0.6, at)
        place(out, impact(knock, 0.4, 0.4, (100, 1500)) * g, at + 0.006)
    return fade(reverb(out, 0.8, 0.22), 0.001, 0.2)


def unlock_click():
    out = np.zeros(int(0.8 * SR))
    place(out, impact([(2100, 0.03, 1.0), (3700, 0.02, 0.6), (6100, 0.012, 0.3)], 0.5, 0.4), 0.0)
    place(out, impact([(1500, 0.04, 1.0), (2600, 0.03, 0.5)], 0.5, 0.3) * 0.7, 0.07)
    return fade(reverb(out, 0.7, 0.25), 0.001, 0.15)


def rustle(dur, density, band=(180, 650)):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.zeros(n)
    for _ in range(density):
        c = rng.uniform(0.06, dur - 0.06)
        w = rng.uniform(0.04, 0.14)
        env += np.exp(-((t - c) / w) ** 2) * rng.uniform(0.4, 1.0)
    x = lowpass(rng.standard_normal(n), band[1]) * env
    return fade(reverb(x, 0.45, 0.12), 0.02, 0.12)


# ---------------------------------------------------------------- scare / music elements
def saw(f, t, detune=0.0):
    ph = (f * (1 + detune)) * t
    return 2 * (ph - np.floor(ph + 0.5))


def stinger():
    dur = 5.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    # reversed swell leading into the hit (0 - 0.5 s)
    sw_n = int(0.5 * SR)
    swell = highpass(rng.standard_normal(sw_n), 300) * np.linspace(0, 1, sw_n) ** 3 * 0.5
    # boom
    boom = np.sin(2 * np.pi * (48 * np.exp(-t / 0.8) + 28) * t) * np.exp(-t / 1.1)
    boom += lowpass(rng.standard_normal(n), 180) * np.exp(-t / 0.5) * 0.8
    # dissonant string screech cluster
    cl = np.zeros(n)
    for f in (1046, 1108, 1174, 1244, 1318, 1480, 1568):
        vib = 1 + 0.008 * np.sin(2 * np.pi * rng.uniform(5, 7) * t)
        rise = 1 + 0.06 * (1 - np.exp(-t / 1.5))
        cl += saw(f * vib * rise, t) * rng.uniform(0.4, 1.0)
    cl = bandpass(cl, 700, 6000) * np.exp(-t / 1.6) * 0.35
    metal = resonator_bank(highpass(rng.standard_normal(n), 2000) * np.exp(-t / 0.05),
                           [(613, 3.0, 1.0), (1567, 2.5, 0.7), (2711, 2.0, 0.5), (4097, 1.5, 0.3)]) * 0.3
    hit = boom + cl + metal
    out = np.concatenate([swell, hit])
    out = reverb(out, 3.0, 0.45, stereo=True)
    return fade(out, 0.01, 0.6)


def siren(dur=16.0):
    t = t_axis(dur)
    # wail: sweeping 650 <-> 1450 Hz, 5.3 s period
    lfo = 0.5 - 0.5 * np.cos(2 * np.pi * t / 5.3)
    f = 650 + 800 * lfo
    ph = np.cumsum(f / SR)
    tone = np.sign(np.sin(2 * np.pi * ph)) * 0.5 + np.sin(2 * np.pi * ph) * 0.5
    tone = bandpass(tone, 400, 4500)
    # distance: lowpass, doppler-ish slight amplitude wobble
    tone = lowpass(tone, 2600) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.3 * t))
    out = reverb(tone, 2.4, 0.55, predelay=0.05, bright=3500, stereo=True)
    out = out[:, : len(t)]
    return make_loop(out, 1.0)


def heartbeat(dur=8.0, bpm=78):
    n = int(dur * SR)
    out = np.zeros(n)
    beat = 60.0 / bpm
    def thump(g):
        m = int(0.35 * SR)
        tt = np.arange(m) / SR
        return (np.sin(2 * np.pi * 52 * tt) * np.exp(-tt / 0.07) + lowpass(rng.standard_normal(m), 120) * np.exp(-tt / 0.04) * 0.5) * g
    k = 0.0
    while k < dur - 0.4:
        place(out, thump(1.0), k)
        place(out, thump(0.65), k + 0.28)
        k += beat
    return make_loop(fade(out, 0.001, 0.01), 0.05)


def intercom_buzz():
    dur = 2.4
    t = t_axis(dur)
    tone = np.zeros_like(t)
    for (a, b, f) in ((0.0, 0.45, 880), (0.6, 1.05, 660), (1.4, 1.85, 880)):
        m = (t >= a) & (t < b)
        tone[m] = np.sign(np.sin(2 * np.pi * f * t[m])) * 0.6
    tone = bandpass(tone, 300, 3500)
    return fade(reverb(tone, 0.6, 0.2), 0.005, 0.1)


def peephole_click():
    out = np.zeros(int(0.5 * SR))
    place(out, impact([(3100, 0.02, 1.0), (5200, 0.012, 0.5)], 0.3, 0.5), 0.0)
    out += bandpass(rng.standard_normal(len(out)), 2000, 8000) * env_ad(len(out), 0.01, 0.06) * 0.15
    return fade(out, 0.001, 0.1)


def rope_creak(dur=6.0):
    out = np.zeros(int(dur * SR))
    for k in range(3):
        c = door_creak(500 + k, dur=1.6, f_start=40, f_peak=90, f_end=55, intensity=0.8)
        c = lowpass(c, 1800)
        place(out, c, 0.3 + k * 1.9, 0.9)
    return make_loop(out, 0.3)


def head_whisper():
    """Short breathy, formant-filtered whisper-like hiss used with the head peek."""
    dur = 2.2
    n = int(dur * SR)
    t = np.arange(n) / SR
    src = rng.standard_normal(n)
    env = np.interp(t, [0, 0.15, 0.6, 0.9, 1.4, 2.2], [0, 1, 0.4, 0.9, 0.3, 0])
    x = np.zeros(n)
    for f1, f2 in ((700, 1200), (400, 2300), (600, 1000)):
        x += bandpass(src, f1 * 0.85, f1 * 1.15) * 0.7 + bandpass(src, f2 * 0.9, f2 * 1.1) * 0.5
    x *= env
    out = reverb(x, 1.4, 0.45, stereo=True)
    return fade(out, 0.01, 0.3)


def breathing_sprint(dur=4.8):
    """Warm, rhythmic heavy panting/breathing loop for sprinting (zero harsh hiss)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    cycle = 0.80  # ~75 breaths/min heavy sprint pace
    k = 0.0
    while k < dur - 0.6:
        # Inhale (soft chesty 350-850 Hz) + exhale (deeper 240-650 Hz)
        for offset, d, band, gain in ((0.0, 0.24, (320, 820), 0.55), (0.30, 0.32, (240, 680), 0.85)):
            m = int(d * SR)
            tt = np.arange(m) / SR
            env = np.sin(np.pi * tt / d) ** 1.6
            br = bandpass(rng.standard_normal(m), *band) * env * gain
            br = lowpass(br, 1100)
            place(out, br, k + offset, 1.0)
        k += cycle
    return make_loop(reverb(out, 0.35, 0.12)[:n], 0.15)


def neck_breath():
    """Chilling 1.4s single cold breath + subtle floorboard creak behind player's neck."""
    dur = 1.4
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip((t - 0.15) / 0.85, 0.0, 1.0)) ** 1.8
    br = bandpass(rng.standard_normal(n), 280, 950) * env * 0.8
    br = lowpass(br, 1100)
    # Subtle single wood creak right before the breath
    cr = door_creak(99, dur=0.45, f_start=140, f_peak=260, f_end=160, intensity=0.35)
    out = np.zeros(n)
    place(out, cr, 0.0, 0.45)
    out += br
    return fade(reverb(out, 0.65, 0.20)[:n], 0.01, 0.20)


def tv_static(dur=6.0):
    """Warm muffled CRT TV static buzz (60Hz hum + soft filtered crackle)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    hum = np.sin(2 * np.pi * 50 * t) * 0.25 + np.sin(2 * np.pi * 100 * t) * 0.12
    crackle = bandpass(rng.standard_normal(n), 350, 1800) * 0.35
    x = lowpass(hum + crackle, 1900)
    return make_loop(x, 0.2)


# ---------------------------------------------------------------- ambience (clean, warm, zero high-freq static hiss)
def room_tone(dur=40.0):
    t = t_axis(dur)
    hum = np.sin(2 * np.pi * 50 * t) * 0.35 + np.sin(2 * np.pi * 100 * t) * 0.18
    hum *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.15 * t)
    air = lowpass(pink(len(t)), 110) * 0.25
    far = np.zeros_like(t)
    for _ in range(5):
        place(far, lowpass(impact([(75, 0.09, 1.0), (140, 0.05, 0.4)], 0.5, 0.15, (60, 300)), 220) * rng.uniform(0.15, 0.3),
              rng.uniform(2, dur - 2))
    x = lowpass(hum * 0.3 + air + far, 300)
    return make_loop(x, 2.0)


def clock_tick(dur=10.0):
    out = np.zeros(int(dur * SR))
    tick = lowpass(impact([(2100, 0.012, 1.0), (1100, 0.018, 0.6)], 0.15, 0.15), 2400)
    tock = lowpass(impact([(1700, 0.014, 1.0), (900, 0.02, 0.6)], 0.15, 0.15), 2000)
    for k in range(int(dur)):
        place(out, tick if k % 2 == 0 else tock, k + 0.01, 0.8)
    out = reverb(out, 0.5, 0.22)[: len(out)]
    return make_loop(out, 0.02)


def kombi_hum(dur=30.0):
    t = t_axis(dur)
    burner = lowpass(pink(len(t)), 120) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.11 * t)) * 0.45
    pump = np.sin(2 * np.pi * 47 * t) * 0.22 + np.sin(2 * np.pi * 94 * t) * 0.10
    return make_loop(lowpass(burner + pump, 180), 1.5)


def night_street(dur=30.0):
    t = t_axis(dur)
    breeze = lowpass(pink(len(t)), 180) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.08 * t)) * 0.35
    dog = np.zeros_like(t)
    for _ in range(3):
        at = rng.uniform(3, dur - 3)
        for b in range(2):
            m = int(0.16 * SR)
            tt = np.arange(m) / SR
            bark = np.sin(2 * np.pi * 380 * np.exp(-tt * 2.5) * tt) * np.exp(-tt / 0.05)
            place(dog, lowpass(bark, 800), at + b * 0.34, 0.08)
    x = np.stack([breeze + dog, np.roll(breeze, 3000) + dog * 0.7])
    x = reverb(x, 1.5, 0.3, stereo=True)[:, : len(t)]
    return make_loop(x, 2.0)


# ---------------------------------------------------------------- music
def music_tension(dur=64.0):
    """Driving dread cue for the escape: low drone, dissonant strings, accelerating pulse, scrapes."""
    t = t_axis(dur)
    n = len(t)
    L = np.zeros(n)
    R = np.zeros(n)
    # sub drone D1 + Eb1 (minor second dissonance) with slow filter movement
    drone = sum(saw(36.71, t, d) for d in (-0.004, 0.0, 0.003)) + 0.6 * saw(38.89, t, 0.002)
    cutoff_mod = 0.5 + 0.5 * np.sin(2 * np.pi * t / 16)
    drone_lo = lowpass(drone, 160)
    drone_hi = lowpass(drone, 600) * cutoff_mod
    dr = (drone_lo + drone_hi * 0.4) * 0.5
    L += dr
    R += dr
    # high string cluster with slow swells
    for i, f in enumerate((587.3, 622.3, 880.0, 932.3, 1174.7)):
        vib = 1 + 0.006 * np.sin(2 * np.pi * (5 + i * 0.3) * t + i)
        sw = (0.5 - 0.5 * np.cos(2 * np.pi * t / (12 + i * 3))) ** 2
        s = bandpass(saw(f * vib, t, 0.002 * i), 400, 5000) * sw * 0.07
        L += s * (0.4 + 0.15 * i)
        R += s * (1.0 - 0.15 * i)
    # accelerating pulse (heartbeat-like low hits)
    pulse = np.zeros(n)
    k = 0.0
    while k < dur - 0.5:
        bpm = 70 + 60 * (k / dur)
        m = int(0.4 * SR)
        tt = np.arange(m) / SR
        hit = np.sin(2 * np.pi * (60 * np.exp(-tt * 8) + 38) * tt) * np.exp(-tt / 0.12)
        place(pulse, hit, k, 0.9)
        place(pulse, hit, k + 0.25 * 60 / bpm, 0.55)
        k += 60.0 / bpm
    L += pulse * 0.7
    R += pulse * 0.7
    # metallic scrapes
    for _ in range(7):
        at = rng.uniform(2, dur - 4)
        m = int(rng.uniform(1.5, 3.0) * SR)
        tt = np.arange(m) / SR
        exc = highpass(rng.standard_normal(m), 1500) * np.sin(np.pi * tt / tt[-1]) ** 2
        sc = resonator_bank(exc, [(rng.uniform(500, 900), 0.6, 1.0), (rng.uniform(1300, 2100), 0.5, 0.6),
                                  (rng.uniform(2800, 3600), 0.4, 0.4)]) * 0.05
        p = rng.uniform(0, 1)
        place(L, sc, at, 1 - p)
        place(R, sc, at, p)
    st = np.stack([L, R])
    st = reverb(st, 3.2, 0.35, stereo=True)[:, :n]
    return make_loop(st, 3.0)


def music_loop_dread(dur=72.0):
    """Clean, dark cinematic sub-drone + distant knocks + detuned music box (no wind hiss)."""
    t = t_axis(dur)
    n = len(t)
    breath = 0.5 - 0.5 * np.cos(2 * np.pi * t / 9.0)
    drone = lowpass(np.sin(2 * np.pi * 43.65 * t) * 0.65 + np.sin(2 * np.pi * 65.4 * t) * 0.35 +
                    saw(43.65, t, 0.004) * 0.25, 190) * (0.65 + 0.35 * breath)
    L = drone * 0.55
    R = drone * 0.55
    for at in (11.0, 33.0, 57.0):
        for j in range(3):
            kn = lowpass(impact([(110, 0.07, 1.0), (220, 0.05, 0.4)], 0.5, 0.2, (70, 500)), 450)
            place(L, kn, at + j * 0.42, 0.30)
            place(R, kn, at + j * 0.42, 0.22)
    notes = (587.3, 554.4, 523.3, 466.2)
    for i, at in enumerate(np.arange(4.0, dur - 6, 7.5)):
        f = notes[i % len(notes)] * (1 + rng.uniform(-0.008, 0.008))
        bell = impact([(f, 3.2, 1.0), (f * 2.0, 1.5, 0.3)], 3.8, 0.02)
        p = rng.uniform(0.25, 0.75)
        place(L, bell, at, 0.16 * (1 - p))
        place(R, bell, at, 0.16 * p)
    st = np.stack([L, R])
    st = reverb(st, 3.5, 0.45, stereo=True)[:, :n]
    return make_loop(st, 3.0)


if __name__ == "__main__":
    save("SFX_DoorCreak_01.wav", door_creak(1, dur=2.0, f_start=180, f_peak=480, f_end=220), 0.78)
    save("SFX_DoorCreak_02.wav", door_creak(2, dur=2.4, f_start=150, f_peak=410, f_end=190), 0.78)
    save("SFX_DoorCreak_03.wav", door_creak(3, dur=1.7, f_start=210, f_peak=560, f_end=260), 0.78)
    save("SFX_StepWood_01.wav", footstep_wood(701), 0.72)
    save("SFX_StepWood_02.wav", footstep_wood(702), 0.72)
    save("SFX_StepWood_03.wav", footstep_wood(703), 0.72)
    save("SFX_StepWood_04.wav", footstep_wood(704), 0.72)
    save("SFX_StepTile_01.wav", footstep_tile(711), 0.75)
    save("SFX_StepTile_02.wav", footstep_tile(712), 0.75)
    save("SFX_StepTile_03.wav", footstep_tile(713), 0.75)
    save("SFX_DoorClose.wav", door_close())
    save("SFX_DoorLocked.wav", door_locked())
    save("SFX_DoorUnlock.wav", unlock_click())
    save("SFX_PanDrop.wav", pan_drop())
    save("SFX_FallWood.wav", wood_fall())
    save("SFX_FallCeramic.wav", ceramic_break())
    save("SFX_FallBook.wav", book_fall())
    save("SFX_CoatRustle.wav", rustle(0.9, 5), 0.35)
    save("SFX_BedRustle.wav", rustle(1.4, 8), 0.40)
    save("SFX_Stinger.wav", stinger(), 0.78)
    save("SFX_Siren.wav", siren(), 0.45)
    save("SFX_Heartbeat.wav", heartbeat(), 0.65)
    save("SFX_IntercomBuzz.wav", intercom_buzz(), 0.55)
    save("SFX_PeepholeClick.wav", peephole_click(), 0.55)
    save("SFX_RopeCreak.wav", rope_creak(), 0.50)
    save("SFX_HeadWhisper.wav", head_whisper(), 0.55)
    save("SFX_Breathing.wav", breathing_sprint(), 0.42)
    save("SFX_NeckBreath.wav", neck_breath(), 0.65)
    save("SFX_TVStatic.wav", tv_static(), 0.35)
    save("AMB_RoomTone.wav", room_tone(), 0.22)
    save("AMB_ClockTick.wav", clock_tick(), 0.45)
    save("AMB_Kombi.wav", kombi_hum(), 0.22)
    save("AMB_NightStreet.wav", night_street(), 0.24)
    save("MUS_Tension.wav", music_tension(), 0.65)
    save("MUS_LoopDread.wav", music_loop_dread(), 0.55)
    print("ALL_AUDIO_DONE")
