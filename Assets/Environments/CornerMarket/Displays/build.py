"""Export 4 empty shop modules and 15 standalone products. Run in Blender 4.5 in the background."""
from pathlib import Path
import math
import sys
import json

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode=True
from display_tools import begin, block, finish, lathe, poly, sc

WIDTHS=range(-84,85,24)
FRUIT=(-86,-66,-46,-20,0,20,46,66,86)
fixtures={
    'Bay':((55,200,170),(14,54,94,134),(14,-9),WIDTHS),
    'Cooler':((80,200,210),(33,73,113,153),(23,-5),WIDTHS),
    'Fruit':((80,200,80),(69,),(22,0,-22),FRUIT),
    'Window':((45,200,100),(60,100),(11,-10),WIDTHS),
}
groceries=['Tea','Coffee','Rice','Milk','Oil','Beans','Pasta','Oats','Water','Red','Orange','Apple','Pear','Tangerine','Cabbage']
pieces={}
sc.render.resolution_percentage=100
sc.render.resolution_x=1440
sc.render.resolution_y=810
bpy.context.preferences.filepaths.save_version=0


def deck(z,depth,centre,skin,lip,span=200):
    # Two independent returns with narrow folds along a clear 2 m run.
    if lod:
        block(0,centre,z-3,span,depth,3,skin,front=lip,back='bar',skip='b' if lod==2 else '')
        return
    for side in (-1,1):
        u=side*span/4
        block(u,centre-.36,z-3,span*.5-.04,depth-.72,3,skin,back='bar',
              skip='f'+('r' if side<0 else 'l'))
        block(u,centre+depth/2-.36,z-3,span*.5,.72,3,'zinc',front=lip,skip='b'+('r' if side<0 else 'l'))


def bay():
    block(0,-1.2,0,196,47,11,'char',front='flute',skip='dt')
    for s in (-1,1):
        block(s*50,-26,11,99.9,3,156,'char',front='panel',back='enamel',skip='dt')
    for u in (() if lod==2 else (-98.5,0,98.5)):
        block(u,-22.5,11,3,4,156,'char',front='post',skip='dt')
    block(0,-21.5,167,200,12,3,'enamel',front='bar',top='wood')
    for h in fixtures['Bay'][1]:
        deck(h,48,3.5,'enamel','rail' if h in (54,134) else 'bar')
        if lod==0 and h>14:
            for x in (-97,0,97):
                for s in (-1,1):
                    poly('zinc',[(x+s*.76,-20.4,h-3),(x+s*.76,18,h-3),(x+s*.76,-20.4,h-9)],
                         (s,0,0),[(0,0),(1,0),(0,1)])
                poly('char',[(x-.76,-20.4,h-9),(x+.76,-20.4,h-9),(x+.76,18,h-3),(x-.76,18,h-3)],(0,1,-1))
    if lod==0:
        for x in (-98.8,98.8):
            block(x,-1,0,2.4,49,11,'zinc',front='post',skip='dt')


def cooler():
    if lod<2:
        block(0,-1,0,195,74,5,'black',skip='dt')
    block(0,0,5 if lod<2 else 0,200,80,25 if lod<2 else 30,'char',front='grille',skip='dt')
    block(0,0,188,200,80,22,'char',front='black',skip='')
    block(0,-37,30,190,6,158,'char',front='flute',skip='dtlr')
    for s in (-1,1):
        block(s*97.5,0,30,5,80,158,'char',front='zinc',skip='dt')
    for h in fixtures['Cooler'][1]:
        deck(h,70,1.1,'char','bar',190)
    if lod==2:
        return
    for u in (-47,47):
        block(u,26,186,91,9,2,'light',skip='t')
    for s in (-1,1):
        block(s*93.9,34,30,2,4,156,'black',front='bar',skip='d')
    if lod==0:
        for u in (-75,-25,25,75):
            block(u,-31,30,3,3,158,'char',front='post',skip='dt')
            block(u,38.3,186.2,49.5,1.2,1.8,'bar',front='zinc',skip='t')
        # The two shallow control surrounds sit under the top fascia, away from stock.
        block(78,36,184,23,6,4,'black',front='button',skip='t')


def window():
    if lod:
        block(0,0,0,200,44,57,'sage',front='wood',back='wood',skip='dt')
    else:
        block(0,0,0,194,41,7,'char',front='flute',skip='dt')
        for s in (-1,1):
            block(s*50,0,7,99.9,44,50,'sage',front='wood',back='wood',skip='dt')
    for h in fixtures['Window'][1]:
        deck(h,45,0,'wood','bar')
    for x in (-98,0,98):
        block(x,-21,60,4,3,37,'sage',front='post',skip='dt')
    if lod==0:
        for s in (-1,1):
            block(s*98,19,60,3.8,4,37,'sage',front='post',skip='dt')
        if lod==0:
            for u in (-9,9):
                block(u,-22.22,40,9,.44,2,'char',back='bar',skip='f')


