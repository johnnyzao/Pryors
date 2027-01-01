# Torn wrack ribbons curled around ridged shells. Seat the bottom folds in sand.
for i in range([12,8,4][lod]):
    x=-1.42+.242*i*(1,1.51,3.54)[lod]
    y=.115*sin(i*1.51)
    m=[5,3,2][lod]
    a=[];b=[]
    for j in range(m+1):
        t=j/m
        bend=sin(t*5+2*i)
        c=V((x+t*(.24+.17*cos(i)**2),y+.082*bend,.007+.078*sin(t*pi)**2*cos(i+t)**2))
        w=V((-.016*bend,.016+.022*sin(t*pi),.013*cos(6*t+i)))
        a.append(c-w);b.append(c+w)
    join(a,b,12 if i%4==0 else 15,False)
for j in range([11,6,3][lod]):
    x=-1.37+.252*j
    y=.202*cos(j*2.7)
    s=.029+.024*cos(j*3.1)**2
    n=[7,5,4][lod]
    ring=[V((x+s*cos(2*pi*i/n),y+s*.78*sin(2*pi*i/n),-.006)) for i in range(n)]
    for i in range(n):
        face([ring[i],ring[(i+1)%n],(x+.01,y,s*.61)],4 if i%3 else 15)
