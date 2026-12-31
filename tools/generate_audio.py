#!/usr/bin/env python3
"""Générateur reproductible des musiques et bruitages de Valcorne (WAV 16-bit 22050Hz)."""
import math
import os
import random
import struct
import wave

SR = 22050


def save_wav(path: str, samples: list[float]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        frames = bytearray()
        for s in samples:
            v = max(-1.0, min(1.0, s))
            frames += struct.pack("<h", int(v * 32767.0))
        wf.writeframes(bytes(frames))


def note_freq(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def synth_note(freq: float, dur: float, wave_type: str = "bell", vol: float = 0.25) -> list[float]:
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        p = t / dur
        if wave_type == "bell":
            env = math.exp(-t * 4.5) * min(1.0, t / 0.01)
            s = math.sin(2 * math.pi * freq * t) + 0.35 * math.sin(2 * math.pi * freq * 2.0 * t)
        elif wave_type == "square":
            env = math.exp(-t * 3.0) * min(1.0, t / 0.008) * (1.0 - max(0.0, (p - 0.85) / 0.15))
            s = 0.65 if math.sin(2 * math.pi * freq * t) >= 0 else -0.65
            s = 0.6 * s + 0.4 * math.sin(2 * math.pi * freq * t)
        elif wave_type == "pad":
            env = math.sin(math.pi * p) ** 0.7
            s = math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(2 * math.pi * freq * 1.5 * t)
        else:  # triangle bass
            env = math.exp(-t * 2.2) * min(1.0, t / 0.01)
            phase = (freq * t) % 1.0
            s = 4.0 * abs(phase - 0.5) - 1.0
        out.append(s * env * vol)
    return out


def mix_at(buf: list[float], chunk: list[float], start_sec: float) -> None:
    idx = int(start_sec * SR)
    for i, v in enumerate(chunk):
        if 0 <= idx + i < len(buf):
            buf[idx + i] += v


def gen_morning_music() -> list[float]:
    # Nostalgic waltz / music-box in D minor (16 seconds, seamless loop)
    dur = 16.0
    buf = [0.0] * int(dur * SR)
    melody = [
        (0.0, 62, 0.75), (0.75, 65, 0.75), (1.5, 69, 1.0), (2.5, 67, 0.75), (3.25, 65, 0.75),
        (4.0, 64, 1.25), (5.25, 62, 0.75), (6.0, 60, 1.5),
        (8.0, 62, 0.75), (8.75, 65, 0.75), (9.5, 70, 1.0), (10.5, 69, 0.75), (11.25, 67, 0.75),
        (12.0, 69, 1.5), (13.5, 65, 1.0), (14.5, 64, 1.5),
    ]
    chords = [(0.0, 50), (4.0, 48), (8.0, 46), (12.0, 45)]
    for t, m, d in melody:
        mix_at(buf, synth_note(note_freq(m), d, "bell", 0.22), t)
    for t, m in chords:
        mix_at(buf, synth_note(note_freq(m), 3.9, "pad", 0.14), t)
        mix_at(buf, synth_note(note_freq(m + 7), 3.9, "pad", 0.08), t)
    return buf


def gen_evening_music() -> list[float]:
    # Noir pulsing tension (12 seconds)
    dur = 12.0
    buf = [0.0] * int(dur * SR)
    bass_seq = [45, 45, 48, 45, 43, 43, 46, 43, 41, 41, 45, 41, 40, 40, 43, 40]
    step = dur / len(bass_seq)
    for i, m in enumerate(bass_seq):
        mix_at(buf, synth_note(note_freq(m), step * 0.9, "bass", 0.26), i * step)
        if i % 2 == 0:
            mix_at(buf, synth_note(note_freq(m + 24), step * 0.6, "bell", 0.11), i * step + 0.15)
    return buf


def gen_duel_music() -> list[float]:
    # Undertale-inspired energetic rhetorical duel theme (8 seconds)
    dur = 8.0
    buf = [0.0] * int(dur * SR)
    lead = [62, 62, 74, 69, 68, 67, 65, 62, 65, 67, 60, 60, 72, 69, 68, 67]
    bass = [38, 38, 45, 38, 36, 36, 43, 36, 34, 34, 41, 34, 33, 33, 40, 45]
    step = dur / len(lead)
    for i in range(len(lead)):
        mix_at(buf, synth_note(note_freq(lead[i]), step * 0.85, "square", 0.18), i * step)
        mix_at(buf, synth_note(note_freq(bass[i]), step * 0.9, "bass", 0.24), i * step)
    return buf


def gen_horloges_music() -> list[float]:
    # Tender, haunting music-box in the Hall of Clocks (16 seconds)
    dur = 16.0
    buf = [0.0] * int(dur * SR)
    notes = [
        (0.0, 69), (1.0, 64), (2.0, 65), (3.0, 62),
        (4.0, 67), (5.0, 64), (6.0, 60), (7.0, 57),
        (8.0, 69), (9.0, 72), (10.0, 71), (11.0, 67),
        (12.0, 69), (13.0, 64), (14.0, 62), (15.0, 60),
    ]
    for t, m in notes:
        mix_at(buf, synth_note(note_freq(m), 1.8, "bell", 0.20), t)
    for t, m in [(0.0, 45), (8.0, 41)]:
        mix_at(buf, synth_note(note_freq(m), 7.8, "pad", 0.15), t)
    return buf


def gen_siren() -> list[float]:
    dur = 3.2
    n = int(dur * SR)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / SR
        freq = 320.0 + 260.0 * math.sin(math.pi * t / dur)
        phase += 2 * math.pi * freq / SR
        env = min(1.0, t / 0.3) * min(1.0, (dur - t) / 0.4)
        out.append((math.sin(phase) * 0.4 + math.sin(phase * 2.0) * 0.12) * env * 0.55)
    return out


def gen_midnight_slam() -> list[float]:
    dur = 2.4
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        boom = math.sin(2 * math.pi * (95.0 * math.exp(-t * 2.5)) * t) * math.exp(-t * 3.5) * 0.7
        bell = (math.sin(2 * math.pi * 220.0 * t) + 0.5 * math.sin(2 * math.pi * 443.0 * t)) * math.exp(-t * 1.6) * 0.35
        noise = (random.random() * 2 - 1) * math.exp(-t * 24.0) * 0.4
        out.append(boom + bell + noise)
    return out


def gen_footstep() -> list[float]:
    dur = 0.09
    n = int(dur * SR)
    return [(random.random() * 2 - 1) * math.exp(-(i / SR) * 48.0) * 0.25 for i in range(n)]


def gen_metro() -> list[float]:
    dur = 1.4
    n = int(dur * SR)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        env = math.sin(math.pi * t / dur)
        buf[i] += (random.random() * 2 - 1) * env * 0.14
    mix_at(buf, synth_note(523.25, 0.35, "bell", 0.28), 0.15)
    mix_at(buf, synth_note(659.25, 0.55, "bell", 0.28), 0.42)
    return buf


def gen_ui_click() -> list[float]:
    dur = 0.06
    n = int(dur * SR)
    return [math.sin(2 * math.pi * 980.0 * (i / SR)) * math.exp(-(i / SR) * 75.0) * 0.30 for i in range(n)]


def gen_puzzle_ok() -> list[float]:
    buf = [0.0] * int(0.85 * SR)
    mix_at(buf, synth_note(523.25, 0.25, "bell", 0.30), 0.0)
    mix_at(buf, synth_note(659.25, 0.25, "bell", 0.30), 0.12)
    mix_at(buf, synth_note(783.99, 0.45, "bell", 0.34), 0.24)
    return buf


def gen_puzzle_err() -> list[float]:
    buf = [0.0] * int(0.38 * SR)
    mix_at(buf, synth_note(185.0, 0.16, "square", 0.22), 0.0)
    mix_at(buf, synth_note(145.0, 0.20, "square", 0.22), 0.14)
    return buf


def gen_duel_hit() -> list[float]:
    dur = 0.22
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        s = math.sin(2 * math.pi * (160.0 * math.exp(-t * 8.0)) * t) * 0.5 + (random.random() * 2 - 1) * 0.3
        out.append(s * math.exp(-t * 18.0))
    return out


def gen_duel_win() -> list[float]:
    buf = [0.0] * int(1.3 * SR)
    for idx, f in enumerate([523.25, 659.25, 783.99, 1046.5]):
        mix_at(buf, synth_note(f, 0.45, "bell", 0.28), idx * 0.16)
    return buf


def main() -> None:
    random.seed(42)
    save_wav("assets/audio/music/valcorne_morning.wav", gen_morning_music())
    save_wav("assets/audio/music/valcorne_evening.wav", gen_evening_music())
    save_wav("assets/audio/music/valcorne_duel.wav", gen_duel_music())
    save_wav("assets/audio/music/valcorne_horloges.wav", gen_horloges_music())
    save_wav("assets/audio/sfx/siren.wav", gen_siren())
    save_wav("assets/audio/sfx/midnight_slam.wav", gen_midnight_slam())
    save_wav("assets/audio/sfx/footstep.wav", gen_footstep())
    save_wav("assets/audio/sfx/metro.wav", gen_metro())
    save_wav("assets/audio/sfx/ui_click.wav", gen_ui_click())
    save_wav("assets/audio/sfx/puzzle_ok.wav", gen_puzzle_ok())
    save_wav("assets/audio/sfx/puzzle_err.wav", gen_puzzle_err())
    save_wav("assets/audio/sfx/duel_hit.wav", gen_duel_hit())
    save_wav("assets/audio/sfx/duel_win.wav", gen_duel_win())
    print("Generated 4 music loops + 9 SFX WAV files in assets/audio/")


if __name__ == "__main__":
    main()
