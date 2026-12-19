# usage: python -I render.py <pdf> <outdir> <prefix> <dpi> <page> [page ...]
# Renders PDF pages (1-based) to PNG.
import sys, os, fitz
pdf, outdir, prefix, dpi = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
d = fitz.open(pdf)
for p in map(int, sys.argv[5:]):
    pix = d[p - 1].get_pixmap(dpi=dpi)
    fn = os.path.join(outdir, f"{prefix}_p{p:03d}.png")
    pix.save(fn)
    print(fn, pix.width, pix.height)
