#!/usr/bin/env python3
"""Fetch a small curated set of CC0 GLB models for the Blender renderer.
Models are downloaded at workflow runtime, not committed as binary blobs.
"""
from pathlib import Path
from urllib.request import Request, urlopen
import json

ROOT = Path("assets/3d")
ROOT.mkdir(parents=True, exist_ok=True)

ASSETS = [
    ("knight.glb", "https://mint.gg/free-3d-models/download/medieval-knight-character.glb", "CC0 1.0", "https://mint.gg/free-3d-models/medieval-knight-character"),
    ("archer.glb", "https://mint.gg/free-3d-models/download/medieval-archer-character.glb", "CC0 1.0", "https://mint.gg/free-3d-models/medieval-archer-character"),
    ("town_guard.glb", "https://mint.gg/free-3d-models/download/medieval-town-guard.glb", "CC0 1.0", "https://mint.gg/free-3d-models/medieval-town-guard"),
    ("castle_fortress.glb", "https://mint.gg/free-3d-models/download/medieval-castle-fortress.glb", "CC0 1.0", "https://mint.gg/free-3d-models/medieval-castle-fortress"),
    ("stone_castle.glb", "https://mint.gg/free-3d-models/download/medieval-stone-castle.glb", "CC0 1.0", "https://mint.gg/free-3d-models/medieval-stone-castle"),
    ("village.glb", "https://mint.gg/free-3d-models/download/medieval-village-diorama.glb", "CC0 1.0", "https://mint.gg/free-3d-models/medieval-village-diorama"),
    ("horse.glb", "https://mint.gg/free-3d-models/download/saddled-riding-horse.glb", "CC0 1.0", "https://mint.gg/free-3d-models/saddled-riding-horse"),
]
manifest = []
for name, url, license_name, source in ASSETS:
    target = ROOT / name
    try:
        if not target.exists() or target.stat().st_size < 1024:
            req = Request(url, headers={"User-Agent": "AI-Documentary-Maker/1.0"})
            with urlopen(req, timeout=90) as response:
                data = response.read()
            if len(data) < 1024 or not (data[:4] == b"glTF"):
                raise ValueError("download did not return a valid GLB file")
            target.write_bytes(data)
        manifest.append({"file": name, "license": license_name, "source": source,
                         "bytes": target.stat().st_size, "status": "ready"})
        print(f"ASSET_READY {name} {target.stat().st_size}")
    except Exception as exc:
        manifest.append({"file": name, "license": license_name, "source": source,
                         "status": "unavailable", "error": str(exc)})
        print(f"ASSET_WARNING {name}: {exc}")

(ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
ready = [x for x in manifest if x["status"] == "ready"]
if not ready:
    raise SystemExit("No 3D assets downloaded; cannot continue with real-asset 3D render.")
print(f"ASSET_DOWNLOAD_SUMMARY {len(ready)}/{len(ASSETS)}")
