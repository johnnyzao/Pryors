"""Blender 4.5 source of the fixed bridge fittings. No scene or texture import in Unreal."""
import gzip
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
DOCK = HERE.parents[2] / 'Shared/Materials/Dock07'
PLAN = json.loads((HERE/'BridgeLayout.json').read_text(encoding='utf-8'))
SIGNS = (-1, 1)


def surface(slot, family):
    mat = bpy.data.materials.new(slot)
    mat.use_nodes = True
    nodes, wire = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    maps = []
    for i, channel in enumerate(('basecolor', 'normal', 'orm')):
        node = nodes.new('ShaderNodeTexImage')
        node.location = (-1050, 400-350*i)
        node.image = bpy.data.images.load(str(DOCK/family/f'{family}_{channel}.png'))
        if i:
            node.image.colorspace_settings.name = 'Non-Color'
        maps.append(node.outputs[0])
    norm = nodes.new('ShaderNodeNormalMap')
    norm.location = (-360, 40)
    wire(maps[1], norm.inputs['Color'])
    wire(norm.outputs[0], shader.inputs['Normal'])
    split = nodes.new('ShaderNodeSeparateColor')
    split.location = (-730, -330)
    wire(maps[2], split.inputs[0])
    colour, rough = maps[0], split.outputs[1]
    if slot == 'Iron':
        # Match the neutral paint response of M_Bridge_Iron. Its world-space
        # six metre wear modulation remains in the game's existing material.
        grey = nodes.new('ShaderNodeRGBToBW')
        grey.location = (-720, 390)
        wire(colour, grey.inputs[0])
        for i, (src, factor, bias) in enumerate(((grey.outputs[0], 2.15, .025), (rough, .68, .36))):
            tune = nodes.new('ShaderNodeMath')
            tune.operation = 'MULTIPLY_ADD'
            tune.location = (-470, 450-i*820)
            tune.inputs[1].default_value, tune.inputs[2].default_value = factor, bias
            wire(src, tune.inputs[0])
            if not i:
                colour = tune.outputs[0]
            else:
                rough = tune.outputs[0]
    wire(colour, shader.inputs['Base Color'])
    wire(rough, shader.inputs['Roughness'])
    wire(split.outputs[2], shader.inputs['Metallic'])
    return mat


