"""Renders the four views of the reference sheet from a saved character:  -- ID gpu|cpu samples scale [views]"""
import sys, os; sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index('--') + 1:]; import bpy
ID, dev, smp, sc = a[0], a[1], int(a[2]), float(a[3]); views = a[4] if len(a) > 4 else '0123'
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(HERE, '..', 'characters', ID + '.blend')))
from core import *; import studio_light; S = bpy.context.scene; rig = bpy.data.objects[ID + '_rig']; bpy.context.view_layer.update(); H = {'hero': 1.84, 'maiden': 1.63, 'friend': 1.76, 'elder': 1.68, 'madam': 1.66}[ID]
e = (rig.pose.bones['eye_l'].head + rig.pose.bones['eye_r'].head) / 2; shot = studio_light.setup(S, None, smp, gpu=dev == 'gpu'); T = {'hero': -18, 'maiden': 0, 'friend': -6, 'elder': -14, 'madam': -8}[ID]; out = lambda i: os.path.join(HERE, '..', 'wip', f'{ID}_s{i}.png'); k = H / 1.75
for v in views:
    if v in '01': shot(out(v), (0, 0, H * .505), T if v == '0' else 180, 6.4 * k, 112, 1.5, (int(620 * sc), int(1086 * sc)))
    if v == '2': shot(out(v), (e.x, 0, e.z - .012), 0, 2.2, 165, 0, (int(760 * sc), int(760 * sc)))
    if v == '3': shot(out(v), (0, e.y + .09, e.z - .012), 90, 2.2, 165, 0, (int(760 * sc), int(760 * sc)))
for v in views:
    if v == '4': shot(out(v), (0, 0, H * .42), T, 3.4, 112, 3, (int(760 * sc), int(900 * sc)))
    if v == '5': shot(out(v), (0, 0, H * .70), T, 3.2, 125, 3, (int(900 * sc), int(700 * sc)))
print('LOG sheet done %.1f' % (time.time() - T0))
