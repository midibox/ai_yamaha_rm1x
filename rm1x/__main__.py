"""Pattern generator for the Yamaha RM1x.

  python -m rm1x detect                               find the RM1x
  python -m rm1x list                                 all songs with their numbers
  python -m rm1x check  songs/first.txt               check a file after changes
  python -m rm1x play   12                             play a song with the sounds of the RM1x
  python -m rm1x play   12                 -s DH -t bass,kick --loop
  python -m rm1x live   12                 -s D        loop, and take over new cues while playing
  python -m rm1x cue    14 -s DH                      other song, sections or tracks for the live player
  python -m rm1x cue    -t -kick,hats --now           mute tracks; -t all: all tracks; --stop: stop
  python -m rm1x record 12                             record a song into the Song mode
  python -m rm1x phrases 12                            Get Phrase jobs to turn the song into patterns
  python -m rm1x record 12                 --pattern D --track bass    one phrase into the Pattern mode
  python -m rm1x export 12                 -o song.mid MIDI file for the RM1x; --gm: for all other players
  python -m rm1x voices saw                           search in the voice list
  python -m rm1x voices --sound dark,slow             search by the measured sound; --like StringPd: similar voices
  python -m rm1x listen 12                 -s DH --audio Multiface --inputs 1,2    measure every track
  python -m rm1x monitor                              show received MIDI messages
"""
import argparse
import os
import sys
import time

from . import device, gm, listen, live, smf, sounds
from .check import check
from .device import DeviceError
from .live import pick, select_tracks
from .song import BAR, KITS, LAYOUTS, LETTERS, SECTION_BARS, SECTIONS, TRACKS, VOICES, SongError, catalog, find_voice, load


def connect(port, need_input=False):
    i, o = device.find(port)
    print(f'RM1x found: {device.port_names()[1][o]}')
    out = device.Output(o)
    return (device.Input(i) if need_input else None), out


def section_name(song, letter):
    return next(s[1] for s in LAYOUTS.get(song.style, SECTIONS) if s[0] == letter)


def only(events, tracks):
    """events of the selected tracks; system exclusive messages stay"""
    ch = {TRACKS.index(t) for t in tracks} | {TRACKS.index(t) + 8 for t in tracks if t in TRACKS[:4]}     # second kit
    return [e for e in events if e.data[0] >= 0xf0 or e.data[0] & 15 in ch]


def cmd_detect(o):
    i, out = device.find(o.port)
    names = device.port_names()
    print(f'RM1x found\n  receives from the output "{names[1][out]}"\n  sends to the input     "{names[0][i]}"')


def cmd_ports(_):
    for title, names in zip(('Inputs', 'Outputs'), device.port_names()):
        print(title + ':', *(f'\n  {n}' for n in names))


def resolve(o):
    """'play 12' or 'play tower': search in all song files"""
    if o.file is None or o.song is not None:
        return
    if o.file.endswith('.txt'):
        raise SongError('which song of this file?')
    songs = catalog()
    if o.file.isdigit():
        found = [x for x in songs if x[1].number == int(o.file)]
    else:
        found = [x for x in songs if x[1].name.lower() == o.file.lower()] or [x for x in songs if o.file.lower() in x[1].name.lower()]
    if len(found) != 1:
        raise SongError(f'"{o.file}": {"no song" if not found else "more than one song"} found, see the list command')
    o.file, o.song = found[0][0], found[0][1].name


def cmd_list(o):
    songs = [s for _, s in catalog()] if o.file is None else load(o.file)
    for s in songs:
        print(f'{s.number or "-":>3} {s.name:20} {s.style:8} {s.key:7} {s.bpm:3.0f} BPM  {s.voices["kick"][3]:9} '
              + ' / '.join(s.voices[t][3] for t in TRACKS[4:]))
    if o.file is None:
        print(f'next free number: {max((s.number or 0 for s in songs), default=0) + 1}')


