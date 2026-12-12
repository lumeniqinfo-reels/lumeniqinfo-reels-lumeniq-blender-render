# lumeniq-blender-render
Public render farm for LumenIQ reel scenes (Blender 5.3 / Cycles CPU on GitHub Actions).
Only procedural Blender scene scripts and their rendered clips live here.

- One folder per job: `jobs/<slug>/scene.py` + `jobs/<slug>/RENDER`.
- `scene.py` contract: `python scene.py OUTDIR START END --res W H --samples S` writes `OUTDIR/f%04d.png` (frames counted from 1).
- `RENDER` (JSON): `{"frames": 1020, "fps": 60, "res": [1080, 1920], "samples": 32, "chunks": 20}`; optional `"start": N` renders only frames N..frames (re-renders).
- Pushing a change to `jobs/<slug>/RENDER` renders it in up to 20 parallel chunks.
- Output: branch `render-out`, `jobs/<slug>/chunks/NN.mp4`; `jobs/<slug>/DONE` appears when all chunks are in.
  Join: `ffmpeg -f concat -safe 0 -i list.txt -c copy full.mp4`.
