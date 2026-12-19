# usage: python -I pgrep.py <txtfile> <regex> [context_lines]
import sys as _s; _s.stdout.reconfigure(encoding="utf-8", errors="replace")
# Prints matches with 1-based PDF page index (split on form feeds) and the last
# non-empty line of the page (usually the printed page number).
import sys, re
path, pat = sys.argv[1], sys.argv[2]
ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 1
txt = open(path, encoding="utf-8", errors="replace").read()
pages = txt.split("\f")
rx = re.compile(pat, re.I)
for i, pg in enumerate(pages, 1):
    lines = pg.split("\n")
    nonempty = [l.strip() for l in lines if l.strip()]
    tail = nonempty[-1] if nonempty else ""
    for j, l in enumerate(lines):
        if rx.search(l):
            lo, hi = max(0, j - ctx), min(len(lines), j + ctx + 1)
            print(f"=== pdfp {i} (last line: {tail[:40]!r}) line {j}")
            for k in range(lo, hi):
                print("   " + lines[k].rstrip())
