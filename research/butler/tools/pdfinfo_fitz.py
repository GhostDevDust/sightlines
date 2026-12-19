import sys
import fitz
for p in sys.argv[1:]:
    d = fitz.open(p)
    print(p, "pages:", d.page_count)
    print("metadata:", d.metadata)
    toc = d.get_toc()
    print("toc entries:", len(toc))
    for t in toc[:80]:
        print("  ", t)
