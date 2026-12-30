"""MIDI connection to the RM1x: detection, playback and synchronised recording."""
import collections
import queue
import threading
import time

IDENTITY_REQUEST = bytes([0xf0, 0x7e, 0x7f, 0x06, 0x01, 0xf7])
CLOCK, START, CONTINUE, STOP = 0xf8, 0xfa, 0xfb, 0xfc
TICKS_PER_CLOCK = 20                                    # 480 ticks / 24 MIDI clocks


class DeviceError(Exception):
    """Problem with the MIDI connection. The message is shown to the user."""


def is_rm1x(message):
    """identity reply of an RM1x (Yamaha, device number code 1DH 03H)"""
    return bytes(message[:4]) == b'\xf0\x7e\x7f\x06' and bytes(message[4:10]) == b'\x02\x43\x00\x41\x1d\x03'


def _rtmidi():
    try:
        import rtmidi
    except ImportError:
        raise DeviceError('python-rtmidi is missing: python -m pip install -r requirements.txt') from None
    return rtmidi


def port_names():
    r = _rtmidi()
    i, o = r.MidiIn(), r.MidiOut()
    names = i.get_ports(), o.get_ports()
    i.delete()
    o.delete()
    return names


class Input:
    """received messages with their arrival time in a queue

    A thread polls the port. python-rtmidi also offers callbacks, but they can block forever if a message
    arrives while a port is opened or closed - and the RM1x sends clock messages all the time.
    """

    def __init__(self, index):
        self.port, self.queue, self.running = _rtmidi().MidiIn(), queue.Queue(), True
        self.port.ignore_types(sysex=False, timing=False, active_sense=True)
        self.port.open_port(index)
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _read(self):
        while self.running:
            event = self.port.get_message()
            if event:
                self.queue.put((time.perf_counter(), bytes(event[0])))
            else:
                time.sleep(0.0005)

    def close(self):
        self.running = False
        self.thread.join()
        self.port.close_port()
        self.port.delete()


class Output:
    def __init__(self, index):
        self.port = _rtmidi().MidiOut()
        self.port.open_port(index)

    def send(self, message):
        self.port.send_message(list(message))

    def close(self):
        self.port.close_port()
        self.port.delete()


def find(port=None):
    """Sends identity requests until an RM1x answers -> (input index, output index).

    port: part of a port name, to ask only there.
    """
    r = _rtmidi()
    names_in, names_out = port_names()

    def match(name):
        return port is None or port.lower() in name.lower()
    inputs = []
    try:
        for i, n in enumerate(names_in):
            if match(n):
                try:
                    inputs.append((i, Input(i)))
                except (r.RtMidiError, RuntimeError):
                    pass                                # used by another program (Windows)
        for o, n in enumerate(names_out):
            if not match(n):
                continue
            try:
                out = Output(o)
            except (r.RtMidiError, RuntimeError):
                continue
            try:
                out.send(IDENTITY_REQUEST)
                end = time.perf_counter() + 0.3
                while time.perf_counter() < end:
                    for i, x in inputs:
                        while not x.queue.empty():
                            if is_rm1x(x.queue.get()[1]):
                                return i, o
                    time.sleep(0.005)
            finally:
                out.close()
    finally:
        for _, x in inputs:
            x.close()
    where = f'ports with "{port}"' if port else 'any MIDI port'
    raise DeviceError(f'no RM1x found at {where}. Is it switched on, MIDI IN and OUT connected, '
                      'and no other program using the port?')


def wait_until(t):
    """sleeps until shortly before t, then polls"""
    while True:
        d = t - time.perf_counter()
        if d <= 0:
            return
        if d > 0.002:
            time.sleep(d - 0.0015)


def send_setup(out, messages):
    """voices and effects; the RM1x needs a moment after an effect was changed"""
    for m in messages:
        out.send(m)
        time.sleep(0.06 if m[0] == 0xf0 else 0.003)
    time.sleep(0.2)


def silence(out, channels=range(12)):
    """stop all notes, and back to neutral portamento, filter and poly mode"""
    for ch in channels:
        for cc, v in ((123, 0), (120, 0), (65, 0), (74, 64), (71, 64), (127, 0)):
            out.send(bytes([0xb0 | ch, cc, v]))


def play(events, out, bpm, end, send_clock=False, progress=None, start=None, poll=None):
    """Plays the events with the clock of the computer.

    send_clock: also start, clock and stop messages, for an RM1x with MIDI sync = MIDI
    progress: called at the start of every bar, before its notes. poll: called in the middle of every bar
    start: time of the first event. Returns the time of the end, to continue without a gap.
    """
    seconds = 60 / bpm / 480
    items = [(e.tick, 1, e.data) for e in events]
    if send_clock:
        items += [(0, -1, bytes([START]))] + [(t, 0, bytes([CLOCK])) for t in range(0, end, TICKS_PER_CLOCK)]
    items += [(t, -2, None) for t in range(0, end, 1920)]
    if poll:
        items += [(t, 2, None) for t in range(1000, end, 1920)]
    items.sort(key=lambda x: x[:2])
    t0 = start or time.perf_counter() + 0.05
    try:
        for tick, order, data in items:
            wait_until(t0 + tick * seconds)
            if data is not None:
                out.send(data)
            elif order > 0:
                poll()
            elif progress:
                progress(tick // 1920)
        if send_clock or not start:
            wait_until(t0 + end * seconds)
    finally:
        if send_clock:
            out.send(bytes([STOP]))
    return t0 + end * seconds


def follow(events, out, received, end, progress=None, timeout=120):
    """Plays the events in sync with the RM1x: waits for its start message, then follows its clock.

    received: queue with (time, message). Between two clocks the time is interpolated.
    """
    while not received.empty():
        received.get()
    limit = time.perf_counter() + timeout
    while True:
        try:
            _, m = received.get(timeout=max(0.01, limit - time.perf_counter()))
        except queue.Empty:
            raise DeviceError('no start message received. Set MIDI control to OUT or IN/OUT '
                              '(UTILITY, MIDI setup page) and try again') from None
        if m[0] == START:
            break
    i, clock, times = 0, 0, collections.deque(maxlen=25)     # one beat, to smooth the jitter
    while clock * TICKS_PER_CLOCK < end:
        try:
            t, m = received.get(timeout=1)
        except queue.Empty:
            raise DeviceError(f'the clock of the RM1x stopped in bar {clock // 96 + 1}') from None
        if m[0] == STOP:
            raise DeviceError(f'the RM1x was stopped in bar {clock // 96 + 1}, the recording is not complete')
        if m[0] != CLOCK:
            continue
        times.append(t)
        period = (t - times[0]) / (len(times) - 1) if len(times) > 1 else 0
        if progress and clock % 96 == 0:
            progress(clock // 96)
        first = clock * TICKS_PER_CLOCK
        while i < len(events) and events[i].tick < first + TICKS_PER_CLOCK:
            wait_until(t + (events[i].tick - first) / TICKS_PER_CLOCK * period)
            out.send(events[i].data)
            i += 1
        clock += 1
    for e in events[i:]:                                # note offs at the very end
        out.send(e.data)
