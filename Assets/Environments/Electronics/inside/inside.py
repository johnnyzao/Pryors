"""Site 29 fixtures. Call build() from the enclosing Blender 4.5 scene, in metres."""
from pathlib import Path
import json
import math
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
ENV = ROOT / 'Assets/Environments'
PROPS = ENV / 'Interiors'
STEEL = ENV / 'Shared/SteelProps'
AREAS = json.loads((STEEL / 'regions.json').read_text())
COLLISIONS = []
# XYZ in shop metres. Each native cabinet also has the angle of its open face.
CASES = {'pc': (-11.45,-6.50,0,90), 'ph': (11.45,0,0,-90)}
LIGHTS = {'sales': (-4.59,1.647,1.445), 'repair': (-6.039,11.96,1.155)}
SERVER = (-11.30,9.40,0,90)


def pose(x, y, z, yaw):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')


def pbr(name, directory, prefix, suffixes=('BaseColor', 'Normal', 'ORM')):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    link = tree.links.new
    shader = tree.nodes.get('Principled BSDF')
    for i, suffix in enumerate(suffixes):
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(directory / (prefix + '_' + suffix + '.png')), check_existing=True)
        tex.image.colorspace_settings.name = 'Non-Color' if i else 'sRGB'
        tex.location = (-930, 390 - i * 320)
        if i == 0:
            link(tex.outputs[0], shader.inputs['Base Color'])
        if i == 1:
            normal = tree.nodes.new('ShaderNodeNormalMap')
            normal.location = (-590, 45)
            link(tex.outputs[0], normal.inputs['Color'])
            link(normal.outputs[0], shader.inputs['Normal'])
        if i == 2:
            sep = tree.nodes.new('ShaderNodeSeparateColor')
            sep.location = (-590, -260)
            link(tex.outputs[0], sep.inputs[0])
            link(sep.outputs[1], shader.inputs['Roughness'])
            link(sep.outputs[2], shader.inputs['Metallic'])
    return mat


