"""Three weathered timber pots, retrieved net and a line of four floats.
Rear closures and hidden folds inferred. The upper and third floats retain
their whitewash, the second and lowest expose dark oxidised surfaces.
"""
exec((base/'LobsterPot'/'pot.py').read_text(),globals())
for level in range(3):
    pot(V(((0,-.015,-.038)[level],0,.428*level)),True)
collision((-.015,0,.595),(1.485,.716,1.19))
collision((-.19,.49,.44),(.94,.24,.88))

# The gathered hem spills forwards on the sand. Use an integral count of
# diamond cells on adjacent panels so the net continues over the folds.
profile=[(-.315,1.035),(-.16,1.264),(.05,1.305),(.363,1.094),
         (.451,.727),(.523,.39),(.57,.04),(.70,.009)]
samples=([0,1,2,3,4,5,6,7],[0,2,3,5,6,7],[0,2,3,6,7])[lod]
folds=(6,4,3)[lod]
for j in samples:
    y,z=profile[j]
    strip=[]
    for i in range(folds+1):
        u=i/folds
        wave=.043*(i%2)+.014*sin(j*2.7+i)
        x=-.77+u*(.89+.026*j)+.033*sin(j*1.9+i)
        strip.append(V((x,y+(wave if j>=3 else 0),z+(wave if j<3 else .004*cos(i+j)))))
    if j:
        for i in range(folds):
            u=96+i*576/folds
            v=u+576/folds
            face([prev[i],prev[i+1],strip[i+1],strip[i]],15,
                 [(u,1936),(v,1936),(v,2032),(u,2032)])
    prev=strip

line=[(.07,-.275,1.11),(-.38,-.095,1.329),(-.16,.155,1.314),
      (.018,.431,1.011),(-.167,.531,.753),(-.289,.60,.394),
      (-.254,.65,.16),(-.027,.641,.084),(.213,.664,.024)]
if not lod:
    pipe(line,.018,6,3,False)
for idx,k in [(3,4),(4,10),(5,4),(7,10)]:
    c=V(line[idx])
    r=.084
    sides=5 if not lod else 4
    def belt(z,radius):
        return [c+V((radius*cos(t),radius*sin(t),z))
                for t in (i*2*pi/sides for i in range(sides))]
    bottom=belt(-.035,.076) if not lod else belt(0,r)
    top=belt(.035,.076) if not lod else bottom
    if not lod:
        join(bottom,top,k)
    for i in range(sides):
        face([bottom[(i+1)%sides],bottom[i],c-Z*r],k)
        face([top[i],top[(i+1)%sides],c+Z*r],k)
