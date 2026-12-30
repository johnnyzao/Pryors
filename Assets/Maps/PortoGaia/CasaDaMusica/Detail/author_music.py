"""Blender background authoring for Porto22's playable copy and fixed fittings.

The profiles are in metres in the *unscaled* host frame, with Z up. Only UV
lengths and the registration of the poured joints include the district fit.
"""
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE))
import hall_music as hall
import gallery_music as gallery
from fit_music import ROOT, HOST, FIT, YAW_DEGREES
CONTROL = '45e0b4b117026657747036c68d2778fcbd5e29c3f773ae79462bfca6f9441440'
YAW = math.radians(YAW_DEGREES)
C, S, D, A, G = 'Concrete', 'stone', 'lamp', 'steel', 'glass'
SPAN = {C: 3., S: .8, A: 1., D: 1., G: 1.6, 'pane': 1., 'wood': 1.2, 'tube': 1.}
FRONT, SERVICE, BACK = -6.4, 10.6, 12.55


def material(key):
    """Use relative references to the original Town and Dock 07 sheets."""
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    connect = mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    if key == 'pane':
        shader.inputs['Alpha'].default_value = .12
        shader.inputs['Roughness'].default_value = .09
        shader.inputs['Base Color'].default_value = (.31,.43,.48,1)
        return mat
    if key == 'tube':
        shader.inputs['Emission Color'].default_value = (1,.90,.75,1)
        shader.inputs['Emission Strength'].default_value = 3.2
        return mat
    for i, channel in enumerate(('BaseColor', 'ORM', 'Normal')):
        if key == C:
            path = ROOT/'Assets/Environments/Shared/Town'/f'T_Town_Concrete_{channel}.png'
        elif key == 'wood':
            path = ROOT/'Assets/Environments/Pharmacy/surfaces/maps'/f'wood_{channel.lower()}.png'
        else:
            path = ROOT/'Assets/Shared/Materials/Dock07'/key/f'{key}_{channel.lower()}.png'
        sample = nodes.new('ShaderNodeTexImage')
        sample.location = (-1050, 330 - 355*i)
        sample.image = bpy.data.images.load(str(path))
        colour = sample.outputs['Color']
        if channel == 'BaseColor':
            connect(colour, shader.inputs['Base Color'])
            continue
        sample.image.colorspace_settings.name = 'Non-Color'
        if channel == 'ORM':
            split = nodes.new('ShaderNodeSeparateColor')
            split.location = (-440, 0)
            connect(colour, split.inputs[0])
            connect(split.outputs[1], shader.inputs['Roughness'])
            connect(split.outputs[2], shader.inputs['Metallic'])
        else:
            if key == C:
                flip = nodes.new('ShaderNodeVectorMath')
                flip.location = (-715, -360)
                flip.operation = 'MULTIPLY_ADD'
                flip.inputs[1].default_value = (1, -1, 1)
                flip.inputs[2].default_value = (0, 1, 0)
                connect(colour, flip.inputs[0])
                colour = flip.outputs[0]
            normal = nodes.new('ShaderNodeNormalMap')
            normal.location = (-440, -300)
            connect(colour, normal.inputs['Color'])
            connect(normal.outputs[0], shader.inputs['Normal'])
    return mat


def end(y):
    return lambda x, z, d: (x, y + math.copysign(1, y)*d, z)


def flank(sign, inclined=False):
    def point(y, z, d):
        x = 5.25+3.15*(z+.25)/4.85 if inclined else 8.4
        return sign*(x+d), y, z
    return point


