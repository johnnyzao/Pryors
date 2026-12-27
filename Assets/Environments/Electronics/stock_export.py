"""Split display products from the building and retain exact individual placements."""
def export_products(scene, directory, stock):
    import bpy, json, math, array, gzip
    sources, groups, data = {}, {}, {}
    for obj in list(scene.objects):
        if not obj.get("goods"):
            continue
        key, group = obj["goods"], obj["display"]
        sources.setdefault(key, obj)
        loc, rotation, scale = obj.matrix_world.decompose()
        yaw = rotation.to_euler()
        assert abs(yaw.x)+abs(yaw.y)<.001, obj.name
        row = [key,100*loc.x,-100*loc.y,4+100*loc.z,-math.degrees(yaw.z),*scale]
        display = groups.setdefault(group, dict(front=90-obj["front"], items=[]))
        assert display["front"]==90-obj["front"],group
        display["items"].append([key]+[round(v,4) for v in row[1:]])
    assert groups and max(len(g["items"]) for g in groups.values())<=12
    with gzip.open(directory/'products.bin.gz','wb') as stream:
        for key, source in sorted(sources.items()):
            levels=[]
            for lod in range(3):
                ob=stock.place(key,0,0,0,lod=lod) if key!='tv' else source
                mesh=ob.data
                mesh.calc_loop_triangles()
                section=[]
                for slot, mat in enumerate(mesh.materials):
                    values=array.array('f')
                    for tri in mesh.loop_triangles:
                        if tri.material_index != slot: continue
                        for j in tri.loops:
                            x,y,z=mesh.vertices[mesh.loops[j].vertex_index].co
                            nx,ny,nz=mesh.corner_normals[j].vector
                            u,v=mesh.uv_layers.active.data[j].uv
                            values.extend((100*x,-100*y,100*z,nx,-ny,nz,u,1-v))
                    section.append([mat.name,len(values)//24])
                    assert values
                    stream.write(values.tobytes())
                levels.append(section)
                if ob!=source:bpy.data.objects.remove(ob,do_unlink=True)
            data[key]=levels
    (directory/'products.json').write_text(json.dumps(dict(meshes=data,displays=groups),indent=1))
    print('ES_PRODUCTS',len(sources),'models',len(groups),'displays',sum(len(g["items"]) for g in groups.values()),'products')
