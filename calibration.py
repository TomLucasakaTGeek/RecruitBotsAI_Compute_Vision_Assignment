"""Infer grid positions and the physical scale in millimetres per pixel from dimension annotations."""

import re
import numpy as np

def find_grids(words, shape):
    """Return grid records inferred from repeated labels on opposing margins."""
    # Search opposing page margins for repeated grid labels.
    h,w=shape[:2]; result={}
    for t,x,y,tw,th in words:
        # Alphabetical labels indicate vertical grids in the supplied plans.
        if re.fullmatch('[A-Z]',t) and (y<h*.07 or y>h*.93):
            result.setdefault(('V',t),[]).append((x,y))
        # Numeric labels indicate horizontal grids; restrict the search to side margins.
        elif re.fullmatch('[1-9][0-9]?',t) and (x<w*.18 or x>w*.78):
            result.setdefault(('H',t),[]).append((y,x))
    grids=[]
    for (axis,label),points in result.items():
        # Split label instances into opposite halves of the drawing.
        extent=h if axis=='V' else w
        low=[a for a,b in points if b<extent*.5]; high=[a for a,b in points if b>extent*.5]
        if low and high:
            # Pair the instances with the closest axis coordinate to reject unrelated text.
            a,b=min(((a,b) for a in low for b in high),key=lambda p:abs(p[0]-p[1]))
            # Average matching coordinates; the tolerance is a heuristic fraction of the page extent.
            if abs(a-b)<extent*.035: grids.append(dict(axis=axis,label=label,position=(a+b)/2))
    return sorted(grids,key=lambda g:(g['axis'],g['position']))

def calibrate(words, grids, shape):
    """Estimate mm/pixel from grid spacing and nearby dimension text."""
    # Fallback: infer scale from dimensions near the midpoint of adjacent grids.
    h,w=shape[:2]; candidates=[]
    for axis in ('V','H'):
        gs=[g for g in grids if g['axis']==axis]
        for a,b in zip(gs,gs[1:]):
            start,end=a['position'],b['position']; distance=end-start
            # Ignore very close grid pairs, which can represent nearby offset axes.
            if distance<min(h,w)*.025: continue
            mid=(start+end)/2
            for t,x,y,tw,th in words:
                if not re.fullmatch(r'\d{4,5}',t): continue
                coord,other=(x,y) if axis=='V' else (y,x)
                extent=h if axis=='V' else w
                # Restrict candidate dimension labels to the outer margin.
                if not (other<extent*.18 or other>extent*.82): continue
                if abs(coord-mid)>distance*.12: continue
                value=int(t)
                # Each plausible dimension contributes a millimetres-per-pixel estimate.
                if 1000<=value<=25000: candidates.append(value/distance)
    if not candidates: return None,0
    # Choose the estimate with the largest consensus within 4.5 percent.
    best=max(candidates,key=lambda c:sum(abs(v/c-1)<.045 for v in candidates))
    inliers=[v for v in candidates if abs(v/best-1)<.045]
    # Require at least three supporting estimates and use their median.
    return (float(np.median(inliers)),len(inliers)) if len(inliers)>=3 else (None,len(inliers))


def vector_calibrate(words,lines,shape):
    """Match dimension labels to the two collinear dimension-line halves."""
    # Primary method: match printed dimensions to actual vector line endpoints.
    h,w=shape[:2]; values=[]
    for axis in ('V','H'):
        segments=[]
        for x1,y1,x2,y2,c in lines:
            # Dimension strokes are near-neutral and dark, unlike red wall boundaries.
            if max(c)-min(c)>.06 or max(c)>.65: continue
            # For this loop V means dimension measured along x; H means along y.
            a,b,p,q=(x1,x2,y1,y2) if axis=='V' else (y1,y2,x1,x2)
            if abs(p-q)>1 or abs(a-b)<15: continue
            segments.append((min(a,b),max(a,b),(p+q)/2))
        # Only four- or five-digit dimension labels are considered.
        for t,x,y,tw,th in words:
            if not re.fullmatch(r'\d{4,5}',t): continue
            a,p,span,depth=(x,y,tw,th) if axis=='V' else (y,x,th,tw)
            extent=h if axis=='V' else w
            if not (p<extent*.2 or p>extent*.8): continue
            # Reject labels whose text orientation does not match the dimension axis.
            if span<depth: continue
            # Find line halves ending just before and beginning just after the label.
            left=[s for s in segments if abs(s[2]-p)<depth*.65 and 0<a-s[1]<span*1.2]
            right=[s for s in segments if abs(s[2]-p)<depth*.65 and 0<s[0]-a<span*1.2]
            for l in left:
                for r in right:
                    # Check collinearity and approximate symmetry around the label center.
                    if abs(l[2]-r[2])>1: continue
                    if abs((l[0]+r[1])/2-a)>span*.6: continue
                    # Physical dimension divided by full endpoint separation gives mm/pixel.
                    values.append(int(t)/(r[1]-l[0]))
    if not values: return None,0
    # Use a tighter 2 percent consensus for direct vector measurements.
    best=max(values,key=lambda v:sum(abs(x/v-1)<.02 for x in values))
    inliers=[v for v in values if abs(v/best-1)<.02]
    return (float(np.median(inliers)),len(inliers)) if len(inliers)>=3 else (None,len(inliers))
