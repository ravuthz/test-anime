from core import *
def setup(S, B, samples=48, w=500, h=640, gpu=True, backdrop=True):
    S.render.engine = 'CYCLES'; cy = S.cycles; cy.samples = samples; cy.use_denoising = True; cy.use_adaptive_sampling = True; cy.max_bounces = 6; cy.transparent_max_bounces = 24
    if gpu:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
        for d in p.devices: d.use = d.type == 'OPTIX'
        cy.device = 'GPU'
    else: cy.device = 'CPU'; S.render.threads_mode = 'FIXED'; S.render.threads = 20
    S.render.resolution_x = w; S.render.resolution_y = h; S.render.image_settings.file_format = 'PNG'; S.view_settings.view_transform = 'AgX'
    try: S.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    S.render.use_persistent_data = True; wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; bg = next(n for n in wd.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.36, .38, .42, 1); bg.inputs[1].default_value = .48
    sc = S.collection
    def area(n, loc, at, size, power, col):
        l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = col; o = bpy.data.objects.new(n, l); sc.objects.link(o); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = n != 'fill'; return o
    area('key', (-2.2, -3.0, 2.9), (0, 0, 1.2), (1.0, 1.0), 285, (1., .91, .80)); area('fill', (3.0, -2.6, 1.6), (0, 0, 1.0), (2.4, 2.4), 34, (.88, .93, 1.)); area('rim', (1.8, 2.6, 2.7), (0, 0, 1.3), (1.2, 1.8), 48, (1., .84, .68)); area('rim2', (-2.2, 2.4, 2.2), (0, 0, 1.3), (1., 1.8), 36, (.85, .92, 1.))
    if backdrop:
        n = 24; V = []; 
        for i in range(n + 1):
            t = i / n; 
            if t < .4: y, z = -6 + t / .4 * 8, 0
            elif t < .7: a = (t - .4) / .3 * math.pi / 2; y, z = 2 + 2 * math.sin(a), 2 - 2 * math.cos(a)
            else: y, z = 4, 2 + (t - .7) / .3 * 5
            V += [(-9, y, z), (9, y, z)]
        me = bpy.data.meshes.new('bd'); me.from_pydata(V, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]); me.polygons.foreach_set('use_smooth', [True] * n); o = bpy.data.objects.new('backdrop', me); sc.objects.link(o); me.materials.append(flat('Backdrop', (.17, .17, .175), .8))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.objects.link(cam); S.camera = cam; stage = bpy.data.objects.new('stage', None); sc.objects.link(stage)
    for o in list(sc.objects):
        if o.type == 'LIGHT' or o.name == 'backdrop': o.parent = stage
    def shot(path, at, ang, dist, lens, elev=0, res=None):
        a = math.radians(ang); stage.rotation_euler = (0, 0, a); at = Vector(at); cam.location = at + Vector((math.sin(a), -math.cos(a), math.tan(math.radians(elev)))) * dist; cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
        if res: S.render.resolution_x, S.render.resolution_y = res
        S.render.filepath = path; bpy.ops.render.render(write_still=True)
    return shot
