"""Draws the cm ruler on pictures of views.py. python grid.py folder name:view:cx:cz:width ..."""
import sys
from PIL import Image,ImageDraw
F=sys.argv[1]
for q in sys.argv[2:]:
    n,v,u,w,W=q.split(':');u,w,W=float(u),float(w),float(W);p=f'{F}/{n}.png';m=Image.open(p).convert('RGB');D=ImageDraw.Draw(m);k=m.width/W;s=-1 if v in'RBK' else 1
    if v=='F':s=1
    X=lambda a:m.width/2+s*(a-u)*k;Y=lambda a:m.height/2-(a-w)*k
    H=W*m.height/m.width
    for a in range(int(u-W/2)-1,int(u+W/2)+2):D.line((X(a),0,X(a),m.height),fill=(90,130,160) if a%5 else (200,120,60));D.text((X(a)+2,2),str(a),fill='yellow')
    for a in range(int(w-H/2)-1,int(w+H/2)+2):D.line((0,Y(a),m.width,Y(a)),fill=(90,130,160) if a%5 else (200,120,60));D.text((2,Y(a)+1),str(a),fill='yellow')
    m.save(p)
