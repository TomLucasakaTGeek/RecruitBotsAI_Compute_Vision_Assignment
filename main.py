"""Orchestrate the complete floor plan analysis workflow for one input at a time."""

from pathlib import Path
import argparse
from image_input import load_plan
from preprocessing import preprocess,raster_lines
from calibration import find_grids,calibrate,vector_calibrate
from wall_detection import detect_walls,merge_walls
from opening_detection import find_tags,associate
from grid_measurement import grid_report
from reporting import report


def run(path,manual_scale=None,dpi=300,output_root=None):
    """Analyze one floor plan, save its deliverables and return run metadata."""
    # Use a separate output subdirectory for each source filename stem.
    path=Path(path).expanduser().resolve(); out=(output_root or Path(__file__).resolve().parent/'output')/path.stem
    out.mkdir(parents=True,exist_ok=True)
    # Read geometry and text and render the original image before processing.
    image,lines,words=load_plan(path,out,dpi)
    # Save diagnostic colour masks for review and possible raster fallback.
    red,blue=preprocess(image,out)
    # Identify grid labels before attempting scale calibration.
    grids=find_grids(words,image.shape)
    # Prefer direct vector dimensions; fall back to grid-based consensus if needed.
    scale,support=vector_calibrate(words,lines,image.shape)
    method="vector dimension consensus"
    if scale is None:
        scale,support=calibrate(words,grids,image.shape)
        method="grid dimension consensus"
    # An explicit user-supplied scale overrides automatic calibration.
    if manual_scale is not None: scale=manual_scale
    # Stop rather than report invented physical dimensions if calibration fails.
    if not scale or scale<=0: raise ValueError('Scale could not be inferred. Supply --mm-per-pixel using a known dimension divided by its pixel length at the selected DPI.')
    # Find opening labels before merging walls so tags can support bridging gaps.
    tags=find_tags(words)
    # Prefer vector faces; use raster faces only if no vector lines were extracted.
    walls=merge_walls(detect_walls(lines or raster_lines(red),scale),tags,scale)
    # Associate openings after final wall IDs and spans have been established.
    openings=associate(tags,walls,scale)
    # Assign walls to grids and compute per-grid totals.
    totals=grid_report(walls,grids,scale)
    # Record review metrics; these counts are candidates, not accuracy scores.
    metadata=dict(source=str(path),dpi=dpi,mm_per_pixel=scale,scale_support=support,scale_method='manual' if manual_scale is not None else method,walls=len(walls),openings=len(openings),unmatched_openings=sum(not t['wall_id'] for t in openings),unassigned_walls=sum(not w['grid'] for w in walls),grid_lines=len(grids),status='heuristic candidates; review required')
    # Write all visual and structured deliverables to the input-specific output folder.
    report(image,walls,openings,totals,scale,out,metadata)
    print(metadata); print('Saved:',out)
    return metadata

if __name__=='__main__':
    # Accept an optional positional path and optional calibration/DPI overrides.
    parser=argparse.ArgumentParser(); parser.add_argument('path',nargs='?'); parser.add_argument('--mm-per-pixel',type=float); parser.add_argument('--dpi',type=int,default=300); args=parser.parse_args()
    if args.path: run(args.path,args.mm_per_pixel,args.dpi)
    else:
        # Interactive mode processes one path per iteration without restarting.
        while True:
            path=input('Enter floor plan image/PDF path (or exit): ').strip().strip('"').strip("'")
            if path.lower()=='exit': break
            if not path: continue
            # Report errors without terminating the interactive session.
            try: run(path,args.mm_per_pixel,args.dpi)
            except Exception as e: print('Error:',e)
