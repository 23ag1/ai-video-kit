#!/usr/bin/env node
// node importers/import_effect.mjs <file> [name] [--dry]   - drop an effect file in, it becomes an entry of library.json (loaded by registerAll()).
//   .cube -> lut | .fs -> ISF | .glsl -> gl-transitions format, or ShaderToy if it has mainImage | .json -> Lottie
//   .ffx/.aep/.prfpset/.drfx/.setting/CapCut draft -> not directly runnable: prints the inspector report + mapping instead.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process';
const here = path.dirname(new URL(import.meta.url).pathname);
const [file, nameArg] = process.argv.slice(2).filter((a) => !a.startsWith('--')); const dry = process.argv.includes('--dry');
if (!file) { console.log(fs.readFileSync(new URL(import.meta.url), 'utf8').split('\n').slice(1, 4).join('\n')); process.exit(1); }
const ext = path.extname(file).toLowerCase(), base = path.basename(file, ext), py = path.join(here, '.venv/bin/python');
const inspectors = { '.ffx': 'ae_inspect.py', '.prfpset': 'ppro_inspect.py', '.drfx': 'resolve_inspect.py', '.setting': 'resolve_inspect.py' };
if (inspectors[ext]) { console.log(execFileSync(py, ['-I', path.join(here, inspectors[ext]), file], { encoding: 'utf8' })); process.exit(0); }
if (ext === '.aep') { console.log(execFileSync(path.join(here, '.venv/bin/aep-inspect'), [file], { encoding: 'utf8' })); process.exit(0); }
const text = fs.readFileSync(file, 'utf8');
let type;
if (ext === '.cube') type = 'lut';
else if (ext === '.fs') type = 'isf';
else if (ext === '.glsl') type = /mainImage\s*\(/.test(text) ? 'shadertoy' : /vec4\s+transition\s*\(/.test(text) ? 'gl-transition' : null;
else if (ext === '.json') { const j = JSON.parse(text); type = j.layers && j.fr ? 'lottie' : null; }
if (!type) { console.error(`cannot classify ${file} (expected .cube, .fs, .glsl with mainImage/transition(), or Lottie .json)`); process.exit(2); }
const name = nameArg || ({ lut: 'lut:', isf: 'fx:', shadertoy: 'fx:', lottie: 'lottie:' }[type] || '') + base;
const rel = `library/${path.basename(file)}`, manifest = path.join(here, 'library.json');
const lib = JSON.parse(fs.readFileSync(manifest, 'utf8'));
if (lib.some((e) => e.name === name)) { console.error(`name ${name} already in library.json`); process.exit(3); }
console.log(`${type}: ${name} <- ${rel}`);
if (!dry) { fs.copyFileSync(file, path.join(here, rel)); lib.push({ type, name, file: rel, license: 'UNKNOWN - fill in' }); fs.writeFileSync(manifest, JSON.stringify(lib, null, 1) + '\n'); }
