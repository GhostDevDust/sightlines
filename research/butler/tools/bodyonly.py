# usage: python -I bodyonly.py <pdf> <out_txt> [sep_x0] [sep_width]
# Writes body text (above the footnote separator rule) per page using pdftotext -layout cropping.
# Pages separated by form feed. Pages without a separator are output whole.
import sys, fitz, subprocess, tempfile, os
pdf, out = sys.argv[1], sys.argv[2]
sx0 = float(sys.argv[3]) if len(sys.argv) > 3 else 108
sw = float(sys.argv[4]) if len(sys.argv) > 4 else 144
d = fitz.open(pdf)
chunks = []
tmpd = tempfile.mkdtemp()
tmp = os.path.join(tmpd, "p.txt")
for i, pg in enumerate(d, 1):
    sep = None
    for dr in pg.get_drawings():
        r = dr["rect"]
        if r.height < 2 and abs(r.x0 - sx0) < 6 and abs(r.width - sw) < 8:
            sep = r.y0 if sep is None else min(sep, r.y0)
    W, H = pg.rect.width, pg.rect.height
    hh = int(sep) if sep else int(H)
    subprocess.run(["C:/Program Files/Git/ucrt64/bin/pdftotext.exe", "-layout", "-f", str(i), "-l", str(i),
                    "-marginb", str(max(0, int(H - hh))), "-q", pdf, tmp], check=True)
    t = open(tmp, encoding="utf-8", errors="replace").read().replace("\f", "")
    chunks.append(t)
open(out, "w", encoding="utf-8").write("\f".join(chunks))
print("pages", len(chunks))
