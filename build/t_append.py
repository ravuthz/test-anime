import bpy, sys, os; import numpy as np
HERE=os.path.dirname(os.path.realpath(__file__)); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
for ID in ('hero','maiden','friend','elder','madam'):
    with bpy.data.libraries.load(os.path.join(HERE,'..','characters',ID+'.blend')) as (a,b): b.collections=[ID]
    c=b.collections[0]; S.collection.children.link(c); rig=next(o for o in c.objects if o.type=='ARMATURE'); body=next(o for o in c.objects if o.name.startswith(ID+'_body')); sk=body.data.shape_keys
    for o in c.objects: o.hide_viewport = o is not rig and o is not body
    names=sorted(x.name for x in bpy.data.actions if x.name.startswith(ID)); ok='no idle track'
    if rig.animation_data.nla_tracks:
        S.frame_set(1); st=np.array(rig.pose.bones['head'].matrix); S.frame_set(31); still=np.abs(np.array(rig.pose.bones['head'].matrix)-st).max()
        for ob in (rig,sk): ob.animation_data.action=None; ob.animation_data.nla_tracks['idle'].mute=False
        S.frame_set(1); p=np.array(rig.pose.bones['head'].matrix); S.frame_set(31); m=np.abs(np.array(rig.pose.bones['head'].matrix)-p).max(); S.frame_set(34); ok='stance still %.4f, same start %.4f, idle moves %.3f, blink %.2f'%(still,np.abs(p-st).max(),m,sk.key_blocks['blink_L'].value)
    print('LOG',ID,names,ok)
