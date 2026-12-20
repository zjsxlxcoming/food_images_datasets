from pathlib import Path
import hashlib
p=Path(__file__).resolve().parent
items=[("image_candidates_unverified_251.zip", "image_candidates_251.zip.part", 61, "5eefbbd3b54501a80d319bf6f0491c7c25cc95474562ee2ebf19b27cd462db95"), ("rigid_objects_10.zip", "rigid_objects_10.zip.part", 2, "3fa133319282f1ad8ce5270e45f2822425c4d9e3a23ebf3429cb7b43cfd226fd")]
for name, prefix, count, expected in items:
 parts=[p/f"{prefix}{i:03}" for i in range(count)]
 missing=[x.name for x in parts if not x.is_file()]
 if missing: raise SystemExit("Missing: "+", ".join(missing))
 target=p/name
 if target.exists(): raise SystemExit(f"Already exists: {target}")
 h=hashlib.sha256()
 with target.open("xb") as out:
  for part in parts:
   with part.open("rb") as src:
    for block in iter(lambda:src.read(1048576),b""):out.write(block);h.update(block)
 if h.hexdigest()!=expected:
  target.unlink();raise SystemExit(f"Checksum failed: {name}")
 print(f"OK: {target}")
