"""Blender 4.5 display tools. Adapted from the approved Corner Market stock builder."""
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent.parent/'Stock'
REG = json.loads((HERE/'regions.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine='CYCLES'
sc.unit_settings.system='METRIC'
mat=bpy.data.materials.new('CornerStock')
mat.use_nodes=True
mat.use_backface_culling=True
tree=mat.node_tree
shader=tree.nodes['Principled BSDF']
shader.location=(40,100)
connect=tree.links.new


def sampler(name,y,data):
    t=tree.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(str(HERE/f'T_CornerStock_{name}.png'))
    t.image.colorspace_settings.name='Non-Color' if data else 'sRGB'
    t.location=(-720,y)
    return t


base=sampler('BaseColor',480,False)
norm=sampler('Normal',-245,True)
orm=sampler('ORM',120,True)
connect(base.outputs[0],shader.inputs['Base Color'])
sep=tree.nodes.new('ShaderNodeSeparateColor')
sep.location=(-320,130)
connect(orm.outputs[0],sep.inputs[0])
connect(sep.outputs[1],shader.inputs['Roughness'])
connect(sep.outputs[2],shader.inputs['Metallic'])
normal=tree.nodes.new('ShaderNodeNormalMap')
normal.location=(-320,-200)
connect(norm.outputs[0],normal.inputs['Color'])
connect(normal.outputs[0],shader.inputs['Normal'])
output=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
output.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
occlusion=tree.nodes.new('ShaderNodeGroup')
occlusion.node_tree=output
occlusion.location=(-315,440)
connect(sep.outputs[0],occlusion.inputs[0])
# Assembly U points toward the viewer's right and V toward the viewer.
# UE (V, -U, Z) cm, Blender (V, U, Z) m.
def pos(point):
    u,v,z=point
    return Vector((v*.01,u*.01,z*.01))


def vector(normal):
    u,v,z=normal
    return Vector((v,u,z)).normalized()

quad=((0,1),(1,1),(1,0),(0,0))
def poly(label,points,normal,uv=quad,smooth=None):
    if len(points)>4:
        # Convex caps must be triangles for MikkTSpace, including in the packed scene.
        for i in range(1,len(points)-1):
            ids=(0,i,i+1)
            poly(label,[points[j] for j in ids],normal,[uv[j] for j in ids])
        return
    x,y,w,h=REG[label]
    pts=[pos(q) for q in points]
    ns=[vector(q) for q in smooth] if smooth else [vector(normal)]*len(pts)
    coords=[((x+u*w)/1024,1-(y+v*h)/2048) for u,v in uv]
    if (pts[1]-pts[0]).cross(pts[2]-pts[0]).dot(vector(normal)) < 0:
        pts.reverse()
        ns.reverse()
        coords.reverse()
    index=len(vertices)
    vertices.extend(pts)
    normals.extend(ns)
    uvs.extend(coords)
    faces.append(tuple(range(index,index+len(pts))))


def block(x,y,z,w,d,h,skin,*,front=None,top=None,side=None,back=None,skip='',taper=1):
    """From bottom centre. Local Y points towards the customer."""
    l,r=x-w/2,x+w/2
    b,f=y-d/2,y+d/2
    a,k=y-d*taper/2,y+d*taper/2
    t=z+h
    if 'f' not in skip:
        poly(front or skin,[(l,f,z),(r,f,z),(r,k,t),(l,k,t)],(0,1,0))
    if 'b' not in skip:
        poly(back or skin,[(r,b,z),(l,b,z),(l,a,t),(r,a,t)],(0,-1,0))
    if 'l' not in skip:
        poly(side or skin,[(l,b,z),(l,f,z),(l,k,t),(l,a,t)],(-1,0,0))
    if 'r' not in skip:
        poly(side or skin,[(r,f,z),(r,b,z),(r,a,t),(r,k,t)],(1,0,0))
    if 't' not in skip:
        poly(top or skin,[(l,k,t),(r,k,t),(r,a,t),(l,a,t)],(0,0,1))
    if 'd' not in skip:
        poly(skin,[(l,b,z),(r,b,z),(r,f,z),(l,f,z)],(0,0,-1))


def lathe(x,y,z,levels,n,materials,lid,rotation=0,fruit=False):
    """Counter-clockwise angular run on a turned cover with the print centred at its front."""
    angles=[math.tau*(i/n-.5) for i in range(n+1)]
    dirs=[(math.sin(a+rotation),math.cos(a+rotation)) for a in angles]
    def ring(r,z1):
        return [(x+dx*r,y+dy*r,z+z1) for dx,dy in dirs]
    poly(materials[0],ring(*levels[0])[:-1],(0,0,-1),[(.5+.49*u,.5-.49*v) for u,v in dirs[:-1]])
    for j,((r,h),(q,k)) in enumerate(zip(levels,levels[1:])):
        lower,upper=ring(r,h),ring(q,k)
        lab=materials[j]
        slope=(r-q)/(k-h)
        grad=[(dx,dy,slope) for dx,dy in dirs]
        if fruit:
            mid=levels[-1][1]*.5
            lower_n=[(dx*r,dy*r,h-mid) for dx,dy in dirs]
            upper_n=[(dx*q,dy*q,k-mid) for dx,dy in dirs]
        for i in range(n):
            a,b=i/n,(i+1)/n
            if lab in products:
                a,b=max(.01,(a-.25)*2),min(.99,(b-.25)*2)
                if b-a<.02:
                    a,b=(0,.06) if i<n/2 else (.94,1)
            u1,u2=(1-j/(len(levels)-1),1-(j+1)/(len(levels)-1)) if fruit else (1,0)
            ns=([lower_n[i],lower_n[i+1],upper_n[i+1],upper_n[i]] if fruit else
                [grad[i],grad[i+1],grad[i+1],grad[i]])
            face_normal=tuple(sum(row[k] for row in ns) for k in range(3)) if fruit else grad[i]
            poly(lab,[lower[i],lower[i+1],upper[i+1],upper[i]],face_normal,
                 [(a,u1),(b,u1),(b,u2),(a,u2)],ns)
    r,h=levels[-1]
    poly(lid,ring(r,h)[:-1],(0,0,1),[(.5+.49*u,.5-.49*v) for u,v in dirs[:-1]])


products=list(REG)[:32]

vertices,faces,normals,uvs=[],[],[],[]
def begin():
    for a in (vertices,faces,normals,uvs):
        a.clear()


def finish(name,expected=None):
    if expected:
        # Keep the entire footprint when a distant level drops a leaf, seam or facet.
        scale=Vector([expected[i]*.01/(max(v[i] for v in vertices)-min(v[i] for v in vertices))
                      for i in range(3)])
        for i,v in enumerate(vertices):
            vertices[i]=Vector([v[k]*scale[k] for k in range(3)])
            normals[i]=Vector([normals[i][k]/scale[k] for k in range(3)]).normalized()
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv',[x for v in uvs for x in v])
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    mesh.normals_split_custom_set(normals)
    obj=bpy.data.objects.new(name,mesh)
    sc.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    return obj, sum(len(f)-2 for f in faces)
