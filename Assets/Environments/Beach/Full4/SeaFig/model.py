# Sea fig. Uneven shoots with rolled edges in pairs along low, forked runners.
tips=[(.535,.124),(.212,.357),(-.303,.282),(-.521,-.091),(-.20,-.368),(.319,-.291)]
core=V((-.038,.02,.025))
def leaf(p,angle,r,h,w,seed):
    axis=V((cos(angle),sin(angle),0))
    side=Z.cross(axis)
    roll=.26*sin(seed*4)
    t=p+r*axis+h*Z+side*(.4*w*cos(seed*1.8))
    raised=p.lerp(t,.29)+Z*(.017+h*.14)
    up=(t-p).cross(side).normalized()
    b=raised-w*side+Z*(roll*w)
    c=raised+w*side-Z*(roll*w)
    bend=p.lerp(t,.79)+Z*(.011+h*.12)-side*w*.45
    normal=[(up-.35*axis).normalized(),(.65*up-side).normalized(),(.65*up+side).normalized(),(.75*Z-.52*side).normalized(),(.7*up+.5*axis).normalized()]
    points=[p,b,c,bend,t]
    u=74+(seed*119)%1860
    tex=[(u,1546),(u-58,1582),(u+58,1582),(u-22,1626),(u,1653)]
    tris=[(0,1,2),(1,3,2),(3,4,2)] if lod<2 else [(0,1,4),(0,4,2)]
    for ids in tris:face([points[i] for i in ids],12,[tex[i] for i in ids],[normal[i] for i in ids])
for j,(x,y) in enumerate(tips):
    base=core+V((.042*cos(j*2.7),.045*sin(j*4),-.006))
    tip=V((x,y,.019+.009*cos(j)))
    along=(tip-base).normalized()
    right=Z.cross(along).normalized()
    w=.009*right
    face([base-w,tip-w*.6,tip+w*.6,base+w],1)
    turn=atan2(y,x)
    for i in range(([10,10,9,9,9,9],[5,5,4,4,4,4],[2]*6)[lod][j]):
        seed=11*j+i
        node=[1,.51,1,.51,.22,.73,.11,.73,.36,.15][i]
        angle=turn+[.34,-1.2,-.69,.75,-.43,1.21,2.14,-.94,1.39,-1.24][i]+.39*sin(seed*14.75)
        reach=(.122+.045*cos(seed*4.8))*(1+.1*lod)
        h=.063+.038*sin(seed*3.52)+(.067 if node<.53 else 0)
        thick=(.023+.006*sin(8.81*seed))*(1+.32*lod)
        leaf(base.lerp(tip,node),angle,reach,h,thick,seed)
