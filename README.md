# RM1x songs from prompts

Describe the music you want, and hear it a moment later on your Yamaha RM1x:

> **You:** generate a goa song\
> **You:** the chord sounds don't really match, please change them\
> **You:** replace them with a second 16th-note line which plays a counter melody, and activate echo\
> **You:** very nice, please store it as MIDI file

This is how "Banyan Signal" was made, one of the examples below. The work is done by a **skill for
[Claude Code](https://claude.com/claude-code)**: Claude composes the basslines, melodies, chords and drums, selects the
sounds of the RM1x, and plays the song via MIDI. You listen, and say what should be different. There is
nothing to operate on the device.

A song can also grow step by step, with short remarks while it is playing. This is a real session, slightly
shortened. The first prompt has been altered on purpose: the names of the artist and the song are only hinted at, to avoid
copyright problems.

> **You:** generate a song like K... T... E.... E....\
> *Claude writes its own song with this character: a train-like machine beat, a stoic bass, cold strings*\
> **You:** more monotonous\
> **You:** no melody, just nice FX sounds\
> **You:** there are still chord sounds which don't really fit, which chord tracks do you have?\
> *Claude lists the two chord tracks, and mutes one of them for comparison*\
> **You:** the stab sounds were disturbing, remove them\
> **You:** start with drums first, and add the bassline later with low volume. The drums should be louder!\
> **You:** please provide 3 different versions for the drum sounds, I will choose the best\
> **You:** next version\
> **You:** version 2 and 3 are nice. Play version 2 for 16 measures, thereafter slowly introduce version 3, and vary the beat
> slightly after each 4 measures\
> **You:** don't play any chords in this song, it's fitting better\
> **You:** sounds very nice

You don't need to know the solution, or any technical terms: say what disturbs you, ask what is playing, or let Claude prepare
several versions to choose from. The final song had not much in common with the first proposal.

Claude can't hear the music, but it can **record the RM1x and measure the sound**, if the audio output is connected with your audio
interface. This improves the results a lot:

> **You:** is there a way you could listen to the audio results, analyze, and improve the sounds?\
> *Claude asks for the audio inputs, records every track alone, and measures the loudness and the frequencies*\
> **You:** the RM1x is connected to Analog 1/2\
> *An effect sound was 27 dB below the mix, and hardly audible. Claude proposes a new mix, and plays both versions*\
> **You:** it works, please do the next step\
> *Claude measures all 654 voices of the RM1x, and from now on selects them by their sound instead of their names*\
> **You:** the acid bassline sounds strange, is there a better option?\
> *The measurement shows a slow start and little bass. Claude proposes three voices which are better in both*\
> **You:** sounds better\
> **You:** surprise me\
> *Claude writes a new song, notices that hi-hats and percussion are 23 dB below the mix, and corrects this before it presents the song*\
> **You:** very good!

The last song is "Lantern Mechanics", number 32 of the [examples](#listen-to-the-examples). The table with the measured voices is part of this
project, so you benefit from it without an audio connection. To measure your own songs see
[Let Claude measure the sound](#optional-let-claude-measure-the-sound).

## Getting started

You need Claude Code, Python 3.9 or newer (Windows: 3.11), and an RM1x whose MIDI IN **and** OUT are connected
with the MIDI interface of your computer.

1. Download this project, and start Claude Code in its folder. The skill `rm1x-live` is found automatically.
2. Ask: **"set up the RM1x"**. Claude installs the MIDI library into the project folder and searches the RM1x.
3. Ask for music.

### No RM1x?

The songs are not tied to the RM1x: only the sounds, the effects and the detection of the device are. So you have several options:

- **MIDI files:** Claude can write songs without any device, and store them as General MIDI files for any player or DAW.
  This works immediately: "write a techno song and store it as General MIDI file".
- **Your own groovebox or synthesizer:** ask Claude to adapt the project to it, e.g. "adapt this to my Roland MC-505, here is the
  MIDI implementation from the manual". Claude needs the list of sounds and drum kits with their program numbers, the
  MIDI channels, and the controllers for filter and effects. The manual usually contains all of this.
- **Music software on your computer:** ask Claude to play the songs live into your DAW or software synthesizer through a virtual MIDI
  port, e.g. "play the songs in Ableton Live, with one MIDI channel per track". macOS has such a port built in (IAC
  driver), on Windows a tool like loopMIDI is needed, and on Linux ALSA provides it.

The last two options are not part of the project yet: Claude has to extend the scripts for your setup first, and you test the
result by listening. Songs, styles, live player and MIDI export can be used again.

## What you can ask for

| | Examples |
|---|---|
| New songs | "a dark acid track with 128 BPM" - "1970s Berlin school" - "three more like that" |
| Changes | "more squelch on the lead" - "darker strings with a slow attack" - "slower and darker" - "drums louder" - "no chords" - "a slight echo on the snare" |
| Arrangement | "start with drums only, and add the bass later" - "vary the beat every 4 measures" |
| Playing | "without drums" - "only bass and kick" - "go to the break" - "only the peak" - "stop" |
| Comparing | "play 12" - "three variations of this one" - "give me 3 versions of the drum sounds" - "next version" |
| Experiments | "this one is private, don't publish it": the song is stored in the folder `private`, which git ignores |
| Measuring | "measure this song and improve the mix" - see [below](#optional-let-claude-measure-the-sound) |
| Sharing | "store it as MIDI file" |
| Keeping it in the RM1x | "record this one" - see [Recording a song into the RM1x](#recording-a-song-into-the-rm1x) |

The skill starts by itself when you ask for music; `/rm1x-live <your wish>` calls it directly.

Styles with their own drums, sounds and tempo: acid, wet acid, techno, house, detroit, garage, breaks, trance, goa,
electro, electroclash, miami, minimal, dark, rave, SID/chip, and berlin (Berlin school, without kick and snare). Other styles are possible: Claude can extend the project.

A song has eight sections with four bars, from the intro to the peak, and eight tracks: kick, snare, hi-hats, percussion,
bass, lead, chords or second melody, and pad. Every song is a short text in the folder `songs`, so nothing gets lost.

If you name a known song or artist, Claude takes over the character (tempo, sounds, mood), and writes its own melodies and riffs.

## Optional: let Claude measure the sound

Claude knows measured values of all 654 voices (brightness, attack, length, loudness), so that it can search for "darker strings with a slow
attack". But it can't hear if a sound is much too quiet in your song. If you connect the audio output of the RM1x
with two inputs of your audio interface, Claude can record every track and measure it:

1. Say which inputs you use: **"the RM1x is connected to the inputs 1/2 of my interface, measure this song"**.
2. Claude installs two more Python libraries into the project folder. On macOS allow the **microphone** for the program in which Claude
   Code runs (System Settings, Privacy & Security, Microphone), and restart it. This is also required for line inputs.
3. You hear the tracks one after another. Then Claude shows the loudness of each track, and proposes changes.
4. Compare the old and the new version, and decide by ear.

This finds, for example, an effect which nobody can hear in the mix, or a second drum kit which is quieter than the first one. If something sounds good
or fits the style is still your decision. The recordings stay on your computer, and are not stored unless you ask for it.

## Recording a song into the RM1x

What you hear is played by the computer. To play a song without the computer, record it into the Song mode
of the RM1x. All tracks are recorded in one take, which takes about one minute. This is the only task with a few
button presses, because REC can't be pressed via MIDI.

**Once: prepare the RM1x**

1. Press UTILITY and open the MIDI setup page.
2. Set **MIDI sync** to **INTR**: the RM1x sends the clock, and the computer follows it.
3. Set **MIDI control** to **OUT** or **IN/OUT**: the RM1x tells the computer when you press PLAY.

**For every song**

1. Select the **SONG** mode, and an **empty song** (01-20) with display knob 1.
   The recording replaces the content of this song!
2. Set the **BPM** to the tempo of your song. Claude tells you the value.
3. Tell Claude: **"record this one"**. A running song is stopped, and the computer waits two minutes for the RM1x.
4. Press **REC**, and select track type **MULTI**, recording type **REPLACE** (REPL), and measure **1**.
   With SINGLE all tracks would be mixed into one.
5. Press **PLAY**. After the count-in the recording starts by itself. The first measure is silent, because it only contains
   the voices and effects. Then you hear the song.
6. Wait until Claude reports that the recording is done (33 measures), then press **STOP**.

**Check it:** go back to measure 1 and press PLAY. The music has to start in measure 2, and muting track 5 has to remove
only the bass. Then save the song to floppy disk, if you want to keep it safe.

| Measures | 1 | 2-5 | 6-9 | 10-13 | 14-17 | 18-21 | 22-25 | 26-29 | 30-33 |
|---|---|---|---|---|---|---|---|---|---|
| Section | setup | A | B | C | D | E | F | G | H |

Tracks: 1 kick, 2 snare, 3 hi-hats, 4 percussion, 5 bass, 6 lead, 7 chords or second melody, 8 pad.
Songs with a second drum kit also use the tracks 9-12 (kick, snare, hi-hats, percussion). Recording such a song is not tested yet.

**If something goes wrong**

| Problem | Solution |
|---|---|
| Nothing happens after PLAY, "no start message received" | MIDI control has to be OUT or IN/OUT. Also check the cable from MIDI OUT of the RM1x |
| The song is empty | Check that notes are allowed in UTILITY, MIDI Filter |
| Everything is on one track | The track type was SINGLE: record again with MULTI |
| The music doesn't start in measure 2 | Tell Claude, it can shift the recording by the count-in |
| Wrong tempo | Set the BPM of the song in the RM1x. It doesn't have to be recorded again |

**Patterns instead of a song:** ask Claude "how do I turn this into patterns?". You get a list of the phrases to copy with the
pattern job 23 (Get Phrase), and the voices to select. That is manual work, about 15 to 35 phrases per song. Details are in
[docs/SCRIPTS.md](docs/SCRIPTS.md#recording).

## Listen to the examples

| No. | Song | Style | For the RM1x | For any player |
|---|---|---|---|---|
| 21 | Banyan Signal | Goa, 145 BPM | [MIDI](songs/midi/banyan_signal_rm1x.mid) | [General MIDI](songs/midi/banyan_signal_gm.mid) |
| 22 | Glass Observatory | Berlin school, 116 BPM | [MIDI](songs/midi/glass_observatory_rm1x.mid) | [General MIDI](songs/midi/glass_observatory_gm.mid) |
| 32 | Lantern Mechanics | Deep techno with mallets, 120 BPM | [MIDI](songs/midi/lantern_mechanics_rm1x.mid) | [General MIDI](songs/midi/lantern_mechanics_gm.mid) |
| 33 | Paper Volcano | Electro with gamelan, 112 BPM | [MIDI](songs/midi/paper_volcano_rm1x.mid) | [General MIDI](songs/midi/paper_volcano_gm.mid) |

The General MIDI files use the standard sounds of your player, and sound different from the RM1x.
Nine more songs without MIDI files are in [songs/first.txt](songs/first.txt), number 23 to 31.

Every song has a permanent number: "play 12", "14 needs a longer bass", "record 21", "list the songs".

### One song for every style

The styles of the AI generated banks of MIDIbox SID V2, from [songs/sid_v2_styles.txt](songs/sid_v2_styles.txt):

| No. | Song | Style | For the RM1x | For any player |
|---|---|---|---|---|
| 6 | Relay Station | Techno, 134 BPM | [MIDI](songs/midi/relay_station_rm1x.mid) | [General MIDI](songs/midi/relay_station_gm.mid) |
| 7 | Corner Window | House, 124 BPM | [MIDI](songs/midi/corner_window_rm1x.mid) | [General MIDI](songs/midi/corner_window_gm.mid) |
| 8 | Rubber Canary | Acid, 132 BPM | [MIDI](songs/midi/rubber_canary_rm1x.mid) | [General MIDI](songs/midi/rubber_canary_gm.mid) |
| 9 | Kettle Logic | Wet acid, 128 BPM | [MIDI](songs/midi/kettle_logic_rm1x.mid) | [General MIDI](songs/midi/kettle_logic_gm.mid) |
| 10 | Overpass Nine | Detroit, 126 BPM | [MIDI](songs/midi/overpass_nine_rm1x.mid) | [General MIDI](songs/midi/overpass_nine_gm.mid) |
| 11 | Side Door Key | Garage, 131 BPM | [MIDI](songs/midi/side_door_key_rm1x.mid) | [General MIDI](songs/midi/side_door_key_gm.mid) |
| 12 | Grey Scaffold | Breaks, 136 BPM | [MIDI](songs/midi/grey_scaffold_rm1x.mid) | [General MIDI](songs/midi/grey_scaffold_gm.mid) |
| 13 | Northern Window | Trance, 138 BPM | [MIDI](songs/midi/northern_window_rm1x.mid) | [General MIDI](songs/midi/northern_window_gm.mid) |
| 14 | Monsoon Radio | Goa, 144 BPM | [MIDI](songs/midi/monsoon_radio_rm1x.mid) | [General MIDI](songs/midi/monsoon_radio_gm.mid) |
| 15 | Latex Umbrella | Electroclash, 126 BPM | [MIDI](songs/midi/latex_umbrella_rm1x.mid) | [General MIDI](songs/midi/latex_umbrella_gm.mid) |
| 16 | Causeway Lights | Miami electro, 125 BPM | [MIDI](songs/midi/causeway_lights_rm1x.mid) | [General MIDI](songs/midi/causeway_lights_gm.mid) |
| 17 | Paper Clip | Minimal, 126 BPM | [MIDI](songs/midi/paper_clip_rm1x.mid) | [General MIDI](songs/midi/paper_clip_gm.mid) |
| 18 | Under Sodium Light | Dark, 130 BPM | [MIDI](songs/midi/under_sodium_light_rm1x.mid) | [General MIDI](songs/midi/under_sodium_light_gm.mid) |
| 19 | Warehouse Kite | Rave, 138 BPM | [MIDI](songs/midi/warehouse_kite_rm1x.mid) | [General MIDI](songs/midi/warehouse_kite_gm.mid) |
| 20 | Sprite Collision | SID / chip, 135 BPM | [MIDI](songs/midi/sprite_collision_rm1x.mid) | [General MIDI](songs/midi/sprite_collision_gm.mid) |

### Replicas of MIDIbox SID V2 patches

[songs/sid_v2_replicas.txt](songs/sid_v2_replicas.txt) contains five patches of these banks (bassline patch B and drum patch F
with the same number). All sequences and drum patterns are identical, only the sounds are voices of the RM1x.

| No. | Patch | Name | Style | For the RM1x | For any player |
|---|---|---|---|---|---|
| 1 | 044 | Wet Machine | Wet acid, 125 BPM | [MIDI](songs/midi/wet_machine_rm1x.mid) | [General MIDI](songs/midi/wet_machine_gm.mid) |
| 2 | 099 | Half Moon Taxi | Goa, 125 BPM | [MIDI](songs/midi/half_moon_taxi_rm1x.mid) | [General MIDI](songs/midi/half_moon_taxi_gm.mid) |
| 3 | 052 | Miami Circuit | Miami electro, 125 BPM | [MIDI](songs/midi/miami_circuit_rm1x.mid) | [General MIDI](songs/midi/miami_circuit_gm.mid) |
| 4 | 088 | Alarm District | Breaks, 125 BPM | [MIDI](songs/midi/alarm_district_rm1x.mid) | [General MIDI](songs/midi/alarm_district_gm.mid) |
| 5 | 092 | Tower Block | Breaks, 125 BPM | [MIDI](songs/midi/tower_block_rm1x.mid) | [General MIDI](songs/midi/tower_block_gm.mid) |

## Good to know

- Claude can't hear the result, at most [measure it](#optional-let-claude-measure-the-sound). Your description of what you like and don't like
  makes the difference.
- Playing changes the sounds and effects which are currently active in the RM1x, but stores nothing. Select another style
  or song to get your own settings back. Only recording replaces the content of the selected song.
- Tested on macOS with a real RM1x. Windows and Linux should work, but are not tested yet.

## More information

- [docs/SCRIPTS.md](docs/SCRIPTS.md): the Python scripts, all commands, recording, and the format of the song files.
  They can also be used without Claude Code.
- [.claude/skills/rm1x-live/SKILL.md](.claude/skills/rm1x-live/SKILL.md): the skill itself.

The voice list is taken from the Yamaha RM1x List Book. The riff notation, the variation rules and most drum grids come from
the [sid-generate skill](https://github.com/midibox/mios8/blob/master/apps/synthesizers/midibox_sid_v2/.claude/skills/sid-generate/SKILL.md) of MIDIbox SID V2.

## License

- Code, skill and documentation: [MIT](LICENSE), Copyright (c) 2026 Thorsten Klose
- Songs and MIDI files in the [songs/](songs/) folder: [CC BY 4.0](songs/LICENSE). You may use, change and share them, also
  commercially, if you credit "Thorsten Klose", link to the license and mention your changes.
- Songs which you generate yourself with this project are yours: no claim is made to them.
