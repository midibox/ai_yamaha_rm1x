---
name: rm1x-live
description: "Compose songs and grooves for the Yamaha RM1x from a prompt and play them immediately on the connected device, without operating it. Use it when the user asks for a new song, groove, bassline, beat or style ('something dark with 128 BPM', 'three more like that'), wants to change what is playing (more acid, other voice, faster, without drums, next section), wants to hear, compare, stop or keep songs, wants to record a favourite into the RM1x, or wants a song as MIDI file. Also for the first setup of this project."
argument-hint: "[what to play, e.g. 'a dark acid track, 128 BPM']"
---

The musical ideas (riffs, chords, voices, names) are your part, `python -m rm1x` does the rest.
Read the song file format in `docs/SCRIPTS.md` before you write a song; `songs/*.txt` contains examples.
Run everything in the project directory with `.venv/bin/python` (Windows: `.venv\Scripts\python`).

## First use

If `.venv` doesn't exist: tell the user that you install `python-rtmidi` into a new folder `.venv` of this
project, then `python3 -m venv .venv` (Windows: `py -m venv .venv`) and `<venv python> -m pip install -r requirements.txt`.
Then `python -m rm1x detect`. If no RM1x is found: MIDI IN **and** OUT have to be connected, and on Windows no
other program may use the port. `python -m rm1x ports` shows what the computer sees.

Without an RM1x songs can still be written, and exported as General MIDI file (see "MIDI files"). Offer this
instead of `live`, and mention that the project can be adapted to another device or to music software.

## Other devices and music software

If the user wants to use another groovebox, synthesizer or DAW, extend the scripts, and keep the RM1x working:

- Ask for the device and its MIDI documentation. Take program numbers, drum notes and controllers from there, never from memory.
- Specific for the RM1x are: `rm1x/voices.json` (sounds, drum kits), the voices in `STYLES`, `Song.setup()` (bank select, XG
  effects), `ROLES` in `rm1x/drums.py` (names of drum sounds), and `device.find()` (identity of the RM1x).
- `rm1x/gm.py` is an example for another target: it translates sounds, channels and drum notes of a finished song.
- Music software: a virtual MIDI port, selected by its name instead of the identity request. The user loads the sounds there.
- Test with one short song first, and let the user listen.

## A prompt for new music

1. Don't ask back if style or tempo are missing: choose, and say what you chose. One song, unless
   the user wants more.
2. Write new songs to `songs/<topic>.txt` (append to a file of the same session). Use new riffs, never copies
   of existing ones. The name must be new, too: it selects the drum grids and variations.
   `number` = next free number, shown by `python -m rm1x list`. Numbers are permanent: never change or reuse them.
3. `python -m rm1x check <file>`, and fix errors. If more than about 15 notes were adjusted, change the melody: use
   scale notes which are no semitone or tritone away from the bass notes at the same step.
4. Play it: `python -m rm1x status`. If the player runs, cue the song, otherwise start it **in the background**:

       python -m rm1x live <number> -s BCDEFGH
       python -m rm1x cue  <number> -s BCDEFGH

   Read the output of the background task once: errors like "no RM1x found" are shown there.
   Hints about stabs which rub against the pad: use chords which share notes, e.g. 1 and 3 instead of 1 and 6.
5. Answer briefly: number, name, style, key, tempo, voices, idea. You can't hear the result: say what
   you wrote, never claim that it sounds good, and ask what to change.

After changes of the Python code restart the player (`cue --stop`, then `live`). Only one player can run. Leave it running until the user wants to stop, and stop it with `cue --stop`.

**"Sounds like" a known song or artist:** take over the character (tempo, kind of sounds, density, arrangement), but write new
melodies, riffs and chord sequences, never transcribe the original. Say this once. If the user asks to get closer, change
sounds, mix and arrangement.

**Private songs:** if a song should not be published, write it to `private/<topic>.txt` (ignored by git) without a number, and play
it with file and position: `live private/<topic>.txt 2`. MIDI files of it belong there, too. Never mention it in published files.

## Numbers

Users call songs by number: "play 12" = `status`, then `live` or `cue --now` as above. "list" = show the output of
`python -m rm1x list` as table. Feedback like "12: bass too loud" refers to this song, feedback without number to the one which is
played (`status`). Use number and name in your answers.

## A prompt to change something

