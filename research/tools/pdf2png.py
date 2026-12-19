import sys, fitz
src, out_prefix = sys.argv[1], sys.argv[2]
dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 200
doc = fitz.open(src)
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=dpi)
    p = f"{out_prefix}-{i+1}.png"
    pix.save(p)
    print(p, pix.width, pix.height)
