// Procedural mesh builder: a port of Source/Sightlines/SLMesh.cpp. Geometry is built in the Unreal frame (cm, X east,
// Y south, Z up) with linear vertex colours; the whole scene sits under one root that maps that frame to three.js.
import * as THREE from 'three';
import { add, sub, mul, madd, dot, cross, norm, len, lerp, dirBasis, rotBasis, bapply, IDENT } from './umath.js';

export class MeshB {
  constructor() { this.v = []; this.n = []; this.c = []; this.i = []; }
  get empty() { return this.i.length === 0; }
  add(p, nr, col) { this.v.push(p[0], p[1], p[2]); this.n.push(nr[0], nr[1], nr[2]); this.c.push(col[0], col[1], col[2]); return this.v.length / 3 - 1; }
  vert(k) { return [this.v[k * 3], this.v[k * 3 + 1], this.v[k * 3 + 2]]; }
  tri(a, b, c, want) {
    const A = this.vert(a), cr = cross(sub(this.vert(b), A), sub(this.vert(c), A));
    if (dot(cr, want) < 0) this.i.push(a, c, b); else this.i.push(a, b, c);
  }
  quad(A, B, C, D, nr, col) {
    const a = this.add(A, nr, col), b = this.add(B, nr, col), c = this.add(C, nr, col), d = this.add(D, nr, col);
    this.tri(a, b, c, nr); this.tri(a, c, d, nr);
  }
  /** Box: centre, half extents, basis (three axis vectors). */
  box(ctr, half, Bs, col) {
    Bs = Bs || IDENT;
    const X = mul(Bs[0], half[0]), Y = mul(Bs[1], half[1]), Z = mul(Bs[2], half[2]);
    const P = (sx, sy, sz) => [ctr[0] + X[0] * sx + Y[0] * sy + Z[0] * sz, ctr[1] + X[1] * sx + Y[1] * sy + Z[1] * sz, ctr[2] + X[2] * sx + Y[2] * sy + Z[2] * sz];
    const m = (a) => [-a[0], -a[1], -a[2]];
    this.quad(P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1), Bs[0], col);
    this.quad(P(-1, 1, -1), P(-1, -1, -1), P(-1, -1, 1), P(-1, 1, 1), m(Bs[0]), col);
    this.quad(P(1, 1, -1), P(-1, 1, -1), P(-1, 1, 1), P(1, 1, 1), Bs[1], col);
    this.quad(P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1), m(Bs[1]), col);
    this.quad(P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), Bs[2], col);
    this.quad(P(-1, 1, -1), P(1, 1, -1), P(1, -1, -1), P(-1, -1, -1), m(Bs[2]), col);
  }
  beam(A, B, halfY, halfZ, col) {
    const D = sub(B, A), L = len(D);
    if (L < 0.01) return;
    this.box(lerp(A, B, 0.5), [L * 0.5, halfY, halfZ], dirBasis(D), col);
  }
  static signedArea(P) { let a = 0; for (let i = 0; i < P.length; ++i) { const p = P[i], q = P[(i + 1) % P.length]; a += p[0] * q[1] - q[0] * p[1]; } return a * 0.5; }
  static clean(In) {
    const P = [];
    for (const p of In) if (!P.length || Math.hypot(P[P.length - 1][0] - p[0], P[P.length - 1][1] - p[1]) > 1) P.push(p);
    if (P.length > 2 && Math.hypot(P[0][0] - P[P.length - 1][0], P[0][1] - P[P.length - 1][1]) < 1) P.pop();
    return P;
  }
  /** Ear clipping; returns index triples or null. */
  static triangulate(In) {
    const n = In.length, out = [];
    if (n < 3) return null;
    const idx = []; for (let i = 0; i < n; ++i) idx.push(i);
    const ccw = MeshB.signedArea(In) > 0;
    const cr = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
    const inside = (p, a, b, c) => { const d1 = cr(a, b, p), d2 = cr(b, c, p), d3 = cr(c, a, p); return !((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0)); };
    let guard = 0;
    while (idx.length > 3 && guard++ < 10000) {
      let found = false;
      for (let k = 0; k < idx.length; ++k) {
        const i0 = idx[(k + idx.length - 1) % idx.length], i1 = idx[k], i2 = idx[(k + 1) % idx.length];
        const c = cr(In[i0], In[i1], In[i2]);
        if (ccw ? c <= 0 : c >= 0) continue;
        let ear = true;
        for (const m of idx) { if (m === i0 || m === i1 || m === i2) continue; if (inside(In[m], In[i0], In[i1], In[i2])) { ear = false; break; } }
        if (!ear) continue;
        out.push(i0, i1, i2); idx.splice(k, 1); found = true; break;
      }
      if (!found) break;
    }
    if (idx.length === 3) out.push(idx[0], idx[1], idx[2]);
    return out.length ? out : null;
  }
  polygon(In, z, up, col) {
    const P = MeshB.clean(In), T = MeshB.triangulate(P);
    if (!T) return;
    const nr = up ? [0, 0, 1] : [0, 0, -1], base = this.v.length / 3;
    for (const p of P) this.add([p[0], p[1], z], nr, col);
    for (let k = 0; k + 2 < T.length; k += 3) this.tri(base + T[k], base + T[k + 1], base + T[k + 2], nr);
  }
  prism(In, z0, z1, wall, top, zTop, topCol) {
    const P = MeshB.clean(In), n = P.length;
    if (n < 3) return;
    const sgn = MeshB.signedArea(P) > 0 ? 1 : -1;
    for (let i = 0; i < n; ++i) {
      const a = P[i], b = P[(i + 1) % n], d = norm([b[0] - a[0], b[1] - a[1], 0]);
      this.quad([a[0], a[1], z0], [b[0], b[1], z0], [b[0], b[1], z1], [a[0], a[1], z1], [d[1] * sgn, -d[0] * sgn, 0], wall);
    }
    if (top) this.polygon(P, zTop, true, topCol);
  }
  fence(pts, h, t, col) {
    for (let i = 0; i + 1 < pts.length; ++i) {
      const a = pts[i], b = pts[i + 1], d = [b[0] - a[0], b[1] - a[1], 0], L = len(d);
      if (L < 1) continue;
      const steps = Math.max(1, Math.ceil(L / 200)), Bs = rotBasis(0, Math.atan2(d[1], d[0]) * 180 / Math.PI, 0);
      for (let s = 0; s < steps; ++s) {
        const p0 = lerp(a, b, s / steps), p1 = lerp(a, b, (s + 1) / steps), c = add(lerp(p0, p1, 0.5), [0, 0, h * 0.5]);
        this.box(c, [Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * 0.5, t * 0.5, h * 0.5], Bs, col);
      }
    }
  }
  sphere(ctr, r, col, detail = 1, squash = null) {
    const { P, F } = icosphere(detail), base = this.v.length / 3;
    for (const p of P) { const q = squash ? [p[0] * squash[0], p[1] * squash[1], p[2] * squash[2]] : p; this.add(madd(ctr, q, r), p, col); }
    for (const f of F) this.tri(base + f[0], base + f[1], base + f[2], add(add(P[f[0]], P[f[1]]), P[f[2]]));
  }
  cylinder(A, B, r, col, sides = 8, caps = false, r2 = null) {
    const ax = norm(sub(B, A));
    if (len(ax) < 0.5) return;
    const U = norm(cross(ax, Math.abs(ax[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0])), W = cross(ax, U), base = this.v.length / 3;
    const rb = r2 == null ? r : r2;
    for (let s = 0; s <= sides; ++s) {
      const th = 2 * Math.PI * s / sides, rd = add(mul(U, Math.cos(th)), mul(W, Math.sin(th)));
      this.add(madd(A, rd, r), rd, col); this.add(madd(B, rd, rb), rd, col);
    }
    for (let s = 0; s < sides; ++s) {
      const a = base + s * 2, b = a + 1, c = a + 2, d = a + 3;
      const mid = lerp(this.vert(a), this.vert(c), 0.5), want = sub(mid, madd(A, ax, dot(sub(mid, A), ax)));
      this.tri(a, c, d, want); this.tri(a, d, b, want);
    }
    if (caps) for (let e = 0; e < 2; ++e) {
      const ctr = e ? B : A, nr = e ? ax : mul(ax, -1), rr = e ? rb : r, c0 = this.add(ctr, nr, col), first = this.v.length / 3;
      for (let s = 0; s <= sides; ++s) { const th = 2 * Math.PI * s / sides; this.add(madd(ctr, add(mul(U, Math.cos(th)), mul(W, Math.sin(th))), rr), nr, col); }
      for (let s = 0; s < sides; ++s) this.tri(c0, first + s, first + s + 1, nr);
    }
  }
  /** Append another builder's triangles moved by transform {B, p}. */
  append(o, X) {
    const base = this.v.length / 3;
    for (let k = 0; k < o.v.length; k += 3) {
      const p = add(X.p, bapply(X.B, [o.v[k], o.v[k + 1], o.v[k + 2]])), n = norm(bapply(X.B, [o.n[k], o.n[k + 1], o.n[k + 2]]));
      this.v.push(p[0], p[1], p[2]); this.n.push(n[0], n[1], n[2]); this.c.push(o.c[k], o.c[k + 1], o.c[k + 2]);
    }
    for (const q of o.i) this.i.push(base + q);
  }
  geometry() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.v, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3));
    g.setIndex(this.v.length / 3 > 65535 ? new THREE.Uint32BufferAttribute(this.i, 1) : new THREE.Uint16BufferAttribute(this.i, 1));
    g.computeBoundingSphere(); g.computeBoundingBox();
    return g;
  }
  /** Triangles for sight-line tests: {tris: Float32Array(9 per triangle), min, max}. */
  collision() {
    const t = new Float32Array(this.i.length * 3), mn = [1e30, 1e30, 1e30], mx = [-1e30, -1e30, -1e30];
    for (let k = 0; k < this.i.length; ++k) for (let a = 0; a < 3; ++a) {
      const val = this.v[this.i[k] * 3 + a]; t[k * 3 + a] = val;
      if (val < mn[a]) mn[a] = val; if (val > mx[a]) mx[a] = val;
    }
    return { tris: t, min: mn, max: mx };
  }
}

