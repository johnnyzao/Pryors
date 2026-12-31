"""Pack the approved study maps into two independent sheets. Run maps.py first."""
from pathlib import Path
import json
from PIL import Image
D=Path(__file__).parent
A=D.parents[2]
for name,rects in {
'MissionBoard':dict(Cork=(0,0,640,448),Fold=(640,0,384,320),Rail=(0,448,640,64),Plan=(0,512,512,416),Paper=(640,320,192,192),Ink=(832,320,192,192),Print0=(512,512,256,256),Print1=(768,512,256,256),Print2=(512,768,256,256),Print3=(768,768,256,256),Steel=(0,928,256,96),Tape=(256,928,256,96)),
'PantryJar':dict(Glaze=(0,0,512,512),Cap=(512,0,512,512),Label=(0,512,1024,256),Wrap=(0,768,256,256),Tape=(256,768,256,256),Steel=(512,768,512,256))}.items():
    dest=D/name
    for channel in ['BaseColor','Normal','ORM']:
        atlas=Image.new('RGB',(1024,1024))
        for key,(x,y,w,h) in rects.items():
            f=D/'maps'/f'{key}_{channel}.png'
            if key=='Steel':f=A/'Shared/Materials/Dock07/steel'/f'steel_{channel.lower()}.png'
            if key=='Rail':f=A/'Environments/Interiors/DrawerChest/final'/f'T_HouseFurniture_{channel}.png'
            im=Image.open(f).convert('RGB')
            if key=='Rail':im=im.crop((399,674,1014,697))
            atlas.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        atlas.save(dest/f'T_Home{name}_{channel}.png')
    (dest/'regions.json').write_text(json.dumps(rects,indent=2))
