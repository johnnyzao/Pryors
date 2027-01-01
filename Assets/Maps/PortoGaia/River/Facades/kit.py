import bpy,sys,json
from pathlib import Path
out=Path(__file__).parent
sys.path.insert(0,str(next(p for p in out.parents if (p/'Pryors.uproject').is_file())/'Tools'))
import foz_parts as kit
kit.PALETTE.update(slate='464E56',oak='786353',stone='B5ADA1',iron='373735',wood='677365',glassA='78807C',glassB='A2AEA9',
                   lip='847E74',plank='876D58',pane='978D79',dark='282829',paint='DED6C7',shade='544D46')
models={}
for n in (0,1,2,3,4,5):
    m=kit.Model()
    m.box(0,.05,0,1.53,.20,1.94,'stone')
    m.panel(0,.16,.09,1.31,.04,1.76,'dark')
    for s in (-1,1):
        m.panel(s*.307,.19,.16,.55,.035,1.18,'glassA' if n else 'glassB')
        m.panel(s*.307,.19,1.41,.55,.035,.36,'glassB')
        if n==2:
            m.panel(s*.307,.22,.16,.55,.035,.68,'pane')
            m.panel(s*.307,.24,.81,.55,.035,.03,'lip')
        if n==0 or (n==4 and s<0) or (n==5 and s>0):
            m.box(s*.96,.24,.1,.53,.105,1.73,('wood' if n==0 else 'slate' if n==4 else 'oak'),yaw=s*(20 if n==0 else 37))
        if n==3:
            m.box(s*.32,.24,.1,.625,.1,1.73,'wood')
            for z in (.24,1.52):m.panel(s*.32,.30,z,.53,.04,.07,'iron')
    m.box(0,.18,-.07,1.68,.56,.14,'lip')
    m.box(0,.10,1.89,1.61,.32,.11,'stone')
    models['Window'+str(n)]=m
m=kit.Model()
m.box(0,.08,-.06,1.78,.22,2.88,'stone')
m.panel(0,.20,0,1.49,.04,2.62,'dark')
for s in (-1,1):
    m.panel(s*.35,.24,.03,.67,.04,2.11,'plank')
    for z in (.22,1.04):m.panel(s*.35,.27,z,.51,.04,.73,'wood')
    m.panel(s*.35,.24,2.22,.65,.04,.31,'glassA')
m.box(.12,.32,.96,.15,.13,.04,'lip')
m.box(0,.12,2.77,1.94,.5,.15,'lip')
models['Door0']=m
m=kit.Model()
m.box(0,.1,0,.50,.29,6.98,'stone')
for h in (.06,.66,3.19,6.65):m.box(0,.12,h,.64,.4,.14,'lip')
models['Pier']=m
m=kit.Model()
m.box(0,.06,0,1.66,.25,.71,'lip')
m.panel(0,.20,.09,1.45,.04,.53,'dark')
for k in range(9):m.panel((k-4)*.16,.24,.09,.033,.03,.53,'iron')
models['Vent']=m
m=kit.Model()
m.box(0,.43,0,3.8,.93,.14,'lip')
# Mitre the handrail and lower rail. Reuse the hidden end caps for
# double-sided uprights on both returns, keeping 108 triangles.
for k in range(15):m.panel((k-7)*(1.8/7),.87,.14,.056,.04,.94,'iron')
for side in (-1,1):
    for y in (.17,.40,.63):
        for face in (-1,1):
            m.panel(side*1.8,y,.14,.051,.018,.94,'iron',yaw=face*90)
for z in (.21,1.03):
    outside=[(-1.83,-.01),(-1.83,.895),(1.83,.895),(1.83,-.01)]
    inside=[(-1.77,-.01),(-1.77,.84),(1.77,.84),(1.77,-.01)]
    for j in range(3):
        base=[outside[j],outside[j+1],inside[j+1],inside[j]]
        corners=[(x,y,h) for h in (z,z+.05) for x,y in base]
        for face in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(2,3,7,6)):
            m.face('iron',*(corners[k] for k in face))
models['Balcony']=m
# Close both triangular ends under the existing clay roof.
m=kit.Model()
for sign in (-1,1):
    m.face('stone',(-sign*.5,sign*.5,0),(sign*.5,sign*.5,0),(0,sign*.5,1))
models['Gable']=m
bpy.ops.wm.read_factory_settings(use_empty=True)
data={}
for name,m in models.items():
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(m.vertices,[],[(i,i+2,i+1) for i in range(0,len(m.vertices),3)])
    assert not mesh.validate()
    attr=mesh.attributes.new('packed','FLOAT_VECTOR','POINT')
    for k,v in enumerate(m.uv):attr.data[k].vector=(*v,0)
    if name!='Gable':
        import bmesh
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bm.normal_update()
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.normal.y < -.999],context='FACES')
        bm.to_mesh(mesh)
        bm.free()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    uv=mesh.uv_layers.new(name='SurfaceID')
    for k,l in enumerate(mesh.loops):uv.data[k].uv=mesh.attributes["packed"].data[l.vertex_index].vector[:2]
    data[name]=[([list(mesh.vertices[j].co) for j in (p.vertices[0],p.vertices[2],p.vertices[1])],list(uv.data[p.loop_start].uv)) for p in mesh.polygons]
    print(name,len(mesh.polygons))
(out/'kit.json').write_text(json.dumps(data))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Porto3.blend'))


# Keep kit.json as the palette control for surveys and legacy placement.
# The opening importer and this Blender document share the same two-level source.
import runpy
runpy.run_path(str(out/'joinery.py'),run_name='__main__')
