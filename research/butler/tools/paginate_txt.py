"""Split a pdftotext -layout output on form feeds and write a copy with page markers.
usage: python -I paginate_txt.py in.txt out.txt"""
import sys
src, dst = sys.argv[1], sys.argv[2]
t = open(src, encoding='utf-8', errors='replace').read()
pages = t.split('\f')
with open(dst, 'w', encoding='utf-8') as f:
    for i, p in enumerate(pages, 1):
        if not p.strip():
            continue
        f.write(f'\n===== PDF p.{i} =====\n')
        f.write(p)
print(len(pages), 'pages')