class Panels:
    """One indexed mesh per fixture, using regions from the existing SteelProps sheet."""
    def __init__(self):
        self.verts, self.faces, self.uv = [], [], []

    def box(self, center, size, finish, front=None):
        # All six polygons share the same eight vertices. A face can have a separate trim region.
        n = len(self.verts)
        for i in range(8):
            self.verts.append(tuple(c + s * (0.5 if i & (1 << j) else -0.5)
                                    for j, (c, s) in enumerate(zip(center, size))))
        for face, indices in enumerate([(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5),
                                        (2, 0, 4, 6), (4, 5, 7, 6), (2, 3, 1, 0)]):
            self.faces.append(tuple(n + i for i in indices))
            u, v, w, h = AREAS[(front if not face and front else finish)]
            corners = [(0,1), (1,1), (1,0), (0,0)]
            if w > 3 * h and size[2] > max(size[:2]) and face < 4:
                corners = corners[1:] + corners[:1]
            self.uv.extend(((u + 1 + a*(w-2))/1024, 1 - (v + 1 + b*(h-2))/1024)
                           for a,b in corners)

    def finish(self, scene, name, transform, material=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        layer = mesh.uv_layers.new(name='UVMap')
        for loop, uv in zip(layer.data, self.uv):
            loop.uv = uv
        mesh.materials.append(material or scene.mats['M_SteelProps'])
        return scene.link(name, mesh, transform)


class Fixtures:
    def __init__(self, stock):
        self.stock = stock
        self.models, self.mats = {}, {}
        self.collection = bpy.data.collections.new('Retail fixtures')
        bpy.context.scene.collection.children.link(self.collection)
        self.assets = {}

    def link(self, name, mesh, transform):
        obj = bpy.data.objects.new(name, mesh)
        self.collection.objects.link(obj)
        obj.matrix_world = transform
        return obj

    def source(self, kind):
        if kind in self.models:
            return self.models[kind]
        folder = PROPS / kind / 'final'
        if kind == 'Camera':
            with bpy.data.libraries.load(str(folder / 'Camera.blend')) as (_, dst):
                dst.objects = ['SM_Camera_Body_LOD1']
            parts = dst.objects
        else:
            if not folder.exists():
                folder = ENV / 'Homes/pieces' / kind
            path = folder / ('SM_' + kind + '_LOD0.glb')
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(path), import_pack_images=True)
            parts = sorted(set(bpy.data.objects) - before, key=lambda o: o.name)
        data = []
        for o in parts:
            mesh = o.data
            assert o.type == 'MESH', o
            for idx, mat in enumerate(mesh.materials):
                key = mat.name.split('.')[0]
                if key == 'M_HomeKitchen' and key not in self.mats:
                    self.mats[key] = pbr(key + '_PBR', ENV / 'Homes/sheets', 'T_HomeKitchen')
                if key not in self.mats:
                    self.mats[key] = mat
                mesh.materials[idx] = self.mats[key]
                if not mat.users:
                    bpy.data.materials.remove(mat)
            part = o.name.replace('SM_' + kind + '_', '').split('_LOD')[0]
            if kind == 'JewelryCounter' and part in ('Glass', 'Slider'):
                mesh.materials[0] = self.mats['M_ShopGlass']
            data.append((part, mesh, o.matrix_basis.copy()))
            bpy.data.objects.remove(o, do_unlink=True)
        self.models[kind] = data
        return data

    def furniture(self, name, kind, x, y, angle, z=0):
        # Project furniture faces local -X. The product kit and shop frame face -Y.
        t = pose(x, y, z, angle)
        points = []
        for part, mesh, local in self.source(kind):
            xf = t @ pose(0,0,0,90) @ local
            obj = self.link(name + '_' + part, mesh, xf)
            if kind == 'GlassCase' or name == 'SalesRegister':
                obj['native_case'] = True
            elif z == 0:
                points.extend(xf @ v.co for v in mesh.vertices)
        if points:
            COLLISIONS.append(tuple(round(f(p[i] for p in points), 5)
                                    for f in (min,max) for i in range(3)))
        self.assets[name] = (kind, x, y, z, angle)
        return t

    def goods(self, label, frame, kind, x, y, z, yaw=0, lod=0):
        loc = frame @ Vector((x, y, z))
        angle = math.degrees(frame.to_euler().z) + yaw
        if kind == 'tv':
            obj = self.television(loc, angle)
        else:
            obj = self.stock.place(kind, *loc, angle, lod=lod)
        obj.name = label + '_' + kind
        obj['goods'] = kind
        obj['display'] = label
        obj['front'] = round(math.degrees(frame.to_euler().z)) % 360
        if obj['front'] == 270:
            obj['front'] = -90
        if self.collection not in obj.users_collection:
            self.collection.objects.link(obj)
            for c in list(obj.users_collection):
                if c != self.collection:
                    c.objects.unlink(obj)
        return obj


    def television(self, loc, angle):
        # The full set comes off the plinth, including both feet. Share its glass and
        # black surround with the laptop on the product sheet, even on the rear wall.
        name = 'SM_Stock_Tv_LOD0'
        mesh = bpy.data.meshes.get(name)
        if mesh is None:
            self.stock.SIZES['tv'] = (1.722,.362,1.10)
            p = self.stock.Part(0)
            p.box(0,0,596,1722,44,1008,'black',c=7)
            p.box(0,-24,600,1669,6,957,'ink',front='glass',c=4)
            p.box(0,44,405,1260,48,600,'dark',c=24)
            p.box(0,70,634,1175,6,55,'rib')
            p.box(0,70,191,401,6,85,'ink')
            p.box(0,-24,107,144,6,10,'rim')
            for x in (-646,646):
                for sign in (-1,1):
                    p.tilt(87*sign,51,sign*62)
                    p.box(x,0,0,24,16,197,'dark',c=4)
            mesh = p.finish(name, 'tv')
        return self.link(name,mesh,pose(*loc,angle))


def server(s):
    t = pose(*SERVER)
    cabinet = Panels()
    spec = json.loads((PROPS / 'Server/boxes.json').read_text(encoding='UTF8'))
    for section in spec['boxes']:
        if section['group'] != 'fixed':
            continue
        x,y,z = section['center']
        d,w,h = section['size']
        cabinet.box((-y/100, -x/100, z/100), (w/100, d/100, h/100), 'p_char')
    for x in (-.248, .248):
        cabinet.box((x,-.282,.92),(.025,.055,1.77),'steel')
    # Separate recorder chassis and patch panels. The repeat detail is on the texture.
    for i in range(10):
        h = .164 + i * .17
        cabinet.box((0,-.013,h),(.471,.594,.156),'dark')
        cabinet.box((0,-.317,h),(.47,.014,.15),'black')
        cabinet.box((-.043,-.327,h+.024),(.324,.006,.076),'grille')
        cabinet.box((.168,-.327,h+.024),(.072,.007,.076),'steel','screen')
        cabinet.box((-.07,-.327,h-.04),(.262,.008,.024),'steel','cardslot')
        for dx in (.15,.179):
            cabinet.box((dx,-.327,h-.04),(.012,.008,.013),'amber' if i in (0,4,9) else 'p_sage')
    cabinet.finish(s,'CameraServer_Rack',t)
    door = Panels()
    for x in (-.247,.247):
        door.box((x,-.38,.925),(.044,.03,1.788),'p_char')
    for z in (.066,1.784):
        door.box((0,-.38,z),(.45,.03,.07),'black')
    door.box((-.238,-.41,.925),(.027,.03,.222),'black')
    door.box((-.238,-.421,1.057),(.025,.007,.025),'steel','lock')
    door.finish(s,'CameraServer_Door',t)
    mesh = bpy.data.meshes.new('CameraServer_Infill')
    mesh.from_pydata([(-.225,-.375,.101),(.225,-.375,.101),(.225,-.375,1.749),(-.225,-.375,1.749)],[],[(0,1,2,3)])
    layer = mesh.uv_layers.new(name='UVMap')
    for q,uv in zip(layer.data,[(0,0),(1,0),(1,1),(0,1)]):
        q.uv = uv
    mesh.materials.append(s.mats['M_ShopGlass'])
    s.link('CameraServer_Glass',mesh,t)
    COLLISIONS.append((-11.725,9.10,0,-10.875,9.70,1.85))


