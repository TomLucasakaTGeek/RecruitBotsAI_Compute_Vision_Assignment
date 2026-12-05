# Architectural floor plan analysis (baseline)

Python 3.10+. Install with `python -m pip install -r requirements.txt`.
Run `python main.py`, paste one PDF or image path at a time, and enter `exit` to quit. Alternatively `python main.py "D:\FloorPlans\FloorPlan1.pdf"`. Output goes to `output/<input stem>/` beside the scripts; same stems overwrite prior results. PDF input must be single-page. Raster input uses red-line segmentation and optional OCR; install the Tesseract executable separately and add it to PATH for OCR. Raster input has not been validated on the supplied files. Prefer original vector PDFs.

## Method
- `image_input.py`: render at 300 DPI, extract vector line geometry and text, account for PDF rotation.
- `preprocessing.py`: red wall-face and blue diagnostic masks; raster line fallback.
- `calibration.py`: identify duplicated perimeter grid labels, estimate mm/pixel using dimension labels and split dimension lines, fallback to grid intervals. Use `--mm-per-pixel` to override at the actual rendering resolution. DPI alone does not define real-world scale.
- `wall_detection.py`: pair parallel red faces, classify nominal thicknesses (125,150,230,250,300 mm), suppress overlapping candidates and merge compatible collinear segments over short gaps or gaps supported by opening tags. Wall length includes merged gaps.
- `opening_detection.py`: find door/window tags, generate per-instance IDs, associate nearest candidate wall, estimate optional width only for a matched merged gap.
- `grid_measurement.py`: assign walls to nearest parallel grid within tolerance; report all detected grids. The supplied drawings have lettered vertical and numbered horizontal grids, opposite the wording of Task 2. Off-grid walls remain in walls.csv.
- `reporting.py`: annotate original raster, export CSVs and summary JSON. Color classes: 125 red, 150 blue, 230 green, 250 purple, 300 orange.

## Outputs
original.png, wall_mask.png, blue_mask.png, annotated_floorplan.png, walls.csv, grid_lengths.csv, openings.csv, summary.json. Coordinates in CSVs are rendered pixels, physical measurements in mm. Gaps are pixel coordinate pairs. Empty fields indicate missing matches/widths. Zero grid total means no candidates assigned, not proof that no wall exists. All output is candidate data, not certified measurement.

## Validation / limitations
Both supplied PDFs ran successfully at 300 DPI: FloorPlan1 78 wall candidates, 52 opening tags, 14 grids, 3 unmatched tags, 45 unassigned walls; FloorPlan2 39 wall candidates, 30 opening tags, 15 grids, 3 unmatched tags, 15 unassigned walls. Vector dimension consensus used 48 and 19 matches respectively. Visual inspection shows detected walls but some window spans and junctions are incomplete, labels can overlap, and wall segmentation can be fragmented or incorrectly merged. Grid labels can be offset from true grid geometry. The method assumes orthogonal red double-line walls, uses inferred nominal thickness classes and tag proximity rather than symbol geometry. It does not detect unlabelled openings reliably or guarantee correct widths or association. Opening tags may be false positives; no independent ground truth was supplied. Mandatory tasks are implemented as a baseline, not verified complete. Do not submit without reviewing and correcting detections. No coordinates or measurements specific to either plan are hardcoded. No external APIs or GPU required.
