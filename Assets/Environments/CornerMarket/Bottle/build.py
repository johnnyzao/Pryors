"""Reproduce the amber bottle. Run with Python for the sheet, then Blender 4.5 for the meshes."""
from pathlib import Path
import math
import json

HERE = Path(__file__).resolve().parent
NAME = "SM_MarketBottle"
MAPS = {"base": "Amber_Base.png", "normal": "Amber_Normal.png", "orm": "Amber_ORM.png"}


def sheet():
    import numpy as np
    import cv2
    from PIL import Image, ImageDraw
    cv2.setNumThreads(1)
    n = 1024
    rng = np.random.default_rng(42)
    iy, ix = np.indices((n, n))
    u, z = (ix+.5)/n, (1-(iy+.5)/n-.02)/.96
    wave = lambda c, w: np.exp(-((z-c)/w)**2)
    sat = lambda x: np.clip(x, 0, 1)
    # Same UV rectangle in all three LODs. A thin seam at the rear resides outside the paper.
    grain = rng.normal(0, 1, (n, n))
    cloud = cv2.resize(rng.normal(0, 1, (48, 48)), (n, n), interpolation=cv2.INTER_CUBIC)
    glass = (.63+.28*sat((z-.045)*13)+.34*wave(.12, .023)+.30*wave(.689, .014)
             -.22*wave(.094, .01)-.20*wave(.787, .006))
    col = np.array([146., 58., 16.])*glass[..., None]+(grain*1.9+cloud*1.8)[..., None]
    head = (z > .79) & (z < .836)
    col[head] = [130, 85, 44]
    relief = .02*grain + .07*cloud
    rough = .20+.016*grain+.015*cloud
    metal = np.zeros_like(rough)
    # Height of the glass foot, crimp and the fine ribs of the cap.
    relief += .55*wave(.095, .002)+.5*wave(.785, .002)
    cap = z >= .835
    ribs = (z > .902) & (z < .976)
    rib = (.5+.5*np.cos(2*np.pi*44*u))**1.8
    relief += 2.8*rib*ribs + wave(.84,.002)+wave(.877,.002)+wave(.982,.003)
    vtd = HERE.parents[2] / "Shared/Materials/Dock07/steel"
    steel = np.array(Image.open(vtd/"steel_basecolor.png").convert("L")).astype(float)
    steel -= np.median(steel)
    col[cap] = [37,31,29]+(steel*.24+grain*3+13*rib*ribs)[cap,None]
    rough[cap] = (.39+.02*grain+.025*cloud)[cap]
    metal[cap] = .31
    gold = ((z > .979) & (z < .993)) | ((wave(.875,.002)+wave(.897,.003)+wave(.84,.002)+
            .45*wave(.026,.01))*(.46*cloud+.23*grain+.4) > .67)
    col[gold] = [183,129,69]+(steel*.35+grain*5)[gold,None]
    metal[gold], rough[gold] = .57, .33
    # Arched paper die cut, worn fold and double rules. Local y increases towards the heel.
    x, y = (u-.5)/.333, (.593-z)/.335
    a = np.abs(x)
    top = .10*(1-np.cos(np.pi*sat(a/.36)))/2+.067*(1-np.cos(np.pi*sat((a-.34)/.092)))/2
    edge = np.minimum.reduce([.5-a, y-top, 1-y]) + grain*.0009
    fold = x + .62*y - 1.01 + cloud*.002
    paper = (edge>=0) & (fold < .067)
    ink = ((edge>.031) & (edge<.046)) | ((edge>.055) & (edge<.061))
    stamp = Image.new("L", (n,n))
    draw = ImageDraw.Draw(stamp)
    def at(x, y):
        return (round((.50+x*.333)*n),round((.98-(.593-y*.335)*.96)*n))
    def line(points, width=2):
        draw.line([at(*p) for p in points], fill=255, width=width)
    def oval(cx, cy, r, value=255):
        draw.ellipse([at(cx-r,cy-r),at(cx+r,cy+r)], fill=value)
    def poly(points):
        draw.polygon([at(*p) for p in points], fill=255)
    poly([(-.115,.2),(-.088,.276),(.088,.276),(.115,.2),(.065,.229),(.052,.185),
          (.032,.213),(0,.155),(-.032,.213),(-.052,.185),(-.065,.229)])
    for j in [-1,0,1]:
        oval(j*.112,.152+abs(j)*.048,.013)
        oval(j*.05,.243,.009,0)
    line([(-.086,.288),(.086,.288)], 4)
    for side in (-1,1):
        def branch(t):
            return (side*(.05+.194*math.sin(1.74*t)),.708-.10*t-.30*t*t)
        line([branch(i/32) for i in range(33)])
        for i in range(8):
            t = (i+.65)/9
            p, q = branch(t), branch(t+.11)
            tx, ty = q[0]-p[0], q[1]-p[1]
            length = math.hypot(tx,ty)
            for f in (-1,1):
                dx,dy = (.060*tx-f*.035*ty)/length,(.060*ty+f*.035*tx)/length
                poly([p, (p[0]+dx/2+dy*.18,p[1]+dy/2-dx*.18),
                      (p[0]+dx,p[1]+dy), (p[0]+dx/2-dy*.18,p[1]+dy/2+dx*.18)])
    ink |= np.array(stamp)>0
    fibres = grain*6 + cloud*4 + steel*.22
    col[paper] = [220.,185.,133.]+fibres[paper,None]
    col[paper & ink] = [99.,54.,24.]+fibres[paper & ink,None]
    turned = paper & (fold>0)
    col[turned] = [193.,146.,90.]+fibres[turned,None]
    relief[paper] = (1.0+.044*grain+.055*cloud-.13*ink)[paper]
    relief[turned] += 1.4
    rough[paper] = (.73-.15*ink+.03*grain)[paper]
    height = cv2.GaussianBlur(relief, (3,3), .61)
    dy, dx = np.gradient(height)
    normal = np.stack([-dx*1.65,dy*1.65,np.ones_like(dy)],axis=2)
    normal /= np.linalg.norm(normal,axis=2,keepdims=True)
    ao = sat(.99-.53*np.maximum(0,cv2.GaussianBlur(height,(13,13),2)-height)
             -.23*wave(.89,.008)-.18*wave(.834,.009)-.16*wave(.034,.026))
    orm = np.stack([ao, sat(rough), metal],axis=2)
    for key, pixels in [("base", col), ("normal", 127.5*(1+normal)), ("orm", 255*orm)]:
        Image.fromarray(np.round(np.clip(pixels,0,255)).astype("uint8")).resize((512,512), Image.Resampling.LANCZOS).save(HERE/MAPS[key])
    (HERE/"manifest.json").write_text(json.dumps({"materials":{"Amber":MAPS},"screens":[1,.085,.029]},indent=2))


