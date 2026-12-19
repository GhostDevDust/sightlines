import sys, fitz, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = fitz.open(sys.argv[1])
pno = int(sys.argv[2])
pg = d[pno - 1]
c = collections.Counter()
for b in pg.get_text("dict")["blocks"]:
    for l in b.get("lines", []):
        for s in l["spans"]:
            c[(round(s["size"], 1), s["font"])] += len(s["text"])
for k, v in c.most_common():
    print(k, v)
