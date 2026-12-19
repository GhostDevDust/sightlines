"""Render a cropped region of one PDF page to PNG at high DPI.

Usage: python -I render_crop.py <in.pdf> <out.png> <dpi> <page> <x0> <y0> <x1> <y1>
Page is a 1-based PDF index; x0..y1 are fractions (0-1) of the page width/height.
"""
import sys
import fitz  # PyMuPDF


def main():
    src, dst, dpi, page = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    fx0, fy0, fx1, fy1 = (float(v) for v in sys.argv[5:9])
    doc = fitz.open(src)
    pg = doc[page - 1]
    r = pg.rect
    clip = fitz.Rect(r.x0 + fx0 * r.width, r.y0 + fy0 * r.height,
                     r.x0 + fx1 * r.width, r.y0 + fy1 * r.height)
    zoom = dpi / 72.0
    pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip)
    pix.save(dst)
    print(dst, pix.width, pix.height)


if __name__ == "__main__":
    main()
