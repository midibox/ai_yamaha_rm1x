"""Song file -> eight sections with eight tracks as MIDI events for the RM1x."""
import configparser
import json
import os
import random
from collections import namedtuple

from . import drums, music
from .music import SongError

PPQ = 480                       # resolution of the RM1x sequencer
STEP, BAR = PPQ // 4, PPQ * 4
SECTION_BARS = 4
TRACKS = ('kick', 'snare', 'hats', 'perc', 'bass', 'lead', 'stab', 'pad')      # track = MIDI channel
Event = namedtuple('Event', 'tick prio data')           # prio: order of events at the same tick
Note = namedtuple('Note', 'tick gate note vel')
Control = namedtuple('Control', 'tick cc value')

with open(os.path.join(os.path.dirname(__file__), 'voices.json'), encoding='utf-8') as _f:
    _TABLE = json.load(_f)
VOICES, KITS = _TABLE['voices'], _TABLE['kits']


def style(bpm, swing, kit, bass, lead, stab, pad, cut=0, res=0, gate=55, dense=0.0):
    return dict(locals())


# cut/res: filter of the bass, gate: length of its notes in %, dense: chance that rests get a low note
STYLES = dict(
    acid=style(132, 50, 'TeknoKit', 'BL Saw1', 'BL Squr1', 'SwDual2B', 'AnalogPd', -14, 34, 55, .5),
    techno=style(134, 50, 'TeknoKit', 'DeepBass', 'PWM Solo', 'HardStab', 'SweepPd1', -6, 14, 60, .2),
    house=style(124, 56, 'HouseKit', 'MG Bass1', 'Organ1', 'St.EP1', 'WarmPad1', 0, 6, 65, 0),
    garage=style(131, 60, 'HouseKit', 'SineBass', 'Vibes1', 'Organ2', 'WarmPad2', 0, 0, 80, 0),
    trance=style(138, 50, 'TeknoKit', 'MonoBas1', 'Dual Saw', 'SyStack1', 'SynthPad', -4, 10, 45, 0),
    wet=style(128, 50, 'TeknoKit', 'BL Saw2', 'SyncLd1', 'SwDual2B', 'AnalogPd', -20, 40, 55, .8),
    detroit=style(126, 52, 'TeknoKit', 'OctBass1', 'SyncLd2', 'SyStack1', 'StringPd', -4, 10, 55, .2),
    clash=style(126, 50, 'AnlgKit2', 'MG Bass2', 'Dual Saw', 'SwDual2B', 'PolySync', 0, 14, 50, .2),
    miami=style(125, 50, 'AnlgKit2', 'SineBass', 'BeepLead', 'SwDual2B', 'WarmPad1', 0, 0, 85, 0),
    rave=style(138, 50, 'BreakKit', 'HdCorBa1', 'BuzzSolo', 'OrganStb', 'Angels', 0, 12, 60, 0),
    sid=style(135, 50, 'SynthKit', 'BL Squr2', 'Pulse A', 'Square B', 'SquarePd', 4, 10, 60, .2),
    berlin=style(116, 50, 'AnlgKit1', 'MG Bass3', 'MG Saw', 'Saw1 B', 'TronChor', -10, 26, 42, 0),
    goa=style(144, 50, 'TeknoKit', 'MG Bass1', 'BL Saw3', 'SwDual1B', 'Atms Pad', -8, 22, 45, 0),
    breaks=style(136, 52, 'BreakKit', 'OB Bass', 'SyncLd1', 'BrassHit', 'StringPd', -4, 10, 70, .2),
    electro=style(128, 50, 'AnlgKit1', 'OctBass1', 'SyncLd2', 'SwDual2B', 'PolySync', 0, 12, 55, .2),
    minimal=style(126, 54, 'RhBoxKit', 'Tri Bass', 'BeepLead', 'ColdStab', 'SmokyPad', 0, 8, 60, 0),
    dark=style(130, 50, 'Hard Kit', 'BL Dist3', 'Wah Saw', 'GiantStb', 'AnaDrone', -16, 20, 75, .3))

