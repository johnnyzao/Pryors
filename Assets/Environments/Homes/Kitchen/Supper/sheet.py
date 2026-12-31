"""Pack the approved kitchen studies into a shared sheet for the three appliance bodies and doors."""
from pathlib import Path
from PIL import Image
import json
root=Path(__file__).parent
src=root/'finishes/maps'
tiles={}
for i,key in enumerate('Kiln Sauce Fold Aluminium Lid Case Oxide Number Rubber Iron Key Steel Liner Handle Pearl Pane'.split()):
    col,row=i%4,i//4
    tiles[key]=[col*512+6,row*512+6,500,500]
for tag,channel in [('BaseColor','Base'),('Normal','Normal'),('ORM','ORM')]:
    image=Image.new('RGB',(2048,2048))
    for k,(x,y,w,h) in tiles.items():
        tile=Image.open(src/f'{k}_{channel}.png').convert('RGB').resize((w,h),Image.Resampling.LANCZOS)
        image.paste(tile,(x,y))
        for i in range(1,7):
            image.paste(tile.crop((0,0,1,h)),(x-i,y))
            image.paste(tile.crop((w-1,0,w,h)),(x+w-1+i,y))
            image.paste(image.crop((x-6,y,x+w+6,y+1)),(x-6,y-i))
            image.paste(image.crop((x-6,y+h-1,x+w+6,y+h)),(x-6,y+h-1+i))
    image.save(root/f'T_HomeSupper_{tag}.png')
(root/'regions.json').write_text(json.dumps(tiles,indent=2))
