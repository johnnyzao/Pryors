"""Four washed limbs. Stations give centre and radius in metres."""
def limb(points, mid, far, row=3, twig=False):
    indices = [range(len(points)),mid,far][lod]
    n = ([4,3,3] if twig else [5,4,3])[lod]
    right = Y
    u = rng.randrange(2000)
    v = row*128+45
    for i in indices:
        p = V(points[i][:3])
        radius = points[i][3]
        tangent = (V(points[min(i+1,len(points)-1)][:3])-V(points[max(i-1,0)][:3])).normalized()
        up = tangent.cross(right).normalized()
        right = up.cross(tangent).normalized()
        ring = [p+radius*(cos(j*2*pi/n)*right+sin(j*2*pi/n)*up) for j in range(n)]
        if i:
            end = u + (p-last).length*440
            for j in range(n):
                k = (j+1)%n
                start = v + 3*j
                face([prev[j],prev[k],ring[k],ring[j]],row,
                     [(u,start),(u,start+24),(end,start+24),(end,start)])
            u = end
        elif not twig:
            cap(ring[::-1],2)
        last,prev = p,ring
    cap(ring,row)

def fork(a,b,c):
    limb([a,b,c],(0,2),(0,2),twig=True)

# Low foreground fork. The heel carries the crossing at the centre.
low = [(-1.07,-.09,.025,.018),(-.91,-.085,.102,.056),(-.52,-.092,.133,.05),
       (-.24,-.113,.132,.047),(.16,-.238,.073,.048),(.47,-.321,.05,.043),
       (.67,-.358,.088,.039),(.94,-.464,.024,.014)]
limb(low,(0,1,3,5,6,7),(0,1,5,6,7))
fork(low[6],(.785,-.326,.117,.028),(.91,-.302,.152,.009))
if not lod:
    limb([low[1],(-1.04,-.127,.106,.009)],(),(),twig=True)

# Rear limb rests on its middle and returns upwards at the right.
rear = [(-.93,.458,.36,.011),(-.755,.432,.314,.03),(-.596,.377,.202,.04),
        (-.255,.246,.146,.036),(.063,.236,.039,.037),(.353,.344,.05,.036),
        (.572,.49,.108,.023)]
limb(rear,(0,2,4,5,6),(0,2,4,6))
fork(rear[2],(-.69,.314,.177,.024),(-.781,.302,.111,.01))
if not lod:
    fork(rear[1],(-.776,.49,.346,.019),(-.803,.52,.397,.007))

# Dark broken stick bridges the rear and front limbs.
short = [(-.36,.368,.249,.021),(-.088,.011,.201,.041),
         (.153,-.14,.176,.043),(.407,-.303,.116,.031)]
limb(short,(0,1,3),(0,3),2)
# High fork, with a pronounced change in slope before the crossing.
high = [(-.851,-.237,.043,.033),(-.55,-.253,.046,.044),(-.375,-.223,.083,.051),
        (-.233,-.158,.214,.044),(.023,-.062,.269,.046),(.275,.008,.279,.045),
        (.765,.133,.392,.034),(.913,.156,.393,.028),(1.097,.232,.439,.01)]
limb(high,(0,2,3,5,6,8),(0,2,3,6,8))
fork(high[6],(.843,.234,.473,.023),(.978,.32,.544,.009))

for path, indices in [(low,[0,3,5,7]),(rear,[0,2,4,6]),(short,[0,3]),(high,[0,2,3,6,8])]:
    for a,b in zip(indices,indices[1:]):
        railhit(path[a][:3],path[b][:3],.068,.068)
