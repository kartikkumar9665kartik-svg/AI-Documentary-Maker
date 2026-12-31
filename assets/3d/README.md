# Blender 3D assets

The 3D workflow downloads a curated set of GLB models into this folder at render time.
Binary assets are not committed to Git to keep the repository lightweight.

- `knight.glb`, `archer.glb`, `town_guard.glb`: CC0 1.0, Mint model library.
- `castle_fortress.glb`, `stone_castle.glb`, `village.glb`: CC0 1.0, Mint model library.
- `horse.glb`: CC0 1.0, Mint model library.

The download script writes `manifest.json` with each source and status. Models are imported by Blender as real textured GLB geometry.
Some models are static display meshes; the workflow does not claim character rigging or facial/lip animation.
