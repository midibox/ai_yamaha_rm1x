"""Measures the sound of the RM1x through an audio input: loudness and brightness of every track of a song.

Needs numpy and sounddevice (requirements-audio.txt). It measures, it can't judge if something sounds good.
"""
import os
import time
import wave

from . import device
from .song import BAR, TRACKS, SongError

RATE, BARS, TAIL = 44100, 2, 0.9                        # bars per track, seconds until the echo has faded out
LOW, MID = 250, 2000                                    # limits of the bands bass, middle, treble in Hz


def libraries():
    try:
        import numpy
        import sounddevice
    except (ImportError, OSError) as e:
        raise SongError(f'{e}. Install the audio libraries: python -m pip install -r requirements-audio.txt') from None
    return numpy, sounddevice


def measure(x, rate=RATE):
    """x: samples x 2 channels -> levels in dB (full scale = 0), and the frequency in the middle of the energy"""
    import numpy as np
    power = (np.abs(np.fft.rfft(x, axis=0)) ** 2 * 2 / len(x) ** 2).mean(1)[1:]
    f = np.fft.rfftfreq(len(x), 1 / rate)[1:]
    ear = (f ** 2 / (f ** 2 + 38 ** 2) * 10 ** (4 / 20 / (1 + (1500 / f) ** 2.5))) ** 2     # similar to K weighting

    def db(v):
        return round(float(10 * np.log10(max(v, 1e-14))), 1)
    weighted = power * ear
    total = np.cumsum(weighted)
    return dict(peak=db(np.abs(x).max() ** 2), loud=db(total[-1]), centre=int(f[np.searchsorted(total, total[-1] / 2)]),
                low=db(weighted[f < LOW].sum()), mid=db(weighted[(f >= LOW) & (f < MID)].sum()), high=db(weighted[f >= MID].sum()),
                balance=round(db((x[:, 1] ** 2).mean()) - db((x[:, 0] ** 2).mean()), 1))


class Recorder:
    """One continuous recording. Opening the input again for every track gave empty recordings."""

    def __init__(self, name=None, inputs=(1, 2)):
        self.np, self.sd = libraries()
        found = [(i, d) for i, d in enumerate(self.sd.query_devices()) if d['max_input_channels'] >= max(inputs)]
        if name:
            found = [x for x in found if name.lower() in x[1]['name'].lower()]
        if not name or not found:
            names = ''.join(f'\n  {d["name"]} ({d["max_input_channels"]} inputs)' for d in self.sd.query_devices() if d['max_input_channels'])
            raise SongError(f'select the audio interface which is connected to the RM1x with --audio and --inputs. Found:{names}')
        self.index, self.name = found[0][0], found[0][1]['name']
        self.columns, self.blocks, self.position, self.faults = [i - 1 for i in inputs], [], 0, 0

    def _receive(self, data, frames, _time, status):
        self.faults += bool(status)
        # time of the first sample of the recording, as seen from this block
        self.blocks.append((self.position, data[:, self.columns].copy(), time.perf_counter() - (self.position + frames) / RATE))
        self.position += frames

    def __enter__(self):
        self.stream = self.sd.InputStream(samplerate=RATE, channels=max(self.columns) + 1, device=self.index, dtype='float32', callback=self._receive)
        self.stream.start()
        end = time.perf_counter() + 3
        while not any(b.any() for _, b, _ in list(self.blocks)):       # an analog input always has some noise
            if time.perf_counter() > end:
                self.__exit__()
                raise SongError(f'{self.name} only delivers digital silence. macOS: allow the microphone for the program in which '
                                'this runs (System Settings, Privacy & Security, Microphone), and restart it')
            time.sleep(0.05)
        time.sleep(0.5)
        return self

    def __exit__(self, *_):
        self.stream.stop()
        self.stream.close()

    def cut(self, begin, end):
        """samples between two times of time.perf_counter(); older ones are dropped

        The clocks of the audio interface and the computer differ (0.1 s in 15 minutes), therefore only the latest
        blocks are used for the start time. The minimum is the block which was delivered without delay.
        """
        limit = time.perf_counter() + 1                 # the last samples arrive later, in blocks of up to 0.1 s
        while True:
            blocks = list(self.blocks)
            start = min(t for _, _, t in blocks[-200:])
            if start + self.position / RATE > end + 0.01 or time.perf_counter() > limit:
                break
            time.sleep(0.01)
        first, a = blocks[0][0], round((begin - start) * RATE)
        b = a + round((end - begin) * RATE)
        x = self.np.concatenate([d for _, d, _ in blocks])[max(0, a - first):b - first]
        if len(x) < b - a:
            raise SongError('the recording is incomplete, measure again')
        del self.blocks[:max(0, len(blocks) - 200)]
        return x


def save(path, x):
    with wave.open(path, 'wb') as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((x.clip(-1, 1) * 32767).astype('<i2').tobytes())


def record(song, letters, tracks, out, recorder, report=None):
    """plays the first bars of every track alone, then all together -> [(letter, track or None, kit, samples)]"""
    result = []
    device.send_setup(out, song.setup())
    for letter in letters:
        used = [t for t in tracks if any(e.tick < BARS * BAR for e in song.events(letter, [t]) if e.data[0] & 0xf0 == 0x90)]
        for t in used + [None]:
            events = [e for e in song.events(letter, [t] if t else used) if e.tick < BARS * BAR]
            begin = time.perf_counter()
            device.play(events, out, song.bpm, BARS * BAR)
            for ch in range(12):
                out.send(bytes([0xb0 | ch, 123, 0]))
            time.sleep(TAIL)
            kit = 2 if t and song.channel(t, letter) > 7 else 1
            result.append((letter, t, kit, recorder.cut(begin, time.perf_counter())))
            if report:
                report(*result[-1])
    return result


def advice(rows):
    """rows: [(letter, track or None, kit, measured values)] -> hints about the mix"""
    hints, mix = [], {letter: m for letter, t, _, m in rows if t is None}
    for letter, t, _, m in rows:
        if t is None:
            if m['peak'] > -0.5:
                hints.append(f'{letter}: the input is overdriven, reduce its level')
        elif m['peak'] < -65:
            hints.append(f'{letter} {t}: silent. Measure it again before you draw a conclusion')
        elif m['loud'] < mix[letter]['loud'] - 20:
            hints.append(f'{letter} {t}: {mix[letter]["loud"] - m["loud"]:.0f} dB below the mix, hardly audible')
    for t in TRACKS[:4]:
        level = {kit: m['loud'] for _, x, kit, m in rows if x == t}
        if len(level) == 2 and abs(level[1] - level[2]) >= 4:
            hints.append(f'{t}: the second kit is {abs(level[1] - level[2]):.0f} dB {"louder" if level[2] > level[1] else "quieter"}, see "{t} second volume"')
    return hints


def write(folder, song, letter, track, x):
    os.makedirs(folder, exist_ok=True)
    save(os.path.join(folder, f'{song.name.lower().replace(" ", "_")}_{letter}_{track or "mix"}.wav'), x)