# volume, pan, reverb send, delay send
MIX = dict(kick=(112, 64, 0, 0), snare=(96, 64, 26, 0), hats=(80, 70, 8, 0), perc=(76, 52, 28, 14),
           bass=(104, 64, 0, 0), lead=(82, 60, 28, 44), stab=(74, 72, 36, 36), pad=(64, 64, 48, 0))

# letter, name, kick, snare, hats, shaker, percussion, bass, lead, stab, pad, crash, end of the
# last bar, filter offset of the bass at the start and at the end. Digits select a version.
SECTIONS = (
    ('A', 'Intro', 1, 0, 1, 0, 0, 1, 0, 0, 0, 0, None, -34, -6),
    ('B', 'Groove', 1, 1, 1, 0, 1, 1, 0, 0, 0, 0, None, 0, 0),
    ('C', 'Lead', 1, 2, 2, 1, 1, 1, 1, 0, 0, 1, None, 0, 0),
    ('D', 'Full', 1, 2, 2, 1, 1, 1, 1, 1, 0, 0, 'fill', 0, 10),
    ('E', 'Break', 0, 0, 1, 2, 2, 0, 2, 0, 1, 0, 'roll', 0, 0),
    ('F', 'Groove 2', 2, 3, 3, 0, 2, 2, 0, 1, 0, 1, None, 0, 0),
    ('G', 'Full 2', 2, 3, 3, 2, 2, 2, 2, 1, 1, 0, 'fill', 0, 6),
    ('H', 'Peak', 2, 3, 2, 2, 1, 2, 1, 1, 1, 1, 'fill', 6, 24))
# styles with an own arrangement: a slow development of the sequences, without kick and snare
LAYOUTS = dict(berlin=(
    ('A', 'Drift', 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, None, 0, 0),
    ('B', 'Sequence', 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, None, -36, -14),
    ('C', 'Interlock', 0, 0, 0, 0, 0, 1, 0, 1, 1, 0, None, -14, 0),
    ('D', 'Solo', 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, None, 0, 12),
    ('E', 'Void', 0, 0, 0, 0, 0, 0, 2, 0, 1, 0, None, 0, 0),
    ('F', 'Sequence 2', 0, 0, 1, 0, 0, 2, 0, 1, 1, 0, None, -24, 6),
    ('G', 'Flight', 0, 0, 2, 1, 1, 2, 2, 1, 1, 0, None, 6, 28),
    ('H', 'Return', 0, 0, 1, 0, 0, 1, 0, 1, 1, 0, None, 10, -40)))
FOLLOW = ('berlin',)            # styles whose sequences follow the chords of the pad
LETTERS = ''.join(s[0] for s in SECTIONS)


def clamp(v, low=0, high=127):
    return max(low, min(high, int(round(v))))


def find_voice(name, drum=False):
    """'BL Saw1' or '63/0/43' -> (bank MSB, bank LSB, program 1..128, name)"""
    banks = ('126/0',) if drum else [b for b in VOICES if b.startswith('63/')] + ['0/0']
    if name.count('/') == 2 and name.replace('/', '').isdigit():
        msb, lsb, program = map(int, name.split('/'))
        names = VOICES.get(f'{msb}/{lsb}', []) if f'{msb}/{lsb}' in banks else []
        if 1 <= program <= len(names):
            return msb, lsb, program, names[program - 1]
    for bank in banks:
        for i, n in enumerate(VOICES[bank]):
            if n.lower() == name.lower():
                return (*map(int, bank.split('/')), i + 1, n)
    raise SongError(f'{"drum kit" if drum else "voice"} "{name}" is not in the voice list')


