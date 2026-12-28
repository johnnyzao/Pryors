"""The cave of today and the new one, with the same lamps, cameras and furniture. blender -b -P vista.py -- <antes|depois|jogo> <view,...> [draft]
Places of PryorsCave.cpp; x is Unreal Y and y is Unreal X, in metres. antes: slabs and boxes as in the game. depois: SM_CaveRoom and SM_CaveDoor.
jogo: the new room lit only by its picture, as the material of the game will do it."""
import sys; sys.path.insert(0, __import__('pathlib').Path(__file__).resolve().parents[4].as_posix()+'/output/lobby-01')
from kit import *
import kit
PAGES = 'luzes' in sys.argv; WHO, VIEWS = sys.argv[sys.argv.index('--') + 1:][:2]; DRAFT = 'draft' in sys.argv; EXPO = -.35; pi = math.pi; ME = ROOT + 'output/cave/'
L, R, B, F, H = -5.35, 4.5, -5.75, 4.1, 3.3; D0, D1 = -5.49, -4.25
con = mat('wall', (.115, .135, .155), .82, bump=.5, var=.3); flo = mat('floor', (.135, .142, .148), .62, bump=.35, var=.28, wet=.22); iron = mat('iron', (.05, .07, .085), .45, .7); dark = mat('dark', (.012, .013, .015), .8); ceil = mat('ceil', (.05, .055, .06), .9, bump=.3)
ab = lambda x0, x1, y0, y1, z0, z1, m, bev=.004: box((x0 + x1)/2, (y0 + y1)/2, z0, x1 - x0, y1 - y0, z1 - z0, m, 0, bev)
if WHO == 'antes':
    n = lambda a, b, i: (a + 1.2*i + .005, min(a + 1.2*(i + 1), b) - .005)
    for i in range(9):
        for j in range(9):
            x, y = n(L, R, i), n(B, F, j)
            if x[1] > x[0] and y[1] > y[0]: ab(*x, *y, -.1, 0, flo)
        for k in range(3):
            z = n(0, H, k); x, y = n(L, R, i), n(B, F, i)
            if x[1] > x[0]: ab(*x, F, F + .2, *z, con); ab(*x, B - .2, B, *z, con)
            if y[1] > y[0]: ab(L - .2, L, *y, *z, con)
    for j in range(7):
        for k in range(3): y = n(-4.0, F, j); y[1] > y[0] and ab(R, R + .2, *y, *n(0, H, k), con)
    for y0, y1, z0, z1 in ((B, D0, 0, H), (D1, -4.0, 0, H), (D0, D1, 2.15, H)): ab(R, R + .2, y0, y1, z0, z1, con)
    ab(L - .3, R + .3, B - .3, F + .3, H, H + .1, ceil)
    for y in (-3.0, .84, 3.8): ab(y - .19, y + .19, 3.87, F, 0, H, con)
    for z in (2.665, 2.885): cyl((L + R)/2, 3.96, z, .045, R - L, iron, ry=rad(90))
    for y in (-2.7, 2.15): ab(L, R, y - .1, y + .1, 3.04, H, iron)
    for y0, y1, z0 in ((D0, D0 + .06, 0), (D1 - .06, D1, 0), (D0, D1, 2.09)): ab(R - .04, R + .22, y0, y1, z0, 2.15, iron)
    for i in range(9): ab(R + .3 + i*.28, R + .585 + i*.28, D0, D1, 0, .17*(i + 1), con)
    ab(R + .2, R + .3, D0, D1, -.1, 0, con); ab(R + .2, 7.4, D0 - .2, D0, 0, 4.3, con); ab(R + .2, 7.4, D1, D1 + .2, 0, 4.3, con); ab(7.2, 7.4, D0, D1, 0, 4.3, con); ab(R + .2, 7.4, D0 - .2, D1 + .2, 4.3, 4.4, dark)
    e = D.objects.new('hinge', None); S.collection.objects.link(e); e.location = (4.44, -5.42, 0); e.rotation_euler = (0, 0, rad(28)); orange, rib = mat('door', (.28, .085, .03), .5, .3, bump=.25, scale=9), mat('rib', (.19, .056, .02), .5, .3)
    leaf = lambda x, y, z, sx, sy, sz, m: setattr(ab((y - sy/2)/100, (y + sy/2)/100, (x - sx/2)/100, (x + sx/2)/100, (z - sz/2)/100, (z + sz/2)/100, m), 'parent', e); leaf(55, 0, 105, 109, 5, 206, orange)
    for z in (14, 104, 196): leaf(55, -3.2, z, 103, 2.4, 9, rib)
    for x in (7, 103): leaf(x, -3.2, 105, 9, 2.4, 190, rib)
    leaf(94, -6.5, 118, 5, 8, 18, iron); leaf(87, -10, 118, 19, 2.6, 3.4, iron)
