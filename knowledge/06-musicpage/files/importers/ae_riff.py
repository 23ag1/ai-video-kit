"""Minimal RIFX walker shared by the AE inspectors. Chunks: 4cc type, u32 BE size, data, pad to even. LIST/RIFX hold a 4cc + children."""
import struct

def walk(buf, pos=0, end=None, depth=0):
    end = len(buf) if end is None else end
    while pos + 8 <= end:
        t = buf[pos:pos + 4].decode('latin-1'); size = struct.unpack('>I', buf[pos + 4:pos + 8])[0]
        body = pos + 8; stop = min(body + size, end)
        if t in ('RIFX', 'LIST'):
            sub = buf[body:body + 4].decode('latin-1')
            yield depth, t, sub, None
            yield from walk(buf, body + 4, stop, depth + 1)
        else:
            yield depth, t, None, buf[body:stop]
        pos = body + size + (size & 1)
