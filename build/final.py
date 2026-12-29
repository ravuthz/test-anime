"""final.py -- ID gpu|cpu samples : the four views of the reference sheet at full quality."""
import sys, os; sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE); import bpy
ID, dev, smp = sys.argv[sys.argv.index('--') + 1:][:3]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(HERE, '..', 'characters', ID + '.blend')))
from core import *; import studio_light; S = bpy.context.scene; rig = bpy.data.objects[ID + '_rig']; H = {'hero': 1.84, 'maiden': 1.63, 'friend': 1.76, 'elder': 1.62, 'madam': 1.66}[ID]; T = {'hero': -18, 'maiden': 0, 'friend': -6, 'elder': -14, 'madam': -8}[ID]; k = H / 1.75
e = (rig.pose.bones['eye_l'].head + rig.pose.bones['eye_r'].head) / 2; shot = studio_light.setup(S, None, int(smp), gpu=dev == 'gpu'); S.cycles.adaptive_threshold = .02; out = lambda i: os.path.join(HERE, '..', 'wip', f'{ID}_final{i}.png')
shot(out(0), (0, 0, H * .505), T, 6.1 * k, 112, 1.5, (600, 1320)); shot(out(1), (0, 0, H * .505), 180, 6.1 * k, 112, 1.5, (600, 1320)); shot(out(2), (e.x, 0, e.z - .018), 0, 2.2, 185, 0, (720, 658)); shot(out(3), (0, e.y + .085, e.z - .018), 90, 2.2, 185, 0, (720, 658)); log('final done')