def cmd_check(o):
    songs = load(o.file)
    errors, hints, stats = check(songs)
    for s, voices, ms in stats:
        print(f'{s.name:20} max. {voices:2} voices, {ms:4.1f} ms MIDI data at one step, '
              f'{s.adjusted:2} lead notes adjusted, {len(s.phrases())} phrases')
    for x in hints:
        print('Hint:', x)
    for x in errors:
        print('ERROR:', x)
    print(f'{len(songs)} songs, {len(errors)} errors, {len(hints)} hints')
    return 1 if errors else 0


def cmd_play(o):
    s = pick(load(o.file), o.song)
    letters, tracks = o.sections.upper(), select_tracks(o.tracks)
    events, bars = s.arrangement(letters, setup_bar=False)
    events = only(events, tracks)
    _, out = connect(o.port)
    print(f'{s.name}, {s.style}, {s.bpm:.0f} BPM - Ctrl-C to stop')

    def progress(bar):
        if bar < bars and bar % SECTION_BARS == 0:
            letter = letters[bar // SECTION_BARS]
            print(f'  {letter} {section_name(s, letter)}', flush=True)
    try:
        device.send_setup(out, s.setup())
        end = None
        while True:
            end = device.play(events, out, s.bpm, bars * BAR, progress=progress, start=end)
            if not o.loop:
                break
    except KeyboardInterrupt:
        print()
    finally:
        time.sleep(0.2)
        device.silence(out)
        time.sleep(0.1)
        out.close()


def cmd_live(o):
    if live.status():
        raise SongError('the live player is already running, use the cue command')
    c = live.cue(o.file, o.song, o.sections, o.tracks)
    _, out = connect(o.port)
    print(f'Live player, stop with "cue --stop" or Ctrl-C. Song file: {c["file"]}', flush=True)
    try:
        live.run(out, say=lambda text: print(text, flush=True))
    except KeyboardInterrupt:
        print()
    finally:
        time.sleep(0.1)
        out.close()


def cmd_cue(o):
    if not live.status():
        raise SongError('the live player is not running, start it with the live command')
    c = live.cue(o.file, o.song, o.sections, o.tracks, o.now, o.stop)
    print('stopped' if o.stop else f'{c["song"]}, sections {c["sections"]}, tracks {c["tracks"] or "all"}: '
          + ('at the next bar' if o.now else 'after the current section'))


def cmd_status(_):
    s = live.status()
    print(f'{s.get("number") or ""} {s["song"]}, section {s["section"]} of {s["sections"]}, bar {s["bar"]}, {s["bpm"]:.0f} BPM, tracks {" ".join(s["tracks"])}'
          if s else 'the live player is not running')


def cmd_record(o):
    s = pick(load(o.file), o.song)
    if bool(o.pattern) != bool(o.track):
        raise SongError('--pattern and --track belong together')
    bpm = o.bpm or s.bpm
    if not 25 <= bpm <= 300:
        raise SongError('--bpm: expected 25..300')
    if o.pattern:
        letter, tracks = o.pattern.upper(), select_tracks(o.track)
        if len(tracks) != 1 or letter not in LETTERS or len(letter) != 1:
            raise SongError('--pattern: one section and one track expected')
        if not s.sections[letter][tracks[0]]:
            raise SongError(f'the track {tracks[0]} is empty in section {letter}')
        events, bars = s.events(letter, tracks), SECTION_BARS
        msb, lsb, program, name = s.voice(tracks[0], letter)
        steps = [f'PATTERN mode: select the user style, section and track {s.channel(tracks[0], letter) + 1}, length {bars}',
                 f'voice {name}: bank {msb}/{lsb}, program {program}', 'press REC, recording type REPL, loop OFF']
    else:
        events, bars = s.arrangement()
        steps = ['SONG mode: select an empty song. Its content will be replaced', 'press REC, track type MULTI, recording type REPL, measure 1']
    offset = o.count_in * BAR
    events = [e._replace(tick=e.tick + offset) for e in events]
    bars += o.count_in
    received, out = connect(o.port, need_input=o.sync == 'rm1x')
    print(f'\nRecording of "{s.name}", {bars} bars, {bars * 240 / bpm:.0f} seconds. On the RM1x:')
    if o.sync == 'rm1x':
        steps = ['UTILITY, MIDI setup: MIDI sync INTR, MIDI control OUT or IN/OUT', *steps, f'BPM {bpm:.0f}', 'press PLAY: the recording starts']
    else:
        steps = ['UTILITY, MIDI setup: MIDI sync MIDI, MIDI control IN or IN/OUT', *steps, 'press Enter here: the computer starts the recording']
    for i, x in enumerate(steps, 1):
        print(f'  {i}. {x}')

    def progress(bar):
        print(f'\r  bar {min(bar + 1, bars)}/{bars} ', end='', flush=True)
    complete = False
    try:
        if not o.pattern:                               # the song contains the setup too, but later than bar 1
            device.send_setup(out, s.setup())
        if o.sync == 'rm1x':
            print('\nWaiting for PLAY ... (Ctrl-C to cancel)', flush=True)
            device.follow(events, out, received.queue, bars * BAR, progress)
            print('\nDone: press STOP on the RM1x now.')
        else:
            input()
            device.play(events, out, bpm, bars * BAR, send_clock=True, progress=progress)
            print('\nDone.')
        complete = True
        if not o.pattern:
            print('Check on the RM1x that section A starts in measure 2. '
                  'The phrases command shows how to turn the song into patterns.')
    except KeyboardInterrupt:
        print('\ncancelled')
    finally:
        if not complete:                                # otherwise it would be recorded, too
            device.silence(out)
        time.sleep(0.1)
        out.close()
        if received:
            received.close()


def cmd_phrases(o):
    s = pick(load(o.file), o.song)
    rows = s.phrases()
    print(f'"{s.name}": PATTERN mode, job 23 Get Phrase, {len(rows)} phrases\n')
    print('Phrase  Song track  Measures   Voice                     Used by sections')
    number = {}
    for i, t, first, letters in rows:
        begin = 2 + LETTERS.index(first) * SECTION_BARS
        msb, lsb, program, name = s.voice(t, first)
        voice = f'{name} ({msb}/{lsb}/{program})'
        print(f'US {i:03}  {s.channel(t, first) + 1:2} {t:9} {begin:03}-{begin + SECTION_BARS - 1:03}    {voice:25} {" ".join(letters)}')
        number.update({(t, x): i for x in letters})
    print('\nPATCH screen: phrase per track and section\n\n              ' + ' '.join(f'{t:>5}' for t in TRACKS))
    for letter in LETTERS:
        cells = ' '.join(f'{number.get((t, letter)) or "-":>5}' for t in TRACKS)
        print(f'{letter} {section_name(s, letter):12}{cells}')
    if s.second_kit:
        print(f'\nPhrases with the second kit {s.second_kit[3]} belong to the tracks 9-12: '
              + ', '.join(f'{t} in {" ".join(x for x in LETTERS if x in s.second[t])}' for t in TRACKS[:4] if s.second[t]))


def cmd_export(o):
    s = pick(load(o.file), o.song)
    if os.path.exists(o.output):
        raise SongError(f'{o.output} already exists')
    letters = o.sections.upper()
    events, bars = gm.arrangement(s, letters) if o.gm else s.arrangement(letters)
    with open(o.output, 'wb') as f:
        f.write(smf.dump(events, bars * BAR, s.bpm, s.name))
    print(f'{o.output}: {bars} bars, {bars * 240 / s.bpm:.0f} seconds, the music starts in bar 2')


def cmd_voices(o):
    text = (o.text or '').lower()
    if o.sound or o.like:
        keys = sounds.select(o.sound) if o.sound else list(sounds.SOUNDS)
        if o.like:
            voice = '{}/{}/{}'.format(*find_voice(o.like)[:3])
            if voice not in sounds.SOUNDS:
                raise SongError(f'{o.like} is not measured')
            keys = [k for k in [voice] + sounds.similar(voice) if k in keys or k == voice][:16]
        else:
            keys.sort(key=lambda k: sounds.colour(sounds.SOUNDS[k]))
        for k in keys:
            bank, program = k.rsplit('/', 1)
            name, s = VOICES[bank][int(program) - 1], sounds.SOUNDS[k]
            if text in name.lower():
                print(f'{k:9} {name:9} {s["loud"]:6.1f} dB  {" ".join(sounds.words(s))}')
        return
    for bank, names in VOICES.items():
        for i, n in enumerate(names, 1):
            if text in n.lower():
                extra = f'  ({len(KITS.get(f"126/{i}", {}))} drum sounds)' if bank == '126/0' else ''
                print(f'{bank}/{i:<4} {n}{extra}')


def cmd_listen(o):
    s = pick(load(o.file), o.song)
    letters, tracks = (o.sections or 'DH').upper(), select_tracks(o.tracks)
    if set(letters) - set(LETTERS):
        raise SongError(f'sections "{letters}": expected letters of {LETTERS}')
    try:
        inputs = [int(x) for x in o.inputs.split(',')]
    except ValueError:
        inputs = []
    if len(inputs) != 2 or min(inputs) < 1:
        raise SongError('--inputs: two numbers expected, e.g. 1,2')
    if live.status():
        raise SongError('the live player is running, stop it first: cue --stop')
    recorder, rows = listen.Recorder(o.audio, inputs), []
    _, out = connect(o.port)
    print(f'{s.name}, input {recorder.name} {o.inputs}. Levels in dB, only for comparison\n')
    print('                peak  loudness   centre |  bass middle treble | right-left')

    def report(letter, track, kit, x):
        m = listen.measure(x)
        rows.append((letter, track, kit, m))
        print(f'{letter} {track or "MIX":6}{"kit 2" if kit == 2 else "":6}{m["peak"]:6.1f}{m["loud"]:10.1f}{m["centre"]:6} Hz |'
              f'{m["low"]:6.1f}{m["mid"]:7.1f}{m["high"]:7.1f} |{m["balance"]:6.1f}', flush=True)
        if o.output:
            listen.write(o.output, s, letter, track, x)
    try:
        with recorder:
            listen.record(s, letters, tracks, out, recorder, report)
    except KeyboardInterrupt:
        print()
    finally:
        device.silence(out)
        time.sleep(0.1)
        out.close()
    print()
    for h in listen.advice(rows) if rows and rows[-1][1] is None else []:
        print('Hint:', h)
    if recorder.faults:
        print(f'Hint: {recorder.faults} gaps in the recording, measure again')


def cmd_monitor(o):
    received, out = connect(o.port, need_input=True)
    names = {0xfa: 'START', 0xfb: 'CONTINUE', 0xfc: 'STOP'}
    clocks, t0, last = 0, time.perf_counter(), None
    print('Ctrl-C to stop. Clock messages are only counted.')
    try:
        while True:
            try:
                t, m = received.queue.get(timeout=0.5)
            except device.queue.Empty:
                continue
            if m[0] == 0xf8:
                clocks += 1
                if last is not None and clocks % 96 == 0:
                    print(f'{t - t0:8.3f}  {clocks} clocks, {60 / 24 * 96 / (t - last):.1f} BPM', flush=True)
                if last is None or clocks % 96 == 0:
                    last = t
                continue
            print(f'{t - t0:8.3f}  {names.get(m[0], m.hex(" ").upper())}' + (f'  (after {clocks} clocks)' if m[0] in names else ''), flush=True)
            if m[0] in names:
                clocks, last = 0, None
    except KeyboardInterrupt:
        print()
    finally:
        received.close()
        out.close()


def main(argv=None):
    a = argparse.ArgumentParser(prog='python -m rm1x', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = a.add_subparsers(dest='command', required=True)

    def command(name, function, song=False, file=False, midi=False):
        p = sub.add_parser(name)
        p.set_defaults(function=function)
        if file:
            p.add_argument('file', nargs='?' if name == 'list' else None)
        if song:
            p.add_argument('file', metavar='song', help='number or name of a song, or a song file')
            p.add_argument('song', metavar='song of the file', nargs='?', help='position or name, if a file is given')
        if midi:
            p.add_argument('--port', default=os.environ.get('RM1X_PORT'), help='part of the MIDI port name (default: search)')
        return p
    command('detect', cmd_detect, midi=True)
    command('ports', cmd_ports)
    command('monitor', cmd_monitor, midi=True)
    command('list', cmd_list, file=True)
    command('check', cmd_check, file=True)
    command('phrases', cmd_phrases, song=True)
    p = command('voices', cmd_voices)
    p.add_argument('text', nargs='?')
    p.add_argument('--sound', help=f'measured sound, e.g. dark,slow ({" ".join(sounds.WORDS)})')
    p.add_argument('--like', metavar='VOICE', help='voices which sound similar, the best match first')
    p = command('export', cmd_export, song=True)
    p.add_argument('-o', '--output', required=True)
    p.add_argument('-s', '--sections', default=LETTERS, help=f'order of the sections (default {LETTERS})')
    p.add_argument('--gm', action='store_true', help='General MIDI sounds, for players without an RM1x')
    p = command('play', cmd_play, song=True, midi=True)
    p.add_argument('-s', '--sections', default=LETTERS, help=f'e.g. DH (default {LETTERS})')
    p.add_argument('-t', '--tracks', help=f'e.g. bass,kick ({",".join(TRACKS)})')
    p.add_argument('--loop', action='store_true')
    p = command('live', cmd_live, song=True, midi=True)
    p.add_argument('-s', '--sections', help=f'sections to repeat (default {LETTERS})')
    p.add_argument('-t', '--tracks', help='e.g. bass,kick or -kick,hats (all except these)')
    p = command('cue', cmd_cue)
    p.add_argument('file', nargs='?')
    p.add_argument('song', nargs='?')
    p.add_argument('-s', '--sections')
    p.add_argument('-t', '--tracks', help='e.g. bass,kick or -kick,hats (all except these) or all')
    p.add_argument('--now', action='store_true', help='at the next bar instead of after the section')
    p.add_argument('--stop', action='store_true')
    command('status', cmd_status)
    p = command('listen', cmd_listen, song=True, midi=True)
    p.add_argument('-s', '--sections', help='sections to measure (default DH)')
    p.add_argument('-t', '--tracks', help='e.g. bass,kick or -kick,hats (all except these)')
    p.add_argument('--audio', default=os.environ.get('RM1X_AUDIO'), help='part of the name of the audio interface')
    p.add_argument('--inputs', default='1,2', help='inputs which are connected with the RM1x (default 1,2)')
    p.add_argument('-o', '--output', help='folder for WAV files of the tracks')
    p = command('record', cmd_record, song=True, midi=True)
    p.add_argument('--pattern', help='section A-H: record one phrase in the Pattern mode')
    p.add_argument('--track', help='track for --pattern')
    p.add_argument('--sync', choices=('rm1x', 'computer'), default='rm1x', help='who sends the clock (default: rm1x)')
    p.add_argument('--bpm', type=float, help='record with another tempo, slower is more accurate')
    p.add_argument('--count-in', type=int, default=0, choices=range(9), metavar='BARS',
                   help='bars to wait after the start message (default 0)')
    argv = list(sys.argv[1:] if argv is None else argv)
    for i, x in enumerate(argv[:-1]):                   # "-t -kick" would be taken for two options
        if x in ('-t', '--tracks') and argv[i + 1].startswith('-'):
            argv[i:i + 2] = [f'--tracks={argv[i + 1]}', '']
    argv = [x for x in argv if x]
    o = a.parse_args(argv)
    try:
        if hasattr(o, 'song'):
            resolve(o)
        return o.function(o) or 0
    except (SongError, DeviceError) as e:
        print('ERROR:', e, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
