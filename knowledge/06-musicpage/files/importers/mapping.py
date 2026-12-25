"""Look up foreign effect names (AE matchName, Premiere, Resolve) in ae_map.json -> our technique."""
import json, os
_MAP = None
def load():
    global _MAP
    if _MAP is None:
        _MAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ae_map.json'), encoding='utf-8'))
    return _MAP
def lookup(name):
    m = load(); e = m['effects'].get(name)
    if e: return e
    for k, v in m['effects'].items():          # AE param matchNames carry suffixes: "ADBE Glo2-0001"
        if name.startswith(k + '-'): return v
    return None
def line(name):
    e = lookup(name)
    if not e: return f'{name}: unknown (not in ae_map.json)'
    return f"{name} -> {e['ours']} [{e['status']}]" + (f" - {e['note']}" if e.get('note') else '')
