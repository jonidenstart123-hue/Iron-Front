#!/usr/bin/env python3
"""
IronFront ModelForge - original procedural audio library (pure Python, stdlib only).

Synthesises every sound effect, footstep set, weapon layer, menu/match music loop
and per-map ambience loop as 16-bit PCM WAV. No samples are taken from any game
or third-party library: everything below is generated from oscillators, noise,
envelopes and simple filters.

Outputs (relative to project root):
  Assets/_Project/Audio/Generated/<Category>/*.wav
  Assets/_Project/Audio/Generated/audio_manifest.json   (also handy for Unity Editor)
  Docs/Previews/Audio/audio_weapons.png, audio_sfx.png  (waveform QA sheets)

Usage:
  python3 Tools/ModelForge/audio_synth.py            # rebuild everything
  python3 Tools/ModelForge/audio_synth.py --check    # validate existing files only
"""
import array
import json
import math
import os
import random
import sys
import time
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
AUDIO_ROOT = os.path.join(ROOT, "Assets", "_Project", "Audio", "Generated")
PREV_ROOT = os.path.join(ROOT, "Docs", "Previews", "Audio")
MANIFEST = os.path.join(AUDIO_ROOT, "audio_manifest.json")

SR = 22050          # SFX / weapons / music
AMB_SR = 16000      # ambience loops (smaller files)
TAU = 2.0 * math.pi


# ---------------------------------------------------------------------------
# DSP helpers
# ---------------------------------------------------------------------------
def n_of(dur, sr=SR):
    return max(1, int(round(dur * sr)))


def zeros(n):
    return [0.0] * n


def add_at(buf, sig, start_s, gain=1.0, sr=SR):
    s = int(round(start_s * sr))
    if s >= len(buf):
        return
    end = min(len(buf), s + len(sig))
    for i in range(s, end):
        buf[i] += sig[i - s] * gain


def exp_env(n, tau, sr=SR, attack=0.001):
    """Exponential decay with a tiny linear attack to avoid clicks."""
    a_n = max(1, int(attack * sr))
    k = math.exp(-1.0 / (tau * sr))
    env = [0.0] * n
    v = 1.0
    for i in range(n):
        env[i] = v * (i / a_n if i < a_n else 1.0)
        v *= k
    return env


def fade_edges(sig, sr=SR, attack=0.003, release=0.02):
    n = len(sig)
    an = min(n, max(1, int(attack * sr)))
    rn = min(n, max(1, int(release * sr)))
    for i in range(an):
        sig[i] *= i / an
    for i in range(rn):
        sig[n - 1 - i] *= i / rn
    return sig


def soft_clip(x, drive=1.0):
    return [math.tanh(v * drive) / math.tanh(drive) if drive > 0 else v for v in x]


def normalize(sig, peak=0.9):
    m = 0.0
    for v in sig:
        av = abs(v)
        if av > m:
            m = av
    if m < 1e-9:
        return sig
    g = peak / m
    return [v * g for v in sig]


def lowpass(x, cutoff, sr=SR):
    a = 1.0 - math.exp(-TAU * cutoff / sr)
    y = 0.0
    out = [0.0] * len(x)
    for i, v in enumerate(x):
        y += a * (v - y)
        out[i] = y
    return out


def highpass(x, cutoff, sr=SR):
    a = 1.0 - math.exp(-TAU * cutoff / sr)
    y = 0.0
    px = 0.0
    out = [0.0] * len(x)
    for i, v in enumerate(x):
        y = a * (y + v - px)
        px = v
        out[i] = y
    return out


def bandpass(x, lo, hi, sr=SR):
    return highpass(lowpass(x, hi, sr), lo, sr)


def make_noise(n, rng):
    return [rng.uniform(-1.0, 1.0) for _ in range(n)]


def brown_noise(n, rng, leak=0.996):
    out = [0.0] * n
    v = 0.0
    for i in range(n):
        v = v * leak + rng.uniform(-1.0, 1.0) * 0.08
        out[i] = v
    return out


def sine_buf(n, freq, sr=SR, phase=0.0):
    w = TAU * freq / sr
    return [math.sin(w * i + phase) for i in range(n)]


def sweep_buf(n, f0, f1, sr=SR, expo=True, phase=0.0):
    out = [0.0] * n
    ph = phase
    for i in range(n):
        u = i / max(1, n - 1)
        f = f0 * ((f1 / f0) ** u) if expo else f0 + (f1 - f0) * u
        ph += TAU * f / sr
        out[i] = math.sin(ph)
    return out


def combine(parts):
    """parts: list of (signal, gain); returns element-wise mix up to max length."""
    n = max(len(s) for s, _ in parts)
    out = [0.0] * n
    for s, g in parts:
        for i, v in enumerate(s):
            out[i] += v * g
    return out


def scale(sig, g):
    return [v * g for v in sig]


def click(sr, freq=1800.0, tau=0.006, dur=0.05, noise_amt=0.5, seed=1):
    n = n_of(dur, sr)
    rng = random.Random(seed)
    env = exp_env(n, tau, sr, attack=0.0004)
    nz = make_noise(n, rng)
    tone_sig = sine_buf(n, freq, sr)
    out = [0.0] * n
    for i in range(n):
        out[i] = (tone_sig[i] * (1.0 - noise_amt) + nz[i] * noise_amt) * env[i]
    return out


def loop_crossfade(sig, sr, xfade_s):
    """Turn a `dur + xfade_s` long buffer into a seamless loop of `dur`."""
    x = n_of(xfade_s, sr)
    n = len(sig) - x
    out = sig[:n]
    for i in range(x):
        u = i / float(x)
        out[i] = sig[i] * math.sqrt(u) + sig[n + i] * math.sqrt(1.0 - u)
    return out


def pad_env(n, attack_s, release_s, sr=SR):
    an = max(1, int(attack_s * sr))
    rn = max(1, int(release_s * sr))
    out = [1.0] * n
    for i in range(min(an, n)):
        out[i] = 0.5 - 0.5 * math.cos(math.pi * i / an)
    for i in range(min(rn, n)):
        out[n - 1 - i] *= 0.5 - 0.5 * math.cos(math.pi * i / rn)
    return out


# ---------------------------------------------------------------------------
# WAV IO
# ---------------------------------------------------------------------------
def write_wav(path, samples, sr=SR):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # tiny safety fade + clamp
    samples = [max(-0.999, min(0.999, v)) for v in samples]
    ints = array.array("h", (int(round(v * 32767.0)) for v in samples))
    if sys.byteorder != "little":
        ints.byteswap()
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(ints.tobytes())
    return len(samples)


