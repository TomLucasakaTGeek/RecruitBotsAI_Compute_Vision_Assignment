"""Isolate drawing colours and recover straight wall-face candidates from raster images."""

import cv2
import numpy as np

def preprocess(image, output):
    """Return red and blue uint8 masks and save them for diagnostics."""
    # Use signed integers so channel subtraction cannot wrap around at zero.
    b,g,r=cv2.split(image.astype(np.int16))
    # Threshold the red wall outlines and blue window/section markings independently.
    red=((r>140)&(r-g>65)&(r-b>65)).astype(np.uint8)*255
    blue=((b>140)&(b-r>65)&(b-g>40)).astype(np.uint8)*255
    # Persist diagnostic masks for visual inspection; the blue mask is not used for wall pairing.
    cv2.imencode('.png',red)[1].tofile(output/'wall_mask.png')
    cv2.imencode('.png',blue)[1].tofile(output/'blue_mask.png')
    return red,blue

def raster_lines(mask):
    """Approximate elongated mask components as straight RGB-tagged line records."""
    # Collect horizontal and vertical line candidates in the same format as PDF vectors.
    result=[]
    for horizontal in (True,False):
        # Directional opening removes small features that do not survive a 25-pixel line kernel.
        kernel=cv2.getStructuringElement(cv2.MORPH_RECT,(25,1) if horizontal else (1,25))
        clean=cv2.morphologyEx(mask,cv2.MORPH_OPEN,kernel)
        # Connected components give bounding boxes; skip the background component.
        n,_,stats,_=cv2.connectedComponentsWithStats(clean)
        for x,y,w,h,area in stats[1:]:
            # Accept elongated components and approximate each by its centerline with an RGB red tag.
            if horizontal and w>=3*h: result.append((x,y+h/2,x+w,y+h/2,(1,0,0)))
            elif not horizontal and h>=3*w: result.append((x+w/2,y,x+w/2,y+h,(1,0,0)))
    return result
