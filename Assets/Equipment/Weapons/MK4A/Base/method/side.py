"""python side.py out.png a.png b.png ... : stacks pictures two by two"""
import sys
from PIL import Image
I=[Image.open(p).convert('RGB') for p in sys.argv[2:]];w=max(i.width for i in I)
c=1 if len(I)<3 else 2;r=-(-len(I)//c);h=max(i.height for i in I);O=Image.new('RGB',(w*c,h*r))
for n,i in enumerate(I):O.paste(i,(n%c*w,n//c*h))
O.thumbnail((2500,2500));O.save(sys.argv[1])