def partition(s):
    # Work order pickup faces the rear bench. Demo units face the street.
    t = pose(-5.60,6.72,0,0)
    block = Panels()
    block.box((0,0,.532),(4.7,.20,1.064),'light')
    base = ROOT / 'Assets/Shared/Materials/Dock07/ivory'
    mat = pbr('M_StockroomRender', base, 'ivory', ('basecolor','normal','orm'))
    wall = block.finish(s,'Stockroom_HalfWall',t,mat).data
    for poly in wall.polygons:
        u,v = [i for i in range(3) if abs(poly.normal[i]) < .5]
        for i in poly.loop_indices:
            p = wall.vertices[wall.loops[i].vertex_index].co
            wall.uv_layers.active.data[i].uv = p[u]/1.5, p[v]/1.5
    trims = Panels()
    for i in range(4):
        trims.box((-1.7625+i*1.175,0,1.082),(1.174,.222,.036),'wood')
    for side in (-1,1):
        trims.box((0,.105*side,.052),(4.7,.01,.104),'black')
    trims.finish(s,'Stockroom_Trims',t)
    COLLISIONS.append((-7.95,6.609,0,-3.25,6.831,1.1))


def cases(s):
    for name,prefix in [('WindowCase','pc'), ('PhoneCabinet','ph')]:
        x,y,z,yaw = CASES[prefix]
        t = s.furniture(name,'GlassCase',x,y,yaw,z)
        def upper(kind, x, y, angle=0):
            s.goods(prefix+'Hi', t, kind, x,y,.70,angle)
        def lower(kind, x, y, angle=0):
            s.goods(prefix+'Lo', t, kind, x,y,.14,angle)
        if prefix == 'pc':
            upper('laptop',-.22,-.019,4)
            upper('console',.118,-.093,-5)
            upper('camera',.368,-.116,-8)
            for x in (.064,.236,.408):
                upper('box2',x,.136)
            for x in (-.35,.35):
                lower('speaker',x,-.06)
            lower('receiver',0,-.061)
            for x in (-.32,0,.32):
                lower('box',x,.16)
        else:
            for i,x in enumerate((-.414,-.27,-.126,.018)):
                upper('phone',x,-.122,4-i*2)
            upper('camera',.201,-.112,6)
            upper('camera',.387,-.102,-9)
            lower('console',-.32,-.115,4)
            lower('console',-.021,-.11,-5)
            lower('headphones',.284,-.055)
            for x in (-.32,-.085,.15):
                lower('box',x,.154)


def tube(panels, coords, radius, finish, sides=6, closed=False):
    """Faceted metal and cable runs, tangentially joined in one sweep."""
    pts = [Vector(q) for q in coords]
    start = len(panels.verts)
    u,v,w,h = AREAS[finish]
    for i, p in enumerate(pts):
        d = (pts[(i+1) % len(pts)] if closed or i != len(pts)-1 else p) - (pts[i-1] if closed or i else p)
        d.normalize()
        across = Vector((0,1,0)) if abs(d.y)<.9 else Vector((0,0,1))
        a = d.cross(across).normalized()
        b = d.cross(a)
        r = radius[i] if isinstance(radius,list) else radius
        for j in range(sides):
            ang = math.tau*j/sides
            panels.verts.append(tuple(p + r*(math.cos(ang)*a + math.sin(ang)*b)))
    for i in range(len(pts) if closed else len(pts)-1):
        for j in range(sides):
            f = start+i*sides
            g = start+((i+1)%len(pts))*sides
            k = (j+1)%sides
            panels.faces.append((f+j, f+k, g+k, g+j))
            panels.uv.extend(((u+2+x*(w-4))/1024, 1-(v+2+y*(h-4))/1024)
                             for x,y in [(0,j/sides),(0,(j+1)/sides),(1,(j+1)/sides),(1,j/sides)])


