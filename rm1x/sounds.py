"""Search for voices by their measured sound (sounds.json), because names don't tell how a voice sounds."""
import json
import math
import os

from .music import SongError

with open(os.path.join(os.path.dirname(__file__), 'sounds.json'), encoding='utf-8') as _f:
    _data = json.load(_f)
SOUNDS = {k: dict(zip(_data['fields'], v)) for k, v in _data['voices'].items()}     # 'msb/lsb/program' -> values
WORDS = ('dark', 'medium', 'bright', 'fast', 'soft', 'slow', 'short', 'decaying', 'long', 'tonal', 'mixed', 'noisy', 'wide', 'ringing')


def colour(s):
    """brightness in multiples of the played note, so that basses and leads are comparable"""
    return math.sqrt(s['bright'] * s['top']) / (440 * 2 ** ((s['note'] - 69) / 12))


def words(s):
    """dark/medium/bright, fast/soft/slow attack, short/decaying/long when held, tonal/mixed/noisy: share of the played note"""
    c = colour(s)
    out = ['dark' if c < 2 else 'medium' if c < 5 else 'bright',
           'fast' if s['attack'] < 30 else 'soft' if s['attack'] < 150 else 'slow',
           'short' if s['sustain'] < -40 else 'decaying' if s['sustain'] < -10 else 'long',
           'tonal' if s['tonal'] >= .85 else 'mixed' if s['tonal'] >= .4 else 'noisy']
    if s['width'] >= .15:
        out.append('wide')
    if out[2] != 'short' and s['release'] > -20:
        out.append('ringing')
    return out


def _position(s):
    """the differences between two of these lists are similar to the differences for the ear"""
    return (math.log2(max(colour(s), .5)), math.log2(s['attack'] + 15) * .8, max(s['sustain'], -40) / 10, max(s['release'], -40) / 20 if s['sustain'] > -40 else 0,
            s['tonal'] * 3, min(s['width'], .5) * 2)


def similar(voice):
    """all other voices, measured with the same note, the most similar ones first"""
    s = SOUNDS[voice]
    a = _position(s)
    return sorted((k for k in SOUNDS if k != voice and SOUNDS[k]['note'] == s['note']), key=lambda k: math.dist(a, _position(SOUNDS[k])))


def select(wanted):
    wanted = [w.strip().lower() for w in wanted.split(',')]
    unknown = [w for w in wanted if w not in WORDS]
    if unknown:
        raise SongError(f'"{unknown[0]}", known: {" ".join(WORDS)}')
    return [k for k, s in SOUNDS.items() if set(wanted) <= set(words(s))]
