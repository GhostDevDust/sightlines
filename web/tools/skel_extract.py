import struct, sys, json
path = sys.argv[1]
d = open(path, 'rb').read()
TF = 27633; N = 89
def try_parse(o):
    if struct.unpack_from('<i', d, o)[0] != N: return None
    p = o + 4; out = []
    for i in range(N):
        ni, nn, par, sl = struct.unpack_from('<4i', d, p); p += 16
        if not (-1 <= par < N) or not (0 < sl < 64): return None
        s = d[p:p + sl]; p += sl
        if s[-1] != 0: return None
        out.append((s[:-1].decode('ascii', 'replace'), par))
    return out, p
found = None
for o in range(TF - 4 - 89 * 80, TF - 4):
    r = try_parse(o)
    if r and r[1] == TF - 4: found = r[0]; break
if not found:
    for o in range(max(0, TF - 20000), TF):
        r = try_parse(o)
        if r: found = r[0]; print('end at', r[1], 'expected', TF - 4); break
bones = []
for i, (name, par) in enumerate(found):
    q = struct.unpack_from('<4d', d, TF + 80 * i)
    t = struct.unpack_from('<3d', d, TF + 80 * i + 32)
    bones.append({'name': name, 'parent': par, 'q': [round(x, 6) for x in q], 't': [round(x, 4) for x in t]})
json.dump(bones, open('manny_skel.json', 'w'))
# component space
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz)
def qrot(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx = 2 * (y * vz - z * vy); ty = 2 * (z * vx - x * vz); tz = 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))
cs = []
for b in bones:
    if b['parent'] < 0: cs.append((tuple(b['q']), tuple(b['t'])))
    else:
        pq, pt = cs[b['parent']]
        r = qrot(pq, b['t'])
        cs.append((qmul(pq, tuple(b['q'])), (pt[0] + r[0], pt[1] + r[1], pt[2] + r[2])))
for b, c in zip(bones, cs):
    print('%-22s par %-3d  cs %7.2f %7.2f %7.2f' % (b['name'], b['parent'], *c[1]))
