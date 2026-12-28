"""R-38 diagnostic side lettering and the archive checkering boundary."""
import numpy as np, cv2
# Keep the entire diagnostic word on uninterrupted metal beyond the stamped marks.
SKIN=dict(part='sleeve',metal=True,left=((1507-410)/68,(700-196)/68,1.96),
          right=((1640-410)/68,(700-196)/68,1.96),
          bands=[(15.45,1.44,'rust'),(16.85,.56,'cream')])

def panel_field(u,v):
    # Signed distance in the profile plane. These Beziers follow the walnut inset, not its highlights.
    points=[(527,506)]
    for seg in [[(465,503),(389,563),(332,635)],[(253,737),(203,872),(191,987)],
                [(187,1023),(225,1029)],[(308,1040),(395,1031)],[(411,1029),(416,1019),(412,991)],
                [(402,870),(431,737),(529,617)],[(612,508),(527,506)]]:
        a=np.array([points[-1]]+seg,float)
        t=np.linspace(0,1,65)[:,None,None]
        while a.shape[-2]>1:a=a[...,:-1,:]*(1-t)+a[...,1:,:]*t
        points.extend(a[1:,0,:])
    img=np.zeros((2400,1560),'u1')
    cv2.fillPoly(img,[np.round(np.array(points)*2).astype('i4')],1)
    f=(cv2.distanceTransform(img,cv2.DIST_L2,5)-cv2.distanceTransform(1-img,cv2.DIST_L2,5))*.5
    return cv2.remap(f,(2*u).astype('f4'),(2*v).astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)

