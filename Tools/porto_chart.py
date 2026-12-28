"""Rasterize the level data in the existing chart coordinate convention."""
from pathlib import Path
import json
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parents[1]
data=json.loads((root/'Assets/Maps/PortoGaia/River/layout.json').read_text(encoding='utf8'))
canvas=Image.new('RGBA',(3840,2944),(86,203,214,255))
brush=ImageDraw.Draw(canvas)
def pixel(p):
    x,y=p
    return (1920+y*3840/2040,1472-x*3840/2040)
for bank in data['banks']:brush.polygon(list(map(pixel,bank)),fill='#e8dfcb')
for square in data['squares']:brush.polygon(list(map(pixel,square['p'])),fill='#d4cbb9')
for r in data['roads']+data['access']:
    brush.line(list(map(pixel,r['p'])),fill='#9d9fb9',width=round(r['w']*3840/2040),joint='curve')
for b in data['buildings']:
    brush.polygon(list(map(pixel,b['p'])),fill='#bd8d77',outline='#926956',width=2)
canvas.resize((1920,1472),Image.Resampling.LANCZOS).save(root/'Assets/Interface/HUD/PortoGaiaChart.png')
