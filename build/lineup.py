"""lineup.py -- gpu|cpu samples scale : appends the five characters into an empty file, as a film would, and renders them side by side."""
import sys, os; sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE); import bpy
dev, smp, sc = sys.argv[sys.argv.index('--') + 1:][:3]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='bl_ext.user_default.mpfb') if False else None
import importlib, addon_utils; addon_utils.enable('bl_ext.user_default.mpfb'); addon_utils.enable('cycles')
from core import *; import studio_light; S = bpy.context.scene
for i, (ID, x) in enumerate((('elder', -1.72), ('friend', -.88), ('hero', .02), ('maiden', .90), ('madam', 1.66))):
    p = os.path.abspath(os.path.join(HERE, '..', 'characters', ID + '.blend'))
    with bpy.data.libraries.load(p) as (a, b): b.collections = [ID]
    S.collection.children.link(b.collections[0]); r = next(o for o in b.collections[0].objects if o.type == 'ARMATURE'); r.location.x = x; r.rotation_euler.z = -x * .10; print('LOG appended', ID, len(b.collections[0].objects), 'objects, action', r.animation_data.action.name if r.animation_data and r.animation_data.action else None)
missing = [im.name for im in bpy.data.images if im.source == 'FILE' and not im.packed_file and not os.path.exists(bpy.path.abspath(im.filepath))]; print('LOG missing images', missing); bpy.context.view_layer.update()
shot = studio_light.setup(S, None, int(smp), gpu=dev == 'gpu')
for n, k in (('key', 3.4), ('fill', 3.2), ('rim', 2.6), ('rim2', 2.6)): bpy.data.objects[n].data.energy *= k; bpy.data.objects[n].location *= 1.45; bpy.data.objects[n].location.z /= 1.2; bpy.data.objects[n].data.size *= 1.8
bpy.data.objects['backdrop'].scale = (2, 1.35, 1.6)
if dev == 'eevee':
    for n in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try: S.render.engine = n; break
        except TypeError: pass
    print('LOG engine', S.render.engine)
k = float(sc); shot(os.path.join(HERE, '..', 'wip', 'lineup_eevee.png' if dev == 'eevee' else 'lineup.png'), (0, 0, .93), 0, 9.5, 82, 2, (int(1920 * k), int(1080 * k))); log('lineup done')