def lamp(p, x, y, z):
    p.box((x,y,z+.016),(.236,.161,.032),'black')
    for offset in (-.014,.014):
        tube(p,[(x+offset,y,z+.025),(x-.153+offset,y,z+.351),(x+.177+offset,y,z+.598)],.009,'steel')
    for a,b in [(0,.044),(-.153,.351),(.177,.598)]:
        p.box((x+a,y,z+b),(.055,.041,.045),'black')
    tube(p,[(x+.177,y,z+.598),(x+.178,y,z+.65),(x+.229,y,z+.68),(x+.278,y,z+.64)],.005,'black')
    tube(p,[(x+.278,y,z+.641),(x+.279,y,z+.563),(x+.315,y,z+.518),(x+.336,y,z+.454)],
         [.034,.043,.09,.118],'black',12)
    tube(p,[(x+.336,y,z+.455),(x+.338,y,z+.45),(x+.345,y,z+.444)],[.118,.11,.0005],'p_cream',12)


def coiled(p, x, y, z, r, color):
    for k in range(2):
        pts = [(x+r*math.cos(i*math.tau/16),y-.014*k,z+r*1.25*math.sin(i*math.tau/16)) for i in range(16)]
        tube(p,pts,.009,color,4,True)
    p.box((x,y+.01,z+r*1.24),(.016,.09,.018),'steel')
    p.box((x+r,y-.017,z-.013),(.025,.037,.048),'black')
    p.box((x+r,y-.017,z-.048),(.016,.016,.024),'steel')


def wall_tools(s):
    p = Panels()
    p.box((0,0,0),(2.56,.039,.726),'p_grey')
    for i in (-1,1):
        p.box((0,-.021,i*.362),(2.58,.021,.024),'black')
    for i in range(9):
        x = -.49+i*.154
        h = .07 + .075*(i%2)
        p.box((x,-.043,h),(.029,.03,.069),'black')
        if i < 4:
            for d in (-1,1):
                tube(p,[(x+d*.026,-.068,h+.079),(x,-.068,h),(x+d*.033,-.068,h-.089)],.013,'steel')
                tube(p,[(x+d*.033,-.068,h-.078),(x+d*.047,-.068,h-.192)],.016,'amber' if i%2 else 'black')
        else:
            tube(p,[(x,-.064,h+.098),(x,-.064,h-.05)],.021,'amber' if i%2 else 'black')
            tube(p,[(x,-.064,h-.05),(x,-.064,h-.216)],.007,'steel')
    for x,z,r in [(-1.04,-.048,.15),(-.744,.063,.08),(.965,.063,.123)]:
        coiled(p,x,-.059,z,r,'black')
    p.finish(s,'Repairs_Tools',pose(-5.66,12.28,1.56,0))
    p = Panels()
    p.box((0,0,0),(1.39,.023,1.36),'p_char')
    for i in range(3):
        for j in range(5):
            x = -.55+j*.275
            z = .44-i*.42
            coiled(p,x,-.047,z,.094+((j+i)%3)*.008,['black','p_grey','black','amber','black'][(j+i)%5])
    p.finish(s,'CableBoard',pose(11.785,-1.534,1.763,-90))


def storage(p, x,y,z, cols, rows):
    p.box((x,y,z+rows*.046),(cols*.135+.021,.196,.092*rows+.014),'p_navy')
    for j in range(rows):
        for i in range(cols):
            dx = x + (i-(cols-1)/2)*.135
            dz = z+.053+j*.092
            p.box((dx,y-.104,dz),(.126,.03,.081),'p_grey','pull')
            p.box((dx,y-.125,dz-.023),(.056,.013,.024),'black','label')


