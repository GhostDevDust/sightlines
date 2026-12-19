# usage: python -I render_pages.py <in.pdf> <out_dir> [dpi] [first] [last]
# Renders PDF pages to grayscale PNG (p0001.png ...) for OCR. Pages are 1-based, inclusive.
import sys, os
import pymupdf as fitz

pdf, out = sys.argv[1], sys.argv[2]
dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 200
d = fitz.open(pdf)
first = int(sys.argv[4]) if len(sys.argv) > 4 else 1
last = int(sys.argv[5]) if len(sys.argv) > 5 else len(d)
os.makedirs(out, exist_ok=True)
for i in range(first, last + 1):
    pg = d[i - 1]
    pix = pg.get_pixmap(dpi=dpi, colorspace=fitz.csGRAY)
    pix.save(os.path.join(out, f"p{i:04d}.png"))
print('rendered', last - first + 1, 'pages of', len(d))