def read_wav_stats(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        sr = w.getframerate()
        raw = w.readframes(n)
    arr = array.array("h")
    arr.frombytes(raw)
    if sys.byteorder != "little":
        arr.byteswap()
    peak = 0.0
    ss = 0.0
    for v in arr:
        f = v / 32767.0
        av = abs(f)
        if av > peak:
            peak = av
        ss += f * f
    rms = math.sqrt(ss / max(1, len(arr)))
    return {"frames": n, "rate": sr, "seconds": round(n / float(sr), 3),
            "peak": round(peak, 4), "rms": round(rms, 4)}


# ---------------------------------------------------------------------------
# Weapons
# ---------------------------------------------------------------------------
WEAPON_CLASSES = [
    ("AKR", "AssaultRifle"), ("M4", "AssaultRifle"), ("M4A1", "AssaultRifle"), ("FAMAS", "AssaultRifle"),
    ("DesertEagle", "Pistol"), ("USP", "Pistol"), ("G22", "Pistol"), ("P350", "Pistol"),
    ("UMP45", "SMG"), ("MP5", "SMG"), ("MP7", "SMG"), ("P90", "SMG"),
    ("AWM", "Sniper"), ("M40", "Sniper"), ("M110", "Sniper"),
    ("Karambit", "Knife"), ("Butterfly", "Knife"), ("M9", "Knife"), ("Kunai", "Knife"),
    ("FragGrenade", "Grenade"), ("SmokeGrenade", "Grenade"), ("FlashGrenade", "Grenade"),
]

# Per-weapon sonic signature: body sweep (Hz), body tau, crack, tail, mechanical amount, length
GUN_PROFILES = {
    "AKR":         dict(f0=165, f1=58, body_tau=0.075, crack=0.9, tail=0.20, mech=0.35, dur=0.48),
    "M4":          dict(f0=205, f1=72, body_tau=0.060, crack=1.0, tail=0.17, mech=0.30, dur=0.40),
    "M4A1":        dict(f0=155, f1=68, body_tau=0.070, crack=0.34, tail=0.15, mech=0.22, dur=0.34, supp=True),
    "FAMAS":       dict(f0=220, f1=80, body_tau=0.050, crack=0.95, tail=0.14, mech=0.32, dur=0.34),
    "DesertEagle": dict(f0=125, f1=44, body_tau=0.105, crack=1.15, tail=0.27, mech=0.18, dur=0.55),
    "USP":         dict(f0=210, f1=88, body_tau=0.055, crack=0.45, tail=0.12, mech=0.20, dur=0.30, supp=True),
    "G22":         dict(f0=235, f1=95, body_tau=0.045, crack=0.78, tail=0.10, mech=0.22, dur=0.26),
    "P350":        dict(f0=245, f1=100, body_tau=0.042, crack=0.86, tail=0.11, mech=0.24, dur=0.27),
    "UMP45":       dict(f0=150, f1=58, body_tau=0.070, crack=0.65, tail=0.16, mech=0.34, dur=0.38),
    "MP5":         dict(f0=185, f1=74, body_tau=0.052, crack=0.74, tail=0.13, mech=0.42, dur=0.32),
    "MP7":         dict(f0=225, f1=85, body_tau=0.042, crack=0.82, tail=0.10, mech=0.36, dur=0.26),
    "P90":         dict(f0=170, f1=70, body_tau=0.050, crack=0.58, tail=0.12, mech=0.30, dur=0.28),
    "AWM":         dict(f0=105, f1=34, body_tau=0.150, crack=1.25, tail=0.42, mech=0.25, dur=0.80),
    "M40":         dict(f0=118, f1=40, body_tau=0.120, crack=1.10, tail=0.34, mech=0.28, dur=0.68),
    "M110":        dict(f0=160, f1=52, body_tau=0.095, crack=1.00, tail=0.26, mech=0.30, dur=0.56),
}


def gunshot(wid, prof, sr=SR):
    rng = random.Random("shot:" + wid)
    n = n_of(prof["dur"], sr)
    out = zeros(n)
    # low body sweep
    body = sweep_buf(n, prof["f0"], prof["f1"], sr, expo=True)
    benv = exp_env(n, prof["body_tau"], sr, attack=0.0008)
    for i in range(n):
        out[i] += body[i] * benv[i] * 0.95
    # crack: high-passed noise burst
    cn = n_of(0.10, sr)
    crack = highpass(make_noise(cn, rng), 1400.0, sr)
    cenv = exp_env(cn, 0.010 + 0.012 * prof.get("supp", False), sr, attack=0.0004)
    for i in range(cn):
        out[i] += crack[i] * cenv[i] * (0.75 if prof["crack"] > 0.5 else 0.55) * (0.4 + 0.6 * prof["crack"])
    # mid punch (lowpassed noise around 500-900)
    mn = n_of(0.09, sr)
    mid = lowpass(highpass(make_noise(mn, rng), 180.0, sr), 900.0, sr)
    menv = exp_env(mn, 0.018, sr, attack=0.0005)
    for i in range(mn):
        out[i] += mid[i] * menv[i] * 0.9
    # decaying tail (reflection)
    tn = n_of(prof["dur"], sr)
    tail = lowpass(make_noise(tn, rng), 520.0 + 300.0 * (1.0 - prof.get("supp", False)), sr)
    tenv = exp_env(tn, prof["tail"] * 0.45, sr, attack=0.004)
    tg = prof["tail"] * (0.7 if prof.get("supp", False) else 1.05)
    for i in range(tn):
        out[i] += tail[i] * tenv[i] * tg
    # metallic action click slightly after the shot
    if prof["mech"] > 0:
        ck = click(sr, freq=2500.0 + 900.0 * prof["mech"], tau=0.0035, dur=0.045, noise_amt=0.7, seed=3)
        for i, v in enumerate(ck):
            j = int(0.032 * sr) + i
            if j < n:
                out[j] += v * prof["mech"] * 0.55
    out = soft_clip(normalize(out, 1.25), 1.6)
    out = normalize(out, 0.92)
    fade_edges(out, sr, attack=0.0003, release=min(0.03, prof["dur"] * 0.2))
    return out


def knife_sounds(wid, sr=SR):
    rng = random.Random("knife:" + wid)
    heavy = {"Karambit": 0.0, "Butterfly": 0.25, "M9": 0.35, "Kunai": 0.15}.get(wid, 0.1)
    # swing: band noise whoosh with rising/falling centre + blade ring
    dur = 0.30
    n = n_of(dur, sr)
    out = zeros(n)
    env_src = make_noise(n, rng)
    for i in range(n):
        u = i / float(n)
        env = math.sin(math.pi * u) ** 1.6 * (0.55 + 0.45 * math.sin(math.pi * min(1.0, u * 1.25)))
        out[i] += env_src[i] * env
    # cheap moving band emphasis: blend of lowpassed and highpassed copies
    lp = bandpass(out, 350.0, 1300.0, sr)
    hp = bandpass(out, 1800.0, 5200.0, sr)
    for i in range(n):
        u = i / float(n)
        out[i] = lp[i] * (1.2 - u) + hp[i] * (0.4 + 1.4 * u)
    ring_n = n_of(0.22, sr)
    ring = combine([
        (sine_buf(ring_n, 2950.0 + 180.0 * heavy, sr), 0.35),
        (sine_buf(ring_n, 4410.0 + 220.0 * heavy, sr), 0.22),
        (sine_buf(ring_n, 6100.0, sr), 0.12),
    ])
    renv = exp_env(ring_n, 0.055, sr, attack=0.002)
    add_at(out, [ring[i] * renv[i] for i in range(ring_n)], 0.055, 0.55 + 0.4 * heavy)
    out = normalize(out, 0.85)
    fade_edges(out, sr, 0.002, 0.02)
    return out


def weapon_reload(wid, cls, sr=SR):
    rng = random.Random("reload:" + wid)
    if cls == "Knife":
        dur = 0.45
        out = zeros(n_of(dur, sr))
        for k, (t, f) in enumerate([(0.03, 3200.0), (0.17, 4100.0), (0.28, 2800.0)]):
            add_at(out, click(sr, freq=f, tau=0.012, dur=0.09, noise_amt=0.35, seed=k + 4), t, 0.55)
        add_at(out, bandpass(make_noise(n_of(0.3, sr), rng), 500.0, 2600.0, sr), 0.04, 0.25)
        out = normalize(out, 0.8)
        fade_edges(out, sr, 0.002, 0.03)
        return out
    dur = {"Pistol": 0.95, "SMG": 1.15, "AssaultRifle": 1.25, "Sniper": 1.45}.get(cls, 1.1)
    out = zeros(n_of(dur, sr))
    # cloth / hand movement
    rustle = bandpass(make_noise(n_of(0.28, sr), rng), 450.0, 2400.0, sr)
    for i in range(len(rustle)):
        rustle[i] *= math.sin(math.pi * i / len(rustle)) * 0.5
    add_at(out, rustle, 0.0, 0.35)
    # mag release click
    add_at(out, click(sr, 2900.0, 0.004, 0.05, 0.65, seed=11), 0.16, 0.8)
    # mag slide out
    slide = bandpass(make_noise(n_of(0.20, sr), rng), 700.0, 3000.0, sr)
    for i in range(len(slide)):
        u = i / len(slide)
        slide[i] *= math.sin(math.pi * u) * (0.25 + 0.75 * u)
    add_at(out, slide, 0.24, 0.55)
    # new mag insert: low clunk + click
    n = n_of(0.11, sr)
    thump = sine_buf(n, 150.0, sr)
    tenv = exp_env(n, 0.026, sr, attack=0.001)
    add_at(out, [thump[i] * tenv[i] for i in range(n)], 0.52, 0.85)
    add_at(out, click(sr, 1400.0, 0.006, 0.06, 0.6, seed=12), 0.54, 0.75)
    # bolt rack / slide release (two mechanical clicks)
    add_at(out, click(sr, 2100.0, 0.005, 0.07, 0.55, seed=13), 0.78, 0.85)
    add_at(out, click(sr, 2800.0, 0.004, 0.06, 0.65, seed=14), 0.88, 0.75)
    if cls == "Sniper":
        add_at(out, click(sr, 1700.0, 0.006, 0.08, 0.5, seed=15), 1.10, 0.8)
        add_at(out, click(sr, 2500.0, 0.005, 0.07, 0.6, seed=16), 1.24, 0.85)
    elif cls == "Pistol":
        add_at(out, click(sr, 2500.0, 0.004, 0.05, 0.6, seed=17), 0.80, 0.6)
    out = normalize(out, 0.8)
    fade_edges(out, sr, 0.004, 0.04)
    return out


def weapon_empty(wid, cls, sr=SR):
    rng = random.Random("empty:" + wid)
    if cls == "Knife":
        out = zeros(n_of(0.16, sr))
        add_at(out, click(sr, 1900.0, 0.007, 0.06, 0.45, seed=21), 0.01, 0.7)
        add_at(out, click(sr, 2600.0, 0.006, 0.05, 0.4, seed=22), 0.07, 0.45)
        return normalize(out, 0.7)
    n = n_of(0.12, sr)
    out = zeros(n)
    add_at(out, click(sr, 2300.0, 0.0035, 0.035, 0.7, seed=23), 0.0, 0.9)
    add_at(out, click(sr, 3100.0, 0.003, 0.03, 0.6, seed=24), 0.045, 0.55)
    out = normalize(out, 0.75)
    fade_edges(out, sr, 0.0005, 0.015)
    return out


def weapon_equip(wid, cls, sr=SR):
    rng = random.Random("equip:" + wid)
    dur = 0.34 if cls != "Knife" else 0.30
    out = zeros(n_of(dur, sr))
    cloth = bandpass(make_noise(n_of(0.22, sr), rng), 380.0, 2100.0, sr)
    for i in range(len(cloth)):
        cloth[i] *= math.sin(math.pi * i / len(cloth))
    add_at(out, cloth, 0.0, 0.5)
    add_at(out, click(sr, 1700.0, 0.005, 0.06, 0.55, seed=31), 0.10 if cls != "Knife" else 0.04, 0.7)
    if cls == "Knife":
        add_at(out, click(sr, 3600.0, 0.015, 0.12, 0.25, seed=32), 0.07, 0.45)
    else:
        add_at(out, click(sr, 2600.0, 0.004, 0.05, 0.6, seed=33), 0.17, 0.5)
    out = normalize(out, 0.8)
    fade_edges(out, sr, 0.003, 0.03)
    return out


def grenade_pin(kind, sr=SR):
    rng = random.Random("pin:" + kind)
    out = zeros(n_of(0.42, sr))
    add_at(out, click(sr, 3100.0, 0.004, 0.04, 0.5, seed=41), 0.0, 0.7)
    f = {"FragGrenade": 3100.0, "SmokeGrenade": 2700.0, "FlashGrenade": 3500.0}[kind]
    ring_n = n_of(0.30, sr)
    ring = combine([(sine_buf(ring_n, f, sr), 0.5), (sine_buf(ring_n, f * 1.52, sr), 0.25)])
    renv = exp_env(ring_n, 0.075, sr, attack=0.001)
    add_at(out, [ring[i] * renv[i] for i in range(ring_n)], 0.04, 0.7)
    out = normalize(out, 0.8)
    fade_edges(out, sr, 0.001, 0.03)
    return out


# ---------------------------------------------------------------------------
# Surfaces / footsteps
# ---------------------------------------------------------------------------
SURFACES = ["Concrete", "Metal", "Wood", "Sand", "Snow", "Dirt", "Water", "Glass", "Default"]


def _step_noise(sr, rng, dur, lo, hi, env_tau, attack=0.002, mod=0.0):
    n = n_of(dur, sr)
    nz = bandpass(make_noise(n, rng), lo, hi, sr)
    env = exp_env(n, env_tau, sr, attack=attack)
    if mod > 0:
        m = make_noise(n, rng)
        for i in range(n):
            env[i] *= 1.0 + mod * m[i]
    return [nz[i] * env[i] for i in range(n)]


def _thump(sr, freq, tau, dur, attack=0.002):
    n = n_of(dur, sr)
    s = sweep_buf(n, freq * 1.6, freq, sr, expo=True)
    env = exp_env(n, tau, sr, attack=attack)
    return [s[i] * env[i] for i in range(n)]


def footstep(surface, kind, variant, sr=SR):
    """kind in walk/run/jump/land; variant 1 or 2 (jump/land use 1)."""
    rng = random.Random("%s:%s:%d" % (surface, kind, variant))
    heavy = 1.35 if kind == "land" else (1.1 if kind == "run" else 1.0)
    dur = {"walk": 0.24, "run": 0.20, "jump": 0.22, "land": 0.40}[kind]
    out = zeros(n_of(dur, sr))
    pitch = 1.0 + 0.05 * (variant - 1) + rng.uniform(-0.03, 0.03)
    if surface == "Concrete":
        add_at(out, _step_noise(sr, rng, 0.13, 650 * pitch, 3100 * pitch, 0.026), 0.0, 0.9)
        add_at(out, _thump(sr, 105 * pitch, 0.022, 0.10), 0.0, 0.55 * heavy)
    elif surface == "Metal":
        n = n_of(0.24, sr)
        ring = zeros(n)
        for f, g, tau in ((410, 0.55, 0.085), (980, 0.4, 0.07), (1740, 0.28, 0.055), (2660, 0.18, 0.04)):
            s = sine_buf(n, f * pitch, sr)
            e = exp_env(n, tau, sr, 0.001)
            for i in range(n):
                ring[i] += s[i] * e[i] * g
        add_at(out, click(sr, 1900 * pitch, 0.006, 0.06, 0.65, seed=variant + 50), 0.0, 0.8)
        add_at(out, ring, 0.0, 0.42 * heavy)
        add_at(out, _thump(sr, 90 * pitch, 0.025, 0.12), 0.0, 0.45 * heavy)
    elif surface == "Wood":
        add_at(out, _thump(sr, 165 * pitch, 0.05, 0.18), 0.0, 0.85)
        add_at(out, _step_noise(sr, rng, 0.12, 280 * pitch, 1050 * pitch, 0.03), 0.0, 0.65)
        add_at(out, _thump(sr, 305 * pitch, 0.032, 0.12), 0.0, 0.28)
    elif surface == "Sand":
        add_at(out, _step_noise(sr, rng, 0.20, 1500 * pitch, 6500, 0.065, attack=0.018, mod=0.55), 0.0, 0.9)
        add_at(out, _thump(sr, 85 * pitch, 0.03, 0.14), 0.01, 0.42 * heavy)
    elif surface == "Snow":
        add_at(out, _step_noise(sr, rng, 0.22, 750 * pitch, 3800, 0.07, attack=0.022, mod=0.45), 0.0, 0.85)
        add_at(out, _thump(sr, 95 * pitch, 0.035, 0.16), 0.008, 0.5 * heavy)
        add_at(out, _step_noise(sr, rng, 0.12, 3200, 6800, 0.025, attack=0.004), 0.03, 0.25)
    elif surface == "Dirt":
        add_at(out, _step_noise(sr, rng, 0.16, 180 * pitch, 1150 * pitch, 0.038, attack=0.004, mod=0.3), 0.0, 0.8)
        add_at(out, _thump(sr, 82 * pitch, 0.032, 0.15), 0.0, 0.62 * heavy)
    elif surface == "Water":
        add_at(out, _step_noise(sr, rng, 0.30, 900 * pitch, 4800, 0.085, attack=0.012, mod=0.4), 0.0, 0.85)
        add_at(out, _step_noise(sr, rng, 0.24, 2200, 6500, 0.06, attack=0.03, mod=0.5), 0.04, 0.5)
        add_at(out, _thump(sr, 120 * pitch, 0.03, 0.12), 0.0, 0.35 * heavy)
    elif surface == "Glass":
        add_at(out, click(sr, 2500 * pitch, 0.008, 0.06, 0.4, seed=variant + 60), 0.0, 0.65)
        n = n_of(0.18, sr)
        for f, g, tau in ((3100, 0.55, 0.045), (4700, 0.35, 0.032), (6200, 0.2, 0.022)):
            s = sine_buf(n, f * pitch, sr)
            e = exp_env(n, tau, sr, 0.0008)
            add_at(out, [s[i] * e[i] for i in range(n)], 0.004, g * 0.65)
        add_at(out, _thump(sr, 130, 0.02, 0.09), 0.0, 0.3)
    else:
        add_at(out, _step_noise(sr, rng, 0.16, 380, 1900, 0.042, attack=0.004, mod=0.25), 0.0, 0.85)
        add_at(out, _thump(sr, 110 * pitch, 0.028, 0.12), 0.0, 0.45 * heavy)
    if kind == "land":
        add_at(out, _thump(sr, 72, 0.085, 0.32, attack=0.004), 0.0, 0.95)
        add_at(out, _step_noise(sr, rng, 0.26, 220, 1300, 0.07, attack=0.006, mod=0.2), 0.0, 0.6)
    if kind == "jump":
        add_at(out, _step_noise(sr, rng, 0.14, 500, 2400, 0.035, attack=0.004), 0.0, 0.55)
    gain = {"walk": 0.62, "run": 0.82, "jump": 0.7, "land": 0.9}[kind]
    out = normalize(out, gain)
    fade_edges(out, sr, 0.0015, 0.025)
    return out


# ---------------------------------------------------------------------------
# UI, stingers, bomb, grenades
# ---------------------------------------------------------------------------
def ui_click(sr=SR):
    n = n_of(0.07, sr)
    out = zeros(n)
    add_at(out, sine_buf(n_of(0.05, sr), 1180.0, sr), 0.0, 0.5)
    env = exp_env(n_of(0.05, sr), 0.012, sr, 0.0005)
    for i in range(len(env)):
        out[i] *= env[i]
    add_at(out, click(sr, 2400.0, 0.003, 0.03, 0.35, seed=71), 0.0, 0.4)
    return normalize(out, 0.7)


def ui_open(sr=SR):
    n = n_of(0.24, sr)
    out = zeros(n)
    sw = sweep_buf(n, 480.0, 1320.0, sr, expo=True)
    env = [math.sin(math.pi * i / n) ** 1.3 for i in range(n)]
    for i in range(n):
        out[i] += sw[i] * env[i] * 0.6
    add_at(out, sweep_buf(n, 960.0, 2640.0, sr, expo=True), 0.0, 0.15)
    add_at(out, click(sr, 1900.0, 0.006, 0.05, 0.4, seed=72), 0.11, 0.35)
    return normalize(out, 0.7)


def ui_select(sr=SR):
    n = n_of(0.16, sr)
    out = zeros(n)
    for f, g in ((660.0, 0.6), (990.0, 0.45), (1320.0, 0.22)):
        s = sine_buf(n, f, sr)
        e = exp_env(n, 0.045, sr, 0.002)
        for i in range(n):
            out[i] += s[i] * e[i] * g
    add_at(out, click(sr, 2600.0, 0.004, 0.04, 0.4, seed=73), 0.0, 0.35)
    return normalize(out, 0.72)


def _melody(notes, sr=SR, wave_mix=(0.65, 0.25, 0.10), tail=0.6, tempo_gain=0.8):
    """notes: list of (start_s, dur_s, freq_hz, gain). Simple additive bell/brass hybrid."""
    total = (max(s + d for s, d, _, _ in notes) + tail)
    n = n_of(total, sr)
    out = zeros(n)
    for s, d, f, g in notes:
        m = n_of(d + tail, sr)
        ph = [0.0] * m
        w = TAU * f / sr
        sig = zeros(m)
        for i in range(m):
            u = i / float(m)
            # slight vibrato on sustained notes
            ph = w * i + 0.012 * math.sin(TAU * 5.2 * i / sr)
            sig[i] = (wave_mix[0] * math.sin(ph) + wave_mix[1] * math.sin(2 * ph) * 0.6 +
                      wave_mix[2] * math.sin(3 * ph) * 0.35)
        env = zeros(m)
        rel = n_of(tail * 0.65, sr)
        hold = max(1, m - rel)
        for i in range(m):
            if i < hold:
                env[i] = min(1.0, i / (0.012 * sr)) * (1.0 - 0.25 * i / hold)
            else:
                v = (i - hold) / float(rel)
                env[i] = max(0.0, 1.0 - 0.25) * (0.5 + 0.5 * math.cos(math.pi * v)) * (1.0 - v) ** 0.5
        add_at(out, [sig[i] * env[i] * g for i in range(m)], s, tempo_gain)
    return out


def victory_stinger(sr=SR):
    notes = [(0.0, 0.14, 523.25, 0.55), (0.15, 0.14, 659.25, 0.6), (0.30, 0.14, 783.99, 0.62),
             (0.45, 0.55, 1046.50, 0.72), (0.45, 0.55, 523.25, 0.35),
             (1.05, 0.12, 783.99, 0.55), (1.20, 0.70, 1318.51, 0.7), (1.20, 0.70, 659.25, 0.4),
             (0.0, 0.45, 130.81, 0.3), (0.45, 1.4, 130.81, 0.32)]
    out = _melody(notes, sr, tail=0.8)
    # soft noise swell
    n = len(out)
    swell = bandpass(make_noise(n, random.Random(81)), 2500, 7000, sr)
    for i in range(n):
        u = i / n
        out[i] += swell[i] * 0.06 * (u ** 1.5)
    out = normalize(soft_clip(out, 1.15), 0.88)
    fade_edges(out, sr, 0.004, 0.08)
    return out


def defeat_stinger(sr=SR):
    notes = [(0.0, 0.32, 293.66, 0.62), (0.34, 0.32, 220.0, 0.6), (0.68, 0.32, 174.61, 0.62),
             (1.02, 0.85, 146.83, 0.72), (0.68, 0.4, 87.31, 0.32), (1.02, 1.0, 73.42, 0.45)]
    out = _melody(notes, sr, wave_mix=(0.7, 0.22, 0.08), tail=0.9)
    n = len(out)
    rumble = lowpass(brown_noise(n, random.Random(82)), 140.0, sr)
    for i in range(n):
        out[i] += rumble[i] * 0.5 * min(1.0, i / (0.5 * sr))
    out = normalize(soft_clip(out, 1.1), 0.86)
    fade_edges(out, sr, 0.004, 0.12)
    return out


def hitmarker(sr=SR):
    n = n_of(0.09, sr)
    out = zeros(n)
    for f, g, tau in ((1500.0, 0.6, 0.022), (2250.0, 0.35, 0.016)):
        s = sine_buf(n, f, sr)
        e = exp_env(n, tau, sr, 0.0005)
        for i in range(n):
            out[i] += s[i] * e[i] * g
    add_at(out, click(sr, 3400, 0.002, 0.02, 0.6, seed=91), 0.0, 0.35)
    return normalize(out, 0.78)


def headshot(sr=SR):
    n = n_of(0.20, sr)
    out = zeros(n)
    for f, g, tau in ((2350.0, 0.55, 0.04), (3520.0, 0.36, 0.032), (5280.0, 0.2, 0.022)):
        s = sine_buf(n, f, sr)
        e = exp_env(n, tau, sr, 0.0005)
        for i in range(n):
            out[i] += s[i] * e[i] * g
    add_at(out, click(sr, 3800, 0.003, 0.03, 0.55, seed=92), 0.0, 0.45)
    return normalize(out, 0.82)


def body_hit(sr=SR):
    out = zeros(n_of(0.15, sr))
    add_at(out, _thump(sr, 92, 0.04, 0.14), 0.0, 0.9)
    add_at(out, _step_noise(sr, random.Random(93), 0.1, 250, 1300, 0.025, 0.002), 0.0, 0.7)
    out = normalize(out, 0.82)
    fade_edges(out, sr, 0.001, 0.02)
    return out


def armor_hit(sr=SR):
    rng = random.Random(94)
    out = zeros(n_of(0.24, sr))
    add_at(out, click(sr, 1900, 0.006, 0.05, 0.45, seed=95), 0.0, 0.7)
    n = n_of(0.22, sr)
    for f, g, tau in ((640, 0.5, 0.055), (1390, 0.4, 0.045), (2380, 0.28, 0.03)):
        s = sine_buf(n, f, sr)
        e = exp_env(n, tau, sr, 0.0008)
        add_at(out, [s[i] * e[i] for i in range(n)], 0.0, g * 0.55)
    add_at(out, _thump(sr, 120, 0.03, 0.12), 0.0, 0.35)
    out = normalize(out, 0.8)
    fade_edges(out, sr, 0.0008, 0.03)
    return out


def bomb_tick(sr=SR):
    n = n_of(0.085, sr)
    s = sine_buf(n, 1480.0, sr)
    e = exp_env(n, 0.028, sr, 0.0008)
    out = [s[i] * e[i] * 0.85 + (sine_buf(n, 2960.0, sr)[i] * e[i] * 0.2) for i in range(n)]
    return normalize(out, 0.72)


def bomb_plant(sr=SR):
    out = zeros(n_of(0.95, sr))
    for k, (t, f) in enumerate([(0.0, 900), (0.16, 900), (0.32, 1200)]):
        n = n_of(0.11, sr)
        s = sine_buf(n, f, sr)
        e = pad_env(n, 0.005, 0.03, sr)
        add_at(out, [s[i] * e[i] for i in range(n)], t, 0.5)
    add_at(out, click(sr, 2100, 0.006, 0.06, 0.5, seed=101), 0.0, 0.3)
    add_at(out, _thump(sr, 160, 0.06, 0.25), 0.52, 0.75)
    add_at(out, click(sr, 1600, 0.006, 0.06, 0.5, seed=102), 0.55, 0.45)
    return normalize(out, 0.8)


def bomb_defuse(sr=SR):
    out = zeros(n_of(1.0, sr))
    for k, (t, f0, f1, d) in enumerate([(0.0, 1300, 1100, 0.25), (0.28, 1050, 880, 0.25), (0.56, 900, 620, 0.36)]):
        n = n_of(d, sr)
        s = sweep_buf(n, f0, f1, sr, expo=True)
        e = pad_env(n, 0.008, 0.05, sr)
        add_at(out, [s[i] * e[i] for i in range(n)], t, 0.45)
    add_at(out, click(sr, 1800, 0.008, 0.08, 0.55, seed=103), 0.0, 0.35)
    add_at(out, click(sr, 1300, 0.008, 0.08, 0.5, seed=104), 0.56, 0.4)
    return normalize(out, 0.75)


def explosion(sr=SR, seed=111, dur=1.9, big=1.0):
    rng = random.Random(seed)
    n = n_of(dur, sr)
    out = zeros(n)
    # primary low sweep
    low = sweep_buf(n, 115.0 * (1.1 - 0.2 * big), 27.0, sr, expo=True)
    for i in range(n):
        out[i] += low[i] * math.exp(-i / (0.30 * sr)) * 1.1
    # secondary rumble
    low2 = sweep_buf(n, 68.0, 24.0, sr, expo=True)
    for i in range(n):
        out[i] += low2[i] * math.exp(-i / (0.6 * sr)) * 0.55 * big
    # blast noise
    nz = highpass(lowpass(make_noise(n, rng), 4500.0, sr), 120.0, sr)
    for i in range(n):
        t = i / sr
        env = math.exp(-t / 0.16) * 0.9 + math.exp(-t / 0.75) * 0.32
        out[i] += nz[i] * env * 0.95
    # debris crackle in the tail
    for _ in range(int(18 * big)):
        t = rng.uniform(0.12, dur * 0.75)
        c = click(sr, rng.uniform(900, 3400), 0.008, 0.05, 0.85, seed=int(t * 1000))
        add_at(out, c, t, rng.uniform(0.12, 0.3) * math.exp(-t * 1.8))
    out = soft_clip(normalize(out, 1.3), 1.8)
    out = normalize(out, 0.94)
    fade_edges(out, sr, 0.001, 0.15)
    return out


def grenade_throw(sr=SR):
    rng = random.Random(121)
    n = n_of(0.28, sr)
    nz = make_noise(n, rng)
    lp = bandpass(nz, 350, 1400, sr)
    hp = bandpass(nz, 1600, 4800, sr)
    out = zeros(n)
    for i in range(n):
        u = i / n
        env = math.sin(math.pi * u) ** 1.5
        out[i] = (lp[i] * (1.1 - 0.8 * u) + hp[i] * (0.25 + 1.0 * u)) * env
    return normalize(out, 0.7)


def smoke_start(sr=SR):
    rng = random.Random(122)
    n = n_of(1.5, sr)
    out = zeros(n)
    hiss = bandpass(make_noise(n, rng), 1800, 6500, sr)
    pop = _thump(sr, 150, 0.03, 0.12)
    add_at(out, pop, 0.0, 0.8)
    for i in range(n):
        t = i / sr
        env = (1.0 - math.exp(-t * 28.0)) * math.exp(-t * 1.6)
        flutter = 1.0 + 0.22 * math.sin(TAU * 23.0 * t + 1.3 * math.sin(TAU * 7.0 * t))
        out[i] += hiss[i] * env * flutter * 0.75
    out = normalize(out, 0.72)
    fade_edges(out, sr, 0.002, 0.12)
    return out


def flashbang(sr=SR):
    rng = random.Random(123)
    out = explosion(sr, seed=124, dur=1.3, big=0.75)
    # append tinnitus ring
    n_ring = n_of(1.4, sr)
    ring = combine([(sine_buf(n_ring, 4150.0, sr), 0.5), (sine_buf(n_ring, 6225.0, sr), 0.22)])
    renv = zeros(n_ring)
    for i in range(n_ring):
        t = i / sr
        renv[i] = (1.0 - math.exp(-t * 30.0)) * math.exp(-t * 2.4) * 0.5
    out = out + zeros(0)
    out = out[: n_of(1.3, sr)] + [0.0] * n_of(0.5, sr)
    add_at(out, [ring[i] * renv[i] for i in range(n_ring)], 0.06, 1.0)
    for i in range(len(out)):
        if i < n_of(0.7, sr):
            pass
    # bright snap
    snap = highpass(make_noise(n_of(0.08, sr), rng), 3000, sr)
    senv = exp_env(len(snap), 0.012, sr, 0.0004)
    add_at(out, [snap[i] * senv[i] for i in range(len(snap))], 0.0, 0.8)
    out = normalize(soft_clip(normalize(out, 1.2), 1.4), 0.9)
    fade_edges(out, sr, 0.001, 0.2)
    return out


# ---------------------------------------------------------------------------
# Music loops
# ---------------------------------------------------------------------------
def _music_voice_mix(out, start_s, dur_s, freq, gain, kind, sr=SR):
    n = n_of(dur_s, sr)
    if kind == "bass":
        s1 = sweep_buf(n, freq * 1.01, freq * 0.99, sr, expo=False)
        sig = [0.8 * v + 0.2 * math.sin(TAU * 2 * freq * i / sr) for i, v in enumerate(s1)]
        env = pad_env(n, 0.015, 0.08, sr)
    elif kind == "pad":
        sig = zeros(n)
        for det, g in ((-0.004, 0.4), (0.0, 0.5), (0.004, 0.4)):
            w = TAU * freq * (1.0 + det) / sr
            for i in range(n):
                sig[i] += math.sin(w * i + 0.35 * math.sin(TAU * 0.22 * i / sr)) * g
        sig = lowpass(sig, 1700.0, sr)
        env = pad_env(n, min(0.6, dur_s * 0.35), min(0.7, dur_s * 0.4), sr)
    elif kind == "pluck":
        sig = zeros(n)
        w = TAU * freq / sr
        for i in range(n):
            v = math.sin(w * i) + 0.32 * math.sin(2 * w * i) + 0.12 * math.sin(3 * w * i)
            sig[i] = v
        env = exp_env(n, 0.16, sr, 0.004)
    elif kind == "drone":
        sig = zeros(n)
        for f, g in ((freq, 0.6), (freq * 2.004, 0.25), (freq * 3.01, 0.12)):
            w = TAU * f / sr
            for i in range(n):
                sig[i] += math.sin(w * i) * g
        env = pad_env(n, 0.8, 1.2, sr)
    else:
        sig = sine_buf(n, freq, sr)
        env = exp_env(n, 0.2, sr, 0.004)
    for i in range(n):
        j = int(round(start_s * sr)) + i
        if 0 <= j < len(out):
            out[j] += sig[i] * env[i] * gain


def _drum(out, t, kind, gain=1.0, sr=SR, rng=None):
    if kind == "kick":
        s = _thump(sr, 52.0, 0.13, 0.34, 0.001)
        add_at(out, s, t, 0.85 * gain)
        add_at(out, click(sr, 130, 0.008, 0.03, 0.3, seed=131), t, 0.3 * gain)
    elif kind == "hat":
        rng = rng or random.Random(132)
        n = n_of(0.06, sr)
        s = highpass(make_noise(n, rng), 6500, sr)
        e = exp_env(n, 0.013, sr, 0.0005)
        add_at(out, [s[i] * e[i] for i in range(n)], t, 0.11 * gain)
    elif kind == "snare":
        rng = rng or random.Random(133)
        n = n_of(0.17, sr)
        nz = bandpass(make_noise(n, rng), 1100, 4200, sr)
        e = exp_env(n, 0.045, sr, 0.0008)
        add_at(out, [nz[i] * e[i] for i in range(n)], t, 0.36 * gain)
        add_at(out, _thump(sr, 185, 0.035, 0.11), t, 0.26 * gain)


def menu_music(sr=SR):
    bpm = 100.0
    beat = 60.0 / bpm
    bars = 10
    dur = bars * 4 * beat            # 24.0 s
    xfade = 0.5
    out = zeros(n_of(dur + xfade, sr))
    # chords (root, minor/major third, fifth) 2 bars each: Dm Dm Bb Bb F F C C Dm Dm
    chords = [
        (73.42, 87.31, 110.00), (73.42, 87.31, 110.00),
        (58.27, 73.42, 87.31), (58.27, 73.42, 87.31),
        (87.31, 110.00, 130.81), (87.31, 110.00, 130.81),
        (65.41, 82.41, 98.00), (65.41, 82.41, 98.00),
        (73.42, 87.31, 110.00), (73.42, 87.31, 110.00),
    ]
    for bi, (r, th, fi) in enumerate(chords):
        t0 = bi * 4 * beat
        for f, g in ((r, 0.50), (th, 0.36), (fi, 0.34), (r * 2, 0.2), (th * 2, 0.13)):
            _music_voice_mix(out, t0, 4 * beat + 0.25, f, g * 0.38, "pad", sr)
        # sub bass pulse on eighths with accents
        for e in range(8):
            if e in (0, 3, 4, 6):
                _music_voice_mix(out, t0 + e * beat * 0.5, beat * 0.46, r, 0.62 if e in (0, 4) else 0.42, "bass", sr)
        # arpeggio (skip first bar intro)
        if bi >= 1:
            arp = [r * 4, fi * 2, th * 4, fi * 4, r * 4, th * 4, fi * 4, th * 2]
            for s16 in range(16):
                if s16 % 2 == 0 or s16 in (3, 7, 11, 15):
                    f = arp[s16 % len(arp)]
                    g = 0.21 if s16 % 4 == 0 else 0.14
                    _music_voice_mix(out, t0 + s16 * beat * 0.25, beat * 0.42, f, g, "pluck", sr)
        # light percussion from bar 2
        if bi >= 2:
            for b in range(4):
                if b in (0, 2):
                    _drum(out, t0 + b * beat, "kick", 0.55, sr)
                if b in (1, 3):
                    _drum(out, t0 + b * beat, "snare", 0.22, sr)
                _drum(out, t0 + (b + 0.5) * beat, "hat", 0.8, sr)
                _drum(out, t0 + b * beat + 0.25 * beat, "hat", 0.35, sr)
    # high sustained tension tone
    _music_voice_mix(out, 0.0, dur + 0.2, 146.83, 0.18, "drone", sr)
    out = loop_crossfade(out, sr, xfade)
    out = normalize(soft_clip(normalize(out, 1.15), 1.25), 0.84)
    fade_edges(out, sr, 0.02, 0.02)
    return out


def match_music(sr=SR):
    bpm = 120.0
    beat = 60.0 / bpm
    bars = 10
    dur = bars * 4 * beat            # 20.0 s
    xfade = 0.4
    out = zeros(n_of(dur + xfade, sr))
    roots = [73.42, 73.42, 58.27, 58.27, 65.41, 65.41, 73.42, 73.42, 82.41, 82.41]
    rng = random.Random(141)
    for bi, r in enumerate(roots):
        t0 = bi * 4 * beat
        _music_voice_mix(out, t0, 4 * beat + 0.1, r, 0.52, "drone", sr)
        _music_voice_mix(out, t0, 4 * beat + 0.1, r * 1.5, 0.15, "pad", sr)
        # 16th pulse bass
        for s16 in range(16):
            g = 0.55 if s16 % 4 == 0 else (0.3 if s16 % 2 == 0 else 0.17)
            _music_voice_mix(out, t0 + s16 * beat * 0.25, beat * 0.22, r, g, "bass", sr)
        # drums: four-on-floor kick, snare on 2/4, hats 8ths
        for b in range(4):
            _drum(out, t0 + b * beat, "kick", 0.8, sr)
            if b in (1, 3):
                _drum(out, t0 + b * beat, "snare", 0.55, sr, rng=rng)
            _drum(out, t0 + (b + 0.5) * beat, "hat", 1.0, sr, rng=rng)
            _drum(out, t0 + b * beat + 0.25 * beat, "hat", 0.4, sr, rng=rng)
        # staccato signal melody every other bar
        if bi % 2 == 0:
            seq = [(0.0, 293.66), (0.75, 349.23), (1.5, 293.66), (2.0, 440.0), (2.75, 392.0), (3.25, 349.23)]
            for off, f in seq:
                _music_voice_mix(out, t0 + off * beat, 0.34, f, 0.2, "pluck", sr)
    out = loop_crossfade(out, sr, xfade)
    out = normalize(soft_clip(normalize(out, 1.2), 1.3), 0.82)
    fade_edges(out, sr, 0.02, 0.02)
    return out


# ---------------------------------------------------------------------------
# Ambience loops (one per map theme)
# ---------------------------------------------------------------------------
def ambience(theme, sr=AMB_SR):
    dur = 10.0
    xfade = 1.0
    n = n_of(dur + xfade, sr)
    rng = random.Random("amb:" + theme)
    out = zeros(n)
    brown = brown_noise(n, rng, 0.997)
    white = make_noise(n, rng)
    white_lp2400 = lowpass(white, 2400.0, sr)
    white_hp3200 = highpass(white, 3200.0, sr)
    white_bp_mid = bandpass(white, 500.0, 1800.0, sr)
    brown_mix_lp = lowpass([brown[i] * 1.1 + white[i] * 0.16 for i in range(n)], 1400.0, sr)
    white_bp_hi = bandpass(white, 2500.0, 6000.0, sr)
    white_lp520 = lowpass(white, 520.0, sr)
    if theme == "desert_wind":
        base = bandpass(brown, 120, 900, sr)
        air = bandpass(white, 800, 2800, sr)
        for i in range(n):
            t = i / sr
            gust = 0.45 + 0.30 * math.sin(TAU * 0.11 * t + 0.4) + 0.18 * math.sin(TAU * 0.27 * t + 1.7) + 0.1 * math.sin(TAU * 0.43 * t)
            out[i] = base[i] * (0.8 + 0.6 * gust) + air[i] * 0.11 * (0.3 + 0.7 * max(0.0, gust))
        peak = 0.55
    elif theme == "terminal_hall":
        hum = combine([(sine_buf(n, 60.0, sr), 0.32), (sine_buf(n, 120.0, sr), 0.22), (sine_buf(n, 180.0, sr), 0.08)])
        for i in range(n):
            t = i / sr
            swell = 0.6 + 0.4 * math.sin(TAU * 0.09 * t)
            out[i] = hum[i] * swell + brown[i] * 0.7 + white[i] * 0.03
        # distant pa chime every ~4.5 s
        for t0 in (1.2, 5.7, 9.1):
            for k, f in enumerate((659.25, 783.99)):
                m = n_of(0.5, sr)
                s = sine_buf(m, f, sr)
                e = exp_env(m, 0.16, sr, 0.01)
                add_at(out, [s[i] * e[i] for i in range(m)], t0 + k * 0.22, 0.05, sr)
        peak = 0.45
    elif theme == "factory_hum":
        hum = combine([(sine_buf(n, 50.0, sr), 0.3), (sine_buf(n, 100.0, sr), 0.25), (sine_buf(n, 150.0, sr), 0.16),
                       (sine_buf(n, 200.0, sr), 0.09)])
        for i in range(n):
            t = i / sr
            throb = 0.75 + 0.25 * math.sin(TAU * 1.25 * t)
            out[i] = hum[i] * throb + white_lp2400[i] * 0.18 * throb
            # distant press thump every 2 s
            u = t % 2.0
            if u < 0.16:
                out[i] += math.sin(TAU * 58 * u) * math.exp(-u * 26.0) * 0.55
            # steam hiss around 7.2 s each cycle
            u2 = (t + 0.8) % 10.0
            if 6.8 < u2 < 8.4:
                out[i] += white_hp3200[i] * math.sin(math.pi * (u2 - 6.8) / 1.6) * 0.16
        peak = 0.5
    elif theme == "city_air":
        rumble = lowpass(brown, 260, sr)
        for i in range(n):
            t = i / sr
            swell = 0.6 + 0.25 * math.sin(TAU * 0.08 * t + 0.7) + 0.15 * math.sin(TAU * 0.21 * t)
            out[i] = rumble[i] * 1.0 * swell + white_bp_mid[i] * 0.05
            # distant siren-ish swell once per loop
            u = t % 10.0
            if 4.0 < u < 7.4:
                ph = 1.0 - abs(((u - 4.0) / 3.4) * 2.0 - 1.0)
                f = 520.0 + 120.0 * ph
                out[i] += math.sin(TAU * 0.38 * i / sr * 2.2 + 3.0 * math.sin(TAU * 0.55 * i / sr)) * 0.03 * math.sin(math.pi * ph)
        peak = 0.45
    elif theme == "snow_wind":
        base = bandpass(brown, 90, 650, sr)
        howl = zeros(n)
        # time-varying bandpass via crossfaded low/high bands
        lo_band = bandpass(white, 320, 600, sr)
        hi_band = bandpass(white, 650, 1200, sr)
        for i in range(n):
            t = i / sr
            m = 0.5 + 0.5 * math.sin(TAU * 0.13 * t + 1.1)
            howl[i] = lo_band[i] * (1 - m) + hi_band[i] * m
            gust = 0.5 + 0.35 * math.sin(TAU * 0.07 * t + 0.2) + 0.15 * math.sin(TAU * 0.19 * t)
            out[i] = base[i] * gust * 1.15 + howl[i] * 0.22 * (0.4 + 0.6 * gust)
        peak = 0.55
    elif theme == "port_waves":
        for i in range(n):
            t = i / sr
            wave = 0.45 + 0.35 * math.sin(TAU * 0.12 * t - 1.2) + 0.2 * math.sin(TAU * 0.27 * t)
            wave = max(0.05, wave)
            out[i] = brown_mix_lp[i] * (0.45 + 0.75 * wave)
            # creak / gull-ish sparse chirp
            for t0 in (2.6, 7.9):
                if t0 < t < t0 + 0.38:
                    u = (t - t0) / 0.38
                    out[i] += math.sin(TAU * (1750.0 - 520.0 * u) * t) * 0.05 * math.sin(math.pi * u) ** 1.5
        peak = 0.52
    elif theme == "mansion_garden":
        breeze = bandpass(brown, 180, 1200, sr)
        for i in range(n):
            t = i / sr
            sw = 0.55 + 0.3 * math.sin(TAU * 0.1 * t) + 0.15 * math.sin(TAU * 0.23 * t + 0.4)
            out[i] = breeze[i] * 0.9 * sw + white_bp_hi[i] * 0.06 * sw
        # water trickle pulse + bird calls
        for t0, f0, f1, g in ((0.9, 2800, 3400, 0.07), (1.15, 3100, 2600, 0.055), (3.8, 2400, 3100, 0.06),
                              (6.3, 3200, 2900, 0.05), (6.55, 2900, 3500, 0.045), (8.7, 2600, 3300, 0.06)):
            m = n_of(0.16, sr)
            s = sweep_buf(m, f0, f1, sr, expo=True)
            e = pad_env(m, 0.015, 0.05, sr)
            add_at(out, [s[i] * e[i] for i in range(m)], t0, g, sr)
        peak = 0.46
    elif theme == "metro_rumble":
        hum = combine([(sine_buf(n, 60.0, sr), 0.22), (sine_buf(n, 120.0, sr), 0.14)])
        rumble = lowpass(brown, 180, sr)
        for i in range(n):
            t = i / sr
            out[i] = hum[i] + rumble[i] * 1.3
            # train pass-by around 3.2-7.6 s
            u = (t - 3.2) / 4.4
            if 0.0 < u < 1.0:
                env = math.sin(math.pi * u) ** 2
                out[i] += (white_lp520[i] * 0.9 + math.sin(TAU * 46.0 * t) * 0.25) * env
                out[i] += math.sin(TAU * 31.0 * t + 2 * math.sin(TAU * 5.0 * t)) * env * 0.18
            # station chime near end
            for k, (t0, f) in enumerate(((8.7, 880.0), (8.95, 1108.7), (9.2, 1318.5))):
                if t0 < t < t0 + 0.7:
                    uu = t - t0
                    out[i] += math.sin(TAU * f * uu) * math.exp(-uu * 7.0) * 0.085
        peak = 0.5
    else:
        out = brown
        peak = 0.4
    out = loop_crossfade(out, sr, xfade)
    out = normalize(out, peak)
    fade_edges(out, sr, 0.03, 0.03)
    return out


AMBIENCE_MAPS = [
    ("dust town", "dust_wind", "DustTown"), ("terminal_hall", "terminal_hall", "Terminal"),
    ("factory_hum", "factory_hum", "Factory"), ("city_air", "city_air", "Downtown"),
    ("snow_wind", "snow_wind", "Snowbase"), ("port_waves", "port_waves", "Port"),
    ("mansion_garden", "mansion_garden", "Mansion"), ("metro_rumble", "metro_rumble", "Metro"),
]
AMBIENCE_THEMES = ["desert_wind", "terminal_hall", "factory_hum", "city_air", "snow_wind", "port_waves", "mansion_garden", "metro_rumble"]


# ---------------------------------------------------------------------------
# Build everything
# ---------------------------------------------------------------------------
class LibraryBuilder:
    def __init__(self):
        self.entries = []
        self.by_key = {}

    def save(self, category, key, rel_file, samples, sr, loop=False, extra=None):
        path = os.path.join(AUDIO_ROOT, rel_file)
        write_wav(path, samples, sr)
        st = read_wav_stats(path)
        rel = "Assets/_Project/Audio/Generated/" + rel_file.replace(os.sep, "/")
        entry = dict(key=key, path=rel, category=category, loop=bool(loop), rate=st["rate"],
                     seconds=st["seconds"], peak=st["peak"], rms=st["rms"],
                     bytes=os.path.getsize(path))
        if extra:
            entry.update(extra)
        self.entries.append(entry)
        self.by_key[key] = entry
        return rel

    @property
    def n(self):
        return len(self.entries)


def build_all(log=print):
    t0 = time.time()
    if os.path.isdir(AUDIO_ROOT):
        for dirpath, _dirs, files in os.walk(AUDIO_ROOT):
            for fn in files:
                if fn.lower().endswith(".wav"):
                    os.remove(os.path.join(dirpath, fn))
    lb = LibraryBuilder()

    # ---- UI / feedback / bomb / grenades ----
    ui_map = {
        "uiClick": ("UI/ui_click.wav", ui_click()), "uiOpen": ("UI/ui_open.wav", ui_open()),
        "uiSelect": ("UI/ui_select.wav", ui_select()),
        "victory": ("Stingers/victory.wav", victory_stinger()), "defeat": ("Stingers/defeat.wav", defeat_stinger()),
        "hitMarker": ("Stingers/hitmarker.wav", hitmarker()), "headshot": ("Stingers/headshot.wav", headshot()),
        "bodyHit": ("Stingers/body_hit.wav", body_hit()), "armorHit": ("Stingers/armor_hit.wav", armor_hit()),
        "bombPlant": ("Bomb/bomb_plant.wav", bomb_plant()), "bombDefuse": ("Bomb/bomb_defuse.wav", bomb_defuse()),
        "bombTick": ("Bomb/bomb_tick.wav", bomb_tick()), "bombExplosion": ("Bomb/bomb_explosion.wav", explosion(SR, seed=111, dur=1.9, big=1.0)),
        "grenadeThrow": ("Grenades/grenade_throw.wav", grenade_throw()), "grenadeExplode": ("Grenades/grenade_explode.wav", explosion(SR, seed=112, dur=1.7, big=0.9)),
        "smokeStart": ("Grenades/smoke_start.wav", smoke_start()), "flashBang": ("Grenades/flash_bang.wav", flashbang()),
        "menuMusic": ("Music/menu_music.wav", menu_music()), "matchMusic": ("Music/match_music.wav", match_music()),
    }
    library = {}
    for key, (rel, sig) in ui_map.items():
        cat = "Music" if key.endswith("Music") else rel.split("/")[0]
        library[key] = lb.save(cat, key, rel, sig, SR, loop=key.endswith("Music"))

    # ---- Ambience loops ----
    ambience_list = []
    for theme, aid, map_id in [
        ("desert_wind", "amb_desert_wind", "DustTown"), ("terminal_hall", "amb_terminal_hall", "Terminal"),
        ("factory_hum", "amb_factory_hum", "Factory"), ("city_air", "amb_city_air", "Downtown"),
        ("snow_wind", "amb_snow_wind", "Snowbase"), ("port_waves", "amb_port_waves", "Port"),
        ("mansion_garden", "amb_mansion_garden", "Mansion"), ("metro_rumble", "amb_metro_rumble", "Metro")]:
        rel = lb.save("Ambience", "ambience." + map_id, "Ambience/%s.wav" % aid, ambience(theme), AMB_SR, loop=True)
        ambience_list.append({"theme": theme, "map": map_id, "path": rel})

    # ---- Weapons ----
    weapons = []
    for wid, cls in WEAPON_CLASSES:
        if cls == "Knife":
            fire, reload_s, empty, equip = knife_sounds(wid), weapon_reload(wid, cls), weapon_empty(wid, cls), weapon_equip(wid, cls)
        elif cls == "Grenade":
            fire, reload_s, empty, equip = grenade_pin(wid), weapon_reload(wid, "Pistol"), weapon_empty(wid, cls), weapon_equip(wid, cls)
        else:
            prof = GUN_PROFILES[wid]
            fire, reload_s, empty, equip = gunshot(wid, prof), weapon_reload(wid, cls), weapon_empty(wid, cls), weapon_equip(wid, cls)
        paths = {
            "fire": lb.save("Weapons", "weapon.%s.fire" % wid, "Weapons/%s_fire.wav" % wid, fire, SR),
            "reload": lb.save("Weapons", "weapon.%s.reload" % wid, "Weapons/%s_reload.wav" % wid, reload_s, SR),
            "empty": lb.save("Weapons", "weapon.%s.empty" % wid, "Weapons/%s_empty.wav" % wid, empty, SR),
            "equip": lb.save("Weapons", "weapon.%s.equip" % wid, "Weapons/%s_equip.wav" % wid, equip, SR),
        }
        weapons.append({"id": wid, "class": cls, **paths})

    # ---- Surfaces ----
    surfaces = []
    for s in SURFACES:
        w1 = lb.save("Surface", "surface.%s.walk.1" % s, "Surface/%s_walk_1.wav" % s, footstep(s, "walk", 1), SR)
        w2 = lb.save("Surface", "surface.%s.walk.2" % s, "Surface/%s_walk_2.wav" % s, footstep(s, "walk", 2), SR)
        r1 = lb.save("Surface", "surface.%s.run.1" % s, "Surface/%s_run_1.wav" % s, footstep(s, "run", 1), SR)
        r2 = lb.save("Surface", "surface.%s.run.2" % s, "Surface/%s_run_2.wav" % s, footstep(s, "run", 2), SR)
        jp = lb.save("Surface", "surface.%s.jump" % s, "Surface/%s_jump.wav" % s, footstep(s, "jump", 1), SR)
        ld = lb.save("Surface", "surface.%s.land" % s, "Surface/%s_land.wav" % s, footstep(s, "land", 1), SR)
        surfaces.append({"surface": s, "walk": [w1, w2], "run": [r1, r2], "jump": [jp], "land": [ld]})

    total_bytes = sum(e["bytes"] for e in lb.entries)
    manifest = {
        "generator": "IronFront ModelForge audio_synth.py (pure Python procedural synthesis)",
        "license_note": "All clips are original procedural synthesis; no third-party or copied game audio.",
        "sample_rate_sfx": SR, "sample_rate_ambience": AMB_SR, "count": lb.n,
        "total_seconds": round(sum(e["seconds"] for e in lb.entries), 2), "total_bytes": total_bytes,
        "library": library, "ambience": ambience_list, "weapons": weapons, "surfaces": surfaces,
        "entries": lb.entries,
    }
    os.makedirs(AUDIO_ROOT, exist_ok=True)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    log("Audio: %d clips, %.1f s, %.2f MB in %.1fs" % (lb.n, manifest["total_seconds"], total_bytes / 1048576.0, time.time() - t0))
    lb2 = (lb, manifest)
    return lb2


def build_waveform_sheets(manifest, log=print):
    import render
    import sheet
    entries = {e["key"]: e for e in manifest["entries"]}
    groups = [
        ("audio_weapons.png", "WEAPON FIRE + RELOAD LAYERS (WAVEFORM QA)", "AKR / M4A1 / DesertEagle / AWM / MP5 / M4 / Karambit / FragGrenade",
         [["weapon.AKR.fire", "weapon.AKR.reload", "weapon.M4A1.fire", "weapon.M4A1.reload"],
          ["weapon.DesertEagle.fire", "weapon.DesertEagle.reload", "weapon.AWM.fire", "weapon.AWM.reload"],
          ["weapon.MP5.fire", "weapon.MP5.reload", "weapon.Karambit.fire", "weapon.Karambit.equip"],
          ["weapon.USP.fire", "weapon.USP.reload", "weapon.FragGrenade.fire", "weapon.FragGrenade.reload"]]),
        ("audio_sfx.png", "SURFACES / UI / FEEDBACK / LOOPS (WAVEFORM QA)", "walk + run variants / click / hitmarker / victory / defeat / explosion / menu music / ambience",
         [["surface.Concrete.walk.1", "surface.Metal.run.1", "surface.Wood.walk.1", "surface.Sand.walk.1"],
          ["surface.Snow.run.1", "surface.Water.walk.1", "surface.Glass.walk.1", "surface.Dirt.walk.1"],
          ["uiClick", "hitMarker", "headshot", "victory"],
          ["defeat", "bombTick", "bombExplosion", "smokeStart"],
          ["menuMusic", "matchMusic", "ambience.DustTown", "ambience.Snowbase"]]),
    ]
    os.makedirs(PREV_ROOT, exist_ok=True)
    paths = []
    for out_name, title, subtitle, rows in groups:
        cols = 4
        cw, ch = 300, 112
        header, pad, label_h = 74, 14, 48
        W = cols * cw + (cols + 1) * pad
        H = header + len(rows) * (ch + label_h + pad) + pad + 8
        buf = bytearray(W * H * 3)
        for i in range(W * H):
            buf[i * 3] = 11; buf[i * 3 + 1] = 14; buf[i * 3 + 2] = 20
        sheet.fill_rect(buf, W, H, 0, 0, W, header - 6, (15, 19, 28))
        sheet.fill_rect(buf, W, H, 0, header - 8, W, header - 6, (86, 196, 236))
        sheet.draw_text(buf, W, H, pad + 8, 16, title, (236, 241, 248), scale=3)
        sheet.draw_text(buf, W, H, pad + 8, 44, subtitle, (132, 148, 168), scale=2)
        for r, keys in enumerate(rows):
            oy = header + pad + r * (ch + label_h + pad)
            for c, key in enumerate(keys):
                ox = pad + c * (cw + pad)
                e = entries[key]
                sheet.fill_rect(buf, W, H, ox, oy, ox + cw, oy + ch, (16, 20, 28))
                sheet.fill_rect(buf, W, H, ox, oy + ch // 2 - 1, ox + cw, oy + ch // 2, (33, 41, 56))
                # read wav and draw peak envelope (64 buckets)
                p = os.path.join(ROOT, e["path"])
                with wave.open(p, "rb") as w:
                    n = w.getnframes()
                    raw = w.readframes(n)
                arr = array.array("h")
                arr.frombytes(raw)
                if sys.byteorder != "little":
                    arr.byteswap()
                buckets = 96
                step = max(1, len(arr) // buckets)
                for b in range(buckets):
                    chunk = arr[b * step:(b + 1) * step]
                    if not chunk:
                        break
                    mx = max(abs(v) for v in chunk) / 32767.0
                    if e["loop"]:
                        mx = min(1.0, mx * 1.6)
                    hh = int(mx * (ch * 0.44))
                    x = ox + int((b + 0.5) * cw / buckets)
                    sheet.fill_rect(buf, W, H, x, oy + ch // 2 - hh, x + max(1, cw // buckets - 1), oy + ch // 2 + hh,
                                    (86, 196, 236) if not e["loop"] else (238, 170, 86))
                sheet.draw_text(buf, W, H, ox + 2, oy + ch + 6, key.upper(), (226, 232, 242), scale=2)
                # Compact stats line + auto-fit so long clips never bleed into the next cell.
                secs = e["seconds"]
                info = "%s PK %.2f RMS %.3f" % (("%.1fs" if secs >= 10.0 else "%.2fs") % secs, e["peak"], e["rms"])
                iscale = 2
                while iscale > 1 and sheet.text_width(info, iscale) > cw - 6:
                    iscale -= 1
                sheet.draw_text(buf, W, H, ox + 2, oy + ch + 26, info.upper(), (132, 148, 168), scale=iscale)
        out = os.path.join(PREV_ROOT, out_name)
        render.write_png(out, W, H, buf)
        paths.append(out)
        log("waveform sheet:", out)


def check_existing(log=print):
    if not os.path.exists(MANIFEST):
        log("missing manifest")
        return False
    m = json.load(open(MANIFEST, encoding="utf-8"))
    bad = 0
    for e in m["entries"]:
        p = os.path.join(ROOT, e["path"])
        if not os.path.exists(p):
            log("MISSING", e["path"]); bad += 1; continue
        st = read_wav_stats(p)
        if abs(st["seconds"] - e["seconds"]) > 0.002 or st["peak"] > 0.999 or st["peak"] < 0.05:
            log("BAD", e["key"], st); bad += 1
    log("Audio check: %d entries, %d problems, %.2f MB" % (len(m["entries"]), bad, m["total_bytes"] / 1048576.0))
    return bad == 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--check" in argv:
        ok = check_existing()
        return 0 if ok else 1
    lb, manifest = build_all()
    build_waveform_sheets(manifest)
    check_existing()
    return 0


if __name__ == "__main__":
    sys.exit(main())
