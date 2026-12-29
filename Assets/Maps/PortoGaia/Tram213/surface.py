"""Pack existing Dock07 VTD materials and destination lettering into shared trims."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageFont,ImageDraw
here=Path(__file__).resolve().parent
library=here.parents[2]/'Shared/Materials/Dock07'
tiles=[
 ('navy','a66a35'),('navy','ecd9ac'),('gate','764126'),('lamp','302e2c'),
 ('steel','a39b88'),('rubber','85382b'),('lamp','58534b'),('light','fbe9bf'),
 ('paint','a12119'),('steel','bb904e'),('rubber','403b37'),('lamp','1c1a18'),
 ('lamp','191915'),('lamp','191915'),('navy','a66a35'),('gate','503021')]
for channel,key in [('basecolor','Color'),('normal','Normal'),('orm','ORM')]:
    image=Image.new('RGB',(2048,2048))
    for k,(src,color) in enumerate(tiles):
        a=np.array(Image.open(library/src/f'{src}_{channel}.png').convert('RGB').resize((512,512)),float)
        y,x=np.indices((512,512))
        if channel=='basecolor':
            a=a-np.mean(a,(0,1))+np.array(list(bytes.fromhex(color)))
            if k in (2,15):
                a+= (4*np.sin(.41*x+np.sin(.02*y))+6*np.sin(.14*x+.6*np.sin(.03*y+x*.007)))[:,:,None]
            if k in (0,1,2,5,15):
                edge=np.minimum.reduce([x,y,511-x,511-y])
                a*=1-.22*np.exp(-np.maximum(0,edge-11)/9)[:,:,None]
        elif channel=='orm' and k in (2,5,15):
            a[:,:,2]=0
            a[:,:,1]=np.clip(a[:,:,1]-a[:,:,1].mean()+110,65,155)
        tile=Image.fromarray(np.uint8(a.clip(0,255)))
        if k in (12,13,14) and channel=='basecolor':
            label=('CARMO','22','213')[k-12]
            font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',160)
            mask=Image.new('L',(900,220))
            ImageDraw.Draw(mask).text((12,0),label,font=font,fill=255)
            mask=mask.crop(mask.getbbox()).resize((414,338))
            tile.paste('#f2e7cb' if k!=14 else '#391f13',(49,87,463,425),mask)
        image.paste(tile,(k%4*512,k//4*512))
    image.save(here/f'T_Tram213_{key}.png')
