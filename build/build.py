"""Builds one character and saves characters/<id>.blend:  blender -b --python build.py -- hero"""
import sys, os; sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE)
from core import *; from cast import CAST, INFO; from face import *; from hair import make_hair; from wear import *
import pose
def groups(o, W, bones):
    """Vertex weights in 1/64 steps, so that whole lists can be written at once."""
    Q = np.round(np.asarray(W) * 64).astype(int)
    for j in np.nonzero(Q.max(0) > 0)[0]:
        g = o.vertex_groups.new(name=bones[j]); q = Q[:, j]
        for l in np.unique(q[q > 0]): g.add(np.nonzero(q == l)[0].tolist(), l / 64, 'REPLACE')
def rigged(o, rig):
    m = o.modifiers.new('Rig', 'ARMATURE'); m.object = rig; m.use_deform_preserve_volume = True
def keys(o, D, body=None):
    if not any(np.abs(d).max() > 1e-5 for d in D.values()): return
    P = getco(o); o.shape_key_add(name='Basis')
    for a, d in D.items():
        if np.abs(d).max() < 1e-5: continue
        k = o.shape_key_add(name=a); k.slider_min = -.5; k.slider_max = 1.5; k.data.foreach_set('co', (P + d).astype(np.float32).ravel())
        if body: f = k.driver_add('value').driver; f.type = 'SUM'; v = f.variables.new(); v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'KEY'; v.targets[0].id = body.data.shape_keys; v.targets[0].data_path = f'key_blocks["{a}"].value'
def follow(B, SK, o, G, m, rig):
    """Long hair: the guide locks carry the bone weights, and every strand point moves with the same point of its guide."""
    P = G.reshape(-1, 3); n = G.shape[1]; W = weights_near(B, SK, P, ARM + ('head',)); k = ss(B.chin[2] + .01, B.J['neck_01'][2] - .06, P[:, 2])[:, None]; hd = np.zeros_like(W); hd[:, B.bi['head']] = 1; W = hd * (1 - k) + W * k
    c = link(bpy.data.objects.new(o.name + '_cage', bpy.data.meshes.new(o.name + '_cage'))); c.data.vertices.add(len(P)); c.data.vertices.foreach_set('co', P.astype(np.float32).ravel()); c.data.update(); groups(c, W, B.bones); rigged(c, rig); c.hide_render = True; c.display_type = 'BOUNDS'; c.parent = rig; c.hide_select = True
    ci = (np.asarray(m)[:, None] * n + np.arange(n)[None]).ravel(); a = o.data.attributes.new('guide', 'INT', 'POINT'); a.data.foreach_set('value', ci.astype(np.int32)); a = o.data.attributes.new('guide_rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', P[ci].astype(np.float32).ravel())
    t = bpy.data.node_groups.new('FollowGuides', 'GeometryNodeTree'); t.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N_ = t.nodes.new; L = t.links.new; on = lambda s, nm: next(x for x in s if x.name == nm and x.enabled)
    a, b = N_('NodeGroupInput'), N_('NodeGroupOutput'); oi = N_('GeometryNodeObjectInfo'); oi.inputs[0].default_value = c; oi.transform_space = 'RELATIVE'; si = N_('GeometryNodeSampleIndex'); si.data_type = 'FLOAT_VECTOR'; si.domain = 'POINT'; ps = N_('GeometryNodeInputPosition'); sp = N_('GeometryNodeSetPosition'); gi, gr = N_('GeometryNodeInputNamedAttribute'), N_('GeometryNodeInputNamedAttribute'); gi.data_type = 'INT'; gi.inputs[0].default_value = 'guide'; gr.data_type = 'FLOAT_VECTOR'; gr.inputs[0].default_value = 'guide_rest'; vm = N_('ShaderNodeVectorMath'); vm.operation = 'SUBTRACT'
    L(a.outputs[0], sp.inputs['Geometry']); L(oi.outputs['Geometry'], si.inputs['Geometry']); L(ps.outputs[0], on(si.inputs, 'Value')); L(on(gi.outputs, 'Attribute'), si.inputs['Index']); L(on(si.outputs, 'Value'), vm.inputs[0]); L(on(gr.outputs, 'Attribute'), vm.inputs[1]); L(vm.outputs[0], sp.inputs['Offset']); L(sp.outputs[0], b.inputs[0]); g = o.modifiers.new('Follow', 'NODES'); g.node_group = t
