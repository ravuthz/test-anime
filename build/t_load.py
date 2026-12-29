"""Open every .blend of the project and print what is inside (run after scrub.py).
blender -b --python build/t_load.py
"""
import bpy, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
bad = 0
for rel in ['characters/%s.blend' % i for i in ('hero', 'maiden', 'friend', 'elder', 'madam')] + ['boardwalk/boardwalk.blend', 'boardwalk/film.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, rel))
    S = bpy.context.scene
    for f in (S.frame_start, (S.frame_start + S.frame_end) // 2):
        S.frame_set(f)
    bpy.context.view_layer.update()
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath))]
    libs = [l.filepath for l in bpy.data.libraries]
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    ok = len(bpy.data.objects) > 0 and not lost and not libs
    bad += not ok
    print('LOG %-26s %s objects %3d, rigs %d, meshes %3d, actions %2d, images %2d (missing %d), linked files %d, frames %d-%d'
          % (rel, 'ok ' if ok else 'BAD', len(bpy.data.objects), len(rigs), len(bpy.data.meshes), len(bpy.data.actions),
             len(bpy.data.images), len(lost), len(libs), S.frame_start, S.frame_end))
sys.exit(7 if bad else 0)