class Part:
    """Build in metres with X pointing out of the attachment face, Y along the deck."""

    def __init__(self, lod):
        self.lod = lod
        self.v, self.f, self.slots = [], [], []

    def solid(self, points, faces, slot='Iron'):
        start = len(self.v)
        self.v.extend(points)
        for f in faces:
            self.f.append(tuple(start+i for i in f))
            self.slots.append(slot)

    def extrusion(self, axis, low, high, outline, slot='Iron'):
        assert high > low
        n = len(outline)
        if sum(x*v-y*u for (x,y),(u,v) in zip(outline, outline[1:]+outline[:1])) < 0:
            outline = outline[::-1]
        vertices = []
        for a in (low, high):
            for u, v in outline:
                p = (a, u, v)
                vertices.append(p[-axis:] + p[:-axis])
        polygons = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        for i in range(n):
            j = (i+1) % n
            polygons.append((i,j,n+j,n+i))
        self.solid(vertices, polygons, slot)

    def box(self, x, y, z, w, d, h, slot='Iron'):
        x0, x1 = x-w/2, x+w/2
        y0, y1 = y-d/2, y+d/2
        self.extrusion(2, z-h/2, z+h/2, [(x0,y0),(x1,y0),(x1,y1),(x0,y1)], slot)

    def rail(self, length, section):
        self.extrusion(1, -length/2, length/2, [(z,x) for x,z in section])

    def plate(self, x, depth, width, z, height, clip, y=0, slot='Iron'):
        a, b = y-width/2, y+width/2
        c, d = z-height/2, z+height/2
        if clip and not self.lod:
            outline = [(a+clip,c),(b-clip,c),(b,c+clip),(b,d-clip),
                       (b-clip,d),(a+clip,d),(a,d-clip),(a,c+clip)]
        else:
            outline = [(a,c),(b,c),(b,d),(a,d)]
        self.extrusion(0, min(x,x+depth), max(x,x+depth), outline, slot)

    def head(self, x, y, z, radius, side=1, slot='Iron'):
        # Shallow, faceted snap head, with its back buried in the contact face.
        n = 8 if radius > .032 else 6
        points = [(x, y+math.cos(math.tau*i/n)*radius, z+math.sin(math.tau*i/n)*radius)
                  for i in range(n)]
        points.append((x+side*radius*.58,y,z))
        faces = [(i,(i+1)%n,n) for i in range(n)]
        self.solid(points, [f[::side] for f in faces], slot)

    def disk(self, x0, x1, radius, slot='Iron'):
        n = (16, 10, 6)[self.lod]
        self.extrusion(0, x0, x1, [(math.cos(i*math.tau/n)*radius,
                                    math.sin(i*math.tau/n)*radius) for i in range(n)], slot)

    def luis_bay(self):
        # The substrate is the entire 320 mm solid parapet, with its top at 1.18.
        # Roll a narrow cap over the existing edge and leave a lip on each side.
        if self.lod < 2:
            self.rail(5.986, [(-.363,1.121),(-.363,1.18),(-.336,1.207),
                              (.016,1.207),(.042,1.181),(.042,1.121)])
            self.box(-.33,0,.172,.074,5.972,.108)
            self.box(.015,0,.013,.082,5.972,.105)
            self.box(.021,0,-.911,.074,5.978,.11)
            for i in (-2,0,2):
                # Raised, overlapping diagonal flats. Keep the centre junction proud.
                for s in SIGNS:
                    a, b = (.213,1.139) if s == 1 else (1.139,.213)
                    x = -.349 if s == 1 else -.341
                    self.extrusion(0,x,-.315,[(i-.965,a-.038),(i+.965,b-.038),
                                               (i+.965,b+.038),(i-.965,a+.038)])
                if not self.lod:
                    self.plate(-.347,-.016,.158,.676,.158,.045,i)
                    self.head(-.363,i,.676,.028,-1)
            if not self.lod:
                self.box(-.324,0,1.067,.048,5.947,.035)
                # Outward-facing webs keep the road slab from reading as bare asphalt.
                for s in SIGNS:
                    self.box(.01, s*1.5,-.443,.055,.113,.89)
                    self.box(-.326,s*1.,.668,.056,.083,.941)
                self.box(.012,0,.972,.048,5.94,.079)
                self.box(.012,0,.303,.048,5.94,.078)
                # Shallow chevron webs on the river side, set between the two
                # flanges. The lower deck pier begins 100 mm outside this face.
                for j in range(6):
                    a,b = (.31,.97) if j%2 else (.97,.31)
                    y = j-3
                    self.extrusion(0,-.008,.026,[(y+.023,a-.039),(y+.977,b-.039),
                                                 (y+.977,b+.039),(y+.023,a+.039)])
        else:
            self.box(-.16,0,1.168,.399,5.986,.078)
            self.box(.016,0,-.911,.074,5.978,.11)

    def luis_tie(self):
        # Folded cover and planted straps on both faces. The pier at Y=120
        # starts 100 mm outside the lower deck so the outer foot stays short.
        self.rail(.224,[(-.389,1.151),(-.389,1.193),(-.358,1.224),
                        (.038,1.224),(.069,1.193),(.069,1.151)])
        self.plate(-.317,-.058,.175,.663,1.094,.023)
        self.box(.019,0,.56,.091,.157,1.231)
        if self.lod < 2:
            self.plate(-.356,-.026,.312,.24,.286,.043)
            self.plate(-.356,-.026,.253,1.054,.211,.034)
            self.extrusion(0,-.006,.068,[(-.176,-.957),(.176,-.957),(.075,-.59),
                                           (.075,-.29),(.178,.038),(-.178,.038),
                                           (-.075,-.29),(-.075,-.59)])
            if not self.lod:
                self.box(-.378,0,.652,.021,.047,.67)
                self.box(.063,0,-.464,.018,.048,.883)
                for s in SIGNS:
                    for z in (.164,.301,1.054):
                        self.head(-.382,s*.085,z,.025,-1)
                    self.head(.068,s*.093,-.873,.03)
                    self.head(.0645,0,.60+s*.361,.038)

    def luis_gusset(self):
        self.plate(-.018,.081,.92,0,.77,.17)
        if self.lod < 2:
            self.plate(.056,.035,.288,0,.681,.052)
            if not self.lod:
                for s in SIGNS:
                    for z in (-.166,0,.166):
                        self.head(.063,.321*s,z,.045)
                    self.head(.091,0,s*.197,.052)

    def walk_joint(self):
        # Width in X is fitted between the kerb and guard without reaching the road.
        # The split and the recessed central strip follow the actual deck grade.
        self.box(0,0,.0005,1,.14,.006)
        self.box(0,0,.0036,.998,.011,.002,'Steel')
        if self.lod < 2:
            for s in SIGNS:
                self.box(0,.044*s,.004,.998,.052,.005)
                if not self.lod:
                    for j in range(-3,4):
                        x,y = j*.143,s*.013
                        self.extrusion(0,x-.034,x+.034,[(y-.005,.003),(y+.005,.003),
                                                       (y,.006)],'Steel')

    def maria_knee(self):
        # The top of the original chord sits at -0.215, below the walk slab.
        self.extrusion(0,-.014,.028,[(-.346,.111),(.346,.111),(.278,-.112),
                                     (.083,-.392),(-.083,-.392),(-.278,-.112)])
        if self.lod < 2:
            self.box(.022,0,.105,.071,.716,.036)
            self.plate(.019,.024,.153,-.149,.421,.024)
            if not self.lod:
                for s in SIGNS:
                    self.head(.028,.228*s,.018,.035)
                for z in (-.237,-.064):
                    self.head(.043,0,z,.029)

    def maria_splice(self):
        self.plate(-.005,.028,.565,0,.094,.018)
        if self.lod < 2:
            self.box(.017,0,-.038,.033,.556,.016)
            if not self.lod:
                for y in (-.215,-.088,.088,.215):
                    self.head(.023,y,.005,.021)

    def maria_buffer(self):
        self.plate(-.009,.045,.36,0,.258,.032)
        self.disk(.033,.081,.099)
        self.disk(.077,.109,.147,'Steel')
        if self.lod < 2:
            self.disk(.027,.051,.126)
            if not self.lod:
                for sy in SIGNS:
                    for sz in SIGNS:
                        self.head(.036,sy*.144,sz*.087,.018)

    def arrabida_vent(self):
        # Shallow folded louvres on the previously bare inner tower faces.
        self.plate(-.009,.024,1.905,0,1.319,.046)
        if self.lod < 2:
            for s in SIGNS:
                self.box(.038,s*.89,0,.066,.081,1.273)
                self.box(.04,0,s*.592,.077,1.82,.065)
            self.box(.051,0,0,.085,.041,1.155)
            n = 11 if not self.lod else 6
            for i in range(n):
                z = (i-(n-1)/2)*1.07/n
                self.rail(1.717,[(.012,z+.046),(.076,z-.034),(.076,z-.055),(.01,z+.022)])
            if not self.lod:
                self.box(.067,0,.654,.161,1.998,.043)
                for s in SIGNS:
                    for z in (-.435,0,.435):
                        self.head(.071,s*.89,z,.022)

    def arrabida_spout(self):
        # A cast hopper, short drop, flange and splash lip. Stop above the soffit.
        self.plate(-.026,.084,.464,-.328,.497,.052)
        self.extrusion(0,.033,.245,[(-.198,-.178),(.198,-.178),(.161,-.407),
                                     (.078,-.515),(-.078,-.515),(-.161,-.407)])
        if self.lod < 2:
            self.box(.122,0,-.193,.302,.448,.068)
            self.box(.146,0,-.643,.15,.154,.296)
            self.box(.144,0,-.768,.195,.195,.059)
            if not self.lod:
                self.box(.252,0,-.272,.031,.334,.036)
                self.box(.13,0,-.602,.245,.21,.048)
                for s in SIGNS:
                    self.head(.273,s*.144,-.194,.024)

    def rail_cuff(self):
        # Paired retaining rings sit either side of the slip sleeve.
        self.rail(.314,[(-.071,-.056),(.071,-.056),(.071,.044),(.049,.064),
                        (-.049,.064),(-.071,.044)])
        if self.lod < 2:
            for s in SIGNS:
                self.box(0,s*.115,.001,.158,.036,.14)
                if not self.lod:
                    self.head(-.079,s*.115,0,.021,-1)
                    self.head(.079,s*.115,0,.021)

    def make(self, name):
        methods = dict(LuisBay=self.luis_bay, LuisTie=self.luis_tie,
                       LuisGusset=self.luis_gusset, WalkJoint=self.walk_joint,
                       MariaKnee=self.maria_knee, MariaSplice=self.maria_splice,
                       MariaBuffer=self.maria_buffer, ArrabidaVent=self.arrabida_vent,
                       ArrabidaSpout=self.arrabida_spout, RailCuff=self.rail_cuff)
        methods[name]()
        obj_name = f'SM_BridgeDetail_{name}_LOD{self.lod}'
        mesh = bpy.data.meshes.new(obj_name)
        mesh.from_pydata(self.v, [], self.f)
        mesh.update()
        assert not mesh.validate(), obj_name
        obj = bpy.data.objects.new(obj_name, mesh)
        collections[self.lod].objects.link(obj)
        # Keep the kit apart in the editable scene without changing any export pivot.
        i = list(PLAN['groups']).index(name)
        obj.location = ((i//5)*3., (i%5)*7., 0)
        obj['module'] = name
        obj['lod'] = self.lod
        slots = sorted(set(self.slots))
        for slot in slots:
            mesh.materials.append(surfaces[slot])
        uv = mesh.uv_layers.new(name='Surface')
        for face, slot in zip(mesh.polygons, self.slots):
            face.material_index = slots.index(slot)
            n = face.normal
            t = Vector((-n.y,n.x,0)).normalized() if abs(n.z)<.999 else Vector((1,0,0))
            b = n.cross(t)
            for idx in face.loop_indices:
                p = mesh.vertices[mesh.loops[idx].vertex_index].co
                uv.data[idx].uv = p.dot(t), p.dot(b)
        return export(mesh)


def export(mesh):
    mesh.calc_loop_triangles()
    buffers = {m.name: [] for m in mesh.materials}
    for tri in mesh.loop_triangles:
        assert tri.area > 1.e-7
        out = buffers[mesh.materials[tri.material_index].name]
        for idx in tri.loops:
            p = mesh.vertices[mesh.loops[idx].vertex_index].co
            u, v = mesh.uv_layers.active.data[idx].uv
            values = (*(q*100 for q in p), *mesh.corner_normals[idx].vector, u, 1-v)
            out.extend(round(x, 6) for x in values)
    return buffers


def generate():
    global collections, surfaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene.unit_settings.system = 'METRIC'
    surfaces = {name: surface(name, base) for name, base in [('Iron','lamp'),('Steel','steel')]}
    collections = []
    for i in range(3):
        coll = bpy.data.collections.new(f'Bridge fittings LOD{i}')
        bpy.context.scene.collection.children.link(coll)
        coll.hide_viewport = coll.hide_render = i > 0
        collections.append(coll)
    meshes = {}
    for key in PLAN['groups']:
        levels = [Part(i).make(key) for i in range(3)]
        assert all(list(level) == list(levels[0]) for level in levels), key
        meshes[key] = levels
        print(key, [sum(len(buf)//24 for buf in level.values()) for level in levels])
    payload = json.dumps(meshes, separators=(',', ':'), allow_nan=False).encode()
    (HERE/'BridgeMeshes.json.gz').write_bytes(gzip.compress(payload, mtime=0))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'BridgeDetail.blend'), compress=True)


if __name__ == '__main__':
    generate()
