"""Reproject the architecture in the larger hall and fit all open stall accessories."""
import bpy,json,os,sys
from pathlib import Path
from mathutils import Vector
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
D=ROOT/'Assets/Maps/PortoGaia/MarketsDetail'
sys.path.insert(0,str(D))
import architecture,author


class Gallery(author.Batch):
    def __init__(self):
        super().__init__(10)
        self.skip=False

    def group(self,title,index):
        self.skip=title.startswith('Fresh counter')
        if not self.skip:
            super().group(title,index)

    def loft(self,*args,**kwargs):
        if not self.skip:
            super().loft(*args,**kwargs)


def build():
    info=json.loads((HERE/'bolhao_large.json').read_bytes())
    sx,sy,sz=info['scale']
    author.FITS[10]['scale']=info['scale']
    author.HERE=HERE
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    front,inside=author.Batch(10),Gallery()
    architecture.bolhao(front,inside)
    for i,(x,y,side,closed) in enumerate(info['islands']):
        if closed:continue
        inside.group(f'Sales island {i:02}',i+2)
        first=len(inside.vertices)
        architecture.bolhao_island(inside,0,side,i%8)
        for j in range(first,len(inside.vertices)):
            u,v,w=inside.vertices[j]
            inside.vertices[j]=Vector((x+u/sx,-y+(v+side*2.7)/sy,w/sz))
    data={}
    for name,batch,exterior in [('SM_BolhaoFronts',front,True),('SM_BolhaoTrading',inside,False)]:
        data[name]=author.export(batch,name,exterior)
        data[name]['cull_cm']=19500 if exterior else 9100
    for image in bpy.data.images:
        if image.source=='FILE':
            image.filepath='//'+Path(os.path.relpath(image.filepath,HERE)).as_posix()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'BolhaoLargeDetail.blend'),compress=True,relative_remap=False)
    (HERE/'large_detail.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':
    build()
