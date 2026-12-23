"""An original pentatonic score for 八千岁为春. No external samples."""

import math

import numpy as np


def _valley(wave, rate):
    """Early cliff reflections followed by a soft, diffuse tail."""
    t = np.arange(round(rate * 2.4)) / rate
    rng = np.random.default_rng(433)
    air = rng.standard_normal(len(t)) * np.exp(-2.45 * t) * np.minimum(1, t * 12)
    air = np.convolve(air, np.ones(max(1, round(rate * 0.00018))), "same")
    ir = air * (0.115 / np.linalg.norm(air))
    for delay, gain in [(0.039, 0.16), (0.087, -0.12), (0.155, 0.10), (0.326, 0.07)]:
        ir[round(rate * delay)] += gain

    # Overlap-add keeps the FFT working set independent of film length.
    block = 1 << (len(ir) - 1).bit_length()
    kernel = np.fft.rfft(ir, 2 * block)
    result = wave.copy()
    for i in range(0, len(wave), block):
        wet = np.fft.irfft(np.fft.rfft(wave[i : i + block], 2 * block) * kernel)
        count = min(len(wet), len(wave) - i)
        result[i : i + count] += wet[:count]
    return result


def compose(
    seconds: float, bpm: float, events: list[tuple[float, str]], rate: int = 48000, *, music=True
) -> np.ndarray:
    """Return mono float32 PCM. The cue names share the cut list with score.py."""
    if not (seconds > 0 and bpm > 0 and rate >= 8000):
        raise ValueError("Expected positive duration and tempo, sample rate >= 8000 Hz")
    track = np.zeros(round(seconds * rate), dtype=np.float32)
    if not len(track):
        return track
    rng = np.random.default_rng(831)
    beat = 60 / bpm
    tau = math.tau

    def clock(length):
        return np.arange(round(length * rate)) / rate

    def put(at, sound):
        start = round(at * rate)
        lo, hi = max(start, 0), min(len(track), start + len(sound))
        if lo < hi:
            track[lo:hi] += sound[lo - start : hi - start]

    def noise(t, width):
        n = max(1, round(width * rate))
        x = rng.standard_normal(len(t) + n - 1).cumsum()
        return (x[n - 1 :] - np.r_[0, x[: len(t) - 1]]) / math.sqrt(n)

    def strings(note, length):
        t = clock(length)
        hz = 440 * 2 ** ((note - 69) / 12)
        # Two bows with independent vibrato and a slow change in pressure.
        wave = np.zeros_like(t)
        for detune in (0.9982, 1.0018):
            phase = tau * hz * detune * t + rng.uniform(0, tau)
            phase += 0.11 * np.sin(tau * rng.uniform(4.3, 5.2) * t)
            tone = sum(np.sin(h * phase) / h**1.55 for h in range(1, 7))
            wave += tone * (0.85 + 0.15 * np.sin(2.5 * t + rng.uniform(0, tau)))
        fade = np.clip(np.minimum(t, length - t) / (3 * beat), 0, 1)
        return wave * np.sin(math.pi / 2 * fade)

    def qin(note, slide=False):
        t = clock(3.8)
        hz = 440 * 2 ** ((note - 69) / 12)
        # The lower string slides up from below. Harmonics decay from the top.
        phase = tau * hz * (t - (0.003 if slide else 0.00012) * (1 - np.exp(-13 * t)))
        phase += 0.12 * np.sin(27 * t) * np.exp(-1.6 * t)
        wave = 0.16 * noise(t, 0.00038) * np.exp(-70 * t)
        for h, gain in enumerate((1, 0.46, 0.31, 0.13, 0.17, 0.08, 0.05), 1):
            if h * hz < rate / 2:
                partial = np.sin(h * (1 + 0.00006 * h * h) * phase)
                wave += gain * partial * np.exp(-(1.3 + 0.41 * h) * t)
        return wave * (1 - np.exp(-360 * t))

    # Six two-bar phrases. At 90 BPM the last open fifth resolves at 32 seconds.
    chords = [
        (38, 45, 53, 60),
        (36, 43, 50, 57),
        (41, 48, 55, 57),
        (36, 43, 50, 55),
        (31, 43, 50, 57),
        (38, 45, 50, 62),
    ]
    melody = [
        [(1, 74), (3.5, 69)],
        [(0, 67), (4.5, 72), (5.5, 74)],
        [(2, 77), (5, 69)],
        [(1, 67), (3, 62)],
        [(0, 67), (2.5, 69), (4, 74), (5.5, 79)],
        [(0, 81), (3, 74)],
    ]
    if music:
        for bar in range(math.ceil(seconds / (8 * beat))):
            k = bar % len(chords)
            at = bar * 8 * beat
            for note, level in zip(chords[k], (0.97, 0.74, 0.52, 0.35)):
                put(at - 1.5 * beat, level * strings(note, 11 * beat))
            for when, note in melody[k]:
                put(at + when * beat, 1.54 * qin(note))
        track *= 0.070 / max(0.55, np.sqrt(np.mean(track**2)))

    for at, cue in events:
        if cue == "rev":  # bronze bell with paired, slightly detuned modes
            t = clock(7)
            bell = np.zeros_like(t)
            for hz, level, decay in [
                (73.4, 0.103, 0.72),
                (146.8, 0.079, 0.94),
                (221.3, 0.046, 1.3),
                (354, 0.037, 1.7),
                (593, 0.023, 2.7),
            ]:
                beating = 0.75 + 0.25 * np.cos(0.021 * hz * t)
                bell += level * np.sin(tau * hz * t) * beating * np.exp(-decay * t)
            put(at, bell * (1 - np.exp(-95 * t)))
        elif cue == "hit":
            put(at, 0.143 * qin(50, slide=True))
            put(at + 0.068, 0.075 * qin(57))
        elif cue == "click":
            t = clock(0.48)
            drop = np.sin(tau * (630 * t + 1250 * t * t)) * np.exp(-23 * t)
            wood = np.sin(tau * 411 * t) * np.exp(-41 * t)
            put(at, (0.098 * drop + 0.081 * wood) * (1 - np.exp(-800 * t)))
            put(at + 0.132, 0.022 * drop)
        elif cue == "whoosh":
            t = clock(2.7)
            wind = 0.035 * noise(t, 0.004) + 0.014 * noise(t, 0.00087)
            put(at - 1.3, wind * np.exp(-(((t - 1.3) / 0.53) ** 2)))
        else:
            raise ValueError(f"Unknown sound cue: {cue}")

    mix = _valley(track, rate)
    fade = min(len(mix), round(rate * 0.06))
    mix[:fade] *= np.linspace(0, 1, fade)
    fade = min(len(mix), round(rate * 1.45))
    mix[-fade:] *= np.linspace(1, 0, fade)
    return (0.54 * np.tanh(mix / 0.54)).astype(np.float32)
