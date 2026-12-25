#!/usr/bin/env python3
"""Inspect a DaVinci Resolve/Fusion .setting (Lua-table text) or a .drfx bundle (zip containing .setting files / .fuse / .dctl).
Usage: resolve_inspect.py file.drfx|file.setting
RECOVERED: every tool node (name, Fusion type), its non-default input values, expressions, InstanceInput wiring of macros, embedded Fuse/DCTL
  code (listed by size; the code itself is GLSL-like and can be handed over as a shader). NOT RECOVERED: node-graph connections are not
  resolved into a flow (only listed), keyframe splines (BezierSpline blocks are counted), and tools that call compiled plug-ins."""
import sys, os, re, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapping

OPEN = re.compile(r'^\s*([A-Za-z_][\w]*)\s*=\s*([A-Za-z_][\w.]*)(?:\(\))?\s*\{\s*(?:--.*)?$')
PAIR = re.compile(r'^\s*([A-Za-z_]\w*)\s*=\s*(.+?),?\s*$')

def parse(text):
    stack, tools, owner = [], [], {}          # owner[depth] = tool dict whose body we are inside
    in_code = False
    for ln in text.splitlines():
        if in_code:                                  # inside [[ ... ]] (Fuse/DCTL/Custom Tool code): braces there are not table braces
            tl = next((owner[d] for d in sorted(owner, reverse=True)), None)
            if tl: tl['code'] += len(ln) + 1
            in_code = ']]' not in ln; continue
        if '[[' in ln and ']]' not in ln: in_code = True
        if re.match(r"^\s*\{\s*$", ln): stack.append(("", "")); continue
        m = OPEN.match(ln)
        if m:
            stack.append((m.group(1), m.group(2)))
            if len(stack) >= 2 and stack[-2][0] == 'Tools' and m.group(2) != 'ordered':   # a tool: direct child of any `Tools = ordered() {`
                t = {'name': m.group(1), 'type': m.group(2), 'inputs': {}, 'splines': 0, 'code': 0}; tools.append(t); owner[len(stack)] = t
            continue
        if ln.rstrip().endswith("{"): stack.append(("?", "?")); continue          # any other opener, e.g. [1] = {
        if re.match(r'^\s*\},?\s*$', ln):
            owner.pop(len(stack), None)
            if stack: stack.pop()
            continue
        cur = next((owner[d] for d in sorted(owner, reverse=True) if d <= len(stack)), None)
        if cur is None: continue
        if 'Spline' in ln and '{' in ln: cur['splines'] += 1
        p = PAIR.match(ln)
        if p and p.group(1) in ('Value', 'Expression', 'SourceOp', 'Source', 'Default') and len(stack) >= 2 and stack[-1][0] != 'Inputs':
            cur['inputs'].setdefault(stack[-1][0], {})[p.group(1)] = p.group(2).strip().strip('"')
        elif p and p.group(1) == 'Code': cur['code'] += len(ln)
    return tools

def inspect(path):
    texts = {}
    if zipfile.is_zipfile(path):
        z = zipfile.ZipFile(path)
        for n in z.namelist():
            if n.lower().endswith(('.setting', '.comp')): texts[n] = z.read(n).decode('utf-8', 'replace')
            elif n.lower().endswith(('.fuse', '.dctl')): texts[n] = '--CODE ' + str(len(z.read(n))) + ' bytes'
    else: texts[os.path.basename(path)] = open(path, encoding='utf-8', errors='replace').read()
    return {n: parse(t) if not t.startswith('--CODE') else t for n, t in texts.items()}

if __name__ == '__main__':
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    for n, tools in inspect(sys.argv[1]).items():
        print(f'== {n} ==')
        if isinstance(tools, str): print('  ' + tools); continue
        for t in tools:
            print(f"  {t['name']} : {t['type']}  ->  {mapping.line('fusion:' + t['type'])}")
            for k, v in list(t['inputs'].items())[:12]:
                print(f"      {k}: " + ', '.join(f'{a}={b}' for a, b in v.items()))
            if t['splines']: print(f"      ({t['splines']} animation spline(s) not decoded)")
