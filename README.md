# RM1x pattern generator

Generates patterns for the Yamaha RM1x from short text files, plays them with the sounds of the RM1x,
and records them into its sequencer - only with a MIDI interface, no floppy disk is needed.

Works on Windows, macOS and Linux with Python 3.9 or newer (Windows: 3.11 or newer for exact timing).

> Tested with a real RM1x on macOS: `detect`, `play`, and `record` into the Song mode with the RM1x as
> clock master. Not tested yet: Windows and Linux, `--pattern` and `--sync computer`.

## Installation

    python -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt        (Windows: .venv\Scripts\python)

Connect MIDI IN **and** OUT of the RM1x with the MIDI interface, then:

    python -m rm1x detect

The scripts search the RM1x at all MIDI ports. To use only one port: `--port HDSP`, or set the
environment variable `RM1X_PORT`. On Windows a MIDI port can only be used by one program at a time.

## Commands

| Command | |
|---|---|
| `python -m rm1x list songs/first.txt` | songs of a file |
| `python -m rm1x play songs/first.txt 1` | play song 1; `-s DH` only sections D and H, `-t bass,kick` only these tracks, `--loop` |
| `python -m rm1x live songs/first.txt 1 -s D` | repeat section D, and take over cues while playing |
| `python -m rm1x cue songs/first.txt 2 -s DH` | the live player continues with another song or other sections; `--now` at the next bar |
| `python -m rm1x cue -t -kick,hats` | mute tracks; `-t bass,kick` only these, `-t all` everything |
| `python -m rm1x cue --stop` | stop the live player; `status` shows what is played |
| `python -m rm1x record songs/first.txt 1` | record song 1 into the Song mode |
| `python -m rm1x phrases songs/first.txt 1` | how to turn the recorded song into patterns |
| `python -m rm1x check songs/first.txt` | check a file after changes |
| `python -m rm1x export songs/first.txt 1 -o song.mid` | MIDI file (format 0) for the RM1x; with `--gm` for everything else; `-s AABBCC` selects and repeats sections |
| `python -m rm1x voices saw` | search in the voice list |
| `python -m rm1x monitor` | show what the RM1x sends |

`play` changes voices, filter and effect settings of the current pattern or song in the tone generator.
Nothing is stored; select another style or song to get your own settings back.

## With prompts

The skill `.claude/skills/rm1x-live` is for Claude Code: start it in this directory, and ask for music, e.g.
"a dark acid track with 128 BPM", "more like that, but with less drums", "only the peak", "stop". Claude writes the
song file and plays it with the live player. Nothing has to be operated at the RM1x, except for recording:
REC can't be pressed via MIDI.

## Recording

`record` prints the steps for the RM1x. The Song mode can record all tracks in one take (track type
MULTI). The RM1x is the clock master, the computer follows it.

| Measure | 1 | 2-5 | 6-9 | 10-13 | 14-17 | 18-21 | 22-25 | 26-29 | 30-33 |
|---|---|---|---|---|---|---|---|---|---|
| | Setup | A Intro | B Groove | C Lead | D Full | E Break | F Groove 2 | G Full 2 | H Peak |

Tracks: 1 kick, 2 snare/clap, 3 hi-hats/cymbals, 4 percussion, 5 bass, 6 lead, 7 stab, 8 pad.

To get patterns, copy the phrases with pattern job 23 (Get Phrase). `phrases` prints the measures, the
voices, and which phrase belongs to which track and section. The job doesn't copy voices: select them in
the VOICE submode. Single phrases can also be recorded directly:

    python -m rm1x record songs/first.txt 1 --pattern D --track bass

### First recording

1. Use an empty song: the recording replaces its content. Save your data to floppy disk before.
2. Press STOP only after "Done" is displayed, and check that section A starts in measure 2. This was
   the case without further options; if your RM1x behaves differently, try `--count-in 1`.
3. "no start message received": set MIDI control to OUT or IN/OUT. `monitor` shows if START arrives.
4. For more accurate timing record slower, e.g. `--bpm 60`, and set the tempo afterwards.
5. `--sync computer` is the other way round: the computer sends start and clock.

## MIDI files

`songs/midi` contains songs to play without these scripts. The first bar only contains the setup.

- `*_rm1x.mid`: for the RM1x, with its voices, filter and effects. Tracks 1-8 = MIDI channels 1-8. Play
  it with any sequencer into MIDI IN, or load it from floppy disk (not tested yet).
- `*_gm.mid`: General MIDI, for any player, DAW or synthesizer. Similar standard sounds, drums on channel 10; the
  echo consists of notes on channels 5 and 6. It sounds different, because GM has no RM1x voices.

## Song files

    [Copper Weather]
    style    = acid
    key      = G0 phr
    bass     = 0! 0 12~ 13 0 0! 12 0 1~ 0 0 12! 0 10 8~ 7
    bassfill = 0! 12~ 13 12
    lead     = 12 . . 15! . 13~ 12 . . 19 . 17! . . 15 .
    leadfill = 20! 19~ 15 12
    stab     = . . 1! . . . 1 . . . . 1 . . 1! .
    pad      = 1 1 2 1

- **Name**: also selects the random variations and drum grids. Same name, same result.
- **style**: acid, techno, house, garage, trance, goa, berlin, breaks, electro, minimal, dark. Selects drum grids, voices, tempo, swing.
  berlin (Berlin school) has an own arrangement without kick: Drift, Sequence, Interlock, Solo, Void, Sequence 2,
  Flight, Return. Its bass and counter sequences follow the chords of the pad.
- **key**: root note of the bass with octave (C3 = 60) and scale: min, dor, phr (phrygian), hmi (harmonic
  minor), phm (phrygian dominant), maj, mix (mixolydian).
- **bass, lead**: 16 steps in semitones above the root. `.` rest, `_` hold, `!` accent, `~` slide into the next step.
- **bassfill, leadfill**: replaces the last four steps in some bars.
- **stab**: 16 steps, chords as scale degrees 1-7. **pad**: one chord per bar, 4 bars.
- **counter, counterfill**: a second melody instead of the stab (same notation and root as the lead, same track as the stab).
- **echo**: 0-127, level of the tempo synchronised delay for the melodies, default 44.
- Optional: **bpm**, **swing** (50-75), **kit**, **bass voice**, **lead voice**, **stab voice**, **counter voice**, **pad voice**.
  Voices by name (`BL Saw1`) or number (`63/0/43`).

Lead notes and chords which clash with the bass are adjusted automatically.

## Files

`rm1x/voices.json` contains the voice and drum lists of the Yamaha RM1x List Book. The notation, the
variation rules and most drum grids are taken from the sid-generate skill of MIDIbox SID V2.

Tests: `python -m unittest discover tests`