else:
    lod = next((a[3] for a in sys.argv if a.startswith('lod')), '0'); room = put(ME + f'sala/SM_CaveRoom_LOD{lod}.glb', 0, 0, rz=rad(-90)); put(ME + f'porta/SM_CaveDoor_LOD{lod}.glb', 4.44, -4.25, rz=rad(-90 - 208))
for c in (KIT if WHO != 'antes' else {}):
    for o in KIT[c].objects:
        for m in o.data.materials if o.type == 'MESH' else (): m.use_backface_culling = False
if WHO == 'jogo':
    for f, C in KIT.items():
        if 'CaveRoom' not in f: continue
        o = next(q for q in C.objects if q.type == 'MESH'); m = o.data.materials[0]; q = m.node_tree; p = q.nodes['Principled BSDF']; b = p.inputs['Base Color'].links[0].from_socket; i = q.nodes.new('ShaderNodeTexImage'); i.image = D.images.load(ME + ('sala/T_CaveRoomLight.png' if PAGES else 'sala/maps/v2_light.png')); u = q.nodes.new('ShaderNodeUVMap'); u.uv_map = o.data.uv_layers[1].name; x = q.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; e = q.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = 1.6
        for a, c in ((u.outputs[0], i.inputs[0]), (b, x.inputs[6]), (i.outputs[0], x.inputs[7]), (x.outputs[2], e.inputs[0]), (e.outputs[0], q.nodes['Material Output'].inputs[0])): q.links.new(a, c)
print('SHELL', len([o for o in S.objects if o.type == 'MESH']))
# furniture of today, the same in both
T = A + 'Equipment/CashTable/SM_CashTable.glb'; K = A + 'Equipment/CashTable/SM_CashBrick.glb'; DU = A + 'Equipment/Backpacks/Duffel/Drop/Duffel_Drop.glb'; TZ = .78
NEW = WHO in ('novo', 'jogo')
def sheet(fam, folder):
    M = D.materials.new('M_' + fam); M.use_nodes = True; t = M.node_tree; p = t.nodes['Principled BSDF']; I_ = []
    for tag in ('BaseColor', 'Normal', 'ORM'): x = t.nodes.new('ShaderNodeTexImage'); x.image = D.images.load(f'{ME}{folder}/T_{fam}_{tag}.png'); x.image.colorspace_settings.name = 'sRGB' if tag == 'BaseColor' else 'Non-Color'; I_.append(x)
    ao, mu = t.nodes.new('ShaderNodeSeparateColor'), t.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = .7; g = t.nodes.new('ShaderNodeNormalMap'); c = t.nodes.new('ShaderNodeCombineColor')
    for a, b in ((I_[2].outputs[0], ao.inputs[0]), (I_[0].outputs[0], mu.inputs[6]), (ao.outputs[0], c.inputs[0]), (ao.outputs[0], c.inputs[1]), (ao.outputs[0], c.inputs[2]), (c.outputs[0], mu.inputs[7]), (mu.outputs[2], p.inputs['Base Color']), (ao.outputs[1], p.inputs['Roughness']), (ao.outputs[2], p.inputs['Metallic']), (I_[1].outputs[0], g.inputs['Color']), (g.outputs[0], p.inputs['Normal'])): t.links.new(a, b)
    if PAGES and fam == 'CaveHome':
        n = t.nodes.new; u = n('ShaderNodeUVMap'); q = n('ShaderNodeSeparateXYZ'); t.links.new(u.outputs[0], q.inputs[0]); last = None
        for axis, mid in ((0, 1690/2048), (1, 1 - 670/2048)):
            c = n('ShaderNodeMath'); c.operation = 'COMPARE'; c.inputs[1].default_value = mid; c.inputs[2].default_value = 23/2048; t.links.new(q.outputs[axis], c.inputs[0])
            if last: k = n('ShaderNodeMath'); k.operation = 'MULTIPLY'; t.links.new(last.outputs[0], k.inputs[0]); t.links.new(c.outputs[0], k.inputs[1]); last = k
            else: last = c
        g2 = n('ShaderNodeMath'); g2.operation = 'MULTIPLY'; g2.inputs[1].default_value = .55; t.links.new(last.outputs[0], g2.inputs[0]); t.links.new(g2.outputs[0], p.inputs['Emission Strength']); p.inputs['Emission Color'].default_value = (1, .62, .32, 1)
    return M
