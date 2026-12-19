import sys, fitz
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = fitz.open(sys.argv[1])
for pno in map(int, sys.argv[2:]):
    pg = d[pno - 1]
    out = []
    for dr in pg.get_drawings():
        r = dr["rect"]
        if r.height < 2 and r.width > 50:
            out.append((round(r.x0), round(r.y0), round(r.x1), round(r.y1)))
    # first 10pt span y
    fy = None
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if abs(s["size"] - 10.0) < 0.05 and "Italic" not in s["font"] and "Times" in s["font"]:
                    y = s["bbox"][1]
                    fy = y if fy is None else min(fy, y)
    print(pno, "hlines:", out[:6], "first10pt_y:", fy, "pageH:", pg.rect.height)
