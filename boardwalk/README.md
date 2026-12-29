# Boardwalk set

The place of the reference video: a wooden walk between a lotus pond (left) and a rice field (right), a temple with five towers and sugar palms behind, a big evening cloud, yellow petals in the air. Standalone Blender project; it only borrows the two characters from `../characters/`.

| File | What it is |
| --- | --- |
| `boardwalk.blend` | The finished set: collection `boardwalk_set`, sun, soft front light `fill`, a small `catch` light on the camera that only puts a glint in the eyes, camera, sky. 9:16, 1080x1920, 24 fps, frames 1-240. Open it or append the collection. |
| `world.py` | Builds the set from nothing and saves `boardwalk.blend`. Every size and colour is a number in this file. |
| `shot.py` | Opens the set, brings in the friend and the maiden, poses them like the video at 2.2 s and renders `out/shot.png`. |
| `faces.py` | Head close-ups of the two in the set, posed like four moments of the video (5.6 s and 8.0 s for him, 6.6 s and 8.0 s for her): `out/face_<id>_a.png`, `_b.png`. `../build/facecmp.py TAG` lays them next to the video crops in `../wip/`. |
| `kit.py` | Small helpers (many copies in one mesh, leaf and haze materials). Uses `../build/core.py`. |
| `out/set.png`, `out/shot.png`, `out/shot_vs_video.jpg` | The empty set, the two walkers in it, and that picture next to the video frame. |

## Where things are

The walkers come down the boards towards -Y; the camera looks along +Y. The top of the boards is z = 0, the water -0.40, the field -0.30. The walk is 2.2 m wide and runs from y = -12 to y = 70. The sun stands low behind the walkers on their right (picture left).

Only the petals move (80 objects `petal_00` ... with keys over 240 frames; the first 16 lie on the boards). Rice, lotus and palms stand still: wind is not built yet.

## Rebuild and look

From `../build/`:

```bash
bash run.sh 300 1 ../boardwalk/world.py "render 50 48"    # rebuild the set, quick look in out/set.png
bash run.sh 400 1 ../boardwalk/shot.py "gpu 128 1"        # the two walkers in the set, full size
python ../boardwalk/cmp.py                                # next to the video frame
bash run.sh 240 1 ../boardwalk/faces.py "gpu 128"        # face close-ups in four acted moments
```

The set builds in about 4 seconds. One full-size picture takes about 11 seconds without and about 25 seconds with the two characters (RTX 4060 laptop, OptiX).

The picture uses the view "Khronos PBR Neutral" at exposure -0.3. AgX turned the golden sky pink-grey.