def main(ID):
    C = CAST[ID]; clear(); S = bpy.context.scene; col = bpy.data.collections.new(ID); S.collection.children.link(col); COL[0] = col; B = make_body(C); SK = Skin(B); rig = B.rig; D = Dress(B, SK, C); OUTFITS[ID](D); log('dressed')
    [c.objects.unlink(rig) for c in list(rig.users_collection)]; col.objects.link(rig); rig.name = ID + '_rig'; rig.data.name = ID + '_rig'; rig.show_in_front = True; active(rig); bpy.ops.object.mode_set(mode='EDIT')
    for s in 'lr': e = rig.data.edit_bones.new('eye_' + s); e.head = Vector(B.eye[s]); e.tail = Vector(B.eye[s] + [0, -.05, 0]); e.parent = rig.data.edit_bones['head']; e.roll = 0
    bpy.ops.object.mode_set(mode='OBJECT'); B.extra_w = getattr(B, 'extra_w', {}); B.extra_keys = getattr(B, 'extra_keys', {}); ew = {}
    masks = skin_masks(B, C.get('skinx', {}).get('blush')); hairs, SC, hm = make_hair(B, C, ID, D.colliders); log('hair'); used, F = subset(B, B.body & ~D.hide); body = mesh('body', B.P[used], F, None); attrv(body, 'rest', B.P[used])
    for k, v in masks.items(): attrf(body, k, v[used])
    attrf(body, 'scalp', (hm(SC.loc(B.P)) * (B.P[:, 2] > B.chin[2]))[used]); attrf(body, 'stubble', np.zeros(len(used))); body.data.materials.append(skin_material(B, C)); groups(body, B.W[used], B.bones); keys(body, {a: d[used] for a, d in B.D.items()}); rigged(body, rig); m = body.modifiers.new('Smooth', 'SUBSURF'); m.levels = 1; m.render_levels = 2
    eyes = make_eyes(B, C); make_brows(B, SK, C); make_lashes(B, SK, C); make_beard(B, SK, C)
    for nm, gs, c in (('teeth', ('helper-upper-teeth', 'helper-lower-teeth'), flat('Teeth', '#e9dfcf', .3)), ('tongue', ('helper-tongue',), flat('Tongue', '#a3463f', .45))):
        mk = np.any([B.G[g] for g in gs if g in B.G], 0)
        if mk.any(): u, f = subset(B, mk); tc = B.P[u].mean(0); tk = C.get('teeth', .80); sh_ = lambda q: tc + (q - tc) * (tk, tk + .08, 1) + (0, .0035 + (.80 - tk) * .02 + C.get('teethback', 0), 0); o = mesh(nm, sh_(B.P[u]), f, c); w = np.zeros((len(u), len(B.bones))); w[:, B.bi['head']] = 1; B.extra_w[o.name] = w; B.extra_keys[o.name] = {a: d[u] for a, d in B.D.items()}
    if ID == 'maiden':
        fs = C.get('flower', -1); c = SC.c + np.array([fs * SC.rx * 1.23, -SC.ry * .30, SC.U * .40]); n = np.array([fs * .78, -.62, .08]); v, f, t = plumeria(c, n, .040); pm = N('Plumeria'); a = pm.attr('t'); pm.put('Base Color', pm.mix(pm.ramp(a, .10, .62, smooth=True), lin('#f2b01e'), lin('#fffaf0'))); pm.set(Roughness=.5, Subsurface_Weight=.25, Subsurface_Scale=.004); o = mesh('plumeria', v, f, pm.m); attrf(o, 't', t); w = np.zeros((len(v), len(B.bones))); w[:, B.bi['head']] = 1; finish(B, o, w, thick=.0009, sub=1)
    bones = B.bones
    for o in list(col.objects):
        if o.type == 'MESH' and o.name in B.extra_w: groups(o, B.extra_w[o.name], bones); keys(o, B.extra_keys.get(o.name, {}), body); rigged(o, rig)
        if o in eyes: g = o.vertex_groups.new(name=o['bone']); g.add(range(len(o.data.vertices)), 1, 'REPLACE'); rigged(o, rig)
        if o.type == 'MESH' and o.get('sub', 0): m = o.modifiers.new('Smooth', 'SUBSURF'); m.levels = 0; m.render_levels = int(o['sub'])
        if o.type == 'MESH' and o.get('thick', 0) > 0: m = o.modifiers.new('Thickness', 'SOLIDIFY'); m.thickness = o['thick']; m.offset = -1
    for i, h in enumerate(hairs):
        if ID == 'maiden' and i == 0: follow(B, SK, h, *SC.guides, rig)
        else: h.parent = rig; h.parent_type = 'BONE'; h.parent_bone = 'head'; bn = rig.data.bones['head']; h.matrix_parent_inverse = (rig.matrix_world @ bn.matrix_local @ Matrix.Translation((0, bn.length, 0))).inverted()
    for o in list(col.objects):
        if o is not rig and o.parent is None: o.parent = rig
        if o is not rig and not o.name.startswith(ID): o.name = f'{ID}_{o.name}'
        for k in ('_', 'bone', 'thick', 'sub'):
            if k in o: del o[k]
    for h in [B.H]: bpy.data.objects.remove(h)
    rig['character'] = INFO[ID]; vis = {o: o.hide_viewport for o in col.objects if o is not rig}; [setattr(o, 'hide_viewport', True) for o in vis]; pose.actions(rig, body, ID, B); [setattr(o, 'hide_viewport', v) for o, v in vis.items()]; log('posed'); col.asset_mark(); col.asset_data.description = INFO[ID]
    S.render.engine = 'CYCLES'; S.render.fps = 30; S.unit_settings.system = 'METRIC'; bpy.ops.outliner.orphans_purge(do_recursive=True) if bpy.context.area else bpy.data.orphans_purge(do_recursive=True)
    out = os.path.join(HERE, '..', 'characters'); os.makedirs(out, exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, ID + '.blend')), compress=True); log('saved', ID, len(col.objects), 'objects')
if __name__ == '__main__': main(sys.argv[-1])