def fruit():
    # Open produce bins with shelf contact at Z 69. The customer lip is 5 cm high.
    for u in ((-96,96) if lod else (-96,-33,33,96)):
        for v in (-34,34):
            block(u,v,0,5,5,65,'walnut',skip='dt')
    for s in (-1,1):
        for j in range(5 if lod==0 else 2 if lod==1 else 1):
            step=60/(5 if lod==0 else 2 if lod==1 else 1)
            block(0,s*37.6,4+j*step,200,2,step-1.6,'wood',top='brown')
            block(s*98.8,0,4+j*step,2.4,73.2,step-1.6,'wood',top='brown')
    block(0,0,65,200,80,4,'wood',front='brown',skip='d' if lod==2 else '')
    for u in (-99,-33,33,99):
        block(u,0,69,2,76,11,'wood',top='brown',skip='dfb')
    block(0,39,69,200,2,5,'wood',top='brown',skip='d')
    block(0,-39,69,200,2,11,'wood',top='brown',skip='d')
    if lod==0:
        for u in (-66,0,66):
            block(u,0,58,50,73,7,'walnut',front='brown',skip='t')


def carton(kind,w,d,h):
    if kind in ('Milk','Orange') and lod<2:
        block(0,0,0,w,d,h-4.4,'card',front=kind,back='side',side=kind,skip='t')
        block(0,0,h-4.4,w,d,3.3,'card',front='light',skip='dt',taper=.09)
        block(0,0,h-1.1,w,d*.09,1.1,'card',front='brown',skip='d')
    elif kind in ('Rice','Coffee') and lod<2:
        block(0,0,0,w,d,h-1.3,'card',front=kind,back='side',side=kind,taper=.13)
        block(0,0,h-1.3,w,d*.13,1.3,'brown',top='card',skip='d')
    else:
        block(0,0,0,w,d,h,'card',front=kind,back='side',side=kind)
        if lod==0:
            block(0,0,h,w-.4,d*.37,.12,'card',top='light',skip='d')


def bottle(kind):
    colour,r,h,cap={'Oil':('amber',4.8,26.8,'sage'),'Water':('frost',4.35,25.9,'zinc'),
                    'Red':('gbottle',4.1,27.8,'black')}[kind]
    if lod==0:
        q=.38 if kind=='Red' else .43
        rings=[(.87,0),(1,.035),(1,.17),(1,.57),(.98,.65),(q,.79),(q,.91),(q+.06,.92),(q+.06,.985),(q,1)]
        labels=[colour,colour,kind,colour,colour,colour,'tin',cap,cap]
    elif lod==1:
        rings=[(1,0),(1,.17),(1,.57),(.4,.8),(.4,1)]
        labels=[colour,kind,colour,cap]
    else:
        rings=[(1,0),(1,.63),(.4,.8),(.4,1)]
        labels=[kind,colour,cap]
    lathe(0,0,0,[(a*r,b*h) for a,b in rings],(12,8,6)[lod],labels,cap)


def loose_produce(kind):
    r,label={'Apple':(4.8,'fruit0'),'Tangerine':(4.9,'fruit1'),'Pear':(4.3,'fruit2'),
             'Cabbage':(8.15,'fruit6')}[kind]
    profiles={
        'Pear':[(.48,0),(.9,.3),(1,.83),(.92,1.35),(.57,2.01),(.40,2.53),(.19,2.61)],
        'Apple':[(.49,0),(.89,.41),(1,.98),(.89,1.5),(.53,1.81),(.14,1.68)],
        'Tangerine':[(.37,0),(.8,.28),(1,.78),(.88,1.29),(.61,1.58),(.17,1.71)],
        'Cabbage':[(.46,0),(.88,.34),(1,.81),(.9,1.37),(.56,1.66),(.24,1.77)]}
    levels=profiles[kind]
    if lod==1:
        levels=levels[::2]+([levels[-1]] if len(levels)%2==0 else [])
    if lod==2:
        levels=[levels[0],levels[2],levels[-1]]
    lathe(0,0,0,[(a*r,b*r) for a,b in levels],(12,8,6)[lod],[label]*7,label,0,True)
    h=levels[-1][1]*r
    if kind in ('Pear','Apple'):
        block(0,0,h,.38,.38,1.25,'fruit7',skip='d')
        if lod==0:
            poly('fruit6',[(0,0,h+1.12),(1,-.75,h+1.37),(2.47,-.17,h+1.54),(1.3,.52,h+1.24)],(0,0,1))
    if kind=='Cabbage' and lod<2:
        for m in range(8 if lod==0 else 4):
            a=m*math.tau/(8 if lod==0 else 4)
            u,v=math.sin(a),math.cos(a)
            def leaf(radius,tangent,height):
                return (r*(u*radius+v*tangent),r*(v*radius-u*tangent),r*(height+.78))
            fold=.97+.06*math.cos(m*4)
            poly('fruit2' if m%3==0 else label,[leaf(1.02,0,0),leaf(.72,.42,.71),
                 leaf(.25,.15,fold),leaf(.8,-.4,.69)],(u,v,1))


