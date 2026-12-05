"""Identify architectural opening tags and associate them with nearby reconstructed walls."""

import re

def find_tags(words):
    """Return candidate door and window tag occurrences with pixel coordinates."""
    # Keep each tag occurrence separate because the same architectural type can recur.
    result=[]
    for text,x,y,_,_ in words:
        # Normalize case and apostrophes before matching architectural tag patterns.
        t=text.upper().strip().replace('’',"'")
        # Recognize door, sliding door, window, kitchen window and ventilator prefixes.
        if not re.fullmatch(r'(?:SD|TD|MD|D|SW|KW|W|V)\d*\x27?',t): continue
        # Exclude ambiguous single-letter grid labels.
        if t in ('D','W','V'): continue
        # Door prefixes map to Door; the remaining accepted prefixes map to Window.
        kind='Door' if t.startswith(('SD','TD','MD','D')) else 'Window'
        result.append(dict(tag=t,type=kind,x=x,y=y))
    return result

def associate(tags,walls,scale):
    """Map each opening tag to a nearby wall and estimate width when supported."""
    # Maintain independent counters for door and window instance IDs.
    counts={'Door':0,'Window':0}; out=[]
    for tag in tags:
        kind=tag['type']; counts[kind]+=1
        # Measure distance to a finite wall centerline, not an infinitely extended line.
        def distance(w):
            """Return the distance in mm from the current tag to a finite wall span."""
            along,across=(tag['x'],tag['y']) if w['axis']=='H' else (tag['y'],tag['x'])
            # Penalize tags lying beyond either wall endpoint.
            outside=max(w['start']-along,along-w['end'],0)
            return ((across-w['position'])**2+outside**2)**.5*scale
        # Choose the nearest wall only if it is within the 850 mm association threshold.
        ranked=sorted(walls,key=distance)
        wall=ranked[0] if ranked and distance(ranked[0])<=850 else None
        width=None
        # A width is available only when the tag matches exactly one recorded wall gap.
        if wall:
            along=tag['x'] if wall['axis']=='H' else tag['y']
            # Allow 150 mm of along-wall tolerance for offset labels.
            gaps=[(a,b) for a,b in wall['gaps'] if a-150/scale<=along<=b+150/scale]
            if len(gaps)==1: width=round((gaps[0][1]-gaps[0][0])*scale,1)
        # Preserve unknown measurements as blank fields rather than inventing values.
        out.append(dict(tag,opening_id=('D' if kind=='Door' else 'W')+str(counts[kind]),wall_id=wall['wall_id'] if wall else '',wall_thickness_mm=wall['thickness_mm'] if wall else '',opening_width_mm=width if width is not None else '',association_distance_mm=round(distance(wall),1) if wall else '',status='candidate' if wall else 'unmatched'))
    return out
