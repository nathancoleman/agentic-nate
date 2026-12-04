"""Turns a raw voice recording into the reference the narrator clones from:
trims the silence around the speech and transcribes exactly what was said.

    python prepare_voice.py RAW.wav

Writes reference.wav and reference.txt to ~/Library/Application Support/build-demo/voice.
"""

import math
import os
import struct
import sys
import wave

from mlx_audio.stt.utils import load_model

raw = sys.argv[1]
voice = os.path.expanduser("~/Library/Application Support/build-demo/voice")
os.makedirs(voice, exist_ok=True)

w = wave.open(raw)
rate, n, width = w.getframerate(), w.getnframes(), w.getsampwidth()
if width != 2 or w.getnchannels() != 1:
    sys.exit("Expected 16-bit mono WAV (the record tool writes that).")
samples = struct.unpack("<%dh" % n, w.readframes(n))

# Speech is where 100 ms windows rise above the room's noise.
win = rate // 10
rms = [math.sqrt(sum(x * x for x in samples[i : i + win]) / win) / 32768 for i in range(0, n - win, win)]
floor = sorted(rms)[len(rms) // 10]
loud = [i for i, v in enumerate(rms) if v > max(0.008, floor * 3)]
if not loud:
    sys.exit("No speech found in the recording.")
a, b = max(0, loud[0] - 3), min(len(rms), loud[-1] + 5)
speech = samples[a * win : b * win]
secs = len(speech) / rate
if secs < 30:
    print(f"Only {secs:.1f} s of speech: about 90 s clones better.", file=sys.stderr)

out = os.path.join(voice, "reference.wav")
with wave.open(out, "wb") as o:
    o.setnchannels(1)
    o.setsampwidth(2)
    o.setframerate(rate)
    o.writeframes(struct.pack("<%dh" % len(speech), *speech))

text = load_model("mlx-community/parakeet-tdt-0.6b-v3").generate(out).text.strip()
open(os.path.join(voice, "reference.txt"), "w").write(text + "\n")
print(f"{secs:.1f} s of speech → {out}")
print(f"Heard: {text}")
