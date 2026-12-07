#!/usr/bin/env bash
# Sets up the build-demo tools on this Mac (Apple Silicon), once:
#   - a Python venv with mlx-audio (Parakeet, to check the narration)
#   - a check for the Voicebox app, which narrates in the cloned voice
#   - the Swift tools: record, compose, prompter
# Everything lives in ~/Library/Application Support/build-demo, outside any repo.
# Re-running it is safe; it skips what's there.
set -euo pipefail

home="$HOME/Library/Application Support/build-demo"
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$home/bin" "$home/voice"
chmod 700 "$home"

if [ ! -x "$home/venv/bin/python" ]; then
	echo "Creating the Python venv…"
	python3 -m venv "$home/venv"
	"$home/venv/bin/pip" install -q -U pip
fi
if ! "$home/venv/bin/python" -c "import mlx_audio" 2>/dev/null; then
	echo "Installing mlx-audio…"
	"$home/venv/bin/pip" install -q mlx-audio
fi

for tool in record compose prompter; do
	if [ ! -x "$home/bin/$tool" ] || [ "$here/$tool.swift" -nt "$home/bin/$tool" ]; then
		echo "Building $tool…"
		swiftc -O "$here/$tool.swift" -o "$home/bin/$tool"
	fi
done

# Playwright drives the app for screenshots; any installed playwright-core works.
if ! ls "$HOME"/Library/Caches/ms-playwright/chromium-* >/dev/null 2>&1; then
	echo "No Playwright Chromium found: run 'npx playwright install chromium' if you'll capture screens." >&2
fi

if [ -d /Applications/Voicebox.app ]; then
	echo "Voicebox: installed"
else
	echo "No Voicebox app: narration needs it (see SKILL.md, Voice)." >&2
fi

if [ -f "$home/voice/reference.wav" ] && [ -f "$home/voice/reference.txt" ]; then
	echo "Voice reference: $home/voice/reference.wav"
else
	echo "No voice reference yet: record one (see SKILL.md, Voice)."
fi
echo "Ready: $home"
