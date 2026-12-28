"""python uvmap.py <weapon folder> size out.png : picture of the UV coloured by zone, triangles drawn"""
import sys,json,numpy as np
from PIL import Image,ImageDraw
W,S=sys.argv[1],int(sys.argv[2]);d=np.load(W+'/levels.npz');j=json.load(open(W+'/uv.json'));C=dict(body='#6b87b0',handguard='#5fa37a',stock='#b08a55',grip='#a8667f',mag='#8a74b8',metal='#9a9a9a',suppressor='#d8d8d8')
im=Image.new('RGB',(S,S),'#181818');D=ImageDraw.Draw(im)
for t,c in zip(d['uv0']*S,j['chart0']):D.polygon([tuple((x,S-y)) for x,y in t],fill=C[j['charts'][c]['zone']],outline='#00000060')
im.save(sys.argv[3])
