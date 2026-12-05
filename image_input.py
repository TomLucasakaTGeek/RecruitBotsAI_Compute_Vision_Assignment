"""Load a floor plan and normalize vector geometry, text and raster pixels into one coordinate system."""

from pathlib import Path
import fitz
import cv2
import numpy as np


# Use a common pixel coordinate system for all downstream modules.
def load_plan(path, output, dpi=300):
    """Return BGR image, vector line records, text records, and coordinate scale."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    lines, words = [], []
    # Prefer native PDF geometry because it avoids rasterization and OCR errors.
    if path.suffix.lower() == '.pdf':
        with fitz.open(path) as doc:
            if len(doc) != 1:
                raise ValueError('Provide a single-page floor plan PDF.')
            page = doc[0]
            # Render at the requested DPI; PyMuPDF produces RGB, while OpenCV expects BGR.
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            image = cv2.cvtColor(np.frombuffer(pix.samples, np.uint8).reshape(pix.height,pix.width,3),cv2.COLOR_RGB2BGR)
            # PDF points are 1/72 inch; convert them to pixels and account for page rotation.
            factor = dpi / 72
            matrix = page.rotation_matrix
            # Extract straight stroked paths only; curves and filled shapes are not handled here.
            for drawing in page.get_drawings():
                color = drawing['color']
                if color is None: continue
                for item in drawing['items']:
                    if item[0] != 'l': continue
                    a,b = item[1]*matrix,item[2]*matrix
                    lines.append((a.x*factor,a.y*factor,b.x*factor,b.y*factor,tuple(color)))
            # Store text and bounding-box centers in the same pixel space as the lines.
            for w in page.get_text('words'):
                r = fitz.Rect(w[:4])*matrix
                words.append((w[4],(r.x0+r.x1)*factor/2,(r.y0+r.y1)*factor/2,r.width*factor,r.height*factor))
    # Raster inputs have no native vector geometry; optionally recover labels using OCR.
    else:
        image = cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
        if image is None: raise ValueError('Cannot read image.')
        try:
            import pytesseract
            data=pytesseract.image_to_data(image,config='--psm 11',output_type=pytesseract.Output.DICT)
            for t,x,y,w,h in zip(data['text'],data['left'],data['top'],data['width'],data['height']):
                if t.strip(): words.append((t.strip(),x+w/2,y+h/2,w,h))
        except Exception:
            print('OCR unavailable; raster grid labels and opening tags may be missing.')
    # Use imencode/tofile to support Windows paths containing Unicode characters.
    cv2.imencode('.png',image)[1].tofile(output/'original.png')
    return image,lines,words
