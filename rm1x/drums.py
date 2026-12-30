"""Drum grids per style (taken from sid-generate) and the mapping to RM1x drum kits.

X = loud, o = soft, 2 = second instrument (kick: soft kick, snare: clap, hi-hat: open).
"""
K4 = ['X...X...X...X...', 'X...X...X...X.2.', 'X...X...X..2X...', 'X..2X...X...X...', 'X...X.2.X...X...', 'X...X..2X...X.2.']
KE = ['X.....X...X.....', 'X..X..X...X.....', 'X.....2.X.X.....', 'X.....X.X.....2.', 'X..X....X.X.....', 'X.2...X...X..2..']
KB = ['X.o.......X.....', 'X.X....X..X.....', 'X......X.XX.....', 'X..o....X.X.....', 'X.X.......X..2..', 'X..X......X....2']
KG = ['X.........X.....', 'X......2..X.....', 'X..2......X.....', 'X.........X..2..', 'X......2.2X.....']
KM = ['X..o..o...X.....', 'X..X....X.X..o..', 'X.....X.X.X.....', 'X..o..X...X..X..', 'X.X...X...X.X...', 'X..X..X...X...o.']
S0 = ['................']
SC = ['....2.......2...']
SN = ['....X.......X...']
SNG = ['....X..o....X...', '....X..o.o..X...', '....X.......X..o', '....X....o..X..o', '....X.o.....X.o.']
SCG = ['....2.......2..2', '....2.....o.2...', '....2..o....2...', '....2.......2.o.']
HO = ['..2...2...2...2.', '..2...2...2...2o', '..2...2...2..o2.']
HF = ['oo2.oo2.oo2.oo2.', 'o.2.o.2.o.2.o.2.', 'oo2ooo2ooo2ooo2o', 'o.2oo.2oo.2oo.2o', 'o.2.oo2.o.2.oo2.']
HE = ['X.o.X.o.X.o.X.o.', 'X.ooX.ooX.ooX.oo', 'X.o.X.2.X.o.X.o.', 'X.ooX.o2X.ooX.o.', 'XoooX.o.XoooX.2.']
HB = ['X.o.X.o.X.o.X.o.', 'X.o.X.o.X.o.X.2.', 'X.ooX.o.X.o.X.oo', 'o.o.o.2...o.o.2.']
HG = ['..o...oo..o...o2', '..o.o.o...oo..o.', '..oo..2...oo..o.', '..o..oo...o..o2.', 'o.o...o.o.o2..o.']
HM = ['..o...o...o...o.', 'o...o...o...o...', '..o..o....o..o..', '..2.....o.2.....', '..oo......oo....']
SH = ['.o.o.o.o.o.o.o.o', 'XoooXoooXoooXooo', '..oo..oo..oo..oo', 'o..oo..oo..oo..o']
PC = ['..o..o....o..o..', '...o..o...o..o..', '.o..o..o...o..o.', '...o...o..o....o', 'o..o..o....o....', '.....o.2.....o2.', 'o..2..o...2.o...']
PS = ['...o.......o....', '......o.......2.', '.......o..2.....', '..........o..o..', '...o......2.....']
FILLS = ['oooX', 'o.oX', '..oX', '.ooX', 'X.Xo', 'oXoX']

# style: kicks, basic snare, snares, simple hi-hat, hi-hats, shakers, percussion
GRIDS = dict(
    acid=(K4, S0, SCG, HO, HF, SH, PC), techno=(K4, S0, SCG, HO, HF, SH, PC),
    house=(K4, SC, SCG, HO, HF, SH, PC), trance=(K4, SC, SC + SCG[:1], HO, HF, SH, PS),
    wet=(K4, S0, SCG, HO, HF, SH, PC), detroit=(K4, SC, SCG, HO, HF, SH, PC),
    clash=(KE + K4[:1], SN, SNG[2:] + SC, HE[:2], HE, SH[1:2], PS), miami=(KM, SN, SNG + SCG[:1], HE[:2], HE, SH[1:3], PC),
    rave=(KB + K4[:2], SN, SNG + SC, HO, HF + HB, SH[1:3], PC), sid=(KE, SN, SNG, HE[:2], HE, SH[1:3], PS),
    berlin=(K4[:2], S0, PS, HM[:2], HM, SH[:1], PS),
    goa=(K4, S0, SC, HO, HF, SH, PC),
    garage=(KG, SN, SNG, HG[:2], HG, SH[:1], PC), breaks=(KB, SN, SNG, HB[:2], HB, SH[1:3], PC),
    electro=(KE, SN, SNG, HE[:2], HE, SH[1:2], PS), minimal=(K4[:3], S0, PS[:3], HM[:1], HM, SH[:1], PC),
    dark=(K4, S0, SC + SCG, HM[:2], HF[:2] + HM, SH[2:], PS))

# instrument: accepted names in the drum voice list, wanted notes (in this order)
ROLES = dict(
    kick=(('BD', 'Kick', 'Bass Drum'), (36, 35, 24, 23)), snare=(('Snare', 'SD'), (38, 40, 26, 28)),
    clap=(('Clap',), (39, 27, 38, 69)), chh=(('HH Cl', 'Hi-Hat Cl'), (42, 30, 44)),
    ohh=(('HH Op', 'HH OpAna', 'Hi-Hat Op'), (46, 34, 44)), crash=(('Crash', 'Cymbal'), (49, 57, 52)),
    shaker=(('Shaker', 'Maracas', 'Cabasa', 'Tambourine'), (82, 70, 69, 54)),
    rim=(('Side Stick', 'Rim'), (37, 25)), cowbell=(('Cowbell',), (56, 58)),
    conga=(('Conga', 'Djembe', 'Tabla', 'Udu'), (62, 63, 64, 65)), bongo=(('Bongo',), (60, 61)),
    claves=(('Claves', 'Hi Q'), (75, 76, 77)), tom=(('Tom',), (45, 47, 43)),
    ride=(('Ride', 'Cymbal'), (51, 59, 53)), zap=(('SFX Gun', 'Hi Q', 'Scratch'), (77, 72, 71, 79)))
FALLBACK = dict(clap='snare', rim='snare', cowbell='rim', conga='tom', bongo='tom', claves='rim',
                crash='ohh', shaker='chh', tom='snare', ride='chh', zap='claves')
PERC = [('rim', 'conga'), ('conga', 'bongo'), ('claves', 'cowbell'), ('bongo', 'rim'), ('conga', 'claves')]


def kit_notes(kit):
    """instrument -> note number, taken from the names in the drum voice list"""
    found = {}
    for role, (names, wanted) in ROLES.items():
        for note in wanted:
            if any(n in kit.get(str(note), '') for n in names):
                found[role] = note
                break
    for role in ROLES:
        r = role
        while r not in found and r in FALLBACK:
            r = FALLBACK[r]
        if r in found:
            found[role] = found[r]
    return found
