#!/usr/bin/env bash
# usage: bash fetch_news.sh <outlet-slug folder name> <url>
# Saves raw HTML (desktop browser UA) to sources/news/<folder>/page.html, then a text copy page.txt.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
NEWS="$HERE/../sources/news"
TOOLS="$HERE"
d="$NEWS/$1"; url="$2"
mkdir -p "$d"
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
code=$(curl -sS --http1.1 -L --compressed --max-time 45 -A "$UA" \
  -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8' \
  -H 'Accept-Language: en-US,en;q=0.9' \
  -H 'Sec-Fetch-Dest: document' -H 'Sec-Fetch-Mode: navigate' -H 'Sec-Fetch-Site: none' \
  -H 'Upgrade-Insecure-Requests: 1' \
  -o "$d/page.html" -w '%{http_code}' "$url")
sz=$(stat -c %s "$d/page.html" 2>/dev/null || echo 0)
echo "HTTP $code size $sz -> $d/page.html"
if [ "$code" = "200" ] && [ "$sz" -gt 2000 ]; then
  python -I "$TOOLS/html2txt.py" "$d/page.html" "$d/page.txt" "$url"
else
  echo "FAILED (keep for WebFetch fallback)"
fi
