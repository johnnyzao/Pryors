# Short irregular trails with the heel separated from the toe impression.
for j in range([2,2,1][lod]):
    for i in range([5,4,4][lod]):
        x=-1.29+i*2.6/(4 if not lod else 3)+.089*sin(i+j)
        side=1 if (i+j)%2 else -1
        y=(j-.5)*.62+side*.11+.08*sin(i)
        a=.15*side-.06*j
        def imprint(v,w,z):
            return (x+v*cos(a)-w*sin(a),y+v*sin(a)+w*cos(a),z)
        n=[7,6,4][lod]
        q=[imprint(.113*cos(2*pi*t/n),.061*sin(2*pi*t/n),0) for t in range(n)]
        for t in range(n):face([q[t],q[(t+1)%n],imprint(.04,0,.016)],15)
        if not lod:
            cap([imprint(-.15+.04*cos(2*pi*t/5),.041*sin(2*pi*t/5),.011) for t in range(5)],15)
