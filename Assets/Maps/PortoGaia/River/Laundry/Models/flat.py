import numpy as np
from PIL import Image
y,x=np.mgrid[:2048,:2048]
Image.fromarray(np.stack([x//8,y//8,x*0+128,x*0+255],axis=-1).astype("uint8")).save('sources/position.png')

