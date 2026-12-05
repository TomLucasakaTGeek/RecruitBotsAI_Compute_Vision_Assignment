"""Detect parallel wall faces, classify thickness and reconstruct wall spans across plausible openings."""

from collections import defaultdict
import numpy as np

# Nominal classes in millimetres; additional classes match the supplied drawings.
CLASSES=(125,150,230,250,300)

def detect_walls(lines, scale):
    # Coordinates are pixels; scale is mm/pixel. Pair parallel red wall faces.
    """Return candidate wall centerlines from parallel red faces using mm/pixel scale."""
    # Group near-axis-aligned red strokes by orientation.
    groups=defaultdict(list)
    for x1,y1,x2,y2,c in lines:
        # PDF vector colours are normalized RGB values, not OpenCV BGR values.
        if not(c[0]>.75 and c[1]<.3 and c[2]<.3): continue
        dx,dy=abs(x2-x1),abs(y2-y1)
        # Store each face as (cross-axis position, along-axis start, along-axis end).
        if dx>=75/scale and dy<max(1.5,dx*.003): groups['H'].append(((y1+y2)/2,min(x1,x2),max(x1,x2)))
        elif dy>=75/scale and dx<max(1.5,dy*.003): groups['V'].append(((x1+x2)/2,min(y1,y2),max(y1,y2)))
    candidates=[]
    for axis,items in groups.items():
        # Sorting by cross-axis position allows early termination of the inner search.
        items.sort()
        for i,(p,a,b) in enumerate(items):
            for q,c,d in items[i+1:]:
                # Convert perpendicular separation of the two faces into physical thickness.
                thickness=(q-p)*scale
                if thickness>340: break
                if thickness<95: continue
                # Intersect their along-axis extents to obtain the supported wall span.
                start,end=max(a,c),min(b,d)
                # Reject short overlaps that are unlikely to represent meaningful wall segments.
                if (end-start)*scale<max(240,thickness*1.4): continue
                # Snap to the nearest nominal thickness only within a 35 mm tolerance.
                nominal=min(CLASSES,key=lambda t:abs(t-thickness))
                if abs(nominal-thickness)>35: continue
                candidates.append(dict(axis=axis,position=(p+q)/2,start=start,end=end,thickness_mm=nominal,measured_mm=thickness))
    # Prefer long, well-matched pairs; suppress overlapping alternatives.
    candidates.sort(key=lambda c:(-(c['end']-c['start']),abs(c['measured_mm']-c['thickness_mm'])))
    accepted=[]
    # Suppress candidates that substantially overlap already accepted parallel walls.
    for c in candidates:
        if any(c['axis']==a['axis'] and abs(c['position']-a['position'])*scale<max(c['thickness_mm'],a['thickness_mm'])*.65 and min(c['end'],a['end'])-max(c['start'],a['start'])>.6*(c['end']-c['start']) for a in accepted): continue
        accepted.append(c)
    return accepted

def merge_walls(walls, tags, scale):
    """Merge compatible wall spans and retain supported gaps before assigning IDs."""
    # Process candidates in deterministic orientation, position and start order.
    walls=sorted(walls,key=lambda a:(a['axis'],a['position'],a['start']))
    result=[]
    for w in walls:
        match=None
        for a in result:
            # Merge only walls of the same orientation and nominal thickness within 45 mm.
            if a['axis']!=w['axis'] or a['thickness_mm']!=w['thickness_mm'] or abs(a['position']-w['position'])*scale>45: continue
            # Compute the uncovered distance between spans; overlapping spans have zero gap.
            gap=max(w['start']-a['end'],a['start']-w['end'],0)*scale
            # Do not bridge gaps larger than 2400 mm.
            if gap>2400: continue
            lo=min(a['end'],w['end']); hi=max(a['start'],w['start'])
            # A nearby architectural opening tag supports bridging a larger gap; this is heuristic.
            supported=any(lo-150/scale <= (t['x'] if w['axis']=='H' else t['y']) <= hi+150/scale and abs((t['y'] if w['axis']=='H' else t['x'])-w['position'])*scale<650 for t in tags)
            # Bridge small discontinuities or gaps supported by an opening tag.
            if gap<=300 or supported: match=a; break
        # Start a new wall if no existing candidate is compatible.
        if match is None:
            result.append(dict(w,gaps=[])); continue
        # Record larger bridged gaps for optional opening-width estimation.
        if gap>300:
            match['gaps'].append((lo,hi))
        # Expand the wall span to include the gap and both detected fragments.
        match['start']=min(match['start'],w['start']); match['end']=max(match['end'],w['end'])
    # Assign deterministic IDs and measure the complete reconstructed span, including gaps.
    for i,w in enumerate(result,1):
        w['wall_id']=f'WL{i:03d}'; w['length_mm']=round((w['end']-w['start'])*scale,1)
    return result
