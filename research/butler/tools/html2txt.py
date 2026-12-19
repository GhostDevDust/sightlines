# usage: python -I html2txt.py <in.html> <out.txt> <source_url>
# Plain-text copy of a saved news page (stdlib only). Writes a header (URL, title, dates from
# meta / JSON-LD), any JSON-LD articleBody, then the visible text of the page (scripts/styles
# dropped, one line per block element). Never executes anything from the page.
import sys, json, re, html, datetime
from html.parser import HTMLParser

src, out, url = sys.argv[1], sys.argv[2], sys.argv[3]
raw = open(src, 'rb').read().decode('utf-8', errors='replace')

SKIP = {'script', 'style', 'noscript', 'svg', 'template', 'head', 'iframe', 'button', 'select', 'option'}
BLOCK = {'p', 'div', 'br', 'li', 'ul', 'ol', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'section', 'article',
         'figcaption', 'figure', 'blockquote', 'tr', 'table', 'header', 'footer', 'aside', 'time', 'dd', 'dt'}

class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0; self.buf = []; self.meta = {}; self.ld = []; self.in_ld = False; self.ldbuf = []
        self.title = ''; self.in_title = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta':
            k = a.get('property') or a.get('name') or a.get('itemprop')
            if k and a.get('content') and k not in self.meta: self.meta[k] = a['content']
        if tag == 'link' and a.get('rel') == 'canonical' and a.get('href'): self.meta.setdefault('canonical', a['href'])
        if tag == 'script' and (a.get('type') or '').lower() == 'application/ld+json':
            self.in_ld = True; self.ldbuf = []
        if tag == 'title': self.in_title = True
        if tag in SKIP: self.skip += 1
        if tag in BLOCK: self.buf.append('\n')
        if tag == 'img' and a.get('alt') and not self.skip: self.buf.append(f"\n[img alt: {a['alt']}]\n")
    def handle_endtag(self, tag):
        if tag == 'script' and self.in_ld:
            self.in_ld = False; self.ld.append(''.join(self.ldbuf))
        if tag == 'title': self.in_title = False
        if tag in SKIP and self.skip: self.skip -= 1
        if tag in BLOCK: self.buf.append('\n')
    def handle_data(self, d):
        if self.in_ld: self.ldbuf.append(d); return
        if self.in_title: self.title += d
        if not self.skip: self.buf.append(d)

p = P(); p.feed(raw)

def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)

bodies, ldmeta = [], {}
for s in p.ld:
    try: j = json.loads(s)
    except Exception: continue
    for d in walk(j):
        for k in ('headline', 'datePublished', 'dateModified'):
            if k in d and isinstance(d[k], str) and k not in ldmeta: ldmeta[k] = d[k]
        if isinstance(d.get('articleBody'), str) and d['articleBody'].strip(): bodies.append(d['articleBody'].strip())

text = ''.join(p.buf)
lines = [re.sub(r'[ \t ]+', ' ', l).strip() for l in text.split('\n')]
clean, blank = [], 0
for l in lines:
    if l: clean.append(l); blank = 0
    elif not blank: clean.append(''); blank = 1

m = p.meta
hdr = [f"URL: {url}",
       f"Canonical: {m.get('canonical', '')}",
       f"Title: {m.get('og:title') or ldmeta.get('headline') or p.title.strip()}",
       f"Published: {m.get('article:published_time') or ldmeta.get('datePublished') or m.get('date') or m.get('pubdate') or ''}",
       f"Modified: {m.get('article:modified_time') or ldmeta.get('dateModified') or ''}",
       f"Author: {m.get('author') or m.get('article:author') or ''}",
       f"Description: {m.get('og:description') or m.get('description') or ''}",
       f"Fetched: {datetime.datetime.now().astimezone().isoformat(timespec='seconds')} via curl (raw HTML saved alongside); text below extracted by html2txt.py"]
with open(out, 'w', encoding='utf-8') as f:
    f.write('\n'.join(hdr) + '\n')
    for i, b in enumerate(bodies):
        f.write(f"\n==== JSON-LD articleBody {i + 1} ====\n{html.unescape(b)}\n")
    f.write('\n==== VISIBLE PAGE TEXT ====\n' + '\n'.join(clean).strip() + '\n')
print('ok', out, 'ld bodies', len(bodies), 'chars', sum(len(c) for c in clean))
