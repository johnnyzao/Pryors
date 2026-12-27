from PIL import Image,ImageOps
from pathlib import Path
src=Path(__file__).resolve().parent.parent/'Shared/Town'
for channel in ['BaseColor','Normal','ORM']:
    im=Image.open(src/f'T_Town_Brick_{channel}.png').convert('RGB')
    if channel=='BaseColor':
        im=ImageOps.colorize(im.convert('L'),'#251e19','#f1b386')
    if channel=='Normal':
        a,b,c=im.split()
        im=Image.merge('RGB',(a,ImageOps.invert(b),c))
    im.save('tiles/brick_'+channel+'.png')
