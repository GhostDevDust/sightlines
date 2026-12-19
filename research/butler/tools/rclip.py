# usage: python -I rclip.py <pdf> <out_png> <page> <dpi> [x0 y0 x1 y1 in points]
# Renders a clipped region of a PDF page (1-based). Without a rect, clips to union of large images.
import sys, fitz
pdf, out, p, dpi = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
d = fitz.open(pdf)
pg = d[p - 1]
if len(sys.argv) >= 9:
    clip = fitz.Rect(*map(float, sys.argv[5:9]))
else:
    clip = None
    for inf in pg.get_image_info():
        r = fitz.Rect(inf["bbox"])
        if r.width * r.height < 0.01 * pg.rect.width * pg.rect.height:
            continue
        clip = r if clip is None else clip | r
    clip = clip & pg.rect
pix = pg.get_pixmap(dpi=dpi, clip=clip)
pix.save(out)
print(out, pix.width, pix.height, tuple(round(v) for v in clip))
