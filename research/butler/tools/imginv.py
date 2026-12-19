# usage: python -I imginv.py <pdf>
# Lists pages with embedded raster images (count, sizes, on-page bbox area fraction)
import sys, fitz
d = fitz.open(sys.argv[1])
for i, pg in enumerate(d, 1):
    infos = pg.get_image_info(xrefs=True)
    if not infos:
        continue
    W, H = pg.rect.width, pg.rect.height
    parts = []
    for inf in infos:
        bb = fitz.Rect(inf["bbox"])
        frac = (bb.width * bb.height) / (W * H)
        if frac < 0.01:
            continue
        parts.append(f"{inf['width']}x{inf['height']}@({bb.x0:.0f},{bb.y0:.0f},{bb.x1:.0f},{bb.y1:.0f}) {frac:.2f}")
    if parts:
        print(f"p{i}: " + " | ".join(parts))
