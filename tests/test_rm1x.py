"""python -m unittest discover tests   (no RM1x and no python-rtmidi needed)"""
import os
import queue
import struct
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from rm1x import device, gm, listen, live, music, smf, sounds                                                        # noqa: E402
from rm1x.check import check                                                               # noqa: E402
from rm1x.song import BAR, KITS, LETTERS, SECTION_BARS, STYLES, TRACKS, VOICES, Song, SongError, catalog, find_voice, load  # noqa: E402

FILE = os.path.join(ROOT, 'songs', 'first.txt')


def fields(**changes):
    f = dict(style='acid', key='G0 min', bass='0! 0 12~ 0 ' * 4, bassfill='0 . 12 0', lead='12 . 15 . ' * 4,
             leadfill='12 . 15 .', stab='1 . . . ' * 4, pad='1 1 6 7')
    f.update(changes)
    return f


class FakeRM1x:
    """Records like the RM1x: position = number of own clocks since the start"""

    def __init__(self, bpm):
        self.period, self.queue, self.recorded, self.t0 = 60 / bpm / 24, queue.Queue(), [], None

    def send(self, data):
        if self.t0 is not None:
            self.recorded.append(((time.perf_counter() - self.t0) / self.period * 20, bytes(data)))

    def run(self, bars, stop_after=None):
        time.sleep(0.05)
        self.queue.put((time.perf_counter(), bytes([0xf8])))        # clock while stopped
        self.queue.put((time.perf_counter(), bytes([0xfa])))
        self.t0 = time.perf_counter() + 0.01
        for n in range(bars * 96):
            device.wait_until(self.t0 + n * self.period)
            if stop_after is not None and n == stop_after:
                self.queue.put((time.perf_counter(), bytes([0xfc])))
                return
            self.queue.put((time.perf_counter(), bytes([0xf8])))


class Tables(unittest.TestCase):
    def test_numbers_of_the_specification(self):
        self.assertEqual(sum(len(v) for b, v in VOICES.items() if b.startswith('63/')), 654)
        self.assertEqual(len(VOICES['126/0']), 46)
        self.assertEqual(sum(k.startswith('126/') for k in KITS), 46)

    def test_find_voice(self):
        self.assertEqual(find_voice('RezoBass'), (63, 0, 1, 'RezoBass'))
        self.assertEqual(find_voice('63/2/128')[3], 'Digi12 D')
        self.assertEqual(find_voice('teknokit', True), (126, 0, 8, 'TeknoKit'))
        for bad in ('nothing', '63/9/1', '63/0/87', '63/0/0'):
            self.assertRaises(SongError, find_voice, bad)

    def test_voices_of_all_styles(self):
        for name in STYLES:
            Song(name, fields(style=name, key='G0 min'))


class Music(unittest.TestCase):
    def test_notation(self):
        r = music.parse_riff('0! _ . 12~', 4)
        self.assertEqual([x['n'] for x in r], [0, 0, None, 12])
        self.assertTrue(r[0]['s'] and r[0]['a'] and r[3]['s'])

    def test_mistakes_are_reported(self):
        for change in (dict(bass='0 1'), dict(key='H0 min'), dict(key='G0 foo'), dict(style='polka'), dict(bpm='fast'),
                       dict(bass='1 ' * 16), dict(pad='1 . 1 1'), dict(stab='9 ' * 16), dict(basss='0'),
                       dict(kit='RezoBass'), dict(lead='. ' * 16), dict(bassfill='_ 0 0 0')):
            self.assertRaises(SongError, Song, 'x', fields(**change))
        f = fields()
        del f['lead']
        self.assertRaises(SongError, Song, 'x', f)

    def test_chord(self):
        self.assertEqual({n % 12 for n in music.chord(1, 31, music.SCALES['min'], 57)}, {7, 10, 2})

    def test_slide_overlaps_and_hold_does_not_retrigger(self):
        s = Song('x', fields(style='house'))
        line = s._line([music.parse_riff('0 _ _ . 5~ 7 . . ' + '. ' * 8, 16)], 40, 50, 90, 120)
        notes = [e for e in line if hasattr(e, 'gate')]
        self.assertEqual([n.note for n in notes], [40, 45, 47])
        self.assertGreater(notes[1].tick + notes[1].gate, notes[2].tick)
        self.assertEqual([e.value for e in line if not hasattr(e, 'gate')], [127, 0])


