#!/usr/bin/env python3
"""Reassemble seven split JPEG files and verify their SHA-256 checksums."""
import hashlib
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parent
records = json.loads((root / "large_images_parts.json").read_text(encoding="utf-8"))
for item in records:
    target = root / item["path"]
    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest() != item["sha256"]:
            raise SystemExit(f"Existing file differs, not overwritten: {target}")
        print(f"Already verified: {target}")
        continue
    temporary = target.with_name(target.name + ".restore-tmp")
    digest = hashlib.sha256()
    try:
        with temporary.open("xb") as out:
            for name in item["parts"]:
                with (root / name).open("rb") as part:
                    while block := part.read(1024 * 1024):
                        digest.update(block)
                        out.write(block)
        if digest.hexdigest() != item["sha256"]:
            raise ValueError(f"SHA-256 mismatch: {target}")
        os.replace(temporary, target)
        print(f"Restored and verified: {target}")
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
print("All seven images verified.")