# name: Unreal X, Y, Z, yaw
HOME = [('CaveBed', -572, -140, 0, 0), ('CaveNight', -570, -274, 0, 0), ('CaveSafe', -571, 15, 0, 0), ('CaveCrate', -508, 262, 0, 14), ('CaveBoard', -574.5, -26, 158, 0), ('CaveCoat', -574.5, -176, 172, 0), ('CaveBucket', -553, 178, 0, 25), ('CaveHose', -572, 92, 0, 0), ('CaveMat', -487, 398, 0, 90), ('CaveBoots', -392, 425, 0, -80), ('CaveFridge', -570, -485, 0, 0),
        ('CaveSofa', -48, -531, 0, 90), ('CavePallets', -48, -362, 0, 90), ('CaveTable', -48, -362, 33, 90), ('CaveRug', -40, -222, 0, 0), ('CaveLockers', 108, -532, 0, 90), ('CaveWardrobe', 236, -532, 0, 90), ('CaveMap', -48, -534, 176, 90), ('CaveClock', 86, -534, 238, 90), ('CaveFloorLamp', -186, -505, 0, 40), ('CaveRadiator', -290, -535, 0, 90)]
WORK = [('CaveBench', 345, -170, 0, 180), ('CaveBench', 345, -14, 0, 180), ('CaveBench', 215, 414, 0, -90), ('CaveBench', -60, 414, 0, -90), ('CaveBenchLow', 135, 168, 0, 180), ('CaveVice', 336, -232, 78, 180), ('CavePencils', 352, 34, 78, 180), ('CaveTools', 409.5, -20, 152, 180), ('CaveShelf', 409, 230, 0, 180), ('CaveStool', 283, -140, 0, 25), ('CaveBin', 345, -272, 0, 0), ('CaveReel', 345, 86, 0, 200), ('CaveTrolley', -425, -498, 0, 90)]
if NEW:
    for L_, fam, folder in ((HOME, 'CaveHome', 'viver'), (WORK, 'CaveWork', 'trabalho')):
        M_ = sheet(fam, folder)
        for n_, X, Y, Z, w_ in L_: put(ME + f'{folder}/SM_{n_}_LOD{lod}.glb', Y/100, X/100, Z/100, rz=rad(-90 - w_), fix=M_)
    lamp('SPOT', (-5.05 + .17, -1.64, 1.38), (-4.6, -1.0, .2), (1, .66, .36), 26, .06, angle=130); lamp('SPOT', (-2.54, -5.50, .80), (-2.0, -5.62, .5), (1, .66, .36), 14, .04, angle=140)
if not NEW:
    for x, y, r in ((-.14, 3.45, 0), (-1.70, 3.45, 0), (1.68, 1.35, 0), (4.14, 2.15, 90), (4.14, -.6, 90)): put(T, x, y, rz=rad(r))
def dim(M, k):
    t = M.node_tree; p = t.nodes['Principled BSDF']; q = p.inputs['Base Color'].links[0].from_socket; v = t.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs['Scale'].default_value = k; t.links.new(q, v.inputs[0]); t.links.new(v.outputs[0], p.inputs['Base Color']); return M
