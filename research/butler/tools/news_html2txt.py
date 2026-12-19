"""Convert a downloaded (untrusted) HTML page to plain text, keeping paragraph breaks.
Also dumps <script type="application/ld+json"> articleBody and og/meta descriptions if present.
usage: python -I news_html2txt.py in.html out.txt"""
import sys, re, json, html
from html.parser import HTMLParser

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, encoding='utf-8', errors='replace').read()


class P(HTMLParser):
    SKIP = {'script', 'style', 'noscript', 'svg', 'head'}
    BLOCK = {'p', 'div', 'br', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'figcaption', 'tr', 'section', 'article', 'blockquote'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOCK:
            self.out.append('\n')
        if tag == 'img':
            a = dict(attrs)
            if a.get('alt'):
                self.out.append(f"\n[img alt: {a['alt']}]\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        elif tag in self.BLOCK:
            self.out.append('\n')

    def handle_data(self, d):
        if not self.skip:
            self.out.append(d)


p = P()
p.feed(raw)
text = ''.join(p.out)
text = re.sub(r'[ \t\r\f\v]+', ' ', text)
text = re.sub(r'\n\s*\n+', '\n\n', text)

extra = []
for m in re.finditer(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', raw, re.S | re.I):
    try:
        j = json.loads(m.group(1))
    except Exception:
        continue
    items = j if isinstance(j, list) else [j]
    for it in items:
        if isinstance(it, dict):
            for k in ('headline', 'datePublished', 'author', 'articleBody', 'description'):
                if k in it:
                    extra.append(f'LDJSON {k}: {it[k]}')
for m in re.finditer(r'<meta[^>]+(?:property|name)="(og:title|og:description|description|article:published_time|author)"[^>]+content="([^"]*)"', raw, re.I):
    extra.append(f'META {m.group(1)}: {html.unescape(m.group(2))}')

with open(dst, 'w', encoding='utf-8') as f:
    f.write('\n'.join(extra) + '\n\n==== BODY TEXT ====\n' + text)
print(len(text), 'chars body;', len(extra), 'meta lines')
