"""A short original electric-piano groove and cut cues, in mono PCM."""

import math

import numpy as np


def compose(
    seconds: float, bpm: float, events: list[tuple[float, str]], rate: int = 48000, *, music=True
) -> np.ndarray:
    """Return a reproducible float32 mix. Cue times are seconds from frame zero."""
    if not (seconds > 0 and bpm > 0 and rate > 0):
        raise ValueError("seconds, bpm and rate must be positive")
    track = np.zeros(round(seconds * rate))
    rng = np.random.default_rng(73)
    beat = 60 / bpm
    tau = math.tau

    def clock(duration):
        return np.arange(round(duration * rate)) / rate

    def put(at, wave):
        # A transition can start before frame zero or finish after the last frame.
        start = round(at * rate)
        left, right = max(0, start), min(len(track), start + len(wave))
        if left < right:
            track[left:right] += wave[left - start : right - start]

    def noise(t, width):
        # Smooth white noise over a short window, compensating for the RMS loss.
        n = max(1, round(rate * width))
        return np.convolve(
            rng.standard_normal(len(t) + n - 1), np.ones(n) / math.sqrt(n), mode="valid"
        )

    def pluck(note, length):
        t = clock(length)
        phase = tau * 440 * 2 ** ((note - 69) / 12) * t
        gate = np.clip(np.minimum(t / 0.003, (length - t) / 0.028), 0, 1)
        tone = np.sin(phase) + 0.48 * np.sin(2 * phase) + 0.2 * np.sin(3 * phase)
        return gate * (tone + 0.3 * np.sin(5 * phase) * np.exp(-36 * t)) * np.exp(-6 * t)

    t = clock(0.32)
    kick = np.sin(tau * (53 * t + 2.3 * (1 - np.exp(-64 * t)))) * np.exp(-16 * t)
    t = clock(0.19)
    snare = (0.54 * np.sin(tau * 192 * t) + 0.36 * noise(t, 0.00011)) * np.exp(-26 * t)
    t = clock(0.12)
    hat = np.diff(rng.standard_normal(len(t) + 1)) * np.exp(-54 * t)

    # Em9, A13, Cmaj9, B7#9. Bass on the downbeat, keys in the gaps.
    changes = [
        (40, (55, 59, 62, 66)),
        (33, (55, 59, 61, 66)),
        (36, (55, 59, 62, 64)),
        (35, (57, 63, 66, 74)),
    ]
    for bar in range(math.ceil(seconds / (4 * beat)) if music else 0):
        root, chord = changes[bar % 4]
        start = 4 * bar * beat
        for step in (0, 6, 10 if bar % 2 else 8):
            put(start + step * beat / 4, kick)
        for step in (4, 12):
            put(start + step * beat / 4, 0.68 * snare)
        for eighth in range(8):
            swing = 0.045 if eighth % 2 else 0
            put(start + (eighth / 2 + swing) * beat, (0.08 if swing else 0.05) * hat)
        for step, interval, length in [(0, 0, 3), (3, 12, 1), (6, 7, 2), (9, 0, 3), (14, 7, 1)]:
            put(start + step * beat / 4, 0.52 * pluck(root + interval, length * beat / 4))
        for step in (2, 11 if bar % 2 else 13):
            for i, note in enumerate(chord):
                put(start + step * beat / 4 + i * 0.005, 0.12 * pluck(note, 0.44 * beat))

    if not len(track):
        return track.astype(np.float32)
    track *= 0.072 / max(np.sqrt(np.mean(track**2)), 0.1)
    for at, cue in events:
        if cue == "click":
            t = clock(0.06)
            shutter = (0.16 * noise(t, 0.00008) + 0.1 * np.sin(tau * 1650 * t)) * np.exp(-90 * t)
            put(at, shutter)
            put(at + 0.054, 0.7 * shutter)
        elif cue == "whoosh":
            t = clock(0.52)
            put(at - 0.28, 0.09 * noise(t, 0.00038) * np.exp(-(((t - 0.28) / 0.109) ** 2)))
        elif cue == "hit":
            put(at, 0.36 * kick)
            put(at, 0.28 * snare)
        elif cue == "rev":
            t = clock(1.25)
            # Rising engine harmonics drop in pitch as the car passes.
            phase = tau * np.cumsum(87 + 55 * t - 30 * np.tanh(12 * (t - 0.58))) / rate
            motor = np.sin(phase) + 0.55 * np.sin(2 * phase) + 0.33 * np.sin(4 * phase)
            air = noise(t, 0.00055)
            put(at, (0.116 * motor + 0.046 * air) * np.sin(np.pi * t / 1.25) ** 3)
        else:
            raise ValueError(f"Unknown sound cue: {cue}")

    t = np.arange(len(track)) / rate
    track *= np.clip(np.minimum(t / 0.004, (t[-1] - t) / 0.24), 0, 1)
    return (0.55 * np.tanh(track / 0.55)).astype(np.float32)
