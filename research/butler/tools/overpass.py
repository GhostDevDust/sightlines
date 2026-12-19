# Run an Overpass QL query against several public mirrors with backoff; save raw JSON.
# usage: python -I overpass.py <query-file> <out.json>
import sys, time, json, urllib.request, urllib.parse

MIRRORS = [
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
    'https://overpass.private.coffee/api/interpreter',
    'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
]
q = open(sys.argv[1], encoding='utf-8').read()
out = sys.argv[2]
data = urllib.parse.urlencode({'data': q}).encode()
wait = 5
for attempt in range(8):
    url = MIRRORS[attempt % len(MIRRORS)]
    try:
        req = urllib.request.Request(url, data=data, headers={'User-Agent': 'sightlines-research/1.0'})
        with urllib.request.urlopen(req, timeout=180) as r:
            body = r.read()
        d = json.loads(body)          # must parse as JSON
        open(out, 'wb').write(body)
        print('ok', url, len(body), 'bytes', len(d.get('elements', [])), 'elements',
              'timestamp_osm_base', d.get('osm3s', {}).get('timestamp_osm_base'))
        sys.exit(0)
    except Exception as e:
        print('fail', url, type(e).__name__, str(e)[:150])
        time.sleep(wait); wait = min(wait * 2, 60)
sys.exit(1)