bpy.ops.mesh.primitive_plane_add(size=1, location=(-1.70, 3.45, TZ + .006), rotation=(0, 0, rad(-3))); bpy.context.object.scale = (.8, .4, 1); bpy.context.object.data.materials.append(dim(pic('map', MB + 'T_MapPaper.png', .9), .42))
ph, hs, dk = pic('phone', MB + 'Phone/T_Phone.png', .45), pic('hand', MB + 'Phone/T_PhoneHandset.png', .45), pic('desk', MB + 'Phone/T_PhoneDesk.png', .8)
for n_, m in (('Body', ph), ('Key', ph), ('Lamp', ph), ('Cord', hs), ('Desk', dk)): put(MB + f'Phone/fbx/SM_Phone{n_}.fbx', .12, 3.40, TZ, fix=m)
put(MB + 'Phone/fbx/SM_PhoneHandset.fbx', .005, 3.40, TZ + .085, fix=hs)
for x, y, n_ in ((-.84, 3.38, 3), (-.66, 3.38, 5), (-.48, 3.40, 2)):
    for k in range(n_): put(K, x, y, TZ + k*.086, rz=rad(84 + k*5))
bo, th, gs = pic('boards', MB + 'Shelf/T_ShelfBoards.png', .7), pic('things', MB + 'Shelf/T_ShelfThings.png', .5), pic('guild', MB + 'Guild/T_GuildSkin.png', .5); turn = rad(-90)
put(MB + 'Shelf/fbx/SM_ShelfBoards.fbx', R, -2.5, .72, rz=turn, fix=bo)
for n_, x, z in (('Lighthouse', -.62, 2.251), ('Camera', -.12, 2.11), ('Necklace', .42, 2.181), ('Bottle', -.75, 1.739), ('Coins', -.3, 1.623), ('Gold', .1, 1.618), ('Crown', .55, 1.692)): put(MB + f'Shelf/fbx/SM_Shelf{n_}.fbx', R - .17, -2.5 - x, z + .02, rz=turn, fix=th)
PX = -1.70; put(MB + 'Settings/fbx/SM_PanelBody.fbx', PX, F - .005, 1.42, fix=gs); put(MB + 'Settings/fbx/SM_PanelLid.fbx', PX + .402, F - .036, 1.42, rz=pi, fix=gs); put(MB + 'Settings/fbx/SM_PanelLatch.fbx', PX - .368, F - .036, 1.42, rz=pi, fix=gs)
put(MB + 'Guild/fbx/SM_GuildBody.fbx', -4.0, F - .005, 1.35, fix=gs); put(MB + 'Guild/fbx/SM_GuildDoor.fbx', -4.0, F - .1015, 1.35, rz=pi, fix=gs)
if not NEW: put(A + 'Environments/Farm/Meshes/SM_ShelfPlus.glb', 2.30, 3.65)
for x, z, r in () if NEW else ((1.80, 1.37, 5), (2.45, .53, 8)): put(DU, x, 3.62, z, rz=rad(r))
for i, (x, y, n_) in enumerate(((1.46, 1.25, 3), (1.63, 1.26, 2), (1.42, 1.43, 5), (1.60, 1.44, 4), (1.78, 1.45, 2))):
    for k in range(n_): put(K, x, y, TZ + k*.086, rz=rad(84 + (i*7 + k*5) % 13))
if not NEW: inn('Wardrobe', -4.99, 2.35, rz=pi); inn('Locker', -5.05, 1.35, rz=pi); inn('Locker', -5.05, .82, rz=pi); inn('Sofa', -4.73, -.48, rz=pi); inn('Fridge', -4.85, -5.3, rz=rad(-90)); inn('Bed', -1.4, -5.13); inn('SmallSafe', .15, -5.33, rz=rad(90)); inn('WoodCrate', 2.65, -5.0, rz=rad(20))
if not NEW: box(-3.65, -.48, 0, .55, .9, .36, mat('crate', (.12, .075, .04), .7, bump=.6, scale=20), 0, .01); put(DU, .62, 3.0, 0, rz=rad(64)); put(DU, .92, -5.25, 0, rz=rad(20))
if not NEW: bpy.ops.mesh.primitive_plane_add(size=1, location=(-1.2, -.4, .004)); bpy.context.object.scale = (4.3, 2.7, 1); bpy.context.object.data.materials.append(mat('rug', (.055, .016, .016), .95, bump=.8, scale=40, var=.35))
sk, fi = pic('store', MB + 'Store/T_StoreSkin.png', .55), pic('file', MB + 'File/T_File.png', .85)
for n_, z in (('Case', .783), ('Lid', .898)): put(MB + f'Store/fbx/SM_Store{n_}.fbx', 4.27, 2.15, z, rz=rad(-92.2), fix=sk)
for n_ in ('Back', 'Cover'): put(MB + f'File/fbx/SM_File{n_}.fbx', 4.10, -.60, .7805, rz=rad(-92.5), fix=fi)
sig = mat('exit', (1, .42, .12), e=7); box(R - .05, -4.87, 2.32, .1, .7, .28, mat('signbox', (.03, .03, .03), .5)); text('EXIT', R - .11, -4.87, 2.46, .18, sig, rz=rad(-90))
for i in D.images:
    if 'Basement' in i.filepath: i.alpha_mode = 'CHANNEL_PACKED'
