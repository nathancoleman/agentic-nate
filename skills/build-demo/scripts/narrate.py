"""Narrates a demo script in the user's cloned voice (Qwen3-TTS 1.7B on MLX),
checks each line by transcribing it back, and retakes lines that drift.

    python narrate.py SCRIPT.json OUTDIR [--only id,id] [--temperature 1.25]

SCRIPT.json is a list of {"id", "say"}. Writes OUTDIR/<id>.wav and <id>.caf
(the composer reads the .caf) and prints each line's length and match score.
The voice is ~/Library/Application Support/build-demo/voice/reference.{wav,txt}.
"""

import argparse
import difflib
import json
import os
import re
import subprocess
import wave

import mlx.core as mx
import numpy as np
from mlx_audio.stt.utils import load_model as load_stt
from mlx_audio.tts.utils import load_model

p = argparse.ArgumentParser()
p.add_argument("script")
p.add_argument("out")
p.add_argument("--only", default="", help="comma-separated ids to (re)narrate")
p.add_argument("--temperature", type=float, default=1.25, help="higher is livelier; 1.25 suited Nathan")
p.add_argument("--model", default="mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16")
args = p.parse_args()

voice = os.path.expanduser("~/Library/Application Support/build-demo/voice")
ref_audio = os.path.join(voice, "reference.wav")
ref_text = open(os.path.join(voice, "reference.txt")).read().strip()
os.makedirs(args.out, exist_ok=True)
only = {s for s in args.only.split(",") if s}

tts = load_model(args.model)
stt = load_stt("mlx-community/parakeet-tdt-0.6b-v3")


def words(s):
    return re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()


def write_wav(path, audio, sr):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())


def speak(text, seed):
    mx.random.seed(seed)
    parts = tts.generate(text=text, ref_audio=ref_audio, ref_text=ref_text, temperature=args.temperature, top_p=0.95)
    return np.concatenate([np.array(r.audio) for r in parts]), tts.sample_rate


for line in json.load(open(args.script)):
    if only and line["id"] not in only:
        continue
    wav = os.path.join(args.out, line["id"] + ".wav")
    best = None
    for attempt in range(3):
        audio, sr = speak(line["say"], 1000 + attempt)
        write_wav(wav, audio, sr)
        score = difflib.SequenceMatcher(None, words(line["say"]), words(stt.generate(wav).text)).ratio()
        if best is None or score > best[0]:
            best = (score, audio, sr, attempt)
        if score >= 0.93:
            break
    score, audio, sr, attempt = best
    write_wav(wav, audio, sr)
    subprocess.run(["afconvert", "-f", "caff", "-d", "LEI16", wav, os.path.join(args.out, line["id"] + ".caf")], check=True)
    flag = "" if score >= 0.9 else "  <- check by ear"
    print(f"{line['id']}: {len(audio) / sr:.1f} s, match {score:.2f}, take {attempt + 1}{flag}", flush=True)
