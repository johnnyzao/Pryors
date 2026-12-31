"""Build a transparent dirt overlay for the two paved drives. One pixel per cm."""
from PIL import Image,ImageDraw,ImageFilter
import random,math
from pathlib import Path
r=random.Random(137)
canvas=Image.new('RGBA',(512,2048))
d=ImageDraw.Draw(canvas)
for centre in (166,337):
    for y in range(26,2025,9):
        x=centre+int(9*math.sin(y*.004))
        a=int(48+32*math.sin(y*.014)+r.randrange(-12,16))
        if a<20:continue
        for sign in (-1,1):
            d.line((x+sign*2,y,x+sign*10,y+4),(30,24,17,a),4)
            d.line((x+sign*10,y+5,x+sign*10,y+9),(32,30,27,a//2),2)
for i in range(42):
    x=r.choice((r.randrange(5,31),r.randrange(480,505)))
    y=r.randrange(30,2000)
    for j in range(120):
        u,v=r.gauss(x,8),r.gauss(y,23)
        b=r.uniform(.5,5)
        d.ellipse((u-b,v-b,u+b,v+b),(54,53,25,r.randrange(27,107)))
for i in range(13):
    x,y=r.randrange(22,473),r.randrange(70,1980)
    angle=r.random()*6.28
    for j in range(26):
        angle+=r.uniform(-.75,.75)
        u,v=x+7*math.cos(angle),y+7*math.sin(angle)
        d.line((x,y,u,v),(38,32,28,r.randrange(55,155)),1 if j>6 else 2)
        x,y=u,v
for x,y in [(237,431),(343,1615),(246,1463),(198,762)]:
    for j in range(80):
        u,v=r.gauss(x,10),r.gauss(y,14)
        b=r.uniform(2,11) if j<20 else r.uniform(.4,2.4)
        d.ellipse((u-b,v-b,u+b,v+b),(22,18,14,r.randrange(89,184)))
for i in range(160):
    x,y=r.choice((r.randrange(6,76),r.randrange(450,507))),r.randrange(12,2034)
    a=r.uniform(-3,3)
    d.polygon([(x+math.cos(a+t)*b,y+math.sin(a+t)*b) for t,b in [(0,6),(1.2,3),(3.14,5),(4.5,2)]],(r.randrange(75,148),63,24,194))
canvas.filter(ImageFilter.GaussianBlur(.42)).save(Path(__file__).with_name('T_HomeDrive.png'))
