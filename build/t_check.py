import bpy, sys, os; import numpy as np
HERE=os.path.dirname(os.path.realpath(__file__)); ID=sys.argv[-1]; p=os.path.join(HERE,'..','characters',ID+'.blend'); bpy.ops.wm.open_mainfile(filepath=p); S=bpy.context.scene; rig=bpy.data.objects[ID+'_rig']; body=bpy.data.objects[ID+'_body']; sk=body.data.shape_keys
for o in bpy.data.objects:
    if o.type in ('MESH','CURVES'): o.hide_viewport = o is not body
def use(ob,n): ob.animation_data.action=bpy.data.actions[n]; ob.animation_data.action_slot=bpy.data.actions[n].slots[0]
use(rig,ID+'_idle'); use(sk,ID+'_idle_face'); g=lambda f:(S.frame_set(f),np.array([np.array(b.matrix) for b in rig.pose.bones]),np.array([k.value for k in sk.key_blocks]))[1:]
a,ka=g(1); b,kb=g(121); c,_=g(120); m=[g(f)[0] for f in (31,61,91)]
feet=lambda f:(S.frame_set(f),[rig.pose.bones['foot_'+q].head.copy() for q in 'lr'])[1]; f0=feet(1); slide=max((p-q).length for f in range(1,121,15) for p,q in zip(feet(f),f0))
for o in bpy.data.objects: o.hide_viewport = not (o is body or 'sole' in o.name or 'sandal' in o.name or 'pump' in o.name or 'shoe' in o.name)
low=[]
for a_ in ('_stance','_idle'):
    use(rig,ID+a_); S.frame_set(1); dg=bpy.context.evaluated_depsgraph_get()
    for sg in (1,-1): low.append(min(v.co.z for o in bpy.data.objects if o.type=='MESH' and not o.hide_viewport and o.parent for v in o.evaluated_get(dg).data.vertices if v.co.z<.12 and v.co.x*sg>0))
print('LOG %s feet slide in idle %.4f m, lowest point left/right stance and idle: %s'%(ID,slide,np.round(low,3)))
ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get()); bad=[o.name for o in bpy.data.objects if o.type=='MESH' and not np.isfinite(np.array([v.co for v in o.data.vertices])).all()]
S.frame_set(1); z=min((body.matrix_world@v.co).z for v in ev.data.vertices)
print('LOG %s: %.0f MB | %d bones, %d face shapes | loop: frame 1 vs 121 pose %.5f face %.5f, step 120->1 %.4f | idle motion %.3f | lowest foot point %.3f m | bad coords %s | outside files %s | asset %s'%(ID,os.path.getsize(p)/1e6,len(rig.data.bones),len(sk.key_blocks)-1,np.abs(a-b).max(),np.abs(ka-kb).max(),np.abs(a-c).max(),max(np.abs(a-q).max() for q in m),z,bad,[l.filepath for l in bpy.data.libraries]+[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file],bool(bpy.data.collections[ID].asset_data)))
if ID=='hero': print('LOG shapes',[k.name for k in sk.key_blocks[1:]])