class Songs(unittest.TestCase):
    def test_first_set(self):
        songs = load(FILE)
        self.assertEqual(check(songs)[0], [])
        for s in songs:
            self.assertEqual([t for t in TRACKS if not s.sections['H'][t]], [])
            self.assertEqual(s.sections['E']['kick'], [])

    def test_counter_melody(self):
        f = fields(counter='24 ' * 16, counterfill='24 . 27 .', echo='127')
        del f['stab']
        s = Song('x', f)
        self.assertEqual(check([s])[0], [])
        self.assertGreater(len(s.sections['D']['stab']), 40)
        self.assertEqual(s.sections['B']['stab'], [])
        self.assertIn(bytes([0xb5, 94, 127]), s.setup())            # delay send of the lead
        self.assertIn(bytes([0xb6, 126, 1]), s.setup())             # mono
        self.assertEqual(s.grid, Song('x', fields()).grid)          # the drums stay
        self.assertRaises(SongError, Song, 'x', fields(counter='24 ' * 16))

    def test_berlin_sequences_follow_the_chords(self):
        s = load(os.path.join(ROOT, 'songs', 'berlin.txt'))[0]
        self.assertEqual(check([s])[0], [])
        self.assertEqual([x for v in s.sections.values() for x in v['kick'] + v['snare']], [])
        first = [bar[0]['n'] for bar in s.bass[1]]
        self.assertEqual([n % 12 for n in first], [s.scale[x['n'] - 1] for x in s.pad])

    def test_literal_bars_and_drums(self):
        riff = '0! . 3~ 5 . 0 . . 7 _ . 0 . 10 . 0'
        grids = ' '.join(['X...X...X...X...'] + ['................'] * 6 + ['2.............o.'])
        f = fields(bass='\n'.join([riff] * 3 + ['0 ' * 16]), lead='\n'.join(['24 . . . ' * 4] * 4), stab='none', pad='none',
                   drums='\n'.join([grids] * 8), **{'lead octave': '1'})
        del f['bassfill'], f['leadfill']
        s = Song('x', f)
        self.assertEqual([check([s])[0], s.adjusted], [[], 0])
        self.assertEqual(s.bass[1][:3], [music.parse_riff(riff, 16)] * 3)
        self.assertEqual(s.sections['B']['lead'], [])
        self.assertEqual({e.note for e in s.sections['D']['lead'] if hasattr(e, 'gate')}, {s.root + 36})
        self.assertEqual([e.tick for e in s.sections['A']['kick']], list(range(0, 4 * BAR, 480)))
        self.assertEqual(s.sections['H']['stab'] + s.sections['H']['pad'], [])
        for change in (dict(bass='\n'.join([riff] * 3)), dict(drums=grids), dict(drums='\n'.join([grids[:-1]] * 8))):
            self.assertRaises(SongError, Song, 'x', dict(f, **change))

    def test_struck_slides_do_not_overlap(self):
        for mode, overlaps in (('legato', True), ('struck', False)):
            s = Song('x', fields(lead='12~ 15 . . ' * 4, **{'lead slides': mode}))
            self.assertEqual(check([s])[0], [])
            n = [e for e in s.sections['D']['lead'] if hasattr(e, 'gate')]
            self.assertEqual(any(a.tick + a.gate > b.tick for a, b in zip(n, n[1:])), overlaps)
            self.assertIn(127, [e.value for e in s.sections['D']['lead'] if not hasattr(e, 'gate') and e.cc == 65])

    def test_lead_filter(self):
        s = Song('x', fields(**{'lead filter': '-24'}))
        self.assertIn(bytes([0xb5, 74, 40]), s.setup())
        self.assertEqual(s.sections['D']['lead'][0].value, 40)
        self.assertRaises(SongError, Song, 'x', fields(**{'lead filter': '80'}))

    def test_volume_and_sections(self):
        s, normal = Song('x', fields(**{'bass volume': '60', 'bass sections': 'DH'})), Song('x', fields())
        self.assertIn(bytes([0xb4, 7, 60]), s.setup())
        self.assertIn(bytes([0xb4, 7, 104]), normal.setup())
        self.assertEqual([k for k in LETTERS if s.sections[k]['bass']], ['D', 'H'])
        self.assertEqual(s.sections['D'], normal.sections['D'])
        self.assertRaises(SongError, Song, 'x', fields(**{'bass sections': 'DX'}))
        s = Song('x', fields(**{'pad sections': 'none'}))
        self.assertFalse(any(s.sections[k]['pad'] for k in LETTERS))
        self.assertRaises(SongError, Song, 'x', fields(**{'kick volume': '128'}))

    def test_echo_of_a_track(self):
        s = Song('x', fields(kit='SynthKit', **{'snare echo': '30', 'second kit': 'SE Kit', 'snare second kit': 'H'}))
        normal = Song('x', fields(kit='SynthKit'))
        for m in (bytes([0xb1, 94, 30]), bytes([0xb9, 94, 30]), bytes([0xb5, 94, 44])):
            self.assertIn(m, s.setup())
        self.assertIn(bytes([0xb1, 94, 0]), normal.setup())
        self.assertRaises(SongError, Song, 'x', fields(**{'snare echo': '128'}))

    def test_single_stab_notes(self):
        stab = '1 . . . 4 . . . 6 . . . 7 . . .'
        extra = dict(key='A0 min', bass='. ' * 15 + '0', bassfill='. . . 0', stab=stab)
        chords, single = Song('x', fields(**extra)), Song('x', fields(**extra, **{'stab notes': 'single'}))
        self.assertEqual([e.note % 12 for e in single.sections['F']['stab']][:4], [9, 2, 5, 7])     # A D F G
        self.assertEqual({(e.tick, e.note) for e in single.sections['F']['stab']} - {(e.tick, e.note) for e in chords.sections['F']['stab']}, set())
        extra.update(bass='0 . . . 1 . . . ' * 2, bassfill='1 . . .', key='A0 phr')           # the bass clashes with the root
        chords, single = Song('x', fields(**extra)), Song('x', fields(**extra, **{'stab notes': 'single'}))
        hits = [e.tick for e in single.sections['F']['stab']]
        self.assertEqual((hits, len(hits)), (sorted({e.tick for e in chords.sections['F']['stab']}), len(set(hits))))
        self.assertRaises(SongError, Song, 'x', fields(**{'stab notes': 'two'}))

    def test_second_kit(self):
        extra = {'kit': 'SynthKit', 'second kit': 'SE Kit', 'snare second kit': 'GH', 'hats second kit': 'H'}
        s, normal = Song('x', fields(**extra)), Song('x', fields(kit='SynthKit'))
        self.assertEqual(check([s])[0], [])
        self.assertEqual({(t, x) for t in TRACKS for x in LETTERS if s.channel(t, x) > 7}, {('snare', 'G'), ('snare', 'H'), ('hats', 'H')})
        self.assertEqual(s.events('D'), normal.events('D'))
        self.assertEqual({e.data[0] & 15 for e in s.events('H', ['kick', 'snare', 'hats'])}, {0, 9, 10})
        self.assertIn(bytes([0xc9, 4]), s.setup())
        self.assertNotIn(bytes([0xc8, 4]), s.setup())
        self.assertTrue(all(e.data[1] in gm.DRUMS.values() for e in gm.arrangement(s)[0] if e.data[0] == 0x99))
        loud = Song('x', fields(**dict(extra, **{'hats volume': '90', 'hats second volume': '120', 'snare volume': '95'}))).setup()
        for m in (bytes([0xb2, 7, 90]), bytes([0xba, 7, 120]), bytes([0xb9, 7, 95])):
            self.assertIn(m, loud)
        self.assertRaises(SongError, Song, 'x', fields(**{'snare second kit': 'GH'}))
        self.assertRaises(SongError, Song, 'x', fields(**dict(extra, **{'kick second kit': 'X'})))

        same = Song('x', fields(kit='SynthKit', drums='\n'.join([' '.join(['X...X...X...X...'] * 8)] * 8),
                                **{'second kit': 'SE Kit', 'kick second kit': 'EFGH'}))
        self.assertEqual([letters for _, t, _, letters in same.phrases() if t == 'kick'], [['A', 'B', 'C', 'D'], ['E', 'F', 'G', 'H']])
        self.assertEqual((same.voice('kick', 'A')[3], same.voice('kick', 'E')[3]), ('SynthKit', 'SE Kit'))

    def test_hint_for_chords_which_rub(self):
        for pad, expected in (('6 6 6 6', True), ('1 1 1 1', False)):
            s = Song('x', fields(key='D1 min', bass='0 . . . ' * 4, bassfill='0 . . .', stab='1 . . . ' * 4, pad=pad))
            self.assertEqual(any('semitone' in h for h in check([s])[1]), expected)

    def test_drum_line_for_every_bar(self):
        rest = ' '.join(['................'] * 7)
        lines = '\n'.join('.' * (i % 16) + 'X' + '.' * (15 - i % 16) + ' ' + rest for i in range(32))
        s = Song('x', fields(drums=lines))
        steps = [e.tick // 120 % 16 for x in LETTERS for e in s.sections[x]['kick']]
        self.assertEqual(steps, [i % 16 for i in range(32)])

    def test_all_song_files(self):
        names = []
        for file in sorted(os.listdir(os.path.join(ROOT, 'songs'))):
            if file.endswith('.txt'):
                songs = load(os.path.join(ROOT, 'songs', file))
                self.assertEqual(check(songs)[0], [], file)
                names += [s.name for s in songs]
                self.assertTrue(all(s.number for s in songs), file)
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual([s.number for _, s in catalog()], list(range(1, len(names) + 1)))

    def test_same_input_same_result(self):
        self.assertEqual([s.arrangement() for s in load(FILE)], [s.arrangement() for s in load(FILE)])

    def test_messages_are_valid(self):
        for s in load(FILE):
            for m in s.setup() + [e.data for e in s.arrangement()[0]]:
                body = m[1:-1] if m[0] == 0xf0 else m[1:]
                self.assertTrue(all(b < 128 for b in body), m.hex(' '))
                if m[0] != 0xf0:
                    self.assertEqual(len(m), 2 if m[0] & 0xf0 == 0xc0 else 3)

    def test_setup_stays_in_the_first_bar(self):
        for s in load(FILE):
            events, bars = s.arrangement()
            setup = events[:len(s.setup())]
            self.assertEqual([e.data for e in setup], s.setup())
            self.assertLess(setup[-1].tick, BAR)
            self.assertGreaterEqual(events[len(setup)].tick, BAR)
            self.assertEqual(bars, 33)
            self.assertLessEqual(events[-1].tick, bars * BAR)

    def test_phrases_cover_all_sections(self):
        s = load(FILE)[0]
        used = {(t, x) for _, t, _, letters in s.phrases() for x in letters}
        self.assertEqual(used, {(t, x) for t in TRACKS for x in LETTERS if s.sections[x][t]})

    def test_general_midi(self):
        for s in sum((load(os.path.join(ROOT, 'songs', f'{n}.txt')) for n in ('first', 'goa', 'berlin', 'sid_v2_replicas', 'sid_v2_styles')), []):
            events, bars = gm.arrangement(s)
            self.assertEqual(bars, 33)
            sounding = set()
            for e in events:
                self.assertLessEqual(e.tick, bars * BAR)
                if e.data[0] == 0xf0:
                    continue
                self.assertTrue(all(b < 128 for b in e.data[1:]))
                if e.data[0] & 0xf0 == 0xb0:            # nothing special of the RM1x
                    self.assertIn(e.data[1], (7, 10, 74, 91))
                if e.data[0] & 0xf0 == 0x90:
                    key = e.data[:2]
                    self.assertEqual(key in sounding, e.data[2] == 0)
                    (sounding.add if e.data[2] else sounding.remove)(key)
                    if e.data[0] & 15 == 9:
                        self.assertIn(e.data[1], gm.DRUMS.values())
            self.assertEqual(sounding, set())

    def test_repeated_sections(self):
        s = load(os.path.join(ROOT, 'songs', 'berlin.txt'))[0]
        for f in (s.arrangement, lambda x: gm.arrangement(s, x)):
            self.assertEqual(f('ABB')[1], 13)
            self.assertRaises(SongError, f, 'AX')
        notes = [(e.tick, e.data) for e in s.arrangement('BB')[0] if e.tick >= BAR]
        half = len(notes) // 2
        self.assertEqual([(t + 4 * BAR, d) for t, d in notes[:half]], notes[half:])

    def test_checker_finds_mistakes(self):
        s = load(FILE)[0]
        s.sections['B']['bass'].append(s.sections['B']['bass'][1]._replace(note=s.root + 2, tick=0, gate=10))
        s.sections['C']['kick'].append(s.sections['C']['kick'][0]._replace(note=120))
        s.sections['D']['pad'].append(s.sections['H']['pad'][0]._replace(gate=SECTION_BARS * BAR + 1))
        text = ' '.join(check([s])[0])
        for part in ('not in the scale', 'no sound for note 120', 'longer than the section'):
            self.assertIn(part, text)

    def test_midi_file(self):
        events, bars = load(FILE)[0].arrangement()
        data = smf.dump(events, bars * BAR, 132, 'x')
        self.assertEqual(struct.unpack('>IHHH', data[4:14]), (6, 0, 1, 480))
        self.assertEqual(struct.unpack('>I', data[18:22])[0], len(data) - 22)
        pos, tick, count = 22, 0, 0
        while pos < len(data):                          # read the file again
            v = 0
            while True:
                b = data[pos]
                pos += 1
                v = v << 7 | b & 127
                if b < 128:
                    break
            tick += v
            st = data[pos]
            if st == 0xff:
                pos += 3 + data[pos + 2]
            elif st == 0xf0:
                pos, count = pos + 2 + data[pos + 1], count + 1
            else:
                pos, count = pos + (2 if st & 0xf0 == 0xc0 else 3), count + 1
        self.assertEqual((tick, count), (bars * BAR, len(events)))


class Sounds(unittest.TestCase):
    def test_all_voices_are_measured(self):
        voices = {f'{b}/{i}' for b in VOICES if b.startswith('63/') for i in range(1, len(VOICES[b]) + 1)}
        self.assertEqual(set(sounds.SOUNDS), voices)
        for s in sounds.SOUNDS.values():
            self.assertTrue(-70 < s['loud'] < 0 and s['bright'] <= s['top'] and s['note'] in (36, 60))
            self.assertTrue(set(sounds.words(s)) <= set(sounds.WORDS))

    def test_search(self):
        def key(name):
            return '{}/{}/{}'.format(*find_voice(name)[:3])
        found = sounds.select('dark, slow')
        self.assertIn(key('StringPd'), found)
        self.assertNotIn(key('BL Dist1'), found)
        self.assertIn(key('SynthPad'), sounds.similar(key('StringPd'))[:5])
        self.assertIn('fast', sounds.words(sounds.SOUNDS[key('OB Bass')]))       # swells, but is loud from the beginning
        self.assertNotIn(key('StringPd'), sounds.similar(key('StringPd')))
        self.assertRaises(SongError, sounds.select, 'beautiful')


def _numpy():
    try:
        import numpy
        return numpy
    except ImportError:
        return None


class Listen(unittest.TestCase):
    @unittest.skipUnless(_numpy(), 'needs numpy')
    def test_measure(self):
        np = _numpy()
        t = np.arange(44100) / 44100

        def tone(f, a, right=1):
            return np.stack([a * np.sin(2 * np.pi * f * t), right * a * np.sin(2 * np.pi * f * t)], 1)
        m = listen.measure(tone(1000, .1))
        self.assertAlmostEqual(m['peak'], -20, delta=.2)
        self.assertAlmostEqual(m['loud'], -23, delta=1.5)
        self.assertAlmostEqual(m['centre'], 1000, delta=2)
        self.assertAlmostEqual(listen.measure(tone(1000, .2))['loud'] - m['loud'], 6, delta=.2)
        self.assertAlmostEqual(listen.measure(tone(1000, .1, 2))['balance'], 6, delta=.2)
        self.assertLess(listen.measure(tone(40, .1))['loud'], m['loud'] - 2)       # the ear is less sensitive for bass
        self.assertGreater(listen.measure(tone(60, .1))['low'], listen.measure(tone(60, .1))['mid'] + 30)
        self.assertLess(listen.measure(tone(1000, 0))['peak'], -100)

    @unittest.skipUnless(_numpy(), 'needs numpy')
    def test_audio_clock_which_differs(self):
        np = _numpy()
        r = listen.Recorder.__new__(listen.Recorder)
        r.np, r.columns, r.blocks, r.position, r.faults = np, [0, 1], [], 0, 0
        rate, size, clock = 44100 * (1 - 150e-6), 512, time.perf_counter
        now = [0.]
        listen.time.perf_counter = lambda: now[0]
        try:
            for minute in range(15):                    # a pulse at every full minute + 1 s
                pulse = round((minute * 60 + 1) * rate)
                while r.position < (minute * 60 + 2.2) * rate:
                    n = np.arange(r.position, r.position + size)
                    now[0] = (r.position + size) / rate + (.004 if r.position // size % 3 else 0)    # some blocks are late
                    r._receive(np.stack([n == pulse] * 2, 1).astype('float32'), size, None, None)
                x = r.cut(minute * 60 + .9, minute * 60 + 1.9)
                self.assertEqual(len(x), 44100)
                self.assertAlmostEqual(int(np.argmax(x[:, 0])) / 44100, .1, delta=.002)
        finally:
            listen.time.perf_counter = clock

    def test_advice(self):
        def row(letter, track, loud, kit=1, peak=-20.):
            return letter, track, kit, dict(loud=loud, peak=peak)
        good = [row('D', 'kick', -30), row('D', 'hats', -40), row('D', None, -28), row('H', 'hats', -42, 2), row('H', None, -29)]
        self.assertEqual(listen.advice(good), [])
        hints = listen.advice([row('D', 'lead', -57), row('D', 'snare', -96, peak=-85), row('D', 'hats', -39), row('D', None, -29, peak=0),
                               row('H', 'hats', -46, 2), row('H', None, -31)])
        self.assertEqual(len(hints), 4)
        for word, h in zip(('lead', 'silent', 'overdriven', 'second volume'), hints):
            self.assertIn(word, h)

    def test_record_plays_single_tracks_and_the_mix(self):
        class Fake:
            sent = []

            def send(self, m):
                self.sent.append(bytes(m))

            def cut(self, a, b):
                notes, self.sent[:] = {m[0] & 15 for m in self.sent if m[0] & 0xf0 == 0x90 and m[2]}, []
                return notes
        s = Song('x', fields(bpm=300, kit='SynthKit', **{'second kit': 'SE Kit', 'snare second kit': 'H'}))
        f, tail = Fake(), listen.TAIL
        try:
            listen.TAIL = 0
            rows = listen.record(s, 'H', ['kick', 'snare', 'bass'], f, f)
        finally:
            listen.TAIL = tail
        self.assertEqual(rows, [('H', 'kick', 1, {0}), ('H', 'snare', 2, {9}), ('H', 'bass', 1, {4}), ('H', None, 1, {0, 4, 9})])


class Sync(unittest.TestCase):
    def test_identity(self):
        self.assertTrue(device.is_rm1x(bytes.fromhex('F07E7F06024300411D0300000001F7')))
        self.assertFalse(device.is_rm1x(bytes.fromhex('F07E7F06024300411D0400000001F7')))
        self.assertFalse(device.is_rm1x(device.IDENTITY_REQUEST))

    def record(self, bars, stop_after=None):
        s = load(FILE)[0]
        events = [e for e in s.arrangement()[0] if e.tick < bars * BAR]
        fake = FakeRM1x(280)
        t = threading.Thread(target=fake.run, args=(bars, stop_after))
        t.start()
        try:
            device.follow(events, fake, fake.queue, bars * BAR, timeout=2)
        finally:
            t.join()
        return events, fake

    def test_follow_the_clock_of_the_rm1x(self):
        events, fake = self.record(4)
        self.assertEqual([m for _, m in fake.recorded], [e.data for e in events])
        late = sorted(p - e.tick for (p, _), e in zip(fake.recorded, events))
        n = len(late)                                   # ticks, a 16th has 120; the PC can be busy for a moment
        self.assertGreater(late[n * 2 // 100], -5)
        self.assertLess(late[n * 95 // 100], 15)
        self.assertGreater(late[0], -60)
        self.assertLess(late[-1], 60)

    def test_stop_is_reported(self):
        self.assertRaises(device.DeviceError, self.record, 4, 100)

    def test_no_start_is_reported(self):
        self.assertRaises(device.DeviceError, device.follow, [], None, queue.Queue(), BAR, timeout=0.05)

    def test_computer_clock(self):
        s, sent = load(FILE)[0], []

        class Out:
            send = staticmethod(sent.append)
        events = [e for e in s.arrangement()[0] if e.tick < BAR]
        device.play(events, Out, 300, BAR, send_clock=True)
        self.assertEqual((sent[0], sent[1], sent[-1]), (b'\xfa', b'\xf8', b'\xfc'))
        self.assertEqual(sent.count(b'\xf8'), 96)
        self.assertEqual([m for m in sent if m[0] < 0xf1], [e.data for e in events])


class Live(unittest.TestCase):
    TEXT = '[{}]\n' + '\n'.join(f'{k} = {v}' for k, v in fields(bpm=300).items()) + '\n'

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir, self.file, self.sent, self.said = t.name, os.path.join(t.name, 's.txt'), [], []
        with open(self.file, 'w') as f:
            f.write(self.TEXT.format('One') + self.TEXT.format('Two'))

    def send(self, m):
        self.sent.append((time.perf_counter(), bytes(m)))

    def start(self, *a, **k):
        live.cue(self.file, *a, folder=self.dir, **k)
        t = threading.Thread(target=live.run, args=(self, self.dir, self.said.append))
        t.start()
        return t

    def test_cues(self):
        t = self.start('One', 'B')
        time.sleep(1.5)
        self.assertEqual(live.status(self.dir)['song'], 'One')
        live.cue(tracks='-kick', folder=self.dir)
        time.sleep(3.2)
        live.cue(self.file, 'Two', 'D', now=True, folder=self.dir)
        time.sleep(1.7)
        live.cue(stop=True, folder=self.dir)
        t.join(3)
        self.assertFalse(t.is_alive())
        self.assertEqual(self.said[0], 'One: B')
        self.assertTrue(self.said[1].startswith('One: B (snare'), self.said)
        self.assertEqual(self.said[-1], 'Two: D')
        self.assertEqual(live.status(self.dir), {})
        on = {}
        for _, m in self.sent:                          # after the stop: no hanging notes
            if m[0] & 0xf0 == 0x90:
                on[m[:2]] = m[2]
            elif m[0] & 0xf0 == 0xb0 and m[1] == 123:
                on = {k: v for k, v in on.items() if k[0] & 15 != m[0] & 15}
        self.assertFalse(any(on.values()))

    def test_no_gap_between_sections(self):
        t = self.start('One', 'B')
        time.sleep(4.6)
        live.cue(stop=True, folder=self.dir)
        t.join(3)
        kick = Song('One', fields(bpm=300)).kit['kick']
        beats = [x for x, m in self.sent if m[0] == 0x90 and m[1] == kick and m[2] > 100]
        start = beats[0]
        self.assertGreater(len(beats), 17)
        for x in beats:                                 # all on the beat (0.2 s), also in the second round
            self.assertLess(abs((x - start + 0.1) % 0.2 - 0.1), 0.03)

    def test_mute_now_keeps_the_beat(self):
        t = self.start('One', 'B')
        time.sleep(1.2)
        live.cue(tracks='-bass', now=True, folder=self.dir)
        time.sleep(2.5)
        live.cue(stop=True, folder=self.dir)
        t.join(3)
        self.assertTrue(self.said[1].startswith('One: B (kick'), self.said)
        kick = Song('One', fields(bpm=300)).kit['kick']
        beats = [x for x, m in self.sent if m[0] == 0x90 and m[1] == kick and m[2] > 100]
        for x in beats:
            self.assertLess(abs((x - beats[0] + 0.1) % 0.2 - 0.1), 0.03)

    def test_wrong_cues(self):
        for a in (('Three',), ('One', 'X'), ('One', 'B', 'flute')):
            self.assertRaises(SongError, live.cue, self.file, *a, folder=self.dir)

    def test_tracks(self):
        self.assertEqual(live.select_tracks('-kick,hats'), [t for t in TRACKS if t not in ('kick', 'hats')])
        self.assertEqual(live.select_tracks('bass'), ['bass'])


if __name__ == '__main__':
    unittest.main()
