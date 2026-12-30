"""Standard MIDI files, format 0 (the RM1x loads them from floppy disk, DAWs too)."""
import struct


def _length(v):
    out = [v & 127]
    while v > 127:
        v >>= 7
        out.insert(0, v & 127 | 128)
    return bytes(out)


def dump(events, end, bpm, name):
    title = name.encode('latin-1', 'replace')
    track = b'\0\xff\x03' + _length(len(title)) + title
    track += b'\0\xff\x51\x03' + round(60e6 / bpm).to_bytes(3, 'big') + b'\0\xff\x58\x04\x04\x02\x18\x08'
    last = 0
    for e in events:
        data = b'\xf0' + _length(len(e.data) - 1) + e.data[1:] if e.data[0] == 0xf0 else e.data
        track += _length(e.tick - last) + data
        last = e.tick
    track += _length(max(0, end - last)) + b'\xff\x2f\0'
    return b'MThd' + struct.pack('>IHHH', 6, 0, 1, 480) + b'MTrk' + struct.pack('>I', len(track)) + track
