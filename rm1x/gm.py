"""General MIDI version of a song, for all who don't have an RM1x."""
from .drums import ROLES, kit_notes
from .music import SongError
from .song import BAR, KITS, LETTERS, PPQ, SECTION_BARS, TRACKS, MIX, Event, Note, clamp

DRUMS = dict(kick=36, snare=38, clap=39, chh=42, ohh=46, crash=49, shaker=70, rim=37, cowbell=56,
             conga=62, bongo=60, claves=75, tom=45, ride=51, zap=76)
# part of the RM1x voice name -> GM program (1..128); the first match counts
PROGRAMS = dict(
    bass=(('Sine', 40), ('Tri', 40), ('', 39)),
    lead=(('Squr', 81), ('PWM', 81), ('Pulse', 81), ('Beep', 81), ('Organ', 17), ('Vibes', 12), ('', 82)),
    stab=(('Pulse', 81), ('Squ', 81), ('Organ', 17), ('EP', 5), ('Brass', 63), ('FM', 6), ('', 82)),
    pad=(('Atms', 100), ('TronChor', 53), ('TronStrn', 49), ('Choir', 92), ('Voice', 92), ('Vox', 92), ('Warm', 90), ('Sweep', 96), ('String', 51), ('', 91)))
CHANNEL = dict(kick=9, snare=9, hats=9, perc=9, bass=0, lead=1, stab=2, pad=3)
ECHO = dict(lead=(4, 40), stab=(5, 88))                 # channel and pan of the repeats
DELAY = PPQ * 3 // 4                                    # dotted 8th, as on the RM1x


def arrangement(song, letters=LETTERS):
    """-> (events, length in bars); the first bar contains the setup as in the RM1x version"""
    drum = {song.kit[r]: DRUMS[r] for r in reversed(list(ROLES)) if r in song.kit}
    if song.second_kit:
        second = kit_notes(KITS['126/%d' % song.second_kit[2]])
        drum2 = {second[r]: DRUMS[r] for r in reversed(list(ROLES)) if r in second}
    setup = [bytes([0xf0, 0x7e, 0x7f, 9, 1, 0xf7])]     # GM on

    def channel(ch, program, volume, pan, reverb):
        setup.append(bytes([0xc0 | ch, program - 1]))
        setup.extend(bytes([0xb0 | ch, *c]) for c in ((7, volume), (10, pan), (91, reverb)))
    channel(9, 26 if song.style != 'house' else 1, 110, 64, 20)
    for t in TRACKS[4:]:
        name = song.voices[t][3].lower()
        program = next(p for part, p in PROGRAMS[t] if part.lower() in name)
        volume, (_, pan, reverb, _) = song.volume[t], MIX[t]
        channel(CHANNEL[t], program, volume, pan, reverb + 12)
        if t in ECHO and song.echo and (t == 'lead' or song.counter):
            channel(ECHO[t][0], program, volume, ECHO[t][1], reverb + 24)
    out = [Event(PPQ // 2 + i * 30, 0, m) for i, m in enumerate(setup)]
    out[0] = out[0]._replace(tick=0)
    if not letters or set(letters) - set(LETTERS):
        raise SongError(f'sections "{letters}": expected letters of {LETTERS}')
    end = (1 + len(letters) * SECTION_BARS) * BAR
    notes = {}                                          # (channel, note) -> [(start, end, velocity)]
    for k, letter in enumerate(letters):
        begin = (1 + k * SECTION_BARS) * BAR
        for t in TRACKS:
            ch = CHANNEL[t]
            for e in song.sections[letter][t]:
                if isinstance(e, Note):
                    names = drum2 if song.channel(t, letter) > 7 else drum
                    n = names.get(e.note, e.note) if ch == 9 else e.note
                    a = begin + e.tick
                    notes.setdefault((ch, n), []).append((a, a + e.gate, e.vel))
                    if t in ECHO and (t == 'lead' or song.counter):
                        for r in (1, 2):                # repeats get softer
                            v = clamp(e.vel * song.echo / 127 * (0.62 if r == 1 else 0.36))
                            if v > 8 and a + r * DELAY < end:
                                notes.setdefault((ECHO[t][0], n), []).append((a + r * DELAY, a + r * DELAY + e.gate, v))
                elif e.cc == 74:
                    out.append(Event(begin + e.tick, 0, bytes([0xb0 | ch, 74, e.value])))
    for (ch, n), items in notes.items():
        items.sort()
        for i, (a, b, v) in enumerate(items):
            if i and items[i - 1][0] == a:
                continue                                # same drum twice
            following = next((x[0] for x in items[i + 1:] if x[0] > a), end)
            out += [Event(a, 3, bytes([0x90 | ch, n, v])), Event(min(b, following, end), 1, bytes([0x90 | ch, n, 0]))]
    return sorted(out), end // BAR
