---
name: rm1x-live
description: "Compose songs and grooves for the Yamaha RM1x from a prompt and play them immediately on the connected device, without operating it. Use it when the user asks for a new song, groove, bassline, beat or style ('something dark with 128 BPM', 'three more like that'), wants to change what is playing (more acid, other voice, faster, without drums, next section), wants to hear, compare, stop or keep songs, or wants to record a favourite into the RM1x."
argument-hint: "[what to play, e.g. 'a dark acid track, 128 BPM']"
---

The musical ideas (riffs, chords, voices, names) are your part, `python -m rm1x` does the rest.
The song file format is explained in `README.md`, `songs/first.txt` contains examples.
Run everything in the project directory with `.venv/bin/python` (Windows: `.venv\Scripts\python`).

## A prompt for new music

1. Don't ask back if style or tempo are missing: choose, and say what you chose. One song, unless
   the user wants more.
2. Write new songs to `songs/<topic>.txt` (append to a file of the same session). Use new riffs, never copies
   of existing ones. The name must be new, too: it selects the drum grids and variations.
3. `python -m rm1x check <file>`, and fix errors.
4. Play it: `python -m rm1x status`. If the player runs, cue the song, otherwise start it **in the background**:

       python -m rm1x live <file> <song> -s BCDEFGH
       python -m rm1x cue  <file> <song> -s BCDEFGH

   Read the output of the background task once: errors like "no RM1x found" are shown there.
5. Answer briefly: name, style, key, tempo, voices, idea. You can't hear the result: say what
   you wrote, never claim that it sounds good, and ask what to change.

After changes of the Python code restart the player (`cue --stop`, then `live`). Only one player can run. Leave it running until the user wants to stop, and stop it with `cue --stop`.

## A prompt to change something

| Wish | Action |
|---|---|
| other section, "only the peak" | `cue -s H` (A intro, B groove, C lead, D full, E break, F groove 2, G full 2, H peak) |
| without drums / only bass and kick / everything again | `cue -t -kick,snare,hats,perc` / `cue -t bass,kick` / `cue -t all` |
| immediately | `--now`: at the next bar instead of after the section |
| other notes, voices, kit, tempo, swing | edit the song in the file, `check`, then `cue <file> <song>` with the same sections |
| second melody instead of chords | `counter` and `counterfill` instead of `stab` (goa, trance) |
| more or less echo | `echo = 0..127` in the song (default 44) |
| other drums or variations | new name, e.g. "Night Convoy II" |
| "I like it" | keep the song. For a variation of a favourite add a new song, don't change the old one |

Tracks: kick, snare, hats, perc, bass, lead, stab, pad. Search voices with `python -m rm1x voices <text>`.

## Recording into the RM1x

Only on request: this is the one thing which needs hands on the device, because REC can't be
pressed via MIDI. Stop the live player first. Then start `python -m rm1x record <file> <song>` in the background,
and give the user the steps it prints. It waits two minutes for PLAY. The selected song of the RM1x is
replaced: the user should select an empty one. `phrases` shows how to turn it into patterns.

Commit only when asked.