t = th.node_tree; t.links.new(next(q for q in t.nodes if q.type == 'TEX_IMAGE').outputs['Alpha'], t.nodes['Principled BSDF'].inputs['Metallic']); t.nodes['Principled BSDF'].inputs['Roughness'].default_value = .38
# lamps, the same in both: energies of the picture approved on 2026-12-25
world((.05, .07, .10), .12); cool, warm = (.62, .83, 1), (1, .66, .36)
for x, y, p in ((2.5, -4.2, 78), (-3.3, -4.0, 78)): lamp('AREA', (x, y, 3.0), (x, y, 0), cool, p, .5)
def hang(x, y, z, p):
    if NEW: put(ME + f'viver/SM_CavePendant_LOD{lod}.glb', x, y, z, fix=D.materials['M_CaveHome']); bpy.ops.mesh.primitive_uv_sphere_add(radius=.031, location=(x, y, z - .012), segments=16, ring_count=8); bpy.context.object.data.materials.append(mat('lit', (1, .70, .38), e=9)); bpy.context.object.visible_diffuse = bpy.context.object.visible_glossy = bpy.context.object.visible_shadow = False; lamp('SPOT', (x, y, z - .06), (x, y, 0), warm, p, .05, angle=125, blend=.6); return
    cyl(x, y, (z + H)/2, .006, H - z, dark); bpy.ops.mesh.primitive_cone_add(radius1=.2, radius2=.05, depth=.17, location=(x, y, z + .05), end_fill_type='NOTHING'); bpy.context.object.data.materials.append(mat('shade', (.03, .075, .065), .35, .4)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.04, location=(x, y, z)); bpy.context.object.data.materials.append(mat('bulb', (1, .72, .42), e=40)); lamp('SPOT', (x, y, z - .06), (x, y, 0), warm, p, .05, angle=125, blend=.6)
hang(.15, 3.3, 2.35, 240); hang(-1.6, 3.3, 2.35, 210); hang(1.95, .9, 2.05, 210); hang(-3.65, -.48, 2.1, 230)
lamp('AREA', (-4.4, -4.4, 2.95), (1.5, 1.5, .8), (.48, .68, 1), 70, 1.2); lamp('SPOT', (.6, -1.2, 2.98), (4.5, -3.2, 1.2), (.6, .8, 1), 110, .15, angle=80)
if not PAGES: lamp('SPOT', (-1.7, 2.35, 3.0), (-1.7, F, 1.6), (1, .74, .48), 150, .05, angle=40, blend=.7); lamp('SPOT', (-3.3, 2.0, 3.0), (-4.0, F, 1.5), (1, .74, .48), 170, .05, angle=44, blend=.7); lamp('SPOT', (2.35, -1.7, 3.0), (R, -2.4, 1.6), (1, .74, .48), 190, .05, angle=60, blend=.7); lamp('SPOT', (-2.65, 1.2, 3.02), (-5.05, 1.85, 1.0), (1, .70, .42), 260, .08, angle=62)
else:
    from mathutils import Vector as V3
    sys.path.insert(0, ME); from candeeiros import LAMPS, TONE
    for n_, (q_, p, t_, k_, h_) in LAMPS.items():
        yaw = -90 if n_ == 'file' else math.degrees(math.atan2(t_[1] - p[1], t_[0] - p[0])); at_ = (450, p[0]) if n_ == 'file' else (p[1], p[0])
        put(ME + f'viver/SM_{q_}_LOD{lod}.glb', at_[0]/100, at_[1]/100, p[2]/100, rz=rad(-90 - yaw), fix=D.materials['M_CaveHome'])
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.031, location=(p[1]/100, p[0]/100, p[2]/100), segments=16, ring_count=8); bpy.context.object.data.materials.append(mat('lit', (1, .70, .38), e=9)); bpy.context.object.visible_diffuse = bpy.context.object.visible_glossy = bpy.context.object.visible_shadow = False
        d_ = (V3(t_) - V3(p)).normalized()*6 + V3(p); lamp('SPOT', (d_.y/100, d_.x/100, d_.z/100), (t_[1]/100, t_[0]/100, t_[2]/100), TONE, 667*k_, .04, angle=2*h_, blend=.75)
