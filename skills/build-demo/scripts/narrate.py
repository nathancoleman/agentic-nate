"""Narrates a demo script in the user's cloned voice through the local Voicebox
app (Qwen3-TTS 1.7B), checks each line by transcribing it back, and retakes
lines that drift.

    python narrate.py SCRIPT.json OUTDIR [--only id,id]

SCRIPT.json is a list of {"id", "say"}. Writes OUTDIR/<id>.wav and <id>.caf
(the composer reads the .caf) and prints each line's length and match score.

The voice is ~/Library/Application Support/build-demo/voice/reference.{wav,txt}.
Voicebox clones from at most 30 s, so the first run cuts voicebox.{wav,txt}
from the reference (at a pause, before 30 s) and saves it as the Voicebox
profile "build-demo". A newer reference.wav makes a new cut and profile.
"""

import argparse
import difflib
import hashlib
import json
import math
import os
import re
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
import wave

from mlx_audio.stt.utils import load_model as load_stt

API = "http://127.0.0.1:17493"
PROFILE = "build-demo"
MAX_REF = 28.0

p = argparse.ArgumentParser()
p.add_argument("script")
p.add_argument("out")
p.add_argument("--only", default="", help="comma-separated ids to (re)narrate")
args = p.parse_args()

voice = os.path.expanduser("~/Library/Application Support/build-demo/voice")
reference = os.path.join(voice, "reference.wav")
clip, clip_text = os.path.join(voice, "voicebox.wav"), os.path.join(voice, "voicebox.txt")
os.makedirs(args.out, exist_ok=True)
only = {s for s in args.only.split(",") if s}

stt = load_stt("mlx-community/parakeet-tdt-0.6b-v3")


def words(s):
    return re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()


def call(method, path, body=None, headers=None, raw=False):
    req = urllib.request.Request(API + path, data=body, method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=600) as r:
        data = r.read()
    return data if raw else json.loads(data or b"null")


def post_json(path, obj):
    return call("POST", path, json.dumps(obj).encode(), {"content-type": "application/json"})


def ensure_voicebox():
    try:
        call("GET", "/health")
        return
    except (urllib.error.URLError, OSError):
        pass
    if not os.path.isdir("/Applications/Voicebox.app"):
        sys.exit("Voicebox isn't installed: see SKILL.md, Voice.")
    subprocess.run(["open", "-g", "-a", "Voicebox"], check=True)
    for _ in range(90):
        time.sleep(2)
        try:
            call("GET", "/health")
            return
        except (urllib.error.URLError, OSError):
            pass
    sys.exit("Voicebox didn't start: open it and try again.")


def cut_clip():
    """The reference's first MAX_REF seconds or less, ending in a pause."""
    w = wave.open(reference)
    rate, n = w.getframerate(), w.getnframes()
    samples = struct.unpack("<%dh" % n, w.readframes(n))
    end = n
    if n / rate > MAX_REF:
        win = rate // 20
        limit = int(MAX_REF * rate)
        rms = [math.sqrt(sum(x * x for x in samples[i : i + win]) / win) for i in range(0, limit - win, win)]
        floor = sorted(rms)[len(rms) // 10]
        # The latest run of 300 ms or more near the room's noise floor.
        quiet, end = 0, limit
        for i, v in enumerate(rms):
            quiet = quiet + 1 if v < max(floor * 2, 150) else 0
            if quiet >= 6 and i * win > rate * 10:
                end = (i - 2) * win
    with wave.open(clip, "wb") as o:
        o.setnchannels(1)
        o.setsampwidth(2)
        o.setframerate(rate)
        o.writeframes(struct.pack("<%dh" % end, *samples[:end]))
    text = stt.generate(clip).text.strip()
    open(clip_text, "w").write(text + "\n")
    print(f"Voice clip: {end / rate:.1f} s of the reference, \"{text}\"", flush=True)


def ensure_profile():
    if not os.path.exists(clip) or os.path.getmtime(clip) < os.path.getmtime(reference):
        cut_clip()
    digest = hashlib.sha1(open(clip, "rb").read() + open(clip_text, "rb").read()).hexdigest()[:12]
    for prof in call("GET", "/profiles"):
        if prof["name"] == PROFILE:
            if (prof.get("description") or "") == f"clip {digest}":
                return prof["id"]
            call("DELETE", f"/profiles/{prof['id']}")
    prof = post_json("/profiles", {"name": PROFILE, "description": f"clip {digest}", "language": "en", "voice_type": "cloned", "default_engine": "qwen"})
    boundary = uuid.uuid4().hex
    body = b"".join(
        [
            f'--{boundary}\r\nContent-Disposition: form-data; name="reference_text"\r\n\r\n'.encode(),
            open(clip_text, "rb").read().strip(),
            f'\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="voicebox.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode(),
            open(clip, "rb").read(),
            f"\r\n--{boundary}--\r\n".encode(),
        ]
    )
    call("POST", f"/profiles/{prof['id']}/samples", body, {"content-type": f"multipart/form-data; boundary={boundary}"})
    print(f"Voicebox profile \"{PROFILE}\" cloned from {clip}", flush=True)
    return prof["id"]


def speak(profile_id, text, seed, wav):
    gen = post_json("/generate", {"profile_id": profile_id, "text": text, "language": "en", "seed": seed, "model_size": "1.7B", "engine": "qwen"})
    while True:
        rec = call("GET", f"/history/{gen['id']}")
        if rec["status"] == "completed":
            break
        if rec["status"] in ("failed", "error", "cancelled"):
            raise RuntimeError(f"Voicebox failed: {rec.get('error')}")
        time.sleep(1)
    open(wav, "wb").write(call("GET", f"/audio/{gen['id']}", raw=True))
    return rec["duration"]


ensure_voicebox()
profile_id = ensure_profile()

for line in json.load(open(args.script)):
    if only and line["id"] not in only:
        continue
    wav = os.path.join(args.out, line["id"] + ".wav")
    take = os.path.join(args.out, line["id"] + ".take.wav")
    best = None
    for attempt in range(3):
        secs = speak(profile_id, line["say"], 1000 + attempt, take)
        heard = words(stt.generate(take).text)
        said = words(line["say"])
        # Score against what was heard up to the script's length, so a stray
        # word at the very end doesn't sink an otherwise good take.
        score = difflib.SequenceMatcher(None, said, heard[: len(said) + 3]).ratio()
        if best is None or score > best[0]:
            best = (score, secs, attempt)
            os.replace(take, wav)
        if score >= 0.93:
            break
    if os.path.exists(take):
        os.remove(take)
    score, secs, attempt = best
    subprocess.run(["afconvert", "-f", "caff", "-d", "LEI16", wav, os.path.join(args.out, line["id"] + ".caf")], check=True)
    flag = "" if score >= 0.9 else "  <- check by ear"
    print(f"{line['id']}: {secs:.1f} s, match {score:.2f}, take {attempt + 1}{flag}", flush=True)
