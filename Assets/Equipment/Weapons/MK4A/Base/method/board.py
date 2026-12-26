"""python board.py out.png columns "caption=picture" ... : a labelled comparison sheet"""
import sys
from PIL import Image,ImageDraw,ImageFont
o,c=sys.argv[1],int(sys.argv[2]);I=[a.split('=',1) for a in sys.argv[3:]];w=1900//c+200;P=[(t,Image.open(p).convert('RGB')) for t,p in I];P=[(t,i.resize((w,round(i.height*w/i.width)),Image.LANCZOS)) for t,i in P];h=max(i.height for _,i in P)+54;r=-(-len(P)//c)
O=Image.new('RGB',(w*c+12*(c-1),h*r+12*(r-1)),'#17181a');D=ImageDraw.Draw(O);f=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',27)
for n,(t,i) in enumerate(P):x,y=n%c*(w+12),n//c*(h+12);O.paste(i,(x,y+54));D.text((x+14,y+9),t,font=f,fill='#f0f0f0')
O.save(o)