lamp('AREA', (6.4, -4.87, 4.1), (3.5, -4.87, .2), (1, .62, .32), 380, .6); lamp('AREA', (R - .2, -4.87, 2.3), (R - 1.4, -4.87, .5), (1, .42, .12), 14, .4)
V = {'1': ((3.72, -.86, 1.78), (4.36, -1.36, 1.95), 44), '2': ((-3.75, 2.25, 2.2), (-4.62, 1.72, 2.56), 50), 'u': ((-2.3, -.3, 1.75), (4.5, .05, 1.62), 74), 'w': ((-.6, -.6, 1.75), (3.2, -3.4, 1.9), 74), 'x': ((-1.5, .9, 1.75), (-3.3, 4.1, 1.95), 84), 'y': ((-.2, .1, 1.75), (3.6, 1.75, 1.75), 66), 'z': ((-.9, -.9, 1.75), (-5.2, 1.7, 1.75), 74), 'p': ((.55, .05, 1.85), (4.5, -.12, 1.32), 80), 'q': ((2.3, -.35, 1.7), (4.4, -.75, 1.35), 60), 'r': ((.7, 2.75, 1.75), (4.2, 1.45, 1.62), 76), 's': ((1.6, -1.9, 1.7), (4.4, -2.0, 1.5), 70), 't': ((-2.6, 1.2, 1.7), (-2.7, 4.1, 1.6), 84), 'a': ((-.15, -2.95, 1.80), (.15, 3.2, 1.22), 70), 'b': ((-.1, -3.9, 1.80), (4.5, -4.2, 1.30), 70), 'c': ((1.9, -2.7, 1.80), (-5.1, .75, 1.12), 70), 'd': ((-.4, .5, 1.75), (1.4, -5.75, 1.45), 74), 'e': ((2.7, -2.1, 1.65), (4.0, -4.25, 1.15), 62), 'f': ((1.0, -3.4, 1.6), (1.6, -5.75, 1.45), 60), 'g': ((-1.5, -2.2, 1.7), (.3, 2.6, 3.2), 72), 'i': ((-3.9, -3.0, 1.75), (-1.75, -5.6, .62), 56), 'j': ((-2.9, -2.2, 1.6), (-4.9, -.5, .55), 52), 'k': ((-.6, 1.7, 1.55), (-.7, 3.9, 1.0), 60), 'l': ((1.2, 1.7, 1.5), (2.4, 4.0, 1.05), 62), 'm': ((1.0, -3.6, 1.3), (1.0, -5.75, .85), 58), 'n': ((-3.2, .8, 1.6), (-5.3, 1.7, 1.35), 62), 'o': ((-3.0, -3.4, 1.6), (-5.3, -4.4, .7), 62), 'h': ((2.6, 1.9, 1.65), (.5, 4.1, 1.75), 62)}
for v in VIEWS.split(','): at, to, fov = V[v]; camera(at, to, fov); render('x', *((960, 540, 32) if DRAFT else (1600, 900, 128)), expo=EXPO) if 0 else None; kit.HERE = ME + 'vistas/'; kit.render(f'{"luz" if PAGES else "hoje"}-{v}', *((960, 540, 32) if DRAFT else (1600, 900, 128)), expo=EXPO)
