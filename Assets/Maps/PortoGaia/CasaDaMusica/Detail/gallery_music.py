"""Upper circuit and enlarged concert envelope, before the live actor transform."""
import math
from hall_music import C,S,D,A,W,L,LIGHTS

Z=5.34
RISE=(Z-1.86)/32
RUN=5.5/31
SIDE=6.9
INNER=3.42
LIMIT=8.91
def lift(z):
    return z+1.18*max(z-4.60,0)
def widen(z):
    return 1.82-1.19*min(1,max(0,(z+.25)/4.85))
def move(x,amount):
    return x+math.copysign(amount,x)
def reshape(shell,detail):
    # The common approach, door frames, ticket area, organ, cover and existing
    # downward stairs are carried over at their current installed size.
    for k,points,g in shell.faces:
        lo=min(q.z for q in points)
        hi=max(q.z for q in points)
        for q in points:
            x,y,z=q
            if g=='Retained Porto22':
                if hi<.045 or y < -6.654 or y>12.61:
                    continue
                if abs(x)>5.245 and -6.402<=y<=10.602:
                    q.x=move(x,widen(z))
                q.z=lift(z)
            if g in ('Through entries','Hall enclosure'):
                if abs(x)>7.8:
                    q.x=move(x,.63)
                elif abs(x)>5.075 and abs(x)<5.37:
                    q.x=move(x,1.82)
                q.z=lift(z)
            if g=='Foyer and twin stair' and abs(x)>5.075 and lo>1.85 and hi<1.861 and min(p.y for p in points)<-6:
                q.x=move(x,1.82)
    for k,points,g in detail.faces:
        hi=max(q.z for q in points)
        for q in points:
            x,y,z=q
            if g in ('Hall perimeter','Transom channels','Corrugation crowns'):
                q.x=move(x,.63)
                q.z=lift(z)
            elif g=='Inclined glazing':
                q.x=move(x,widen(z))
            elif g=='Lift joints' or g.startswith('Clerestory'):
                q.z=lift(z)
            elif g=='Acoustic lining':
                if abs(x)>7.6:
                    q.x=move(x,.63)
                    q.z=lift(z)
                elif hi<4 and abs(x)>=4.929 and abs(abs(x)-4.977)>.0001:
                    q.x=move(x,1.82)
            elif g=='Suspended acoustic reflectors':
                q.z=lift(z)
            elif g=='Architectural light troughs' and z>10:
                q.z=5.122 if abs(x)>INNER or y>7.99 else lift(z)
    # Intermediate horizontal seams retain the pour spacing at the taller scale.
    detail.group='Upper lift joints'
    for h in (9.,16.5,19.5,25.5):
        spans = [(-9.027,2.29),(6.09,9.027)] if h>21 else [
            (-9.027,-4.535),(-4.465,4.465),(4.535,9.027)]
        for lo,hi in spans:
            detail.pour(-6.40,lo,hi,h/1.32)
    for lo,hi in ((-5.247,-1.535),(-1.465,1.465),(1.535,5.247)):
        detail.pour(12.55,lo,hi,16.5/1.32)
    for box in shell.boxes:
        x,y,z,X,Y,H=[v/100 for v in box]
        if H<=.026 or y<-6.45 or (y>=10.6 and H<4.6):
            continue
        if H>5.85:
            box[2]=lift(z)*100
            box[5]=lift(H)*100
        if ((abs(y+6.39)<.001 and abs(Y+1.85)<.001)
            or (y<-6.17 and Y>=-6.18 and (Y>10.35 or Y<-6.17)) or (10.37<y<10.4)):
            for idx,t in [(0,x),(3,X)]:
                if abs(t)>8.26 and (H>4.6 or z>=4.425):
                    box[idx]=move(t,.63)*100
                elif 5.079<=abs(t)<=5.361:
                    box[idx]=move(t,1.82)*100
                elif 5.36<abs(t)<8.401:
                    box[idx]=move(t,widen(z))*100
    # Two real, rising stairs start beside the descending runs.
    shell.group='Gallery and ascending stairs'
    detail.group='Gallery finishes'
    def add(k,x,y,h,X,Y,H):
        assert x<X and y<Y and h<H
        shell.box(k,x,y,h,X,Y,H)
        shell.boxes.append([round(v*100,5) for v in (x,y,h,X,Y,H)])
    def floor(x,y,X,Y):
        add(S,x,y,Z-.22,X,Y,Z)
        h=Z-.222
        detail.face(W,[(x,y,h),(X,y,h),(X,Y,h),(x,Y,h)],(0,0,-1))
    def rail(x,y,X,Y,top=Z+.811):
        add(C,x,y,Z,X,Y,top)
        detail.box(W,x+.001,y+.001,top-.026,X-.001,Y-.001,top+.034)
        if not shell.lod:
            # Stop the recessed strip short of abutting parapets. Only the
            # two exposed faces are visible at the foot of a return.
            p,q=Z+.045,Z+.107
            if X-x>Y-y:
                for t,n in ((y-.003,-1),(Y+.003,1)):
                    detail.face(D,[(x+.012,t,p),(X-.012,t,p),(X-.012,t,q),(x+.012,t,q)],(0,n,0))
            else:
                for t,n in ((x-.003,-1),(X+.003,1)):
                    detail.face(D,[(t,y+.012,p),(t,Y-.012,p),(t,Y-.012,q),(t,y+.012,q)],(n,0,0))
    floor(-LIMIT,-6.18,LIMIT,-3.85)
    floor(-LIMIT,7.99,LIMIT,10.38)
    rail(-INNER,-3.94,INNER,-3.85)
    rail(-INNER,7.99,INNER,8.08)
    for s in (-1,1):
        def span(u,v):
            return sorted((s*u,s*v))
        def lane(u,v,y,Y):
            x,X=span(u,v)
            floor(x,y,X,Y)
        def parapet(u,v,y,Y,top=Z+.811):
            x,X=span(u,v)
            rail(x,y,X,Y,top)
        # Close the service pocket below the outer lane, also at the rake.
        x,X=span(SIDE,SIDE+.175)
        add(C,x,-6.18,4.6,X,10.38,Z-.22)
        lane(INNER,5.08,-3.85,7.99)
        lane(SIDE,LIMIT,-3.85,7.99)
        lane(5.08,SIDE,-3.85,-1.85)
        lane(5.08,SIDE,3.65,7.99)
        parapet(INNER,INNER+.095,-3.939,8.079)
        parapet(4.99,5.08,-1.85,3.65)
        parapet(SIDE,SIDE+.09,-1.85,3.65)
        parapet(5.08,SIDE,-1.95,-1.85)
        # Alternating high acoustic piers with short wings, keeping a way
        # past either end via the outer stair return and the two bridges.
        for t in ((-2.25,4.96) if s<0 else (-2.82,5.96)):
            parapet(INNER+.097,4.19,t,t+.37,Z+1.67)
            x,X=span(INNER+.096,4.2)
            detail.box(W,x-.005,t-.025,Z+.025,X+.005,t+.395,Z+1.68)
            for i in range(7 if not shell.lod else 0):
                u=x+.048+i*.115
                detail.box(D,u,t-.034,Z+.07,u+.010,t+.403,Z+1.63)
        for y in (-4.94,8.92):
            parapet(1.46,2.25,y,y+.25)
            parapet(2.25,2.66,y,y+.25,Z+1.58)
        for y in (.16,2.68):
            parapet(7.85,8.855,y,y+.24,Z+1.63)
        for j in range(31):
            y=-1.85+j*RUN
            h=1.86+(j+1)*RISE
            x,X=span(5.08,SIDE)
            add(S,x,y,.025,X,y+RUN,h)
            if shell.lod<2:
                detail.box(D,x+.114,y+.016,h+.001,X-.114,y+.045,h+.004)
            x,X=span(5.08,5.177)
            add(C,x,y,h,X,y+RUN,h+.79)
            detail.box(W,x-.006,y+.001,h+.777,X+.006,y+RUN-.001,h+.82)
            x,X=span(SIDE-.097,SIDE)
            add(C,x,y,h,X,y+RUN,h+.79)
            detail.box(W,x-.006,y+.001,h+.777,X+.006,y+RUN-.001,h+.82)
        x,X=span(5.08,SIDE)
        add(C,x,3.65,.025,X,3.83,Z-.22)
        # Tie each arrival to an acoustic return below.
        x,X=span(5.08,5.24)
        detail.box(W,x-.003,3.633,.04,X+.003,3.848,Z-.23)
    lights=list(LIGHTS)
    for s in (-1,1):
        for j,y in enumerate((-4.55,-.14,4.25,9.12)):
            x=s*(5.91 if j!=1 else 4.26)
            h=8.64
            detail.box(D,x-.795,y-.114,h,x+.795,y+.114,h+.094)
            detail.box(L,x-.756,y-.094,h-.02,x+.756,y+.094,h+.01)
            for sign in (-1,1):
                u=x+sign*.736
                detail.box(A,u-.011,y-.02,h+.06,u+.011,y+.02,lift(11.21))
            lights.append((x,y,h-.156))
    return lights


def stairs(sign):
    return [[5.965*sign,-2.61,1.86]]+[
        [5.965*sign,round(-1.85+RUN*(j+.5),6),round(1.86+RISE*(j+1),6)]
        for j in range(31)]+[[5.965*sign,3.8,Z],[5.965*sign,4.41,Z]]


def circuits():
    """Both crossovers, inner and outer gallery paths and both stair directions."""
    rear=[[-5.965,7.56,Z],[-4.52,8.52,Z],[4.52,8.52,Z],[5.965,7.57,Z]]
    front=[[-4.56,4.41,Z],[-4.56,-4.41,Z],[4.56,-4.41,Z],[4.56,4.41,Z]]
    outer=[[-7.43,4.41,Z],[-7.43,-5.56,Z],[7.43,-5.56,Z],[7.43,4.41,Z]]
    return [stairs(-1)+bridge+stairs(1)[::-1] for bridge in (rear,front,outer)]