def bench(s):
    # Translate the fitted bench kit as a unit to keep tool and worktop contacts.
    shift = pose(-3,7.50,0,0)
    def fit(name, kind, x, y, angle, z=0):
        s.furniture(name,kind,x-3,y+7.50,angle,z)
    for x in (-3.38,-1.954):
        fit('Repairs_'+str(abs(x)),'Desk',x,4.42,0)
    fit('Technician','KitchenChair',-2.329,3.737,171)
    fit('Invoices','FilingCabinet',-4.39,4.423,0)
    fit('SecurityCamera','Camera',-1.42,4.615,0,2.50)
    fit('StaffClock','HomeClock',-2.375,4.797,0,2.304)
    for x in (-3.70,-2.36,-1.61):
        fit('BenchSupply','HomeSocket',x,4.796,0,1.014)
    p = Panels()
    storage(p,-1.563,4.591,.76,4,4)
    storage(p,-3.774,4.586,.76,3,3)
    lamp(p,-3.384,4.46,.76)
    p.box((-2.641,4.321,.763),(.792,.436,.006),'p_green')
    p.box((-2.397,4.342,.774),(.202,.112,.016),'black')
    for j in range(6):
        p.box((-2.462+j*.025,4.343,.784),(.017,.044,.005),'steel')
    p.finish(s,'Repairs_BenchKit',shift)
    for k,x,y,z,yaw in [('laptop',-2.042,4.408,.76,-3),('receiver',-3.356,4.194,.76,0),
                        ('camera',-2.875,4.35,.766,11),('box',-4.41,4.44,1.30,1)]:
        s.goods('Invoices' if z>1 else 'Repairs',shift,k,x,y,z,yaw)
    wall_tools(s)


def service(s):
    t = s.furniture('ServiceDesk','Counter',-4.42,.755,90)
    s.furniture('SalesRegister','CashRegister',-4.449,.209,-90,1.05)
    s.furniture('SalesStool','KitchenStool',-5.149,.707,0)
    p = Panels()
    for i in range(3):
        p.box((.176-.011*i,-.028+.016*i,1.052+.005*i),(.232,.309,.005),'p_cream')
    p.box((.303,-.036,1.065),(.013,.161,.015),'black')
    p.box((-.192,.051,1.092),(.078,.08,.084),'black')
    for i,col in enumerate(('amber','black','p_navy','steel')):
        tube(p,[(-.21+.01*i,.04,1.131),(-.228+i*.023,.049,1.212+.012*(i%2))],.006,col,5)
    lamp(p,.547,.17,1.05)
    p.finish(s,'ServiceDesk_Stationery',t)
    t = s.furniture('Showcase','JewelryCounter',-4.42,-.913,90)
    for k,x,y,yaw in [('laptop',-.425,-.01,4),('console',-.057,-.094,0),('camera',.194,-.113,4),('headphones',.473,0,-12)]:
        s.goods('Showcase',t,k,x,y,.615,yaw)
    for x in (-.038,.168):
        s.goods('Showcase',t,'box2',x,.138,.615,0,1)