def goods(kind):
    if kind in ('Apple','Pear','Cabbage','Tangerine'):
        loose_produce(kind)
    elif kind in ('Oil','Water','Red'):
        bottle(kind)
    elif kind=='Beans':
        profile=[(4.38,0),(4.5,.51),(4.3,.94),(4.3,11.56),(4.52,12.06),(4.37,12.53)]
        labels=['tin','tin',kind,'tin','tin']
        if lod:
            profile=[(4.4,0),(4.4,.6),(4.4,12.1),(4.4,12.53)]
            labels=['tin',kind,'tin']
        lathe(0,0,0,profile,(12,8,6)[lod],labels,'lid')
    else:
        carton(kind,*{'Tea':(12,6.9,13.2),'Coffee':(11.6,8.7,18.3),'Rice':(15,9.3,21.8),
                      'Pasta':(11,7,24.8),'Oats':(15,9,22.9),'Milk':(9.7,9.7,23.5),'Orange':(10.1,9.8,24.1)}[kind])


def export(kind,number):
    begin()
    if kind in fixtures:
        {'Bay':bay,'Fruit':fruit,'Cooler':cooler,'Window':window}[kind]()
        name='SM_Market'+kind
    else:
        goods(kind)
        name='SM_MarketGoods_'+kind
    file_name=name if not lod else name+f'_LOD{lod}'
    obj,triangles=finish(file_name,pieces[name]['size_cm'] if lod else None)
    bpy.context.view_layer.update()
    size=[round(float(i*100),3) for i in obj.dimensions]
    assert abs(min(p[2] for p in obj.bound_box))<1e-5,(name,'foot')
    if kind in fixtures:
        expected,zs,xs,ys=fixtures[kind]
        assert all(abs(a-b)<.01 for a,b in zip(size,expected)),(name,size,expected)
        boxes=[[0,0,expected[2]/2,*expected]]
        slots=[[x,y,z] for z in zs for x in xs for y in ys]
    else:
        assert all(a<=b for a,b in zip(size,[18,20,28])),(name,size)
        boxes=[]
        slots=[]
    if not lod:
        pieces[name]={'size_cm':size,'boxes':boxes,'slots_cm':slots,'triangles':[]}
    assert size==pieces[name]['size_cm'],(file_name,size,pieces[name]['size_cm'])
    bpy.ops.export_scene.fbx(filepath=str(HERE/(file_name+'.fbx')),use_selection=True,
        object_types={'MESH'},axis_forward='-Y',axis_up='Z',global_scale=1.,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE',bake_anim=False,add_leaf_bones=False,mesh_smooth_type='FACE',
        use_triangles=True,use_tspace=True,path_mode='STRIP')
    pieces[name]['triangles'].append(triangles)
    obj.select_set(False)
    # This arrangement exists only in the editable sheet, never in the individual FBXs.
    obj.location=(0,(number-1.5)*2.18,0) if kind in fixtures else (1.45,(number-11)*.265,0)
    print('DISPLAY',file_name,size,triangles)
    return obj


for lod in range(3):
    objs=[export(kind,i) for i,kind in enumerate([*fixtures,*groceries])]
    for obj in objs:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(HERE/f'MarketDisplays_LOD{lod}.glb'),use_selection=True,
                             export_tangents=True,export_image_format='AUTO',export_apply=False)
    for obj in objs:
        obj.select_set(False)
        obj.hide_render=lod>0
        obj.hide_set(lod>0)
bpy.ops.file.pack_all()
bpy.context.view_layer.objects.active=bpy.data.objects['SM_MarketBay']
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'MarketDisplays.blend'))
manifest={'pieces':pieces,'materials':{'CornerStock':{'base':'../Stock/T_CornerStock_BaseColor.png',
                  'normal':'../Stock/T_CornerStock_Normal.png','orm':'../Stock/T_CornerStock_ORM.png'}}}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
