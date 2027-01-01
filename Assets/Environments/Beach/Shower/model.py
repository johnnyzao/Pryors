"""Salted timber shower, built in the Beach coordinate system."""
collision((0,0,.06),(1.2,1.2,.12))
if lod == 2:
    box((0,0,.06),(1.2,1.2,.12))
else:
    box((0,0,.045),(1.19,1.19,.09),2)
    boards = (8,6)[lod]
    pitch = 1.2 / boards
    for i in range(boards):
        x = -.6 + (i+.5)*pitch
        box((x,0,.105),(pitch-.012,1.2,.03),3)

def timber(z,r):
    return [(-.48+i*r,j*r,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]

foot = timber(.09,.1)
shoulder = timber(2.14,.1)
join(foot,shoulder,3)
if lod == 0:
    crown = timber(2.18,.042)
    join(shoulder,crown,3)
    face(crown,3)
else:
    face(shoulder,3)
collision((-.48,0,1.13),(.2,.2,2.02))

# Explicit sections keep the pipe circular at both bends and tangent to the riser.
sections = [(.12,-.35,0)]
steps = [3,2,1][lod]
for i in range(steps+1):
    angle = pi*i/(2*steps)
    sections.append((2.207+.118*sin(angle),-.232-.118*cos(angle),angle))
for i in range(steps+1):
    angle = pi/2 + pi*i/(2*steps)
    sections.append((2.207+.118*sin(angle),.096-.118*cos(angle),angle))
sections.append((2.171,.214,pi))
sides = [6,5,4][lod]
for idx,(z,x,angle) in enumerate(sections):
    radial = Z*sin(angle)-X*cos(angle)
    ring = [V((x,0,z))+.025*(Y*cos(2*pi*j/sides)+radial*sin(2*pi*j/sides)) for j in range(sides)]
    if idx:
        join(last,ring,9)
    last = ring
collision((-.35,0,1.162),(.05,.05,2.084))
collision((-.068,0,2.305),(.566,.05,.062))
collision((.214,0,2.151),(.19,.19,.102))

# Flared bell and recessed dark spray plate.
def bell(z,r):
    return [V((.214+r*cos(2*pi*i/count),r*sin(2*pi*i/count),z)) for i in range(count)]

count = [10,7,5][lod]
rim = bell(2.10,.109)
cap(rim[::-1],5)
if not lod:
    lip = bell(2.132,.105)
    join(rim,lip,9)
    rim = lip
neck = bell(2.174,.033)
join(rim,neck,9)
cap(neck,9)
if not lod:
    pipe([(.214,0,2.173),(.214,0,2.205)],.034,9,6)
    for z in (.72,1.836):
        box((-.35,0,z),(.066,.138,.047),9)
    box((-.37,0,1.12),(.025,.146,.169),9)
    pipe([(-.374,0,1.12),(-.28,0,1.12),(-.265,0,1.12)],[.056,.048,.036],9,8)
    pipe([(-.268,0,1.12),(-.244,0,1.12)],.032,5,6)
else:
    pipe([(-.384,0,1.12),(-.245,0,1.12)],.05,9,5)