| Wish | Action |
|---|---|
| other section, "only the peak" | `cue -s H` (A intro, B groove, C lead, D full, E break, F groove 2, G full 2, H peak; the style berlin has other names, see `docs/SCRIPTS.md`) |
| without drums / only bass and kick / everything again | `cue -t -kick,snare,hats,perc` / `cue -t bass,kick` / `cue -t all` |
| immediately | `--now`: at the next bar instead of after the section |
| other notes, voices, kit, tempo, swing | edit the song in the file, `check`, then `cue <number>` with the same sections |
| stabs are muddy, or thump | `stab notes = single`, or a `fast,short,tonal` voice |
| second melody instead of chords | `counter` and `counterfill` instead of `stab` (goa, trance) |
| notes of the lead seem to be skipped | `lead slides = struck`: use it for all leads which fade out quickly, e.g. SyncLd1, SyncLd2 |
| lead darker or brighter | `lead filter = -64..63` (steps of about 20) |
| louder or quieter track | `<track> volume = 0..127` (defaults in `docs/SCRIPTS.md`) |
| track enters later, "start with drums only" | `<track> sections = DFGH` for every track which has to wait |
| drum sounds which change slowly | `second kit`, and the sections for each drum track; `drums` with 32 lines varies every bar |
| more or less echo | `echo = 0..127` in the song (default 44) |
| echo for one track, e.g. the snare | `<track> echo = 0..127`, about 30 is slight |
| longer, slow development | repeat letters: `-s ABBCCDDEFFGGGHH` |
| replica of an existing pattern | literal bars and `drums` grids, see `docs/SCRIPTS.md`. Never change its notes |
| other drums or variations | new name, e.g. "Night Convoy II" |
| "I like it" | keep the song. For a variation of a favourite add a new song, don't change the old one |

Work in small steps, one change per remark, and let the player run:

- **Unclear wish for a sound** ("other drums", "not nice"): offer three versions which differ only in this one thing, as separate songs with
  the same notes. Start with a short selection of sections where it is heard well, and switch with "next version". Explain the
  difference in a table. Then put the choice into the song.
- **Something disturbs, but it isn't clear what:** name the tracks and what they play, mute the most likely one
  (`cue -t -stab --now`), and ask if it's better. Remove it from the song only after the answer.
- **No melody:** the lead can play effects: bank 63/6 of the voices has e.g. Wind, Steam, Siren, Takeoff. Use few long notes.
- The first intro is quiet for a long time if tracks enter late: tell the user when something new is coming.

Tracks: kick, snare, hats, perc, bass, lead, stab, pad. Search voices with `python -m rm1x voices <text>`.

**Never choose a voice only by its name.** Look at its measured sound: `voices <text> --sound long`, `voices --like <voice>`. Words: dark medium
bright, fast soft slow (attack), short decaying long, tonal mixed noisy, wide, ringing.

- Chords and pads: `tonal` is the safe choice. `mixed` and `noisy` can be detuned, percussive or contain other pitches: the word alone
  is no reason to replace a voice which the user likes.
- Fast sequences and stabs: `fast`. Voices with a `slow` attack are hardly audible there. Long pads: `long`, not `decaying`.
- "darker", "softer", "shorter": take voices from `--like <current voice>` with the wanted word, and offer up to three.
- If the new voice has another loudness (dB), correct `<track> volume`.

## Measuring the sound

Offer it if the user is unsure about the mix, or if you guess volumes. It needs the audio output of the RM1x at an audio interface.

1. Ask which inputs are used, and record only these. Install `requirements-audio.txt` into `.venv`, tell the user before.
2. Stop the live player, then `python -m rm1x listen <song> -s DH --audio <name> --inputs 1,2`. Select sections which contain all
   tracks. It takes about 6 seconds per track, and the user hears it: say so before.
3. "Only digital silence" = no permission for the microphone (macOS). Only the user can change this. Don't look for a way around it.
4. Unexpected results, especially silent tracks: measure again before you report them, it can be a fault of the measurement.
5. Typical corrections: `<track> volume`, `<track> second volume`, accents. 6 dB are clearly audible. Volume 127 is the maximum: if it isn't
   enough, lower the other tracks. Respect earlier wishes, e.g. a quiet bass.
6. Write the corrected mix as a new version, measure it again, show before and after, and play both. The user decides: numbers
   show levels and faults, not if it sounds good. Say "measured", never "heard".

## MIDI files

For users who want to share a song, or have no RM1x. Create both, with the sections which the user liked:

    python -m rm1x export <number> -s ABCDEFGH -o songs/midi/<name>_rm1x.mid
    python -m rm1x export <number> -s ABCDEFGH --gm -o songs/midi/<name>_gm.mid

`_rm1x` contains the voices and effects of the RM1x. `_gm` is for every other player: standard sounds, so
say that it sounds different. Existing files are not overwritten: ask before you delete one.

## Recording into the RM1x

Only on request: this is the one thing which needs hands on the device, because REC can't be
pressed via MIDI. Stop the live player first. Then start `python -m rm1x record <number>` in the background,
and give the user the steps it prints, always with the BPM (details: README, "Recording a song into the RM1x").
It waits two minutes for PLAY; start it again if the user needs longer. When the task has ended, tell the user to press STOP, or
explain the error. If the music doesn't start in measure 2, record again with `--count-in 1`. The selected song of the RM1x is
replaced: the user should select an empty one. `phrases` shows how to turn it into patterns.

Commit only when asked.