class Song:
    """sections: {letter: {track: [Note or Control]}}, ticks count from the start of the section"""
    FIELDS = set('style key bpm swing kit bass bassfill lead leadfill stab pad counter counterfill echo drums number'.split() + ['lead octave', 'lead slides', 'lead filter', 'stab notes']
                 + [f'{t} voice' for t in ('bass', 'lead', 'stab', 'pad', 'counter')]
                 + [f'{t} {k}' for t in TRACKS for k in ('volume', 'sections', 'echo')]
                 + ['second kit'] + [f'{t} second {k}' for t in TRACKS[:4] for k in ('kit', 'volume')])

    def __init__(self, name, fields):
        self.name = name
        try:
            self._build(fields)
        except SongError as e:
            raise SongError(f'[{name}] {e}') from None

    def _number(self, f, key, default, low, high):
        try:
            v = float(f.get(key, default))
        except ValueError:
            v = -1
        if not low <= v <= high:
            raise SongError(f'{key}: expected {low}..{high}')
        return v

    def _build(self, f):
        unknown = set(f) - self.FIELDS
        if unknown:
            raise SongError(f'unknown field: {", ".join(sorted(unknown))}')
        self.counter = None
        second = {'counter', 'counterfill'} if 'counter' in f or 'counterfill' in f else {'stab'}
        missing = {'style', 'key', 'bass', 'bassfill', 'lead', 'leadfill', 'pad'} | second
        missing -= set(f)
        missing -= {f'{k}fill' for k in ('bass', 'lead') if len(self._lines(f, k)) > 1}
        if missing:
            raise SongError(f'missing field: {", ".join(sorted(missing))}')
        if f['style'] not in STYLES:
            raise SongError(f'style "{f["style"]}", known: {" ".join(STYLES)}')
        self.style = f['style']
        self.st = st = STYLES[self.style]
        self.key = f['key']
        self.number = int(self._number(f, 'number', 0, 0, 9999)) or None
        self.root, self.scale = music.parse_key(f['key'])
        self.bpm = self._number(f, 'bpm', st['bpm'], 25, 300)
        self.swing = self._number(f, 'swing', st['swing'], 50, 75)
        if f.get('lead slides', 'legato') not in ('legato', 'struck'):
            raise SongError('lead slides: expected legato or struck')
        if f.get('stab notes', 'chord') not in ('chord', 'single'):
            raise SongError('stab notes: expected chord or single')
        self.stab_single = f.get('stab notes') == 'single'
        self.lead_filter = int(self._number(f, 'lead filter', 0, -64, 63))
        self.legato = f.get('lead slides') != 'struck'
        self.volume = {t: int(self._number(f, f'{t} volume', MIX[t][0], 0, 127)) for t in TRACKS}
        self.second_volume = {t: int(self._number(f, f'{t} second volume', self.volume[t], 0, 127)) for t in TRACKS[:4]}
        self.echo = self._number(f, 'echo', 44, 0, 127)
        # delay send of each track: its own value, or the default level scaled with the echo of the song
        self.sends = {t: int(self._number(f, f'{t} echo', clamp(MIX[t][3] * self.echo / 44), 0, 127)) for t in TRACKS}
        self.rng = random.Random('rm1x ' + self.name)   # the same name gives the same result
        self.voices = {t: find_voice(f.get('kit', st['kit']), True) for t in TRACKS[:4]}
        self.voices.update({t: find_voice(f.get(f'{t} voice', st[t])) for t in TRACKS[4:]})
        if 'counter' in second and 'counter voice' in f:
            self.voices['stab'] = find_voice(f['counter voice'])
        self._melody(f)
        self._drums()
        self.literal_drums = self._drum_lines(f)
        self.sections = {s[0]: self._section(*s) for s in LAYOUTS.get(self.style, SECTIONS)}
        self._second_kit(f)
        for t in TRACKS:                                # tracks which don't play in all sections of the layout
            letters = f.get(f'{t} sections', LETTERS)
            letters = '' if letters == 'none' else letters or '?'
            if set(letters) - set(LETTERS):
                raise SongError(f'{t} sections: expected letters of {LETTERS}, or none')
            for letter in set(LETTERS) - set(letters):
                self.sections[letter][t] = []

    # ---- material

    @staticmethod
    def _lines(f, key):
        return [x.strip() for x in f.get(key, '').splitlines() if x.strip()]

    def _literal(self, f, key):
        """four lines = four bars which are played as written, one line = riff which is varied"""
        lines = self._lines(f, key)
        if len(lines) == 1:
            return None
        if len(lines) != 4:
            raise SongError(f'{key}: one riff, or four lines for four bars expected')
        bars = [music.parse_riff(x, 16, f'{key}, line {i}', self.scale) for i, x in enumerate(lines, 1)]
        return {1: bars, 2: [music.copy(bars[i]) for i in (2, 3, 0, 3)]}

    def _melody(self, f):
        rng, scale = self.rng, self.scale
        literal = {k: self._literal(f, k) for k in ('bass', 'lead')}
        riff = {}
        for k in ('bass', 'lead'):
            riff[k] = literal[k][1][0] if literal[k] else music.parse_riff(f[k], 16, k, scale)
            riff[k + 'fill'] = riff[k][12:] if literal[k] else music.parse_riff(f[k + 'fill'], 4, k + 'fill', scale)
        if rng.random() < self.st['dense'] and not literal['bass']:
            for k in ('bass', 'bassfill'):
                for x in riff[k]:
                    if x['n'] is None:
                        x['n'] = 0
        self.pad = None if f['pad'] == 'none' else music.parse_chords(f['pad'], 4, 'pad')
        if self.pad is None and self.style in FOLLOW:
            raise SongError('pad: this style needs the chords')
        if self.pad and any(x['n'] is None for x in self.pad):
            raise SongError('pad: one scale degree per bar expected, e.g. 1 1 6 7')
        b, bf, m, mf = (riff[k] for k in ('bass', 'bassfill', 'lead', 'leadfill'))
        self.bass = {1: music.develop('0 0f 0 0vf', b, bf, rng, 24), 2: music.develop('s v s vf', b, bf, rng, 24)}
        self.lead = {1: music.develop('0 0f 0v 0vf', m, mf, rng, 34), 2: music.develop('s 0f s 0vf', m, mf, rng, 34)}
        if self.style in FOLLOW:                        # strict sequences, calm solo
            degrees = [x['n'] for x in self.pad]
            self.bass = {1: music.develop('0 0 0 0f', b, bf, rng, 24), 2: music.develop('0v 0 0v 0f', b, bf, rng, 24)}
            self.lead = {1: music.develop('0 0f 0 0f', m, mf, rng, 34), 2: music.develop('0f 0 0f 0', m, mf, rng, 34)}
            for v in self.bass.values():
                music.follow(v, degrees, scale)
        self.bass, self.lead = literal['bass'] or self.bass, literal['lead'] or self.lead
        pitches = sorted(x['n'] for x in m if x['n'] is not None)
        self.lead_root = self.root + 12
        while self.lead_root + pitches[len(pitches) // 2] < 60:
            self.lead_root += 12
        if 'lead octave' in f:
            self.lead_root = self.root + 12 * int(self._number(f, 'lead octave', 1, 0, 4))
        # the lead fits to every bar of both basslines, so that phrases can be combined freely
        self.adjusted = sum(music.fit([bar], self._basses(i), self.lead_root - self.root, scale)
                            for v in self.lead.values() for i, bar in enumerate(v))
        if 'counter' in f:
            self._counter(f)
        else:
            self.stab = music.parse_chords('. ' * 16 if f['stab'] == 'none' else f['stab'], 16, 'stab')

    def _basses(self, bar):
        """bars of the bass which are played together with a bar of the melodies"""
        lines = self.bass.values()
        return [v[bar] for v in lines] if self.style in FOLLOW else [b for v in lines for b in v]

    def _counter(self, f):
        """second melody on the stab track, which fits to the bass and to both versions of the lead"""
        rng = random.Random('rm1x counter ' + self.name)
        c, cf = (music.parse_riff(f[k], n, k, self.scale) for k, n in (('counter', 16), ('counterfill', 4)))
        form = '0 0f 0 0f' if self.style in FOLLOW else '0 0f 0v 0vf'
        self.counter = music.develop(form, c, cf, rng, 36)
        if self.style in FOLLOW:
            music.follow(self.counter, [x['n'] for x in self.pad], self.scale)
        shift = self.lead_root - self.root
        for i, bar in enumerate(self.counter):
            leads = [[dict(x, n=None if x['n'] is None else x['n'] + shift) for x in v[i]] for v in self.lead.values()]
            self.adjusted += music.fit([bar], self._basses(i) + leads, shift, self.scale)

    def _drums(self):
        rng = self.rng
        kicks, basic, snares, simple, hats, shakers, percs = drums.GRIDS[self.style]
        self.kit = drums.kit_notes(KITS['126/%d' % self.voices['kick'][2]])
        for role in ('kick', 'snare', 'chh', 'ohh'):
            if role not in self.kit:
                raise SongError(f'drum kit {self.voices["kick"][3]} has no {role}')

        def two(items):
            return rng.sample(items, 2) if len(items) > 1 else items * 2
        k, s, h, p = two(kicks), two(snares), two(hats), two(percs)
        sh = two(shakers)
        self.grid = dict(kick={1: k[0], 2: k[1]}, snare={1: basic[0], 2: s[0], 3: s[1]},
                         hats={1: rng.choice(simple), 2: h[0], 3: h[1]}, perc={1: p[0], 2: p[1]},
                         shaker={1: sh[0], 2: sh[1]})
        self.perc = rng.choice(drums.PERC)
        self.fill = rng.choice(drums.FILLS)

    def _second_kit(self, f):
        """another kit on the channels 9-12, which replaces the first one for each track in the given sections"""
        self.second_kit, self.second = None, {t: f.get(f'{t} second kit', '') for t in TRACKS[:4]}
        if 'second kit' not in f:
            if any(self.second.values()):
                raise SongError('missing field: second kit')
            return
        for t, letters in self.second.items():
            if set(letters) - set(LETTERS):
                raise SongError(f'{t} second kit: expected letters of {LETTERS}')
        self.second_kit = find_voice(f['second kit'], True)
        first, self.kit = self.kit, drums.kit_notes(KITS['126/%d' % self.second_kit[2]])
        if any(role not in self.kit for role in ('kick', 'snare', 'chh', 'ohh')):
            raise SongError(f'drum kit {self.second_kit[3]} has no kick, snare or hi-hat')
        for s in LAYOUTS.get(self.style, SECTIONS):
            other = self._section(*s)
            for t, letters in self.second.items():
                if s[0] in letters:
                    self.sections[s[0]][t] = other[t]
        self.kit = first

    def channel(self, track, letter):
        """MIDI channel 0..15 of a track in a section"""
        return TRACKS.index(track) + (8 if letter in self.second.get(track, '') else 0)

    def voice(self, track, letter):
        return self.second_kit if self.channel(track, letter) > 7 else self.voices[track]

    def _drum_lines(self, f):
        """eight lines (sections A..H), or 32 lines (every bar), with eight grids: kick snare hats shaker perc blip effect tom"""
        lines = [x.split() for x in self._lines(f, 'drums')]
        if not lines:
            return None
        if len(lines) not in (8, 32) or any(len(x) != 8 or any(len(g) != 16 or set(g) - set('Xo2.') for g in x) for x in lines):
            raise SongError('drums: 8 or 32 lines with 8 grids expected, every grid with 16 characters (X o 2 .)')
        return lines

    def _play_drum_lines(self, letter):
        """fill only in the last bar, crash of the last pattern also in the first one"""
        kit, out, k = self.kit, {t: [] for t in TRACKS[:4]}, LETTERS.index(letter)
        order = dict(D=(2, 2, 2, 3), H=(7, 6, 6, 7)).get(letter, (k,) * SECTION_BARS)
        if len(self.literal_drums) == 32:
            order = range(k * SECTION_BARS, (k + 1) * SECTION_BARS)
        for bar, i in enumerate(order):
            kick, snare, hats, shaker, perc, blip, effect, tom = self.literal_drums[i]
            second = [''.join(c if c == '2' else '.' for c in g) for g in (shaker, tom)]    # ride, crash
            shaker, tom = shaker.replace('2', '.'), tom.replace('2', '.')
            for track, grid, a, b, velocity in (
                    ('kick', kick, 'kick', 'kick', (118, 84, 84)), ('snare', snare, 'snare', 'clap', (112, 64, 104)),
                    ('snare', tom, 'tom', 'tom', (108, 82, 82)), ('hats', hats, 'chh', 'ohh', (104, 70, 96)),
                    ('hats', second[0], 'ride', 'ride', (80, 80, 80)), ('hats', second[1], 'crash', 'crash', (104, 104, 104)),
                    ('perc', shaker, 'shaker', 'shaker', (82, 56, 56)), ('perc', perc, *self.perc, (100, 80, 92)),
                    ('perc', blip, 'claves', 'claves', (92, 72, 80)), ('perc', effect, 'zap', 'zap', (88, 72, 80))):
                out[track] += self._hits(grid, (bar,), kit[a], kit[b], *velocity)
        return {t: list({(e.tick, e.note): e for e in v}.values()) for t, v in out.items()}   # no double notes

    # ---- sections

    def _at(self, step):
        """tick of a step, with swing on every second 16th"""
        return step * STEP + (round((self.swing - 50) / 50 * STEP) if step % 2 else 0)

    def _hits(self, grid, bars, note, second, loud=118, soft=74, second_vel=100):
        out = []
        for bar in bars:
            for i, c in enumerate(grid):
                if c != '.':
                    n, v = (second, second_vel) if c == '2' else (note, loud if c == 'X' else soft)
                    out.append(Note(self._at(bar * 16 + i), 50, n, clamp(v + random.Random(f'{self.name} {grid} {i}').randint(-4, 4), 1)))
        return out

    def _line(self, bars, root, gate, normal, accent, legato=True):
        """monophonic line; a slide is a note with portamento. legato: it overlaps, and is not struck again"""
        steps, out, i = [x for b in bars for x in b], [], 0
        while i < len(steps):
            x = steps[i]
            if x['n'] is None:
                i += 1
                continue
            j = i
            while steps[j]['s'] and j + 1 < len(steps) and steps[j + 1]['n'] == x['n']:
                j += 1                                  # held note
            start, end = self._at(i), self._at(j + 1)
            slide = steps[j]['s'] and j + 1 < len(steps) and steps[j + 1]['n'] is not None
            if slide:
                out += [Control(end - 8, 65, 127), Control(end + STEP // 2, 65, 0)]
                length = end - start + (12 if legato else -10)
            else:
                length = self._at(j) - start + max(20, round((end - self._at(j)) * gate / 100))
            out.append(Note(start, length, root + x['n'], accent if x['a'] else normal))
            i = j + 1
        return out

    def _chord_events(self, stab, pad, bass, lead, bars):
        """chords without notes which clash with bass or lead"""
        out = dict(stab=[], pad=[])
        for b in range(bars):
            low = [None if x['n'] is None else x['n'] + self.root for x in bass[b]] if bass else [None] * 16
            top = [None if x['n'] is None else x['n'] + self.lead_root for x in lead[b]] if lead else [None] * 16
            if stab:
                for i, x in enumerate(self.stab):
                    if x['n'] is None or (i and self.stab[i - 1]['s'] and self.stab[i - 1]['n'] == x['n']):
                        continue
                    j = i
                    while j < 15 and self.stab[j]['s'] and self.stab[j + 1]['n'] == x['n']:
                        j += 1
                    others = [n for n in low[i:j + 1] + top[i:j + 1] if n is not None]
                    tones = music.chord(x['n'], self.root, self.scale, 57)
                    if self.stab_single:                # the root, or another note if it clashes
                        root = self.root + self.scale[x['n'] - 1]
                        fitting = [n for n in tones if not any(music.clash(n, o) for o in others)]
                        tones = sorted(fitting, key=lambda n: (n - root) % 12 != 0)[:1]
                    for n in tones:
                        if not any(music.clash(n, o) for o in others):
                            length = (j - i) * STEP + 70
                            out['stab'].append(Note(self._at(b * 16 + i), length, n, 112 if x['a'] else 88))
            if pad:
                others = [n for n in low + top if n is not None]
                tones = music.chord(self.pad[b]['n'], self.root, self.scale, 52)
                count = {n: sum(music.clash(n, o) for o in others) for n in tones}
                keep = [n for n in tones if count[n] <= 2]
                for n in keep if len(keep) > 1 else sorted(tones, key=count.get)[:2]:
                    out['pad'].append(Note(b * BAR, BAR - 30, n, 84))
        return out

    def _ramp(self, base, start, end, bars):
        """filter cutoff: value at the start of the section, then a ramp in 8th notes"""
        out = [Control(0, 74, clamp(64 + base + start))]
        if start != end:
            points = bars * 8
            for k in range(1, points):
                v = clamp(64 + base + start + (end - start) * k / (points - 1))
                if v != out[-1].value:
                    out.append(Control(k * STEP * 2 + STEP // 2, 74, v))
        return out

    def _section(self, letter, _name, kick, snare, hats, shaker, perc, bass, lead, stab, pad, crash, ending, cut0, cut1):
        n, kit, g, bars = SECTION_BARS, self.kit, self.grid, range(SECTION_BARS)
        t = {name: [] for name in TRACKS}
        if kick:
            t['kick'] = self._hits(g['kick'][kick], bars, kit['kick'], kit['kick'], second_vel=84)
        if snare:
            t['snare'] = self._hits(g['snare'][snare], bars, kit['snare'], kit['clap'], 112, 58, 104)
        if hats:
            t['hats'] = self._hits(g['hats'][hats], bars, kit['chh'], kit['ohh'], 104, 70, 96)
        if crash:
            t['hats'].append(Note(0, 50, kit['crash'], 104))
        if perc:
            t['perc'] = self._hits(g['perc'][perc], bars, kit[self.perc[0]], kit[self.perc[1]], 100, 80, 92)
        if shaker:
            t['perc'] += self._hits(g['shaker'][shaker], bars, kit['shaker'], kit['shaker'], 82, 56)
        last = (n - 1) * 16
        if ending == 'fill':
            begin = self._at(last + 12)
            t['snare'] = [e for e in t['snare'] if e.tick < begin]
            t['snare'] += [Note(self._at(last + 12 + i), 50, kit['snare'], 114 if c == 'X' else 80)
                           for i, c in enumerate(self.fill) if c != '.']
        elif ending == 'roll':
            t['snare'] += [Note(self._at(last + i), 50, kit['snare'], clamp(40 + i * 5)) for i in range(0, 16, 1 if self.style != 'minimal' else 2)]
        if self.literal_drums:
            t.update(self._play_drum_lines(letter))
        low, top = self.bass.get(bass), self.lead.get(lead)
        base = self.st['cut']
        if low:
            t['bass'] = self._ramp(base, cut0, cut1, n) + self._line(low, self.root, self.st['gate'], 92, 124)
        if top:
            rise = (-24, 14) if ending == 'roll' else (0, 0)
            t['lead'] = self._ramp(self.lead_filter, *rise, n) + self._line(top, self.lead_root, 60, 86, 116, self.legato)
        if stab and self.counter:
            t['stab'] = self._line(self.counter, self.lead_root, 45, 82, 110)
        t.update({k: v for k, v in self._chord_events(stab and not self.counter, pad and self.pad, low, top, n).items() if v})
        return {k: sorted(v, key=lambda e: e.tick) for k, v in t.items()}

    # ---- MIDI

    def setup(self):
        """voices, mix and effects, sent before the first section"""
        def xg(address, *data):
            return bytes([0xf0, 0x43, 0x10, 0x4c, 2, 1, address, *data, 0xf7])

        def split(v):
            return v >> 7, v & 127
        ms10 = [clamp(60000 / self.bpm * q * 10, 1, 7150) for q in (.5, .75, .75)]      # 1/10 ms
        out = [xg(0x40, 5, 0), xg(0x5a, 1), xg(0x42, *split(ms10[0])), xg(0x44, *split(ms10[1])),
               xg(0x46, *split(ms10[2])), xg(0x48, *split(ms10[1])), xg(0x4a, 0, 88), xg(0x56, 64)]
        parts = [(ch, t, self.voices[t]) for ch, t in enumerate(TRACKS)]
        if self.second_kit:
            parts += [(ch + 8, t, self.second_kit) for ch, t in enumerate(TRACKS[:4]) if self.second[t]]
        for ch, t, (msb, lsb, program, _) in parts:
            volume, (_, pan, reverb, _), delay = self.volume[t], MIX[t], self.sends[t]
            if ch > 7:
                volume = self.second_volume[t]
            cc = [(0, msb), (32, lsb), None, (7, volume), (10, pan), (11, 127), (1, 0), (91, reverb), (93, 0), (94, delay)]
            if t not in TRACKS[:4]:
                cut, res = (self.st['cut'], self.st['res']) if t == 'bass' else (self.lead_filter if t == 'lead' else 0, 0)
                mono = t in ('bass', 'lead') or (t == 'stab' and self.counter)
                cc += [(74, 64 + cut), (71, 64 + res), (72, 64), (73, 64), (75, 64), (5, 34), (65, 0), (126, 1) if mono else (127, 0)]
            out += [bytes([0xc0 | ch, program - 1]) if c is None else bytes([0xb0 | ch, *c]) for c in cc]
        return out

    def events(self, letter, tracks=TRACKS):
        """MIDI events of one section, sorted"""
        out = []
        for t in tracks:
            ch, prio = self.channel(t, letter), 3 + TRACKS.index(t)
            for e in self.sections[letter][t]:
                if isinstance(e, Note):
                    out.append(Event(e.tick, prio, bytes([0x90 | ch, e.note, e.vel])))
                    out.append(Event(e.tick + e.gate, 1, bytes([0x90 | ch, e.note, 0])))
                else:
                    out.append(Event(e.tick, 0, bytes([0xb0 | ch, e.cc, e.value])))
        return sorted(out)

    def arrangement(self, letters=LETTERS, setup_bar=True):
        """all events of a recording: one bar with the setup, then the sections; and its length in bars"""
        out, bar = [], 0
        if setup_bar:
            messages = self.setup()
            gap = (BAR - PPQ // 2) / len(messages)
            out = [Event(round(i * gap), 0, m) for i, m in enumerate(messages)]
            bar = 1
        for letter in letters:
            if letter not in self.sections:
                raise SongError(f'section "{letter}": expected {LETTERS}')
            out += [Event(e.tick + bar * BAR, e.prio, e.data) for e in self.events(letter)]
            bar += SECTION_BARS
        return sorted(out), bar

    def phrases(self):
        """[(number, track, first section, all sections)]: every different phrase once"""
        found = {}
        for letter in LETTERS:
            for t in TRACKS:
                if self.sections[letter][t]:
                    found.setdefault((t, tuple(self.sections[letter][t]), self.channel(t, letter)), []).append(letter)
        order = sorted(found.items(), key=lambda x: (x[0][2], x[1]))
        return [(i + 1, t, letters[0], letters) for i, ((t, *_), letters) in enumerate(order)]


def catalog(folder=None):
    """all song files of the folder songs -> [(file, Song)], sorted by the numbers of the songs"""
    folder = folder or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'songs')
    found = [(os.path.join(folder, n), s) for n in sorted(os.listdir(folder)) if n.endswith('.txt')
             for s in load(os.path.join(folder, n))]
    numbers = [s.number for _, s in found if s.number]
    double = sorted({n for n in numbers if numbers.count(n) > 1})
    if double:
        raise SongError(f'the song number {double[0]} is used twice')
    return sorted(found, key=lambda x: (x[1].number or 10000, x[0]))


def load(path):
    """song file -> [Song]"""
    ini = configparser.ConfigParser(interpolation=None, delimiters=('=',), comment_prefixes=('#',),
                                    default_section='\0')
    try:
        with open(path, encoding='utf-8') as f:
            ini.read_file(f)
    except (configparser.Error, OSError, UnicodeDecodeError) as e:
        raise SongError(f'{path}: {e}') from None
    if not ini.sections():
        raise SongError(f'{path}: no songs found')
    return [Song(name, dict(ini[name])) for name in ini.sections()]