class Fittings:
    def __init__(self, lod):
        self.lod = lod
        self.faces = []
        self.group = ''

    def face(self, slot, points, outward):
        pts = list(map(Vector, points))
        n = (pts[1]-pts[0]).cross(pts[2]-pts[0])
        assert n.length > 1e-8 and abs(n.normalized().dot(Vector(outward).normalized())) > .01
        if n.dot(Vector(outward)) < 0:
            pts.reverse()
        self.faces.append((slot, pts, self.group))

    def box(self, k, x,y,z, X,Y,Z):
        assert x<X and y<Y and z<Z, (k,x,y,z,X,Y,Z)
        self.run(lambda u,w,d:(u,d,w), x,X, [(z,y),(Z,y),(Z,Y),(z,Y)], k,caps=k)

    def run(self, plane, a, b, profile, slot, *, upright=False, caps=False):
        """Sweep a CCW section. An omitted face is embedded in the substrate."""
        assert a < b
        def at(t, w, d):
            return Vector(plane(w, t, d) if upright else plane(t, w, d))
        origin = at(0, 0, 0)
        for i, (w, d) in enumerate(profile):
            k = slot if isinstance(slot, str) else slot[i]
            if not k:
                continue
            v, h = profile[(i+1) % len(profile)]
            self.face(k, [at(a,w,d), at(a,v,h), at(b,v,h), at(b,w,d)],
                      at(0,h-d,w-v) - origin)
        if caps:
            for t, direction in ((a, -1), (b, 1)):
                self.face(caps, [at(t,w,d) for w,d in profile], at(direction,0,0) - origin)

    def bar(self, plane, a, b, lo, hi, bed, lip, slot, *, upright=False, caps=False):
        assert lo < hi and bed < lip
        profile = [(lo,bed), (hi,bed), (hi,lip), (lo,lip)]
        self.run(plane,a,b,profile,[None, slot, slot, slot],upright=upright,caps=slot if caps else False)

    def pour(self, y, a, b, z, upright=False):
        # Relief registered on the shared formwork joint. Keep the existing
        # row of ties and its rain trails visible on either side of the lip.
        if self.lod == 0:
            profile = [(z-.026,-.002),(z+.026,-.002),(z+.010,.011),
                       (z+.005,.011),(z+.003,.004),(z-.004,.004),(z-.008,.009)]
            self.run(end(y),a,b,profile,[None,C,C,C,D,C,C],upright=upright)
        elif self.lod == 1:
            self.run(end(y),a,b,[(z-.022,-.002),(z+.018,-.002),(z+.003,.012)],
                     [None,C,C],upright=upright)

    def concrete(self):
        self.group = 'Lift joints'
        # Level joints at every third formwork row. Stop short of the
        # clerestory, lobby flashing and changes of facade plane.
        for height, spans in [(4.5,[(-7.60,-4.024),(3.374,7.60)]),
                              (9.,[(-8.397,8.397)]),(13.5,[(-8.397,2.326),(6.044,8.397)])]:
            for a,b in spans:
                self.pour(FRONT,a,b,height/FIT[2])
        self.pour(SERVICE,-7.60,7.60,4.5/FIT[2])
        self.pour(BACK,-5.247,5.247,9./FIT[2])
        for y, start, stop, lines in [(FRONT,.312,13.50/FIT[2],(-9.,)), (FRONT,1.371,9.98,(9.,)),
                                      (BACK,4.575,9.325,(-3.,3.))]:
            for line in lines:
                x = (line + y*FIT[1]*math.sin(YAW))/(FIT[0]*math.cos(YAW))
                zs = [start]+[s/FIT[2] for s in (4.5,9.) if start < s/FIT[2] < stop]+[stop]
                for a,b in zip(zs,zs[1:]):
                    self.pour(y,a+.028,b-.028,x,True)
        self.group = 'Entrance plinth'
        for y, spans in [(FRONT,[(-5.38,-2.66),(2.66,3.28)]),
                         (SERVICE,[(-5.38,-3.62),(3.62,5.38)])]:
            f = end(y)
            for a,b in spans:
                self.run(f,a,b,[(.033,-.003),(.318,-.003),(.284,.046),(.056,.046),(.033,.032)],
                         [None,S,S,S,D],caps=S)
                if self.lod < 2:
                    self.bar(f,a,b,.320,.336,-.002,.012,D,caps=True)
        # Stop the stone returns clear of the host landing.
        self.group = 'Splayed entry bases'
        for a,b in ((-3.96,-2.644),(2.644,3.31)):
            self.run(end(FRONT),a,b,[(1.544,-.004),(1.827,-.004),(1.827,.112),
                     (1.792,.142),(1.620,.142),(1.544,.039)], [None,S,S,S,S,S],caps=S)

    def portal(self, y, left, right, sill, head, bays, name):
        f = end(y)
        main = name == 'Lobby'
        high = name == 'Clerestory'
        self.group = name + ' returns'
        # Concrete recess with a stainless rain edge and a folded dark lining.
        width = .176 if main else .127
        top = head + (.166 if main else .095)
        depth = .222 if main else .162
        bot = sill if main else max(.044, sill-.074)
        for x,s in [(left,-1),(right,1)]:
            p,q = sorted((x+s*.065,x+s*width))
            self.run(f,bot,top,[(p,-.003),(q,-.003),(q,depth-.024),
                     (q-.018,depth),(p+.018,depth),(p,depth-.024)],
                     [None,C,C,C,C,C],upright=True,caps=C)
            l,r = sorted((x+s*.028,x+s*.064))
            self.bar(f,bot,head+.031,l,r,.037,depth-.012,D,upright=True,caps=True)
        self.run(f,left-.064,right+.064,[(head+.034,-.003),(top,-.003),
                 (top,depth-.046),(top-.023,depth+.005),(head+.034,depth+.005)],
                 [None,C,C,C,D],caps=C)
        self.bar(f,left-.03,right+.03,head-.008,head+.033,.042,depth-.026,D,caps=True)
        if self.lod < 2:
            self.group = name + ' flashings'
            self.run(f,left-.047,right+.047,[(head+.017,depth-.037),(head+.044,depth-.037),
                     (head+.031,depth+.018),(head+.018,depth+.018)], [None,A,A,A],caps=A)
            # Deep dark glass head, stopped at the original 46 mm stiles.
            pitch = (right-left)/bays
            for i in range(bays):
                if (main or name=='Service') and 2 <= i < bays-2:
                    continue
                a, b = left+i*pitch+.024, left+(i+1)*pitch-.024
                self.run(f,a,b,[(head-.19,.078),(head-.002,.078),(head-.002,.117),
                                (head-.131,.105)], [None,D,D,G])
                if main:
                    self.bar(f,a,b,head-.421,head-.393,.079,.114,D)
                    if self.lod == 0:
                        for h in (.245,.298):
                            self.run(f,a,b,[(head-h-.015,.079),(head-h+.014,.079),
                                     (head-h,.12),(head-h-.012,.12)], [None,D,A,D])
        if high:
            self.run(f,left-.062,right+.062,[(sill-.083,-.003),(sill+.008,-.003),
                     (sill-.017,.182),(sill-.043,.182)], [None,A,A,D],caps=A)
            return
        self.group = name + ' shoes'
        pitch = (right-left)/bays
        for i in range(bays):
            if (main or name=='Service') and 2 <= i < bays-2:
                continue
            a,b = left+pitch*i+.024, left+pitch*(i+1)-.024
            h = sill+.094
            # Cut around the original guard posts, including their collision.
            runs = [(a,b)]
            if main:
                for post in (-2.56,2.56):
                    if a < post < b:
                        runs = [(a,post-.054),(post+.054,b)]
            for l,r in runs:
                self.run(f,l,r,[(sill+.008,.079),(h,.079),(h-.015,.112),(sill+.008,.112)],
                         [None,A,D,D],caps=D if self.lod == 0 else False)
                if self.lod == 0:
                    self.bar(f,l+.011,r-.011,h-.029,h-.016,.111,.123,A)

    def undercut(self, sign):
        f = flank(sign, True)
        self.group = 'Inclined glazing'
        self.run(f,-5.091,7.991,[(2.915,-.003),(3.046,-.003),(2.997,.113),(2.915,.11)],
                 [None,C,C,D],caps=C)
        self.run(f,-5.097,7.997,[(.039,-.002),(.138,-.002),(.113,.079),(.050,.079)],
                 [None,A,D,D],caps=D)
        for y in (-5.069,7.969):
            self.bar(f,.122,2.914,y-.022,y+.022,-.003,.097,A,upright=True,caps=True)
        if self.lod == 2:
            return
        self.bar(f,-5.043,7.943,1.402,1.468,.022,.060,D,caps=True)
        self.bar(f,-5.044,7.944,2.804,2.914,.021,.082,D,caps=True)
        if self.lod == 0:
            # Close the two exposed edges of every existing paper-thin stile.
            for j in range(13):
                y = -5+j*12.9/12
                for side in (-1,1):
                    edge = y + side*.04
                    self.face(D,[f(edge,z,d) for z,d in ((.114,.022),(.114,.055),
                              (2.914,.055),(2.914,.022))],(0,side,0))
            for j in range(12):
                a = -5+j*12.9/12+.045
                self.run(f,a,a+.985,[(.11,.023),(.193,.023),(.168,.057),(.117,.067)],
                         [None,A,D,D],caps=D)
                for x in (a+.105,a+.82):
                    self.bar(f,x,x+.06,.106,.133,.056,.076,A,caps=True)

    def hall(self, sign, top):
        f = flank(sign)
        self.group = 'Hall perimeter'
        for y in (-5.815,8.385):
            self.bar(f,4.655,top-.182,y-.079,y+.079,-.002,.172,C,upright=True,caps=True)
            if self.lod < 2:
                seat = y + (.10 if y<0 else -.10)
                self.bar(f,4.695,top-.242,seat-.020,seat+.020,.054,.184,D,upright=True,caps=True)
        self.run(f,-5.733,8.303,[(top-.238,-.002),(top-.142,-.002),(top-.159,.191),
                 (top-.216,.191)], [None,C,C,D],caps=C)
        self.run(f,-5.733,8.303,[(4.631,-.002),(4.705,-.002),(4.699,.199),
                 (4.664,.199)], [None,A,A,D],caps=D)
        if self.lod < 2:
            self.group = 'Transom channels'
            for z in (7.10,9.52):
                # The three glazing courses sit on the same pair of horizontal
                # channels as the shell. These dark seats are behind their lips.
                self.run(f,-5.691,8.261,[(z-.153,.083),(z-.051,.083),
                         (z-.051,.186),(z-.127,.179)], [None,D,D,D],caps=D)
                self.run(f,-5.691,8.261,[(z+.051,.083),(z+.127,.083),
                         (z+.074,.183),(z+.051,.191)], [None,A,A,D],caps=D)
                if not self.lod:
                    for j in range(1,29,3):
                        y = -5.68+j*13.93/29
                        for h in (-.096,.088):
                            self.bar(f,y-.071,y+.071,z+h-.034,z+h+.034,.136,.198,A,caps=True)
        # Continuous top recess behind the outer lip. The sloped lower return
        # reflects the sky differently from the dark pressure strip above.
        self.run(f,-5.673,8.243,[(top-.584,.089),(top-.364,.089),
                 (top-.364,.187),(top-.493,.183)], [None,D,D,G],caps=D)
        if self.lod == 0:
            self.group = 'Corrugation crowns'
            # Soften the sharp ridge of each V with a curved glass nose. The
            # trough, most of each sheet and all existing framing stay exposed.
            half = 13.93/58
            for j in range(29):
                y = -5.68 + (2*j+1)*half
                section = [(-.082,.141),(-.055,.168),(0,.178),(.055,.168),(.082,.141)]
                for (u,d),(v,h) in zip(section,section[1:]):
                    self.face(G,[f(y+u,4.803,d),f(y+v,4.803,h),
                                 f(y+v,top-.356,h),f(y+u,top-.356,d)],(sign,0,0))

    def generate(self):
        self.concrete()
        self.portal(FRONT,-3.85,3.2,1.86,4.405,8,'Lobby')
        self.portal(FRONT,2.45,5.92,10.06,12.17,5,'Clerestory')
        self.portal(FRONT,3.40,5.18,.03,1.28,4,'Low window')
        self.portal(SERVICE,-3.50,3.50,.025,2.65,7,'Service')
        for s,top in ((-1,11.8),(1,12.6)):
            self.undercut(s)
            self.hall(s,top)


