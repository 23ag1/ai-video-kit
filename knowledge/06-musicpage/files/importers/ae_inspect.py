#!/usr/bin/env python3
"""Inspect an After Effects .ffx preset (RIFX/FaFX). Usage: ae_inspect.py file.ffx [--json]
RECOVERED (read directly from chunks): effect/property matchNames (tdmn), display names (tdsn), expression text (Utf8),
  static values (cdat raw big-endian doubles), min/max (tdum/tduM), effect instance names (fnam).
NOT RECOVERED / GUESSED: property value TYPES (tdb4 flags are not decoded -> doubles are shown raw), keyframes (list/ldat chunks are only
  counted), bezier/mask shapes, text-document styling. Nothing here can be executed - it only tells which techniques to build.
.aep projects: use py-aep (.venv/bin/aep-inspect) - an existing parser; this file does not duplicate it."""
import sys, struct, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ae_riff import walk
import mapping

def s(b): return b.split(b'\0')[0].decode('latin-1')
def utf8(b):  # 'Utf8' + u32 len + text   (or plain text in an expression chunk)
    if b[:4] == b'Utf8' and len(b) >= 8:
        n = struct.unpack('>I', b[4:8])[0]; return b[8:8 + n].decode('utf-8', 'replace').rstrip('\0')
    return b.decode('utf-8', 'replace').rstrip('\0')
def doubles(b, n=4):
    out = [struct.unpack('>d', b[i:i + 8])[0] for i in range(0, min(len(b) // 8 * 8, n * 8), 8)]
    while len(out) > 1 and out[-1] == 0: out.pop()
    return [round(x, 4) for x in out]

def inspect(path):
    buf = open(path, 'rb').read()
    if buf[:4] != b'RIFX' or buf[8:12] != b'FaFX': raise SystemExit(f'not a .ffx (RIFX/FaFX): {buf[:12]!r}')
    census, effects, props, last_tdmn, last_tdsn, cur, leaf, sub_stack, ppath, by_name = {}, [], [], {}, {}, None, None, [], [], {}
    paths = []
    for d, t, sub, data in walk(buf):
        sub_stack[:] = sub_stack[:d] + [sub]
        key = f'{t}:{sub}' if sub else t; census[key] = census.get(key, 0) + 1
        if sub == 'tdsp': ppath = []
        if sub == 'tdbs':
            top = d >= 1 and sub_stack[d - 1] == 'besc'      # top-level property (expression carrier): matched to its tdsp path by name below
            cur = {'matchName': None if top else last_tdmn.get(d), 'group': None if top else last_tdsn.get(d), 'depth': d, 'top': top}; props.append(cur)
        elif sub in ('tdgp', 'sspc', 'tdsp'): cur = None
        if t == 'tdmn':
            last_tdmn[d] = s(data); paths.append(s(data))
            if d >= 1 and sub_stack[d - 1] == 'tdsi': ppath.append(s(data))
        elif t == 'tdsn' and cur is None:
            last_tdsn[d] = utf8(data); by_name[utf8(data)] = ' > '.join(x for x in ppath if 'sentinel' not in x)
        elif cur is not None and data is not None:
            if t == 'tdsn' and 'name' not in cur: cur['name'] = utf8(data)
            elif t == 'cdat' and 'value' not in cur: cur['value'] = doubles(data)
            elif t == 'tdum': cur['min'] = doubles(data)[0]
            elif t == 'tduM': cur['max'] = doubles(data)[0]
            elif t == 'Utf8': cur['expression'] = utf8(data)
        if t == 'fnam': effects.append(utf8(data))
    for q in props:
        if q.get('top') and q.get('name') in by_name: q['matchName'] = by_name[q['name']]
    # effect matchNames = the entry that follows "ADBE Effect Parade" in each tdsp path
    fx = []
    for i, m in enumerate(paths):
        if m == 'ADBE Effect Parade' and i + 1 < len(paths) and paths[i + 1] not in fx: fx.append(paths[i + 1])
    return {'file': path, 'effect_instances': effects, 'effect_matchNames': fx, 'properties': props, 'chunk_census': census}

def report(r):
    L = [f"== {os.path.basename(r['file'])} ==", 'EFFECTS (recovered):']
    for m in r['effect_matchNames']: L.append('  ' + mapping.line(m))
    for n in r['effect_instances']: L.append(f'  instance name: {n}')
    L.append('PROPERTIES (recovered names/matchNames; values = raw doubles, type NOT decoded):')
    for p in r['properties']:
        if p.get('matchName') in (None, 'ADBE Force CPU GPU', 'ADBE Effect Mask Opacity') or p.get('name') == '-_0_/-': continue
        bits = [f"{p.get('group') or p.get('name') or '?'}{' / ' + p['name'] if p.get('group') and p.get('name') else ''} [{p.get('matchName')}]", f"value={p.get('value')}"]
        if 'min' in p or 'max' in p: bits.append(f"range={p.get('min')}..{p.get('max')}")
        L.append('  ' + ' '.join(bits))
        if p.get('expression'): L += ['    expression:'] + ['      ' + x for x in p['expression'].replace('\r', '\n').split('\n')[:40]]
    unk = [k for k in r['chunk_census'] if k.split(':')[0] in ('list', 'ldat', 'lhd3', 'otda', 'shph')]
    L.append('KEYFRAMES/SHAPES: chunk types present but NOT decoded: ' + (', '.join(unk) or 'none seen'))
    return '\n'.join(L)

if __name__ == '__main__':
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    r = inspect(sys.argv[1])
    print(json.dumps(r, indent=1) if '--json' in sys.argv else report(r))
