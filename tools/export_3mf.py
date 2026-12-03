"""Convert the print STLs (exports/print/*.stl, git-ignored because of their size) into compact,
indexed 3MF files that both print services accept:  /opt/venv/bin/python tools/export_3mf.py [stem ...]
(no stems: every STL; with stems: only those, merged into the existing index)"""
import json
import pathlib
import sys

import trimesh

ROOT = pathlib.Path(__file__).resolve().parent.parent
idx = ROOT / "exports" / "print" / "index.json"
only = set(sys.argv[1:])
out = json.loads(idx.read_text()) if only and idx.exists() else {}
for p in sorted((ROOT / "exports" / "print").glob("*.stl")):
    if only and p.stem not in only:
        continue
    m = trimesh.load(p, process=True)
    q = p.with_suffix(".3mf")
    m.export(q)
    out[p.stem] = dict(faces=int(len(m.faces)), watertight=bool(m.is_watertight), stl_mb=round(p.stat().st_size / 1e6, 1),
                       mf3_mb=round(q.stat().st_size / 1e6, 1), volume_cm3=round(abs(m.volume) / 1000.0, 2))
    print(p.stem, out[p.stem], flush=True)
idx.write_text(json.dumps(dict(sorted(out.items())), indent=1))
