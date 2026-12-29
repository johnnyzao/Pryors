"""Original paint projected from two hand-measured sets of vector landmarks."""
from pathlib import Path
import re
import cv2
import numpy as np
import pymupdf
from PIL import Image
here=Path(__file__).parent
src=np.float64([(275,509),(244,554),(231,635),(302,632),(271,660),(270,704),(305,692),(292,756),(419,749),(403,881),(445,599),(490,477),(478,696),(489,614),(554,668),(465,787),(461,862),(445,939),(471,931),(713,700),(782,837),(918,650),(744,946),(1025,810)])
dst=np.float64([(325,388),(259,403),(241,473),(397,529),(339,536),(343,570),(410,582),(390,628),(581,674),(575,758),(602,582),(633,523),(640,654),(649,606),(714,668),(637,711),(635,757),(623,803),(647,798),(817,703),(854,778),(903,723),(835,821),(935,776)])
M=cv2.findHomography(src,dst,0)[0]
def warp(pts,m):
    return cv2.perspectiveTransform(np.array(pts,np.float64)[None],m)[0]
def flat(x,y):
    d=1-(x-550)/1800+(y-850)/3600
    return ((x-550)/d,(y-850)/d)
def mapped(source,mode):
    """Project path controls only. Photographs are never inputs to the recipe."""
    def path(m):
        front = start < m.start() < end
        def coord(match):
            xy = [float(v) for v in match[0].split()]
            if mode == 'oblique':
                x,y = warp([xy],np.linalg.inv(M))[0] if front else xy
            else:
                x,y = flat(*(xy if front else warp([xy],M)[0]))
                x,y = x+310, y+510
                if mode == 'paint':
                    x = (x-437.5)*.00646/6.24+.515
                    y = (y-12)*.00646/3.72 if y<450 else .76+(y-450)*.24/234
                    x,y = x*2048,y*1024
            return f'{x:.3f} {y:.3f}'
        return re.sub(r'[0-9]+ [0-9]+',coord,m[0])
    start=source.index('<g id="frontal">')
    end=source.index('<!-- Portrait.')
    doc=re.sub(r'd="M[^"]+"',path,source)
    if mode=='paint':
        doc=re.sub(r'stroke-width="([0-9.]+)"',lambda m:f'stroke-width="{float(m[1])*1.58:.3f}"',doc)
    w,h={'paint':(2048,1024),'oblique':(1200,1600),'front':(875,710)}[mode]
    return re.sub(r'<svg [^>]+>',f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',doc)
def raster(mode,scale):
    source=(here/'Paint.svg').read_text(encoding='utf-8')
    hand=(here/'Hand.svg').read_text(encoding='utf-8').split('\n',1)[1].split('</svg>')[0]
    svg=mapped(source.replace('<!-- Hand.svg -->',hand),mode)
    page=pymupdf.open(stream=svg.encode(),filetype='svg')
    p=page[0].get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=True)
    return Image.frombytes('RGBa',(p.width,p.height),p.samples).convert('RGBA')
if __name__=='__main__':
    raster('paint',2).resize((2048,1024),Image.Resampling.LANCZOS).save(here/'T_Mural26.png')


