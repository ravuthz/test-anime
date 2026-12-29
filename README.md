# Village cast 3D

Five rigged Blender characters modelled on the reference sheets in `refs/`. Made with Blender 5.3 and the MPFB extension (MPFB is only needed to rebuild them, not to use them).

| File | Character |
| --- | --- |
| `characters/hero.blend` | Strong young villager: woven vest, navy sampot, barefoot |
| `characters/maiden.blend` | Village maiden: pale pink lace blouse, ankle-length plum sampot with a gold lattice and woven border, gold belt with an oval buckle, fringe, plumeria at her left ear, barefoot |
| `characters/friend.blend` | Cheerful friend: tousled brown-black hair, linen shirt, brown sampot, red krama sash, sandals |
| `characters/elder.blend` | Sly old man: bald crown, moustache, olive sampot, krama on the shoulder |
| `characters/madam.blend` | Wealthy lady: cream lace blouse, bronze brocade, floral sash, gold jewellery |

`sheets/` holds a finished sheet per character and the group picture `lineup.png`.

The maiden and the friend follow their look in the reference video (the walk on the boardwalk): `sheets/pair_vs_video.jpg` shows a frame of the video, the two characters before the last round of changes and as they are now in the same pose on the boardwalk (`boardwalk/shot.py -- gpu 128 1 faces`), with their faces in that frame and in four acted moments of the video (`boardwalk/faces.py -- gpu 128`) below. The other three follow their sheets.

`boardwalk/` is the set of that video (lotus pond, rice field, temple, palms, evening light) with a test picture of the two in it; see `boardwalk/README.md`.

## Use one in a film

1. In your film: **File > Append**, open `characters/hero.blend`, go into `Collection`, pick `hero`. Textures are packed inside the file.
2. Move the character with the object `hero_rig`.
3. The character arrives in `hero_stance`, the pose of the sheet. The idle (120 frames, loops, with blinks) comes along as a muted NLA track called `idle`, on `hero_rig` and on the shape keys of `hero_body`. To play it, unlink the stance action on both and unmute both tracks, or assign `hero_idle` and `hero_idle_face` as the actions.
4. Talk and act with the shape keys of `hero_body`. Every other part (brows, lashes, teeth, beard) follows them:
   `blink_L/R`, `wide_L/R`, `squint_L/R`, `jaw_open`, `smile`, `frown`, `pucker`, `lips_part`, `grin`, `press`, `sneer`, `brow_inner_L/R`, `brow_outer_L/R`, `brow_up_L/R`, `brow_down_L/R`.
5. Aim the eyes with the bones `eye_l` and `eye_r`.

Cycles gives the look of the sheets. EEVEE works too; the hair is darker there.

## Limits

- Fabrics, skin and hair are Blender materials and hair curves. For GLB or Three.js they must be baked and the hair turned into meshes first.
- Clothes follow the bones; there is no cloth simulation. The long skirts are made for standing and small steps, not for sitting or running.
- There is an idle but no walk cycle.

## Change something

`build/cast.py` holds each face, body and hair colour as numbers, `build/wear.py` the clothes, `build/hair.py` the hair, `build/pose.py` the stance and idle. Then, in `build/`:

```bash
python textures.py                      # only after changing a fabric
python quick.py 24 .6 hero:02:gpu       # rebuild hero.blend, preview front (0) and face (2) in wip/
bash finals.sh 72                       # all sheets and the group picture
bash run.sh 300 1 pair.py "gpu 96 1 --faces"   # the maiden and the friend together in evening light, posed like the video: wip/pair.png
```

## Git

The `.blend` files are stored with Git LFS: install it (`git lfs install`) before you clone, or the characters arrive as small text files. Logs and Blender's `.blend1` backups stay out of the repository.

Blender writes the path of this folder on your computer into every picture it renders. Before a commit, in the project folder:

```bash
python build/scrub.py                      # takes the user folder name out of pictures and .blend files
blender -b --python build/t_load.py        # every .blend still opens
```
