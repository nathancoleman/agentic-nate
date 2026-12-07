---
name: build-demo
description: 'Builds a narrated demo video of work that''s been done, on this Mac: works out what shipped and why (merged PRs, the conversation, the meeting or Slack thread that started it), writes a short script that tells that story and shows off features beyond the main flow, narrates it in the user''s own cloned voice (Voicebox, fully local), captures the real app screen by screen with Playwright, and composes an MP4. Also offers a notch teleprompter for recording it live. Use when someone says "make a demo of this", "record a demo video", "build a demo from what we did", "narrate a walkthrough", or wants to show a stakeholder what changed.'
compatibility: claude-code
metadata:
  audience: engineers
  scope: demos
  platform: 'macOS on Apple Silicon'
---

# Build a demo

A demo is a story: why this exists, what it does for someone, and the best of what was built, shown in the real app and narrated in the user's voice. Aim for 2–4 minutes.

Everything runs locally. Tools and the voice live in `~/Library/Application Support/build-demo` (`$BD` below), never in a repo. Run `scripts/setup.sh` once (it's idempotent). Narration also needs the Voicebox app (below).

## Time box

A demo is done when it's sent, not when it's perfect. **The whole job gets 30 minutes** of wall-clock time from the first step, unless the user gave another limit. Note the start time (`date`) and check it at the start of each step.

| Step | Budget |
| --- | --- |
| 1. What was built | 3 min |
| 2. Script, shown to the user | 5 min |
| 3. Voice: sample, then narrate | 5 min (a new recording from the user isn't counted) |
| 4. Capture | 12 min |
| 5. Compose and send | 5 min |

- **Two takes per scene, at most.** If a shot is still wrong after its second take, use the better take, or a title card saying what it shows, and list it as a known issue.
- **Don't fix the product to make the demo look better.** A bug the capture runs into goes on the known-issues list for the user. Change product code only when the user asks, and those minutes still count.
- **One full end-to-end run,** then reshoot only the scenes that need it. Don't rerun the whole flow to fix one shot.
- **At the limit, stop and deliver** what exists: the MP4 if it composes, else the script, the shots and the narration. Include the known issues and the time spent. Ask before going past the limit, saying what more time would buy.
- **A shared app or server another session is using:** don't restart it. Run your own copy, or wait for them to finish and say so.
- **A short limit from the user ("you have 5 minutes"):** first send a cut composed from what's already on disk, then improve it and send each better version as it's ready (v2, v3, …), saying what changed. Never let the limit pass with nothing sent. Work that takes longer than the limit (a slow live scan) runs in the background while you compose with the best shots you have; swap in the new ones when they land.

## 1. Find out what was built, and why

Gather before writing anything:

- **What shipped.** Merged PRs and commits for the work: in this conversation, or `gh pr list --state merged --author @me --search "merged:>=<date>"` in each repo touched. Read each PR's *Why* and *What*. List every user-visible change.
- **Why it exists.** The meeting, Slack thread or ticket that started it, and who asked. Search meeting notes (e.g. Granola) and Slack for the feature's name and the people involved. A demo that opens with the real reason ("This morning Matt and I talked about…") lands better than one that opens on features.
- **How it's built**, in one sentence a non-engineer follows.
- **Who helped.** The person it was designed with, and the people whose knowledge went into what it's built on (e.g. the team whose skills a feature uses). Ask the user if it isn't clear. The script credits them by name, and so does the closing card.
- **Where it runs**: the URL or dev server, and a test account or signed-in session. Use staging or local with test data, never production customer data.

## 2. Write the story

Shape:

1. **Why** (1–2 lines): the problem and who raised it, from step 1. Title cards.
2. **How** (1 line): what it's built on.
3. **The main flow** (5–8 lines): one realistic task from start to finish, in the order a user would do it.
4. **Beyond the main flow** (3–5 lines): features that shipped but the flow doesn't touch. Pick the most visual and surprising from the PR list (fixing a suggestion by number, a hidden panel, an alternative entry point). Always include these; they're what makes people ask for more. A headline feature (a "do it all for me" button) is never optional: show it live, from the click to the finished result.
5. **Credit** (1 line): the collaborators from step 1, over the result their work made possible.
6. **Close** (1–2 lines): the bigger picture, over a **summary card** listing what was built, with the collaborators' names. Always end on this card.

Where a click opens a set of choices (a "Curate your map" menu), add a line and a shot of those choices, at the point in the flow where the user would see them, so viewers know what's possible.

Each line is one screen and one idea. Write it the way the user talks, in the first person ("So I just say so"), mostly under 30 words. Read each line aloud in your head: if it sounds like a slide ("One button: Make the map for me." "Now the other path from my call with Matt: do it for me."), rewrite it as a sentence they'd say to a colleague ("The other way is to let it do the whole thing, so I just click Make the map for me."). Don't attribute complaints or pain points to colleagues ("Matt said photos hurt most today"); say what got better ("Adding photos can be a lot less complex"). Spell numbers the way they're said ("two hundred and seventy nine acres"). Don't name private individuals who appear in data (owners, neighbors); say "the neighbor's parcel".

Write `script.json` in a working folder:

```json
[{ "id": "why", "say": "What the narrator says.", "action": "What's on screen or what to do (for the teleprompter)", "shows": "card | app" }]
```

Show the user the script and adjust before narrating or capturing: words are cheap to change now.

## 3. Voice

The narration is the user's own voice, cloned locally in the [Voicebox](https://github.com/jamiepine/voicebox) app (Qwen3-TTS 1.7B on MLX; Nathan found it sounds much better than calling Qwen3-TTS directly). Only ever clone the voice of the person you're working for, with their go-ahead.

- **Voicebox:** `narrate.py` talks to its local API on `127.0.0.1:17493` and opens the app if it isn't running. If `/Applications/Voicebox.app` is missing, tell the user: it's a free, open-source (GPL-3.0) Mac app from github.com/jamiepine/voicebox, about 640 MB, plus a 4.3 GB Qwen TTS 1.7B model it downloads on first run. Install only with their OK. The user never needs its UI: the script makes and uses a profile called `build-demo`.
- **It plays as it generates.** With Voicebox's *autoplay on generate* setting on (the default), every take plays on the Mac's speakers. Tell the user before narrating, so they can turn it off in Voicebox's settings.

- **No reference yet** (`$BD/voice/reference.wav` missing): ask the user to read this aloud, about 90 seconds at a natural pace, starting as soon as it says "Recording now", the way they'd pitch it to a colleague. The clone copies their energy, and a longer, varied sample (questions, lists, numbers, a bit of excitement) clones better than a short one:

  > I've been walking land with buyers for years, and the first question is always the same: where does the property line actually run? So we start at the road, follow the fence along the creek, and stop at the old barn on the hill. From up there you can see the pond, the hay field and the tree line to the north. That's what a good map should show you before you ever get out of the truck.
  >
  > Last spring I listed a ranch outside of town: two hundred and eighty acres, three ponds, a creek that runs all year, and a farmhouse that's been in the same family since nineteen fifty-two. The first buyer who called asked me three things. How much of it floods? Can I build a second house by the pond? And where does the road easement go? I didn't have to guess, because the map already answered all three.
  >
  > Honestly, that's the part I love. Not the paperwork, not the photos, but watching someone stand on a hill and realize the place they've been picturing is real. A good map gets them there faster. It shows the gates, the trails and the barns, and it leaves out the clutter. Then they can spend their time on what matters: is this the place?

  Give them `"$BD/bin/record" <dir>/raw.wav 100` to run. Then `"$BD/venv/bin/python" -I scripts/prepare_voice.py <dir>/raw.wav` trims the silence and transcribes what they said. Use whatever they read, even if they stop early; at least 30 seconds works, 90 is better. Voicebox clones from at most 30 s, so `narrate.py` cuts `voicebox.wav` and `voicebox.txt` from the reference's first 28 s (ending at a pause) and clones that. To clone from a different stretch, replace those two files (`voicebox.txt` is exactly what the clip says); a newer `reference.wav` makes a new cut.
- **More sample helps.** If the clone sounds off, offer a new recording of about 60 seconds that uses the demo's own words (product names, the numbers in the script, the feature names), so it learns how they say them. Back up the current `reference.wav` and `reference.txt` before `prepare_voice.py` replaces them.
- **Sample before narrating everything.** Narrate one line (`--only <id>`) and send it. If it's flat, a livelier recording helps more than anything else (Voicebox has no temperature setting). Nathan's `voicebox.wav` is his 24-second sample, which he preferred.
- **Narrate:** `"$BD/venv/bin/python" -I scripts/narrate.py script.json audio/`. It retakes any line whose transcription drifts (Parakeet, locally) and flags lines worth a listen. Redo a line with `--only id`. Expect about 1.6× the audio's length: 20 lines took 5 minutes, so run a full script in the background while you capture.

Voicebox also has MCP tools (`voicebox_clone_voice`, `voicebox_speak` at `http://127.0.0.1:17493/mcp/`), but `narrate.py` uses its REST API instead, for fixed seeds, retakes and the WAV files.

Fallbacks, if the user doesn't want their voice cloned: a Voicebox preset voice (Kokoro or Qwen CustomVoice), saved as a preset profile named `build-demo`. macOS Personal Voice sounds flat for narration.

## 4. Capture

Write `scenes.mjs` in the working folder using `scripts/capture-lib.mjs` (Playwright with 2x screenshots, title cards and an idle wait), one `shot(id)` per script line. Then run it with `node scenes.mjs`.

- Drive the real app the way the script says, with the same inputs.
- Wait for the state the line describes, not a fixed time: spinners gone, the reframe done, the result rendered. Slow AI steps can take minutes; give `idle` a long `maxMs`.
- Where a line depends on what the app returned (a suggestion's number), read it from the page and adjust the line's words to match.
- **Keep the story's state consistent.** Each shot shows the app in the state the story has reached by that line. Once something changes on screen (parcels merged into one boundary, a house pinned), no later shot may show the old state, and a shot meant for before the change must show the state before it. Capture the main flow in story order in one run, rather than reusing older shots that don't match. Also check other views of the same state: one view can still draw the old state (Preview Map drew each parcel's outline after a merge). Cut that shot and add the view to the known issues.
- **Run slow flows in parallel.** An AI step can take 8 minutes. Run independent flows (the main flow, the "do it for me" flow) as separate background scripts, each on its own fresh map in its own browser, and let them finish while you work on the script or voice.
- **Live runs create real records** (maps, tours) in staging. List their ids for the user at the end.
- **Title cards made outside `capture-lib.mjs`** need its SwiftShader launch flags, or the headless page renders tiled.
- **Look at every shot** (Read the PNG) before composing. Retake any caught mid-transition, empty, or not matching its line, within the two takes the time box allows.
- Use your own worktree and server if another session shares the checkout, and stop servers by exact name (`pkill -x name`). Before capturing, check whether another session is already capturing into the same folder (`pgrep -fl "node capture"`). If one is, write to a folder of your own rather than running a second capture over its files.

## 5. Compose and deliver

`"$BD/bin/compose" script.json shots/ audio/ demo.mp4` shows each shot for as long as its line runs (with a short beat before and after), at 1920 px with the narration under it. It finds each line's screenshot by the line's id (`shots/<id>.png`). To show one screenshot under two lines, copy it to both ids. To drop a scene, remove its line from the script you pass in.

Check the length and play the start, then send the MP4 (SendUserFile) with one line on what's in it, the time it took, and any known issues from the time box.

Then offer to draft the announcement post in the channel they name: a short explanation of why the feature exists, who it was built with, and what the video shows. A Slack draft can't hold files, so tell them to attach the MP4 before sending it.

To record it live instead, `"$BD/bin/prompter" script.json` puts each line at the MacBook's notch: ⌃⌥→ next, ⌃⌥← back, ⌃⌥Q quit. It's hidden from screen capture; check that with the user's recorder.

## Files

- `scripts/setup.sh`: the venv (mlx-audio, for Parakeet transcription) and the Swift tools, into `$BD`, and checks for Voicebox.
- `scripts/record.swift`: records the microphone to 24 kHz mono WAV after a countdown.
- `scripts/prepare_voice.py`: trims and transcribes a recording into the voice reference.
- `scripts/narrate.py`: narrates `script.json` in the cloned voice through Voicebox and checks each line.
- `scripts/capture-lib.mjs`: Playwright helpers for a scenes file.
- `scripts/compose.swift`: stills plus narration into an MP4 (AVFoundation, no ffmpeg).
- `scripts/prompter.swift`: the notch teleprompter.
