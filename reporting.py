"""Create colour-coded annotations and structured CSV/JSON reports for review."""

import csv
import json
import cv2

# OpenCV colours use BGR order; keys are nominal wall thicknesses in mm.
COLORS={125:(0,0,230),150:(230,60,0),230:(0,160,0),250:(180,0,180),300:(0,145,240)}

def write_csv(path,rows,fields):
    """Write selected dictionary fields to a CSV file with a header."""
    # UTF-8 with BOM improves CSV compatibility with Windows Excel.
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); writer.writeheader(); writer.writerows(rows)

def report(image,walls,openings,grids,scale,out,metadata):
    """Save annotated image, wall/grid/opening CSVs and run metadata."""
    # Draw on a copy so the original floor plan remains unchanged.
    overlay=image.copy(); labels=image.copy()
    for w in walls:
        p,a,b=w['position'],w['start'],w['end']
        # Convert axis-based wall coordinates into image (x, y) endpoints.
        xy=lambda t:(round(t),round(p)) if w['axis']=='H' else (round(p),round(t))
        # Convert physical thickness back into pixel stroke width for the overlay.
        cv2.line(overlay,xy(a),xy(b),COLORS[w['thickness_mm']],max(2,round(w['thickness_mm']/scale)))
    # Blend with the original to retain underlying architectural details.
    labels=cv2.addWeighted(image,.55,overlay,.45,0)
    # Scale annotation font with image width.
    font=max(.42,image.shape[1]/5500)
    def label(text,point,color):
        """Draw outlined annotation text at the given image coordinates."""
        # Draw a white text outline first to improve contrast on busy drawings.
        x,y=point; cv2.putText(labels,text,(x,y),cv2.FONT_HERSHEY_SIMPLEX,font,(255,255,255),4,cv2.LINE_AA); cv2.putText(labels,text,(x,y),cv2.FONT_HERSHEY_SIMPLEX,font,color,1,cv2.LINE_AA)
    # Label each wall at its reconstructed midpoint with ID, length and thickness.
    for w in walls:
        p=round(w['position']); mid=round((w['start']+w['end'])/2); xy=(mid,p) if w['axis']=='H' else (p,mid)
        label(f"{w['wall_id']} {w['length_mm']:.0f}mm/{w['thickness_mm']}",xy,COLORS[w['thickness_mm']])
    # Mark the tag location, not a verified opening boundary.
    for t in openings:
        xy=(round(t['x']),round(t['y'])); color=(0,90,0) if t['type']=='Door' else (150,70,0)
        cv2.circle(labels,xy,12,color,2); label(t['opening_id'],(xy[0]+12,xy[1]-8),color)
    # Save the annotated PNG and three tabular deliverables.
    cv2.imencode('.png',labels)[1].tofile(out/'annotated_floorplan.png')
    write_csv(out/'walls.csv',walls,['wall_id','axis','grid','length_mm','thickness_mm','measured_mm','position','start','end','gaps'])
    write_csv(out/'grid_lengths.csv',grids,['grid','orientation','wall_count','total_length_mm','wall_ids'])
    write_csv(out/'openings.csv',openings,['opening_id','tag','type','wall_id','wall_thickness_mm','opening_width_mm','association_distance_mm','status','x','y'])
    # Record calibration method, support counts and candidate review status.
    (out/'summary.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
