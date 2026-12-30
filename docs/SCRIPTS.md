# Python scripts and song format

The scripts behind the [rm1x-live skill](../README.md). They generate songs for the Yamaha RM1x from short text
files, play them with the sounds of the RM1x, and record them into its sequencer. They can also be used
without Claude Code. All commands are for the main directory of the project.

Works on Windows, macOS and Linux with Python 3.9 or newer (Windows: 3.11 or newer for exact timing).

> Tested with a real RM1x on macOS: `detect`, `play`, and `record` into the Song mode with the RM1x as
> clock master. Not tested yet: Windows and Linux, `--pattern` and `--sync computer`.

## Installation

    python -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt        (Windows: .venv\Scripts\python)

The commands below are written as `python -m rm1x`: use the Python of `.venv` for them. `python-rtmidi` is only
needed for the MIDI connection; `check`, `list`, `phrases`, `voices` and `export` work without it.

Connect MIDI IN **and** OUT of the RM1x with the MIDI interface, then:

    python -m rm1x detect

The scripts search the RM1x at all MIDI ports. To use only one port: `--port HDSP`, or set the
environment variable `RM1X_PORT`. On Windows a MIDI port can only be used by one program at a time.

## Commands

| Command | |
|---|---|
| `python -m rm1x list` | all songs of the folder `songs` with their numbers |
| `python -m rm1x play 12` | play song number 12; `-s DH` only sections D and H, `-t bass,kick` only these tracks, `--loop` |
| `python -m rm1x live 12 -s D` | repeat section D, and take over cues while playing |
| `python -m rm1x cue 14 -s DH` | the live player continues with another song or other sections; `--now` at the next bar |
| `python -m rm1x cue -t -kick,hats` | mute tracks; `-t bass,kick` only these, `-t all` everything |
| `python -m rm1x cue --stop` | stop the live player; `status` shows what is played |
| `python -m rm1x record 12` | record a song into the Song mode |
| `python -m rm1x phrases 12` | how to turn the recorded song into patterns |
| `python -m rm1x check songs/first.txt` | check a file after changes |
| `python -m rm1x export 12 -o song.mid` | MIDI file (format 0) for the RM1x; with `--gm` for everything else; `-s AABBCC` selects and repeats sections |
| `python -m rm1x voices saw` | search in the voice list |
| `python -m rm1x voices --sound dark,slow --like StringPd` | search by the measured sound, see [Finding voices](#finding-voices) |
| `python -m rm1x listen 12 --audio Multiface --inputs 1,2` | measure the sound of every track, see [Measuring the sound](#measuring-the-sound) |
| `python -m rm1x monitor` | show what the RM1x sends |

`play` changes voices, filter and effect settings of the current pattern or song in the tone generator.
Nothing is stored; select another style or song to get your own settings back.

## Recording

`record` prints the steps for the RM1x. The Song mode can record all tracks in one take (track type
MULTI). The RM1x is the clock master, the computer follows it.

| Measure | 1 | 2-5 | 6-9 | 10-13 | 14-17 | 18-21 | 22-25 | 26-29 | 30-33 |
|---|---|---|---|---|---|---|---|---|---|
| | Setup | A Intro | B Groove | C Lead | D Full | E Break | F Groove 2 | G Full 2 | H Peak |

Tracks: 1 kick, 2 snare/clap, 3 hi-hats/cymbals, 4 percussion, 5 bass, 6 lead, 7 stab, 8 pad. Songs with a second kit
also use 9-12 for the drums (recording not tested yet).

To get patterns, copy the phrases with pattern job 23 (Get Phrase). `phrases` prints the measures, the
voices, and which phrase belongs to which track and section. The job doesn't copy voices: select them in
the VOICE submode. Single phrases can also be recorded directly:

    python -m rm1x record 12 --pattern D --track bass

### First recording

1. Use an empty song: the recording replaces its content. Save your data to floppy disk before.
2. Press STOP only after "Done" is displayed, and check that section A starts in measure 2. This was
   the case without further options; if your RM1x behaves differently, try `--count-in 1`.
3. "no start message received": set MIDI control to OUT or IN/OUT. `monitor` shows if START arrives.
4. For more accurate timing record slower, e.g. `--bpm 60`, and set the tempo afterwards.
5. `--sync computer` is the other way round: the computer sends start and clock.

## Finding voices

All 654 voices of the banks 63/0-63/6 were measured with a real RM1x (`rm1x/sounds.json`): one note without effects, basses two octaves lower.

    python -m rm1x voices --sound dark,slow,wide
    python -m rm1x voices --like StringPd
    python -m rm1x voices str --sound long

| Words | |
|---|---|
| dark, medium, bright | brightness in relation to the played note |
| fast, soft, slow | attack, time until half of the maximum level is reached: below 30 ms, below 150 ms, longer |
| short, decaying, long | what remains after 0.7 s while the key is held |
| tonal, mixed, noisy | how much of the sound belongs to the played note; `mixed` can be detuned, percussive, or contain other pitches |
| wide, ringing | stereo; still sounds after the key was released |

The loudness in dB helps to select the volume of a track. All values are for one note and velocity: sequences, slow filter movements and other
octaves can sound different. The words describe the sound, not its quality.

## Measuring the sound

Voice names don't tell how loud or bright a sound is. If the audio output of the RM1x is connected with an audio interface:

    python -m pip install -r requirements-audio.txt
    python -m rm1x listen 12 -s DH --audio Multiface --inputs 1,2

`listen` plays the first two bars of every track alone, then all together, and records them. `--audio` is a part of the name of the
interface (without it the names are shown), or set the environment variable `RM1X_AUDIO`. `-o folder` stores WAV files.

- **loudness**: weighted similar to the human ear, in dB. Only the differences between the tracks are meaningful.
- **centre**: half of the energy is below this frequency; **bass** is below 250 Hz, **treble** above 2 kHz.
- **Hints**: tracks which are more than 20 dB below the mix, a second drum kit with another loudness, silence, overdrive.
- Don't change the volume of the RM1x between two measurements which you want to compare.
- macOS: the program which runs Python (Terminal, Visual Studio Code) needs the permission for the microphone, also for a line
  input. Without it the recording contains only zeros.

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

- **number**: permanent number of the song, unique in all files of the folder `songs`. The commands accept the number
  (`play 12`), a part of the name (`play tower`), or a file and the position or name (`play my.txt 1`).
- **Name**: also selects the random variations and drum grids. Same name, same result.
- **style**: acid, wet (wet acid), techno, house, detroit, garage, trance, goa, berlin, breaks, electro, clash (electroclash),
  miami, minimal, dark, rave, sid (chip). Selects drum grids, voices, tempo, swing.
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

- **lead slides**: `legato` (default, only the pitch glides) or `struck` (every note is struck, for sounds which fade out quickly).
- **lead filter**: -64 (dark) to 63 (bright), default 0.
- **stab** and **pad** can be `none`.
- **stab notes**: `chord` (default) or `single`, only the root of the chord (another note if it clashes). For sounds with a hit or a chord inside, e.g. BrassHit.
- **`<track>` volume**: 0-127, e.g. `bass volume = 64`. Defaults: kick 112, snare 96, hats 80, perc 76, bass 104, lead 82, stab 74, pad 64.
  General MIDI files have one common volume for all drums.
- **`<track>` echo**: 0-127, delay send of one track, e.g. `snare echo = 30`. Not contained in General MIDI files.
- **`<track>` sections**: the track only plays in these sections, e.g. `bass sections = DFGH` for a late entry, or `none`. It can't add
  a track to a section where the arrangement has none.

- **second kit**: another drum kit, on the MIDI channels 9-12. `<track>` second kit: the sections in which this track uses it,
  e.g. `second kit = SE Kit`, `perc second kit = EFGH`, `snare second kit = GH` for a slow change of the drum sounds.
  `<track>` second volume: its volume with the second kit, if the kits are not equally loud.

To play exactly what is written, without variations (see `songs/sid_v2_replicas.txt`):

- **bass, lead** with four indented lines: the four bars of a section. No fill is needed. Sections F-H play them in the order 3 4 1 4.
- **lead octave**: root of the lead in octaves above the bass, otherwise it is selected automatically.
- **drums** with eight indented lines, for the sections A-H. Each line has eight grids with 16 characters: kick, snare,
  hi-hat, shaker, percussion, blip, effect, tom. `X` loud, `o` soft, `2` second sound (clap, open hi-hat, ride, crash).
  D plays grid line C three times, then its own; H plays line G in the bars 2 and 3. Or 32 lines, one for every bar.

Lead notes and chords which clash with the bass are adjusted automatically. Stab and pad are not compared with each other:
`check` only shows a hint if many stabs are a semitone away from the pad.

## Files

`rm1x/voices.json` contains the voice and drum lists of the Yamaha RM1x List Book, `rm1x/sounds.json` the measured sound of the voices. The notation, the
variation rules and most drum grids are taken from the [sid-generate skill](https://github.com/midibox/mios8/blob/master/apps/synthesizers/midibox_sid_v2/.claude/skills/sid-generate/SKILL.md) of MIDIbox SID V2.

Tests: `python -m unittest discover tests`
