"""Live player: loops sections of a song and takes over new cues while playing.

The player and the cue command exchange two small files, so that this works on every system.
"""
import json
import os
import time

from . import device
from .song import BAR, LETTERS, SECTION_BARS, TRACKS, SongError, load

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.live')


def pick(songs, which):
    """number or (part of the) name"""
    if which.isdigit() and 1 <= int(which) <= len(songs):
        return songs[int(which) - 1]
    exact = [s for s in songs if which.lower() == s.name.lower()]
    found = exact or [s for s in songs if which.lower() in s.name.lower()]
    if len(found) != 1:
        raise SongError(f'"{which}": {"no song" if not found else "more than one song"} found, see the list command')
    return found[0]


def select_tracks(text):
    """'bass,kick' = only these, '-kick,hats' = all except these"""
    without = bool(text) and text.startswith('-')
    names = [t.strip() for t in text.lstrip('-').split(',')] if text else []
    for t in names:
        if t not in TRACKS:
            raise SongError(f'track "{t}", known: {" ".join(TRACKS)}')
    return [t for t in TRACKS if (t in names) != without] if names else list(TRACKS)


def _write(folder, name, data):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    temporary = f'{path}.{os.getpid()}'
    with open(temporary, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    for _ in range(20):
        try:
            os.replace(temporary, path)
            return
        except PermissionError:                         # Windows: just being read
            time.sleep(0.01)
    raise SongError(f'{path} can not be written')


def _read(folder, name):
    try:
        with open(os.path.join(folder, name), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def status(folder=FOLDER):
    """what is played, or {} if no player is running"""
    s = _read(folder, 'status.json')
    return s if time.time() - s.get('time', 0) < 15 else {}     # written every bar, the slowest takes 10 s


def cue(file=None, song=None, sections=None, tracks=None, now=False, stop=False, folder=FOLDER):
    """New cue for the player. Values which are not given stay as they are."""
    last = {} if file else _read(folder, 'cue.json')
    c = dict(id=time.time_ns(), stop=stop, now=now, file=os.path.abspath(file) if file else last.get('file'),
             song=song or last.get('song'), sections=(sections or last.get('sections') or LETTERS).upper(),
             tracks=last.get('tracks') if tracks is None else tracks)
    if not stop:
        prepare(c)                                      # report mistakes here, not in the player
    _write(folder, 'cue.json', c)
    return c


def prepare(c):
    if not c.get('file') or not c.get('song'):
        raise SongError('no song selected')
    s, letters = pick(load(c['file']), c['song']), c['sections']
    if not letters or set(letters) - set(LETTERS):
        raise SongError(f'sections "{letters}": expected letters of {LETTERS}')
    return s, letters, select_tracks(None if c['tracks'] in (None, 'all') else c['tracks'])


class _Switch(Exception):
    pass


def run(out, folder=FOLDER, say=print):
    """plays until a stop cue arrives"""
    current, waiting, last_setup, start, position, seen, bar_time = None, None, None, None, 0, 0, 0

    def look():
        """new cue? Called in the middle of a bar, because loading a file takes some time"""
        nonlocal waiting, seen
        c = _read(folder, 'cue.json')
        if not c or c['id'] == seen:
            return
        seen = c['id']
        if c['stop']:
            raise _Switch('stop')
        try:
            waiting = (c, *prepare(c))
        except SongError as e:                          # file changed since the cue: continue with the old song
            say(f'ERROR: {e}')
    try:
        look()
        while True:
            if waiting:
                (_, s, letters, tracks), waiting = waiting, None
                if s.setup() != last_setup:
                    if last_setup:
                        device.silence(out)
                    last_setup, start = s.setup(), None
                    device.send_setup(out, last_setup)
                if not current or (current[0].name, current[1]) != (s.name, letters):
                    position = 0
                current = s, letters, tracks
            if not current:
                raise SongError('no song selected')
            s, letters, tracks = current
            letter = letters[position % len(letters)]
            position += 1
            info = dict(song=s.name, number=s.number, section=letter, sections=letters, tracks=tracks, bpm=s.bpm)
            say((f'{s.number} ' if s.number else '') + f'{s.name}: {letter}' + ('' if len(tracks) == len(TRACKS) else f' ({", ".join(tracks)})'))

            def progress(bar, info=info, seconds=240 / s.bpm, begin=start):
                nonlocal bar_time
                bar_time = begin + bar * seconds if begin else time.perf_counter()
                if bar and waiting and waiting[0]['now']:
                    raise _Switch('now')
                _write(folder, 'status.json', dict(info, bar=bar + 1, time=time.time()))
            try:
                start = device.play(s.events(letter, tracks), out, s.bpm, SECTION_BARS * BAR,
                                    progress=progress, start=start, poll=look)
            except _Switch as e:
                if str(e) == 'stop':
                    raise
                for ch in range(len(TRACKS)):           # end the notes, and continue exactly at this bar
                    out.send(bytes([0xb0 | ch, 123, 0]))
                start = bar_time
    except _Switch:
        pass
    finally:
        device.silence(out)
        _write(folder, 'status.json', {})