const icoCache = new Map();
export function icosphere(detail) {
  if (icoCache.has(detail)) return icoCache.get(detail);
  const t = (1 + Math.sqrt(5)) / 2;
  let P = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]].map(norm);
  let F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  for (let d = 0; d < detail; ++d) {
    const F2 = [], mid = new Map();
    const M = (a, b) => { const key = Math.min(a, b) * 100000 + Math.max(a, b); if (mid.has(key)) return mid.get(key); P.push(norm(add(P[a], P[b]))); mid.set(key, P.length - 1); return P.length - 1; };
    for (const f of F) { const a = M(f[0], f[1]), b = M(f[1], f[2]), c = M(f[2], f[0]); F2.push([f[0], a, c], [f[1], b, a], [f[2], c, b], [a, b, c]); }
    F = F2;
  }
  const r = { P, F };
  icoCache.set(detail, r);
  return r;
}

/** Segment A-B against a set of collision meshes; returns {t, name} of the first hit or null. Triangles are two-sided. */
export function traceSegment(colliders, A, B) {
  const d = sub(B, A);
  let best = 2, name = null;
  for (const C of colliders) {
    // slab test against the mesh's box
    let t0 = 0, t1 = Math.min(best, 1), ok = true;
    for (let a = 0; a < 3 && ok; ++a) {
      if (Math.abs(d[a]) < 1e-9) { if (A[a] < C.min[a] || A[a] > C.max[a]) ok = false; continue; }
      let e = (C.min[a] - A[a]) / d[a], x = (C.max[a] - A[a]) / d[a];
      if (e > x) { const s = e; e = x; x = s; }
      if (e > t0) t0 = e; if (x < t1) t1 = x;
      if (t0 > t1) ok = false;
    }
    if (!ok) continue;
    const T = C.tris;
    for (let k = 0; k < T.length; k += 9) {
      const e1x = T[k + 3] - T[k], e1y = T[k + 4] - T[k + 1], e1z = T[k + 5] - T[k + 2], e2x = T[k + 6] - T[k], e2y = T[k + 7] - T[k + 1], e2z = T[k + 8] - T[k + 2];
      const px = d[1] * e2z - d[2] * e2y, py = d[2] * e2x - d[0] * e2z, pz = d[0] * e2y - d[1] * e2x;
      const det = e1x * px + e1y * py + e1z * pz;
      if (Math.abs(det) < 1e-9) continue;
      const inv = 1 / det, tx = A[0] - T[k], ty = A[1] - T[k + 1], tz = A[2] - T[k + 2];
      const u = (tx * px + ty * py + tz * pz) * inv;
      if (u < 0 || u > 1) continue;
      const qx = ty * e1z - tz * e1y, qy = tz * e1x - tx * e1z, qz = tx * e1y - ty * e1x;
      const v = (d[0] * qx + d[1] * qy + d[2] * qz) * inv;
      if (v < 0 || u + v > 1) continue;
      const t = (e2x * qx + e2y * qy + e2z * qz) * inv;
      if (t >= 0 && t <= 1 && t < best) { best = t; name = C.name; }
    }
  }
  return name === null ? null : { t: best, name };
}

MeshB.prototype.merge = function (o) {
  const base = this.v.length / 3;
  for (let k = 0; k < o.v.length; ++k) { this.v.push(o.v[k]); this.n.push(o.n[k]); this.c.push(o.c[k]); }
  for (const q of o.i) this.i.push(base + q);
};
