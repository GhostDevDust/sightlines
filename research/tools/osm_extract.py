# Extract key Dealey Plaza geometry (lat/lon + local metres) from the OSM download.
import sys, json, math, xml.etree.ElementTree as ET
src, dst = sys.argv[1], sys.argv[2]
root = ET.parse(src).getroot()
nodes = {n.get('id'): (float(n.get('lat')), float(n.get('lon'))) for n in root.iter('node')}
ways = {}
for w in root.iter('way'):
    t = {x.get('k'): x.get('v') for x in w.findall('tag')}
    ways[w.get('id')] = (t, [nd.get('ref') for nd in w.findall('nd')])
want = {
 'tsbd': '727595366', 'tsbd_annex1': '727595367', 'tsbd_annex2': '727595368', 'daltex': '727591237',
 'daltex_b': '727591238', 'daltex_c': '727591239', 'daltex_d': '727591240',
 'records': '727600552', 'records_b': '727600553', 'records_c': '727600554',
 'old_red': '27940349', 'bldg_207_s_houston': '27940303',
 'elm_plaza': '143940200', 'elm_under': '102686403', 'elm_west': '102686354', 'elm_east': '143940201',
 'main_plaza': '102686372', 'main_under': '102686379', 'main_east': '9960153', 'main_east2': '90307384',
 'commerce_plaza': '102686387', 'commerce_under': '102686368', 'commerce_w': '9991189',
 'houston_n': '10009095', 'houston_s': '9953813', 'houston_n2': '30818052',
 'elm_ext': '246567534', 'commerce_ext': '246567535', 'commerce_ext2': '610136502',
 'rail_triple': '102686332', 'mkt_rail': '9984500', 'dfw_rail': '102686357',
 'pergola_n': '471938571', 'pergola_s': '530668138', 'peristyle_n': '763162034', 'peristyle_s': '763162035',
 'pool_n': '610131551', 'pool_s': '610131552', 'dealey_statue': '610131553', 'plaza_park': '138670473',
 'fence_knoll': '763162036', 'parking_knoll': '421594110', 'parking_lot_n': '419522524', 'bldg_300_elm': '179915824',
}
out = {'ref': None, 'ways': {}, 'nodes': {}}
for k, wid in want.items():
    if wid not in ways: print('missing', k, wid); continue
    t, refs = ways[wid]
    out['ways'][k] = {'id': wid, 'tags': t, 'latlon': [nodes[r] for r in refs if r in nodes]}
for k, nid in {'x_mark': '10159862526', 'webcam_6th_se': '9227173548', 'thc_plaque': '9872626788', 'jfk_plaque': '5778593747', 'museum': '368164983'}.items():
    out['nodes'][k] = nodes.get(nid)
json.dump(out, open(dst, 'w'), indent=1)
print('ok', len(out['ways']), 'ways')