def export(name,part,mats):
    lod = part.lod
    mesh = bpy.data.meshes.new(f'{name}_LOD{lod}')
    vertices, faces = [], []
    for _,points,_ in part.faces:
        faces.append(list(range(len(vertices),len(vertices)+len(points))))
        vertices.extend(points)
    mesh.from_pydata(vertices,[],faces)
    assert not mesh.validate()
    mesh.update()
    obj = bpy.data.objects.new(mesh.name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.hide_render = obj.hide_viewport = lod != 0
    for m in mats.values():
        mesh.materials.append(m)
    uv = mesh.uv_layers.new(name='Metric')
    groups = {}
    for poly,(key,pts,group) in zip(mesh.polygons,part.faces):
        poly.material_index = list(mats).index(key)
        if group not in groups:
            groups[group] = obj.vertex_groups.new(name=group)
        groups[group].add(list(poly.vertices),1.0,'REPLACE')
        n = Vector(q/s for q,s in zip(poly.normal,FIT)).normalized()
        u = Vector((-n.y,n.x,0)).normalized() if abs(n.z)<.999 else Vector((1,0,0))
        v = n.cross(u)
        for i,p in zip(poly.loop_indices,pts):
            q = Vector(t*s for t,s in zip(p,FIT))
            uv.data[i].uv = (q.dot(u)/SPAN[key],q.dot(v)/(.60 if key=='wood' else SPAN[key]))
    mesh.calc_loop_triangles()
    rows = {k: [] for k in mats}
    counts = dict.fromkeys(groups,0)
    for tri in mesh.loop_triangles:
        counts[part.faces[tri.polygon_index][2]] += 1
        for i in tri.loops:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            u,v = uv.data[i].uv
            rows[list(mats)[tri.material_index]].extend(
                round(float(t),7) for t in (*[q*100 for q in p],*tri.normal,u,1-v))
    assert all(rows.values())
    print(mesh.name, len(mesh.loop_triangles), counts)
    return rows


if __name__ == '__main__':
    assert hashlib.sha256(HOST.read_bytes()).hexdigest() == CONTROL, 'Recheck host fit before exporting'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    materials = {key: material(key) for key in SPAN}
    base,original_boxes = json.loads(gzip.decompress(HOST.read_bytes()))
    levels,structure = [],[]
    for lod,row in enumerate(base):
        part,shell = Fittings(lod),Fittings(lod)
        part.generate()
        hall.adapt(shell,part,row,original_boxes)
        light_points = gallery.reshape(shell,part)
        structure.append(export('CasaDaMusicaHall',shell,{k:materials[k] for k in row}))
        levels.append(export('MusicDetail',part,{k:materials[k] for k in (C,S,D,A,G,'wood','tube')}))
        if lod==0:
            contacts = [shell.boxes,shell.slopes]
        assert [shell.boxes,shell.slopes]==contacts
    for img in bpy.data.images:
        if img.source == 'FILE':
            img.filepath = bpy.path.relpath(img.filepath,start=str(HERE))
    payload = json.dumps(levels,separators=(',',':')).encode()
    (HERE/'MusicDetail.json.gz').write_bytes(gzip.compress(payload,mtime=0))
    payload = json.dumps([structure,*contacts],separators=(',',':')).encode()
    (HERE/'MusicHall.json.gz').write_bytes(gzip.compress(payload,mtime=0))
    for name,rows in [('interior',hall.contacts()),('lights',light_points)]:
        (HERE/(name+'.json')).write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'MusicDetail.blend'),compress=True,relative_remap=False)
