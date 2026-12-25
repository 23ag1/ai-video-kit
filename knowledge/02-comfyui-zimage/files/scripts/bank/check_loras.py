#!/usr/bin/env python3
"""Проверка safetensors на обрезанные файлы (header vs data size)."""
import json, os, struct, sys
root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models/loras")
bad = 0
for base, _, files in os.walk(root):
    for f in files:
        if not f.endswith(".safetensors"): continue
        p = os.path.join(base, f); sz = os.path.getsize(p)
        try:
            with open(p, "rb") as fh:
                n = struct.unpack("<Q", fh.read(8))[0]
                h = json.loads(fh.read(n))
            need = 8 + n + max(v["data_offsets"][1] for k, v in h.items() if k != "__metadata__")
            if sz < need:
                print(f"TRUNCATED {p}: {sz} < {need}"); bad += 1
        except Exception as e:
            print(f"BAD {p}: {e}"); bad += 1
print(f"checked, bad={bad}")
