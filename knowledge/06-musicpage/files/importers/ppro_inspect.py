#!/usr/bin/env python3
"""Inspect a Premiere Pro .prfpset (XML, root <PremiereData>). Usage: ppro_inspect.py file.prfpset
RECOVERED: effect MatchName (AE.ADBE ... = same effect as in After Effects), display name, every parameter's Name / CurrentValue /
  start keyframe / keyframe count / bounds. NOT RECOVERED: parameter display names are localised (whatever language the preset was saved in);
  interpolation curves (kf records are only counted); the effect itself is not run. Premiere's native effects share AE matchNames -> ae_map.json."""
import sys, os, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapping

def inspect(path):
    root = ET.parse(path).getroot(); comps = []
    ids = {e.get('ObjectID'): e for e in root.iter() if e.get('ObjectID')}
    for c in root.iter():
        if c.tag not in ('VideoFilterComponent', 'AudioFilterComponent', 'VideoTransitionComponent'): continue
        mn = c.findtext('.//MatchName') or c.findtext('MatchName') or ''
        params = []
        for ref in c.findall('.//Params/Param'):       # Premiere stores a flat object graph: <Param ObjectRef="n"/> -> element with ObjectID="n"
            el = ids.get(ref.get('ObjectRef'))
            if el is not None and el.tag in ('VideoComponentParam', 'ArbVideoComponentParam'):
                params.append({'name': el.findtext('Name'), 'value': el.findtext('CurrentValue'), 'start': (el.findtext('StartKeyframe') or '').split(',')[1:2] or None,
                               'keyframes': len(el.findall('.//kf')), 'min': el.findtext('LowerBound'), 'max': el.findtext('UpperBound')})
        comps.append({'kind': c.tag, 'matchName': mn.replace('AE.', '', 1) if mn.startswith('AE.') else mn, 'rawMatchName': mn,
                      'display': c.findtext('.//DisplayName') or c.findtext('InstanceName'), 'params': params})
    return {'file': path, 'components': comps}

def report(r):
    L = [f"== {os.path.basename(r['file'])} =="]
    for c in r['components']:
        L.append(f"{c['kind']}: {c['display']}  ->  {mapping.line(c['matchName']) if c['matchName'] else '(no MatchName)'}")
        for p in c['params']:
            L.append(f"   {p['name']}: value={p['value']} start={p['start']} keyframes={p['keyframes']} range={p['min']}..{p['max']}")
    return '\n'.join(L)

if __name__ == '__main__':
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    print(report(inspect(sys.argv[1])))
