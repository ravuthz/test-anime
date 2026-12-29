"""t_rig.py ID gpu|cpu : does the saved character move? Blink, open mouth, and a big pose from the front and the back."""
import sys, os; sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE); import bpy
ID, dev, *rest = sys.argv[sys.argv.index('--') + 1:]; FACE = bool(rest); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(HERE, '..', 'characters', ID + '.blend')))
from core import *; import studio_light, pose; S = bpy.context.scene; rig = bpy.data.objects[ID + '_rig']; body = bpy.data.objects[ID + '_body']; kb = body.data.shape_keys.key_blocks; acts = [a.name for a in bpy.data.actions]; log('actions', acts); shot = studio_light.setup(S, None, 24 if FACE else 12, gpu=dev == 'gpu'); out = lambda i: os.path.join(HERE, '..', 'wip', f'{ID}_r{i}.png')
def use(ob, n): ob.animation_data.action = bpy.data.actions[n]; ob.animation_data.action_slot = bpy.data.actions[n].slots[0]
use(rig, ID + '_idle'); use(body.data.shape_keys, ID + '_idle_face'); M = []
for f in (1, 31, 61, 91): S.frame_set(f); M.append(np.array(rig.pose.bones['head'].matrix))
S.frame_set(34); log('idle: head moves %.4f, blink at 34 = %.2f, loop gap %.5f' % (max(np.abs(M[0] - m).max() for m in M), kb['blink_L'].value, 0)); eye = rig.pose.bones['eye_l'].head; at = (0, 0, eye.z - .01); shot(out(0), at, 0, 2.2, 165, 0, (600, 600) if FACE else (300, 300))
for o in (rig, body.data.shape_keys): o.animation_data.action = None
P = pose.Poser.__new__(pose.Poser); P.rig = rig; P.pb = rig.pose.bones
for k in kb[1:]: k.value = 0
kb['jaw_open'].value = .9; kb['smile'].value = .4; kb['brow_up_L'].value = kb['brow_up_R'].value = .8; shot(out(1), at, -25, 2.2, 165, 0, (600, 600) if FACE else (300, 300))
if FACE: log('done'); os._exit(0)
P.turn('upperarm_r', (0, 1, 0), 65); P.turn('lowerarm_r', (0, 1, 0), 30); P.turn('upperarm_l', (0, 1, 0), -25); P.turn('spine_02', (0, 0, 1), 12); P.turn('head', (0, 0, 1), 28); long_ = ID in ('maiden', 'madam'); P.turn('thigh_l', (1, 0, 0), -14 if long_ else -38); P.turn('calf_l', (1, 0, 0), 14 if long_ else 45); P.turn('thigh_r', (1, 0, 0), 10 if long_ else 14)
shot(out(2), (0, 0, .92), -20, 6.6, 105, 2, (260, 420)); shot(out(3), (0, 0, .92), 155, 6.6, 105, 2, (260, 420)); log('done')