def shelf(s, i, x, y, angle):
    name = 'Shelf_%02d' % i
    t = s.furniture(name,'ShopShelf',x,y,angle)
    # Walking surfaces are measured from the LOD0 build, not a division of the total height.
    tops = (.11,.38,.743,1.107,1.471)
    rows = {
        'p': ['box2']*5, 'c':['camera','camera','box3','box3','box3'],
        'a':['amplifier','receiver'], 'b':['box']*4, 's':['speaker','speaker','box2'],
        'h':['headphones','headphones','box','box2'], 'l':['laptop','console','box'],
        'm':['box3','box3','box3','box2','box2','box2'], 'f':['box2','box2','box','box'],
        'r':['deck','camera','box2'],'t':['speaker','speaker'], 'd':[]}
    styles = ('paarht','ppdcbf','prhraa','aacfmb','pfmbfp','pmfdfm','ppbffb','ppmlfb','prcbmd',
              'aahrlt','acchmb','prlhft','abalht','prchar','aflrlt','pmhrht')
    style = styles[i%len(styles)]
    for j,key in enumerate(style):
        label = name + ('Lo','Mid','Hi')[j//2]
        items = rows[key]
        level = tops[j] if j<5 else 1.82
        if key == 'd' and j < 5:
            p = Panels()
            storage(p,0,-.064,level,7,3)
            p.finish(s,name + '_Components',t)
        if key == 't':
            s.goods(label,t,'box',.315,-.014,level,0,1)
        if not items:
            continue
        widths = [s.stock.SIZES[k][0] for k in items]
        span = sum(widths)
        space = min(.054,(.982-span)/(len(items)-1))
        left = -.47 if key == 't' else -(span+(len(items)-1)*space)*.5
        for index,(kind,w) in enumerate(zip(items,widths)):
            depth = s.stock.SIZES[kind][1]
            y0 = -.178 + depth*.5 + .01*((i+j+index)%3)
            s.goods(label,t,kind,left+w*.5,y0,level,((i*3+j+index)%3)-1,1 if j>1 else 2)
            left += w + space


def plinth(s, name, x, y, width, angle=0):
    """Reuse the painted shopfront casework. Give each run its own collision."""
    p = Panels()
    p.box((0,0,.2735),(width,.77,.547),'p_navy')
    p.box((0,0,.586),(width,.77,.078),'p_cream')
    for dx in (-width/2+.055,0,width/2-.055):
        for side in (-1,1):
            p.box((dx,.391*side,.275),(.022,.012,.51),'steel')
    frame = pose(x,y,0,angle)
    p.finish(s,name+'_Plinth',frame)
    a,b = (width/2,.397) if angle%180 == 0 else (.397,width/2)
    COLLISIONS.append((x-a,y-b,0,x+a,y+b,.625))
    return frame


def windows(s):
    # The street sees the faces, the customer reaches from the rear of the plinth.
    for name,cx,width in [('West',-9.30,4.46),('Left',-4.45,4.36),
                          ('Right',4.45,4.36),('East',9.30,4.46)]:
        frame = plinth(s,'Window'+name,cx,-11.830,width,180)
        def window(group,kind,x,y=0,z=.625,yaw=0):
            s.goods('Win'+name+group,frame,kind,-x,-y,z,yaw-180)
        def riser(x,z,w,d):
            p = Panels()
            p.box((0,0,z-.02),(w,d,.04),'p_cream')
            for side in (-1,1):
                p.box(((w/2-.03)*side,0,(z+.585)/2),(.023,d-.04,z-.665),'steel')
            p.finish(s,'Window'+name+'_Stand',pose(cx+x,-11.830,0,0))
        if name == 'West':
            window('TV','tv',.53)
            for x in (-1.9,-1.47,1.79):
                window('Sound' if x<0 else 'Bass','tower',x)
            window('Sound','amplifier',-.91)
        elif name == 'Left':
            window('HiFi','tower',-1.947)
            window('HiFi','tower',-1.508)
            window('HiFi','headphones',-1.12,-.14,yaw=8)
            # Fixed shelves keep the remaining equipment supported after each theft.
            riser(-.594,1.064,.59,.45)
            riser(-.594,.845,.53,.398)
            window('Deck','receiver',-.594,0,1.064)
            window('Deck','deck',-.594,0,.845)
            window('Deck','amplifier',-.594)
            window('Deck','speaker',.024,0,yaw=-9)
            riser(1.476,.902,.98,.446)
            for i,x in enumerate((1.165,1.486,1.79)):
                window('Camera','camera',x,-.033,.902,14-12*i)
            for x in (1.135,1.352,1.569,1.786):
                window('Camera','box2',x,-.077)
            window('Camera','headphones',.696,0,yaw=11)
        elif name == 'Right':
            riser(-1.28,1.005,1.52,.47)
            for i,x in enumerate((-1.775,-1.28,-.785)):
                window('PC','laptop',x,0,1.005,10-10*i)
            for x in (-1.779,-1.545,-1.311,-1.077,-.843):
                window('PC','phone',x,-.145,yaw=5)
            window('Sound','speaker',-.172)
            window('TV','tv',.957)
            window('SoundR','speaker',2.029)
        else:
            for i,x in enumerate((-1.909,-1.581,-1.253)):
                window('Play','console',x,-.156,yaw=7-5*i)
                window('Play','box',x,.10)
            window('Play','headphones',-.891,.005,yaw=-8)
            window('Play','speaker',-.556)
            riser(.362,.914,.98,.437)
            for x in (.055,.33,.655):
                window('HiFi','headphones',x,-.027,.914)
                window('HiFi','box',x,-.13)
            window('Music','speaker',1.125)
            window('Music','tower',1.517)
            window('Music','tower',1.941)


# Each fixture is reachable from its own face. Keep open electronics separate
# from sealed cartons so both silhouettes remain legible on a crowded table.
SETS = {
    'stereo': [('tower',-.498,0,4),('amplifier',0,-.08,0),('tower',.498,0,-4)],
    'music': [('speaker',-.504,.041,6),('receiver',0,-.1,0),('speaker',.504,.04,-6),
              ('headphones',0,.182,0)],
    'deck': [('deck',-.401,.06,0),('receiver',.119,.06,0),('headphones',.504,-.108,-10)],
    'listen': [('speaker',-.527,.034,0),('headphones',-.222,-.08,8),
               ('headphones',.053,-.08,-5),('speaker',.518,.037,-7),('box',-.07,.165,0)],
    'camera': [('camera',-.499,-.124,11),('camera',-.225,-.13,-2),('camera',.049,-.129,0),
               ('camera',.323,-.108,-9),('box2',-.476,.155,0),('box2',-.27,.155,0),('box',.506,.157,0)],
    'laptop': [('laptop',-.418,.052,6),('laptop',0,.04,0),('laptop',.426,.037,-5)],
    'game': [('laptop',-.415,.009,3),('console',-.041,-.137,0),('console',.276,-.131,-4),
             ('headphones',.521,.079,-10),('box',.041,.101,0)],
    'phone': [('phone',-.53,-.115,7),('phone',-.319,-.117,7),('phone',-.108,-.113,3),
              ('phone',.104,-.108,-3),('phone',.316,-.111,-7),('phone',.528,-.118,-7),
              ('box3',-.389,.158,0),('box3',-.26,.158,0),('box3',-.131,.158,0),('box3',0,.158,0)],
    'tv': [('tv',0,0,0)]
}


def demo(s, label, style, x, y, angle, counter=False):
    frame = s.furniture(label, 'Counter' if counter else 'Desk', x,y,angle)
    for k,dx,dy,yaw in SETS[style]:
        s.goods(label,frame,k,dx,dy,1.05 if counter else .76,yaw)


def floor(s):
    # Two double-sided islands with an uninterrupted axis from entrance to alley.
    for x,styles in [(-5.60,('stereo','deck','music','listen','music','camera')),
                     (5.60,('game','laptop','phone','camera','game','laptop'))]:
        prefix = 'Sound' if x<0 else 'Digital'
        for i,style in enumerate(styles):
            demo(s,prefix+str(i),style,x+(i%3-1)*1.416,-6.50+(-.356 if i<3 else .356),
                 0 if i<3 else 180)
    # The sales desk wraps west from the lower glazed case.
    demo(s,'Photo', 'camera',-5.45,-1.31,0)
    # New arrivals, two faces of the accessory island.
    for i in range(4):
        shelf(s,i,5.6+(-.246 if i<2 else .246),1.116*(i%2-.5),-90 if i<2 else 90)
    # Double-sided service island. A low partition leaves the tool wall visible.
    for i,style in enumerate(('deck','laptop','game')):
        demo(s,'Trial'+str(i),style,-5.6+(i-1)*1.416,6.245,0)
    for i,style in enumerate(('music','laptop')):
        demo(s,'Pickup'+str(i),style,-6.51+1.82*i,7.19,180,True)
    # Television and speakers on the opposite island.
    for i,style in enumerate(('tv','stereo','listen','tv')):
        demo(s,'Home'+str(i),style,4.69+1.82*(i%2),6.6+(-.35 if i<2 else .35),
             0 if i<2 else 180,True)


def perimeter(s):
    for i,(x,y,angle) in enumerate((
        (-11.51,-4.954,90),(-11.51,-3.838,90),(-11.51,-2.722,90),
        (11.51,1.285,-90),(11.51,2.401,-90),(11.51,3.517,-90),
        (3.47,12,0),(4.586,12,0),(5.702,12,0)),6):
        shelf(s,i,x,y,angle)
    for i,(style,x,y,angle) in enumerate((
        ('music',-11.413,-8.32,90),('tv',-11.413,1.18,90),
        ('stereo',-11.413,3.00,90),('tv',-11.413,4.82,90),
        ('listen',11.413,-1.534,-90),('tv',11.413,-6.11,-90),
        ('game',11.413,-7.93,-90),('laptop',11.413,6.91,-90),
        ('tv',11.413,8.73,-90),('tv',8.20,11.914,0),('stereo',10.02,11.914,0),
        ('deck',-8.60,11.914,0),('music',-3.30,11.914,0))):
        demo(s,'Wall'+str(i),style,x,y,angle,True)


def build():
    """Add the fixtures and individual sale objects. Ownership of the native cases stays in game."""
    path = HERE.parent / 'stock'
    if not (path/'stock.py').is_file():
        path = ENV / 'Electronics/stock'
    if str(path) not in sys.path:
        sys.path.insert(0,str(path))
    import stock
    COLLISIONS.clear()
    s = Fixtures(stock)
    cases(s)
    s.source('Desk')
    service(s)
    server(s)
    partition(s)
    bench(s)
    windows(s)
    floor(s)
    perimeter(s)
    bpy.context.view_layer.update()
    return s.collection

def check(objects):
    """Run this module directly in background Blender to check fit and loot metadata."""
    from collections import Counter, defaultdict
    from itertools import combinations
    bounds, groups = {}, defaultdict(list)
    for o in objects:
        assert o.type == 'MESH' and o.data.uv_layers.active, o.name
        pts = [o.matrix_world @ p.co for p in o.data.vertices]
        x,y,z,X,Y,Z = b = tuple(round(f(v[i] for v in pts),5)
                                for f in (min,max) for i in range(3))
        bounds[o] = b
        assert x>=-11.80 and X<=11.80 and y>=-12.23 and Y<=12.30 and z>=0 and Z<=4, (o.name,b)
        assert x>=2.20 or X<=-2.20, (o.name,b)
        assert bool(o.get('goods')) == ('SM_Stock_' in o.data.name), o.name
        if not o.get('goods'):
            continue
        label = o['display']
        groups[label].append(o)
        assert o['front'] in (-90,0,90,180) and label.isascii(), (o.name,label)
        if label.startswith('Shelf_'):
            tops=(.11,.38,.743,1.107,1.471,1.82)
            ceilings=(.35,.713,1.077,1.441,1.79,4)
            assert z in tops and Z < ceilings[tops.index(z)], (o.name,b)
        elif label in ('pcHi','pcLo','phHi','phLo'):
            cx,cy,cz,a = CASES[label[:2]]
            assert abs(y-cy)<.51 and abs(Y-cy)<.51 and abs(x-cx)<.241 and abs(X-cx)<.241, (o.name,b)
            assert (z==.14 and Z<.67) or (z==.70 and Z<1.32), (o.name,b)
        elif label == 'Showcase':
            assert z==.615 and Z<.93 and -4.708<x<X<-4.132 and -1.641<y<Y<-.185, (o.name,b)
    items = [o for group in groups.values() for o in group]
    print('Products',len(items),'displays',len(groups),'obstacles',len(COLLISIONS),
          'by kind',dict(Counter(o['goods'] for o in items)))
    print('Geometry',len(objects),'unique meshes',len({o.data for o in objects}),
          'triangles',sum(len(o.data.loop_triangles) for o in objects))
    assert len([o for o in objects if o.get('native_case')]) == 6
    assert len({o.data for o in items if o['goods']=='tv'}) == 1
    assert all(len(groups[k+'Hi'])+len(groups[k+'Lo'])==12 for k in CASES)
    spread = 0
    for label,group in groups.items():
        assert len(group)<=12 and len({o['front'] for o in group})==1, label
        for a,b in combinations(group,2):
            distance=(a.location-b.location).length
            assert distance<=1.50, (label,distance)
            spread=max(spread,distance)
    def overlaps(a,b):
        return min(min(a[i+3],b[i+3])-max(a[i],b[i]) for i in range(3))>.0005
    for a,b in combinations(items,2):
        assert not overlaps(bounds[a],bounds[b]), (a.name,b.name,bounds[a],bounds[b])
    boxes = COLLISIONS + [(x-.275,y-.55,0,x+.275,y+.55,1.4) for x,y,z,a in CASES.values()]
    for a,b in combinations(boxes,2):
        assert not overlaps(a,b), (a,b)
    assert len(items)<=500
    # Check actual contact triangles after a small inward offset to ignore resting
    # surfaces. Probe approach from the aisle at a 43 cm horizontal radius.
    from mathutils.bvhtree import BVHTree
    tree = {}
    for o in objects:
        p=[o.matrix_world@v.co for v in o.data.vertices]
        b=bounds[o]
        center=Vector([(b[i]+b[i+3])*.5 for i in range(3)])
        if o.get('goods'):
            p=[v.lerp(center,.005) for v in p]
        tree[o]=BVHTree.FromPolygons(p,[f.vertices for f in o.data.polygons])
    for display,group in groups.items():
        center=sum((o.location for o in group),Vector((0,0,0)))/len(group)
        angle=math.radians(group[0]['front'])
        dx,dy=math.sin(angle),-math.cos(angle)
        ok=False
        for i in range(13):
            for j in (0,-1,1,-2,2,-3,3):
                x=center.x+dx*(.8+.05*i)+dy*.11*j
                y=center.y+dy*(.8+.05*i)-dx*.11*j
                if max(math.hypot(x-o.location.x,y-o.location.y) for o in group)>1.5:continue
                if any(math.hypot(max(a-x,x-d,0),max(b-y,y-e,0))<.43 for a,b,c,d,e,f in boxes):continue
                ok=True
                break
            if ok:break
        assert ok, ('No access within 1.5 m',display,center)
        for o in group:
            a=bounds[o]
            for q,b in bounds.items():
                if q.get('goods') or min(min(a[i+3],b[i+3])-max(a[i],b[i]) for i in range(3))<.0005:continue
                assert not tree[o].overlap(tree[q]), ('Fixture penetration',o.name,q.name)
    print('PASS. Largest group:',max(map(len,groups.values())),'widest separation:',round(spread,3))


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    check(list(build().objects))
