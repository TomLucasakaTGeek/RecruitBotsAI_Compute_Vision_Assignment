"""Associate reconstructed walls with nearby parallel grid axes and aggregate physical lengths."""

def grid_report(walls,grids,scale):
    """Assign grid labels to walls in place and return one aggregate row per grid."""
    for w in walls:
        # Grid V runs vertically, H horizontally, just like walls.
        # Only parallel grids are eligible for association.
        same=[g for g in grids if g['axis']==w['axis']]
        # Select the closest grid by perpendicular pixel distance.
        best=min(same,key=lambda g:abs(g['position']-w['position']),default=None)
        # Convert the offset to millimetres; leave off-grid walls unassigned.
        w['grid']=best['label'] if best and abs(best['position']-w['position'])*scale<=max(200,w['thickness_mm']) else ''
    # Produce one report row per grid, including zero-wall grids, and sum full wall spans.
    return [dict(grid=g['label'],orientation='vertical' if g['axis']=='V' else 'horizontal',wall_count=len(selected),total_length_mm=round(sum(w['length_mm'] for w in selected),1),wall_ids=';'.join(w['wall_id'] for w in selected)) for g in grids for selected in [[w for w in walls if w['axis']==g['axis'] and w['grid']==g['label']]]]
