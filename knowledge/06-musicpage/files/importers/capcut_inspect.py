#!/usr/bin/env python3
"""List effects/transitions/filters/animations used in a CapCut desktop draft, and find their shader files in CapCut's local effect cache.
Usage: capcut_inspect.py [draft_dir_or_draft_info.json]      (no argument: list drafts on this Mac and which contain effects)
This Mac: CapCut 5.6.2032, drafts in ~/Movies/CapCut/User Data/Projects/com.lveditor.draft/<name>/draft_info.json - PLAIN JSON (readable).
  Newer CapCut builds encrypt draft_info.json; then the first byte is not '{' and this tool says so (nothing can be done without CapCut's key).
Effect cache: ~/Movies/CapCut/User Data/Cache/effect/<resource_id>/<hash>/ holds the downloaded effect as ByteDance Effect-SDK
  files: *.frag / *.vert (plain GLSL), *.material, *.json (params), *.lua. A cached effect only exists if it was used/previewed on this Mac."""
import sys, os, json, glob
ROOT = os.path.expanduser('~/Movies/CapCut/User Data')
KINDS = ('video_effects', 'effects', 'transitions', 'filters', 'material_animations', 'text_templates', 'audio_effects', 'speeds')

def load(path):
    if os.path.isdir(path): path = os.path.join(path, 'draft_info.json')
    raw = open(path, 'rb').read()
    if raw[:1] != b'{': raise SystemExit(f'{path}: not plain JSON (first byte {raw[:1]!r}) - draft is encrypted by this CapCut version, cannot read')
    return json.loads(raw)

def cache_shaders(resource_id):
    d = os.path.join(ROOT, 'Cache/effect', str(resource_id))
    return sorted(os.path.relpath(p, d) for p in glob.glob(d + '/**/*.frag', recursive=True)) if os.path.isdir(d) else None

def used(draft):
    out = []
    for k in KINDS:
        for m in draft.get('materials', {}).get(k, []) or []:
            if k == 'speeds' and m.get('mode') == 0 and m.get('speed') == 1.0 and not m.get('curve_speed'): continue
            if k == 'material_animations' and not m.get('animations'): continue
            rid = m.get('resource_id') or m.get('effect_id')
            out.append({'kind': k, 'name': m.get('name') or m.get('type'), 'resource_id': rid, 'duration_us': m.get('duration'),
                        'params': m.get('adjust_params') or m.get('animations') or {k2: m[k2] for k2 in ('speed', 'curve_speed') if k2 in m} or None,
                        'cache_shaders': cache_shaders(rid) if rid else None})
    return out

if __name__ == '__main__':
    if len(sys.argv) < 2:
        for p in sorted(glob.glob(ROOT + '/Projects/com.lveditor.draft/*/draft_info.json')):
            try: u = used(load(p))
            except SystemExit as e: print(e); continue
            print(f"{os.path.basename(os.path.dirname(p))}: {len(u)} effect-like items" + ''.join(f"\n   {x['kind']}: {x['name']} id={x['resource_id']}" for x in u[:6]))
    else:
        d = load(sys.argv[1]); print(f"draft {d.get('name')!r} v{d.get('version')} {d['canvas_config']['width']}x{d['canvas_config']['height']} fps={d.get('fps')}")
        for x in used(d): print(json.dumps(x, ensure_ascii=False)[:400])
        print('tracks:', [(t['type'], len(t['segments'])) for t in d.get('tracks', [])])
