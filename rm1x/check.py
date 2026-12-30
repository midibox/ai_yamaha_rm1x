"""Checks songs for mistakes which would be audible or can't be played by the RM1x."""
from . import music
from .song import BAR, KITS, LETTERS, SECTION_BARS, STEP, TRACKS, Control, Note

POLYPHONY = 32
BYTE_MS = 0.32                                          # 31250 baud


def _chord_rub(s):
    """(stabs which sound together with a pad note a semitone away, all stabs which sound together with the pad)"""
    rub, hits = set(), set()
    for letter in LETTERS:
        stab, pad = ([e for e in s.sections[letter][t] if isinstance(e, Note)] for t in ('stab', 'pad'))
        for e in stab:
            for p in pad:
                if p.tick < e.tick + e.gate and e.tick < p.tick + p.gate:
                    hits.add((letter, e.tick))
                    if abs(p.note - e.note) == 1:
                        rub.add((letter, e.tick))
    return len(rub), len(hits)


def check(songs):
    """-> (errors, hints, statistics per song)"""
    errors, hints, stats = [], [], []
    names = [s.name for s in songs]
    errors += [f'the name "{n}" exists twice' for n in sorted(set(names)) if names.count(n) > 1]
    for s in songs:
        def err(text):
            errors.append(f'{s.name}: {text}')
        kits = [KITS['126/%d' % v[2]] for v in (s.voices['kick'], s.second_kit) if v]
        length, voices_max, burst_max, changes = SECTION_BARS * BAR, 0, 0, 0
        for letter in LETTERS:
            section, sounding = s.sections[letter], []
            for t in TRACKS:
                previous = None
                for e in section[t]:
                    if not 0 <= e.tick < length:
                        err(f'section {letter}, {t}: event outside of the section')
                    if isinstance(e, Control):
                        if not 0 <= e.value < 128:
                            err(f'section {letter}, {t}: controller value {e.value}')
                        continue
                    if not (0 < e.note < 128 and 0 < e.vel < 128 and e.gate > 0):
                        err(f'section {letter}, {t}: invalid note {e}')
                    if e.tick + e.gate > length:
                        err(f'section {letter}, {t}: note sounds longer than the section')
                    if t in TRACKS[:4]:
                        if str(e.note) not in kits[s.channel(t, letter) // 8]:
                            err(f'section {letter}, {t}: the kit has no sound for note {e.note}')
                    elif (e.note - s.root) % 12 not in s.scale:
                        err(f'section {letter}, {t}: {music.note_name(e.note)} is not in the scale')
                    if t in ('bass', 'lead') or (t == 'stab' and s.counter):
                        if previous and e.note == previous.note and previous.tick + previous.gate > e.tick:
                            err(f'section {letter}, {t}: overlapping notes {music.note_name(e.note)}')
                        previous = e
                    # voices can need two elements; drums ring for about one beat
                    size, gate = (1, 4 * STEP) if t in TRACKS[:4] else (2, e.gate + STEP)
                    sounding += [(e.tick, size), (e.tick + gate, -size)]
            n = 0
            for _, size in sorted(sounding):
                n += size
                voices_max = max(voices_max, n)
            for low, high in (('bass', 'lead'), ('bass', 'stab'), ('lead', 'stab')):
                for e in (e for e in section[high] if isinstance(e, Note)):
                    for b in (b for b in section[low] if isinstance(b, Note)):
                        if abs(b.tick - e.tick) < 5 and music.clash(b.note, e.note):
                            err(f'section {letter}, bar {e.tick // BAR + 1}: {low} and {high} clash')
            sizes = {}
            for e in s.events(letter):
                sizes[e.tick] = sizes.get(e.tick, 0) + len(e.data)
            burst_max = max(burst_max, max(sizes.values()))
            on = {}
            for e in s.events(letter):
                if e.data[0] & 0xf0 == 0x90:
                    key = e.data[0], e.data[1]
                    on[key] = on.get(key, 0) + (1 if e.data[2] else -1)
            if any(on.values()):
                err(f'section {letter}: hanging notes')
        if voices_max > POLYPHONY:
            hints.append(f'{s.name}: estimated {voices_max} voices, the RM1x has {POLYPHONY}: some notes could be cut off')
        if burst_max * BYTE_MS > 15:
            hints.append(f'{s.name}: up to {burst_max * BYTE_MS:.0f} ms of MIDI data at one step')
        if s.adjusted > 12:
            hints.append(f'{s.name}: {s.adjusted} melody notes were moved because they clash')
        rub, hits = _chord_rub(s)
        if rub * 3 > hits:
            hints.append(f'{s.name}: {rub} of {hits} stabs are a semitone away from the pad: listen, or change one of the chords')
        stats.append((s, voices_max, burst_max * BYTE_MS))
    return errors, hints, stats
