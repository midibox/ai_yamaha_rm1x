"""Riff notation, scales, variations and chords.

The notation and the variation rules are taken from the sid-generate skill of
MIDIbox SID V2: number = semitones above the root, . = rest, _ = hold,
! = accent, ~ = slide into the next step.
"""
import re

NOTES = 'C C# D D# E F F# G G# A A# B'.split()
SCALES = dict(
    min=(0, 2, 3, 5, 7, 8, 10), dor=(0, 2, 3, 5, 7, 9, 10), phr=(0, 1, 3, 5, 7, 8, 10),
    hmi=(0, 2, 3, 5, 7, 8, 11), phm=(0, 1, 4, 5, 7, 8, 10), maj=(0, 2, 4, 5, 7, 9, 11),
    mix=(0, 2, 4, 5, 7, 9, 10))


class SongError(Exception):
    """Mistake in a song file. The message is shown to the user."""


def note_name(note):
    return f'{NOTES[note % 12]}{note // 12 - 2}'        # Yamaha: C3 = 60


def parse_key(text):
    """'F#1 phr' -> (MIDI note of the root, scale)"""
    m = re.match(r'^([A-G]#?)(\d) +(\w+)$', text.strip())
    if not m or m[1] not in NOTES or m[3] not in SCALES:
        raise SongError(f'key "{text}": expected e.g. "F#1 phr", scales: {" ".join(SCALES)}')
    return 24 + NOTES.index(m[1]) + 12 * int(m[2]), SCALES[m[3]]


def _tokens(text, length, what):
    steps = []
    for token in text.split():
        if token == '_':
            if not steps or steps[-1]['n'] is None:
                raise SongError(f'{what}: "_" needs a note in front of it')
            steps[-1]['s'] = True
            steps.append(dict(n=steps[-1]['n'], s=False, a=False))
            continue
        m = re.match(r'^(?:(\d+)|\.)([!~]*)$', token)
        if not m or (m[1] is None and m[2]):
            raise SongError(f'{what}: step "{token}" is not valid')
        steps.append(dict(n=int(m[1]) if m[1] else None, s='~' in m[2], a='!' in m[2]))
    if len(steps) != length:
        raise SongError(f'{what}: {len(steps)} instead of {length} steps')
    return steps


def parse_riff(text, length, what='riff', scale=None):
    steps = _tokens(text, length, what)
    for i, x in enumerate(steps):
        if scale and x['n'] is not None and x['n'] % 12 not in scale:
            raise SongError(f'{what}: step {i + 1} ({x["n"]}) is not in the scale')
    if length == 16 and all(x['n'] is None for x in steps):
        raise SongError(f'{what}: no notes')
    return steps


def parse_chords(text, length, what):
    """like riffs, but the numbers are scale degrees 1..7"""
    steps = _tokens(text, length, what)
    for i, x in enumerate(steps):
        if x['n'] is not None and not 1 <= x['n'] <= 7:
            raise SongError(f'{what}: step {i + 1}: chords are scale degrees 1..7')
    return steps


def copy(riff):
    return [dict(x) for x in riff]


def follow(bars, degrees, scale):
    """moves every bar within the scale to a chord, like a sequencer which is transposed with the keyboard"""
    for bar, degree in zip(bars, degrees):
        steps = degree - 1 - (7 if degree > 4 else 0)   # to the nearest octave
        for x in bar:
            if x['n'] is not None:
                k = 7 * (x['n'] // 12) + scale.index(x['n'] % 12) + steps
                x['n'] = 12 * (k // 7) + scale[k % 7]


def clash(a, b):
    """semitone, tritone or major seventh"""
    return (a - b) % 12 in (1, 6, 11)


def vary(riff, rng, strong=False, highest=34):
    """octave jumps, an answer in a rest, more slides and accents"""
    r = copy(riff)
    weak = [i for i in range(1, 16) if i % 4 and r[i]['n'] is not None]
    for i in rng.sample(weak, min(3 if strong else 2, len(weak))):
        c = [v for v in (r[i]['n'] + 12, r[i]['n'] - 12) if 0 <= v <= highest]
        if c:
            r[i]['n'] = rng.choice(c)
    rests = [i for i in range(1, 16) if r[i]['n'] is None and r[i - 1]['n'] is not None]
    if len(rests) > 3 and strong:
        i = rng.choice(rests)
        r[i] = dict(n=r[i - 1]['n'], s=False, a=False)
    c = [i for i in range(15) if r[i]['n'] is not None and r[i + 1]['n'] not in (None, r[i]['n'])
         and not r[i]['s'] and not r[i + 1]['s']]
    for i in rng.sample(c, min(len(c), 2 if strong else 1)):
        r[i]['s'] = True
    c = [i for i in range(1, 16) if r[i]['n'] is not None and not r[i]['a'] and not r[i - 1]['s']]
    for i in rng.sample(c, min(len(c), 2 if strong else 1)):
        r[i]['a'] = True
    return r


def develop(form, riff, fill, rng, highest):
    """form: one word per bar, 0 = riff, f = with fill, v = variation, s = halves swapped"""
    bars = []
    for k, f in enumerate(form.split()):
        r = copy(riff)
        if 's' in f:
            r = r[8:] + r[:8]
        if 'v' in f or 's' in f:
            r = vary(r, rng, k == 3, highest)
        if 'f' in f:
            r[12:] = copy(fill)
        for i, x in enumerate(r):                       # no slide into a rest
            following = r[i + 1]['n'] if i < 15 else None
            if following is None:
                x['s'] = False
        bars.append(r)
    return bars


def fit(bars, basses, shift, scale):
    """Moves notes which clash with the bass at the same step; returns the number of changes.

    basses: all bars this line can be combined with. shift: root of this line - root of the bass.
    """
    changes = 0
    for bar in bars:
        original = [x['n'] for x in bar]
        for i, x in enumerate(bar):
            if x['n'] is None:
                continue
            if i and bar[i - 1]['s'] and original[i - 1] == x['n']:
                x['n'] = bar[i - 1]['n']                # held note
                continue
            low = {b[i]['n'] for b in basses if b[i]['n'] is not None}

            def ok(v):
                return v >= 0 and v % 12 in scale and not any(clash(v + shift, y) for y in low)
            if ok(x['n']):
                continue
            near = (bar[i - 1]['n'], bar[(i + 1) % 16]['n'])
            c = [v for v in range(x['n'] - 9, x['n'] + 10) if ok(v)]
            if c:
                x['n'] = min(c, key=lambda v: (abs(v - x['n']) + 1.5 * (v in near), v))
            else:
                x['n'], x['s'], x['a'] = None, False, False
                bar[i - 1]['s'] = False
            changes += 1
    return changes


def chord(degree, root, scale, low):
    """triad on a scale degree, as close voicing in the octave which starts at `low`"""
    pitches = [root + scale[(degree - 1 + k) % 7] for k in (0, 2, 4)]
    return sorted(low + (p - low) % 12 for p in pitches)
