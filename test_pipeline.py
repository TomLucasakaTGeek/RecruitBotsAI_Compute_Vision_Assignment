"""Regression tests for opening-inclusive wall length, thickness, grid totals and unmatched openings."""

import unittest
from wall_detection import detect_walls,merge_walls
from opening_detection import associate
from grid_measurement import grid_report

class PipelineTests(unittest.TestCase):
    def test_wall_with_opening(self):
        """Verify reconstruction preserves the full wall length across a door gap."""
        # Synthetic 5000 mm wall with two 125 mm-spaced faces and a 900 mm door gap.
        red=(1,0,0)
        lines=[(a,y,b,y,red) for a,b in [(0,2000),(2900,5000)] for y in (0,125)]
        # Place the door tag at the center of the gap to support reconstruction.
        tags=[dict(tag='D1',type='Door',x=2450,y=62.5)]
        # Use one mm per pixel so expected physical measurements are easy to verify.
        walls=merge_walls(detect_walls(lines,1),tags,1)
        # Check that reconstruction yields one complete wall, not two fragments.
        self.assertEqual(len(walls),1)
        self.assertEqual(walls[0]['length_mm'],5000)
        self.assertEqual(walls[0]['thickness_mm'],125)
        # Verify the optional opening width and the grid total independently.
        self.assertEqual(associate(tags,walls,1)[0]['opening_width_mm'],900)
        self.assertEqual(grid_report(walls,[dict(axis='H',label='1',position=62.5)],1)[0]['total_length_mm'],5000)
    def test_unmatched_opening(self):
        """Verify that an opening without a wall is reported as unmatched."""
        # No wall candidates means the opening must remain unmatched.
        self.assertEqual(associate([dict(tag='W1',type='Window',x=0,y=0)],[],1)[0]['status'],'unmatched')
if __name__=='__main__': unittest.main()
