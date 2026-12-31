"""Factory dimensions, measured axles and game-space registration."""
import numpy as np
from police_source import SOURCES,ROOT,WORK
TOOLS=ROOT/'Tools/Atelier/CarBody'
FLEET=ROOT/'Content/Pryors/Fleet'
CARS={
 'stahl':('Captain',None,500,195,146,156,-137,37.5,166,8),
 'karsen':('Patrol',None,468.9,182.9,147,143.45,-125.15,32.5,155,10),
 'adler':('Lieutenant',None,471,183,144,154.5,-130.5,34,157,0)}
def init(slug):
 global car,i,dst,L,H,W,F,A,R,T,fx,ax,r,outer,ratio,rank
 car=slug
 i=['stahl','karsen','adler'].index(car)
 dst=WORK/car
 rank,L,fx,ax,r,outer=SOURCES[car]
 _,_,_,W,H,F,A,R,T,_=CARS[car]
 ratio=(T/2+R*.31)/outer
def choose(*args):return args[i]
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-8)
def interp(x,pairs):return np.interp(x,*zip(*pairs))
def register(p):
 # Map the wheel centres to the existing running gear while leaving the roof and overhangs at scale.
 x,y,z=p.T
 span=np.clip((105-z)/32,0,1)
 dx=interp(x,[(-L/2,0),(ax-r-1,A-ax+r-R),(ax+r+1,A-ax-r+R),(fx-r-1,F-fx+r-R),(fx+r+1,F-fx-r+R),(L/2,0)])
 return np.column_stack((x+span*dx,y*ratio,z*H/choose(149.1,152.05,148.69)))
