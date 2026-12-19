# usage: python -I ppage.py <txtfile> <first_pdf_page> [last_pdf_page]
# Prints pages (split on form feeds) with runs of spaces collapsed and blank lines removed.
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
path = sys.argv[1]
a = int(sys.argv[2]); b = int(sys.argv[3]) if len(sys.argv) > 3 else a
pages = open(path, encoding="utf-8", errors="replace").read().split("\f")
for i in range(a, b + 1):
    print(f"######## PDF PAGE {i} ########")
    for l in pages[i - 1].split("\n"):
        l = re.sub(r" {2,}", " ", l).strip()
        if l:
            print(l)