def meshes(b):
    b.ops.wm.read_factory_settings(use_empty=True)
    mat = b.data.materials.new("Amber")
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    def connect(a, out, c, pin):
        tree.links.new(a.outputs[out], c.inputs[pin])
    def node(name, x, y):
        obj = tree.nodes.new(name)
        obj.location = x, y
        return obj
    textures = {}
    for j,(key, file) in enumerate(MAPS.items()):
        tex = node("ShaderNodeTexImage",-880,450-j*310)
        tex.image = b.data.images.load(str(HERE/file))
        if j: tex.image.colorspace_settings.name = "Non-Color"
        textures[key] = tex
    connect(textures["base"],0,shader,"Base Color")
    nm = node("ShaderNodeNormalMap",-420,110)
    connect(textures["normal"],0,nm,"Color")
    connect(nm,0,shader,"Normal")
    split = node("ShaderNodeSeparateColor",-440,-205)
    connect(textures["orm"],0,split,0)
    connect(split,1,shader,"Roughness")
    connect(split,2,shader,"Metallic")
    group = b.data.node_groups.new("glTF Material Output","ShaderNodeTree")
    group.interface.new_socket("Occlusion",in_out="INPUT",socket_type="NodeSocketFloat")
    out = node("ShaderNodeGroup",-150,-410)
    out.node_tree = group
    connect(split,0,out,0)
    rings = [(3.77,0),(4.15,.22),(4.3,.73),(4.3,14.25),(4.20,14.9),(3.75,15.77),(2.28,16.75),
             (1.93,17.13),(1.88,19.1),(2.08,19.29),(2.08,20.23),(1.95,20.39),(2.1,20.57),
             (2.1,22.72),(1.99,22.93),(1.77,23.)]
    levels = [(16,range(16)),(10,[0,2,3,5,7,8,9,13,15]),(7,[0,3,5,7,9,15])]
    for lod,(steps,ids) in enumerate(levels):
        profile = [rings[i] for i in ids]
        verts, faces, uv = [], [], []
        for radius,z in profile:
            for j in range(steps):
                t = (j/steps-.5)*math.tau
                verts.append((.01*radius*math.cos(t),.01*radius*math.sin(t),.01*z))
        for i in range(len(profile)-1):
            for j in range(steps):
                indices = [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
                faces.append([a*steps+c%steps for a,c in indices])
                uv.extend([(c/steps,.02+.96*profile[a][1]/23.) for a,c in indices])
        for ring in [0,len(profile)-1]:
            # Triangle fans keep the two planar caps out of the side smoothing group.
            order = list(range(steps)) if ring else list(reversed(range(steps)))
            for k in range(1,steps-1):
                triangle = (order[0],order[k],order[k+1])
                faces.append([ring*steps+j for j in triangle])
                uv.extend([(.5+.011*math.cos(math.tau*j/steps),(.99 if ring else .01)+.008*math.sin(math.tau*j/steps)) for j in triangle])
        name = NAME + (f"_LOD{lod}" if lod else "")
        geo = b.data.meshes.new(name)
        geo.from_pydata(verts,[],faces)
        geo.materials.append(mat)
        uvmap = geo.uv_layers.new(name="UVMap")
        for i,v in enumerate(uv): uvmap.data[i].uv = v
        for f in list(geo.polygons)[:steps*(len(profile)-1)]: f.use_smooth=True
        obj = b.data.objects.new(name,geo)
        b.context.collection.objects.link(obj)
        b.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        b.context.view_layer.objects.active = obj
        b.ops.export_scene.fbx(filepath=str(HERE/(name+".fbx")),use_selection=True,bake_anim=False,axis_forward="-Y",axis_up="Z")
        b.ops.export_scene.gltf(filepath=str(HERE/(name+".glb")),use_selection=True,export_tangents=True,export_format="GLB")
        obj.hide_render = bool(lod)
        obj.hide_set(bool(lod))
    b.ops.file.pack_all()
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(HERE/"MarketBottle.blend"))


if __name__ == "__main__":
    try:
        import bpy
    except ImportError:
        sheet()
    else:
        meshes(bpy)
