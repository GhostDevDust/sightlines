// The static scene built from the case data: a port of the geometry half of Source/Sightlines/SLScene.cpp
// (terrain, streets, buildings and roofs, the Depository, props, signs, trees, crowds) plus the sight-line tests.
import * as THREE from 'three';
import { MeshB, icosphere, traceSegment } from './mesh.js';
import { S, add, sub, mul, madd, norm, lerp, dist, dist2d, rotBasis, rotVec, bapply, pointInPoly, segPointDist, RandomStream, D2R } from './umath.js';

const Asphalt = S(62, 62, 60), Concrete = S(176, 171, 158), Grass = S(96, 112, 62), Paving = S(150, 146, 136);
const Brick = S(128, 66, 48), Stone = S(178, 170, 152), RedStone = S(150, 74, 54), WindowDark = S(34, 38, 44);
const Leaf = S(54, 70, 36), Bark = S(70, 58, 46), Wood = S(146, 118, 84), Water = S(52, 74, 80), Trim = S(196, 186, 166);
const UP = [0, 0, 1], DOWN = [0, 0, -1];

function propColor(P, def) {
  if (P.color) return P.color;
  switch (P.mat) {
    case 'wood': return Wood; case 'metal': return S(168, 170, 172); case 'white': return S(230, 230, 226); case 'black': return S(32, 32, 34);
    case 'concrete': return Concrete; case 'asphalt': return Asphalt; case 'gravel': return S(128, 124, 116); case 'brick': return Brick; case 'glass': return S(110, 128, 140);
  }
  return def;
}

/** UE-frame matrix (basis + origin) as a THREE.Matrix4 for objects under the scene root. */
export function ueMatrix(B, p, s = 1, out = new THREE.Matrix4()) {
  return out.set(B[0][0] * s, B[1][0] * s, B[2][0] * s, p[0], B[0][1] * s, B[1][1] * s, B[2][1] * s, p[1], B[0][2] * s, B[1][2] * s, B[2][2] * s, p[2], 0, 0, 0, 1);
}
export const toThree = (p, out = new THREE.Vector3()) => out.set(p[0], p[2], p[1]);

/** A flat piece of lettering facing `normal` (UE frame), readable from that side. */
function textQuad(text, ctr, normal, w, h, color, font = 'bold 64px Arial, Helvetica, sans-serif') {
  const lines = text.split('\n'), cv = document.createElement('canvas');
  cv.width = 512; cv.height = Math.max(64, Math.round(512 * h / w));
  const g = cv.getContext('2d');
  g.font = font;
  let wide = 1; for (const l of lines) wide = Math.max(wide, g.measureText(l).width);
  const sc = Math.min((cv.width * 0.94) / wide, (cv.height * 0.9) / (lines.length * 70));
  g.setTransform(sc, 0, 0, sc, cv.width / 2, cv.height / 2);
  g.fillStyle = color; g.textAlign = 'center'; g.textBaseline = 'middle';
  lines.forEach((l, k) => g.fillText(l, 0, (k - (lines.length - 1) / 2) * 70));
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  // reader's right: forward x up in real-world (east, north, up) axes, back in the UE frame (Y south)
  const f = [-normal[0], normal[1], 0], r = norm([f[1], -f[0], 0]), right = [r[0], -r[1], 0];
  const P = (sx, sz) => [ctr[0] + right[0] * sx * w / 2, ctr[1] + right[1] * sx * w / 2, ctr[2] + sz * h / 2];
  const geo = new THREE.BufferGeometry();
  const q = [P(-1, -1), P(1, -1), P(1, 1), P(-1, 1)];
  geo.setAttribute('position', new THREE.Float32BufferAttribute(q.flat(), 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2));
  geo.setIndex([0, 1, 2, 0, 2, 3]);
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: tex, transparent: true, side: THREE.DoubleSide, depthWrite: false }));
  m.matrixAutoUpdate = false;
  return m;
}

export class World {
  constructor(C, opts = {}) {
    this.C = C; this.opts = opts;
    this.root = new THREE.Group();
    this.root.matrixAutoUpdate = false;
    this.root.matrix.set(1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1);     // UE (x east, y south, z up) -> three (x, up, south)
    this.root.matrixWorld.copy(this.root.matrix);
    this.colliders = [];
    this.stats = {};
    this.mat = new THREE.MeshLambertMaterial({ vertexColors: true });
    this.vis = new MeshB();
    this.buildTerrain(); this.buildStreets(); this.buildBuildings(); this.buildProps(); this.buildTrees(); this.buildCrowds();
    const m = this.mesh(this.vis, true, true);
    m.name = 'structures';
    this.vis = null;
  }
  mesh(M, cast, receive, mat) {
    const m = new THREE.Mesh(M.geometry(), mat || this.mat);
    m.matrixAutoUpdate = false; m.castShadow = cast; m.receiveShadow = receive; m.frustumCulled = false;
    this.root.add(m);
    return m;
  }
  /** One named thing: drawn, and (if it blocks sight lines in the Unreal build) added to the colliders. */
  commit(M, name, collide) {
    if (M.empty) return;
    if (collide) this.colliders.push({ name, ...M.collision() });
    this.vis.merge(M);
  }

  buildTerrain() {
    const C = this.C, M = new MeshB(), NX = C.nx, NY = C.ny, cell = C.terrCell;
    const Z = (i, j) => C.terrZ[Math.min(Math.max(j, 0), NY - 1) * NX + Math.min(Math.max(i, 0), NX - 1)];
    for (let j = 0; j < NY; ++j) for (let i = 0; i < NX; ++i) {
      const p = [C.terrOrigin[0] + i * cell, C.terrOrigin[1] - j * cell, Z(i, j)];
      const dx = (Z(i + 1, j) - Z(i - 1, j)) / (2 * cell), dy = -(Z(i, j + 1) - Z(i, j - 1)) / (2 * cell);
      let grass = false;
      for (const G of C.grass) if (pointInPoly(G, p)) { grass = true; break; }
      M.add(p, norm([-dx, -dy, 1]), grass ? Grass : Paving);
    }
    for (let j = 0; j + 1 < NY; ++j) for (let i = 0; i + 1 < NX; ++i) {
      const a = j * NX + i, b = a + 1, c = a + NX + 1, d = a + NX;
      M.tri(a, b, c, UP); M.tri(a, c, d, UP);
    }
    const zFar = C.terrZ.length ? Math.min(C.terrZ[0], C.terrZ[C.terrZ.length - 1]) - 40 : 0, R = 400000;
    M.quad([-R, -R, zFar], [R, -R, zFar], [R, R, zFar], [-R, R, zFar], UP, S(84, 88, 70));
    this.mesh(M, false, true).name = 'ground';
  }

  buildStreets() {
    const C = this.C, M = new MeshB();
    const G = (q, up) => [q[0], q[1], C.groundZ(q[0], q[1]) + up];
    for (const St of C.streets) {
      const P = [];
      for (let i = 0; i + 1 < St.pts.length; ++i) {
        const A = St.pts[i], B = St.pts[i + 1], steps = Math.max(1, Math.ceil(Math.hypot(B[0] - A[0], B[1] - A[1]) / 150));
        for (let s = 0; s < steps; ++s) P.push([A[0] + (B[0] - A[0]) * s / steps, A[1] + (B[1] - A[1]) * s / steps]);
      }
      if (St.pts.length) P.push(St.pts[St.pts.length - 1]);
      if (P.length < 2) continue;
      const hw = St.width * 0.5;
      const dir = (k) => { const a = Math.max(0, k - 1), b = Math.min(P.length - 1, k + 1); return norm([P[b][0] - P[a][0], P[b][1] - P[a][1], 0]); };
      const off = (p, r, s) => [p[0] + r[0] * s, p[1] + r[1] * s];
      for (let i = 0; i + 1 < P.length; ++i) {
        const d0 = dir(i), d1 = dir(i + 1), r0 = [-d0[1], d0[0]], r1 = [-d1[1], d1[0]];
        M.quad(G(off(P[i], r0, -hw), 4), G(off(P[i + 1], r1, -hw), 4), G(off(P[i + 1], r1, hw), 4), G(off(P[i], r0, hw), 4), UP, Asphalt);
        for (let side = -1; side <= 1; side += 2) {
          const walk = side < 0 ? St.walkL : St.walkR, n0 = [r0[0] * side, r0[1] * side], n1 = [r1[0] * side, r1[1] * side];
          const outer = walk > 0 ? hw + walk : hw + 22;
          M.quad(G(off(P[i], n0, hw), 15), G(off(P[i + 1], n1, hw), 15), G(off(P[i + 1], n1, outer), 15), G(off(P[i], n0, outer), 15), UP, Concrete);
          M.quad(G(off(P[i], n0, hw), 2), G(off(P[i + 1], n1, hw), 2), G(off(P[i + 1], n1, hw), 15), G(off(P[i], n0, hw), 15), [-n0[0], -n0[1], 0], Concrete);
        }
      }
    }
    if (!M.empty) this.mesh(M, false, true).name = 'street';
  }

  buildBuildings() {
    for (const B of this.C.buildings) {
      if (B.key === 'tsbd') { this.buildDepository(B); continue; }
      let wall = B.mat === 'brick' ? Brick : (B.mat === 'redstone' ? RedStone : Stone);
      if (B.mat === 'metal') wall = S(196, 194, 186);
      if (B.wallCol) wall = B.wallCol;
      const M = new MeshB();
      if (B.roofFaces.length) {
        const F = B.footprint, sgn = MeshB.signedArea(F) > 0 ? 1 : -1, roofC = B.roofCol || S(120, 122, 120);
        for (let i = 0; i < F.length; ++i) {
          const j = (i + 1) % F.length, a = F[i], b = F[j];
          if (Math.hypot(a[0] - b[0], a[1] - b[1]) < 1) continue;
          const ta = i < B.tops.length ? B.tops[i] : B.roof, tb = j < B.tops.length ? B.tops[j] : B.roof;
          const d = norm([b[0] - a[0], b[1] - a[1], 0]);
          M.quad([a[0], a[1], B.base - 60], [b[0], b[1], B.base - 60], [b[0], b[1], tb], [a[0], a[1], ta], [d[1] * sgn, -d[0] * sgn, 0], wall);
        }
        for (const face of B.roofFaces) {
          if (face.length < 3) continue;
          let nr = [0, 0, 0];
          for (let i = 0; i < face.length; ++i) { const pa = face[i], pb = face[(i + 1) % face.length]; nr = add(nr, [(pa[1] - pb[1]) * (pa[2] + pb[2]), (pa[2] - pb[2]) * (pa[0] + pb[0]), (pa[0] - pb[0]) * (pa[1] + pb[1])]); }
          nr = norm(nr); if (nr[2] < 0) nr = mul(nr, -1);
          const tris = MeshB.triangulate(face);
          if (!tris) continue;
          const idx = face.map((p) => M.add(p, nr, roofC));
          for (let t = 0; t + 2 < tris.length; t += 3) M.tri(idx[tris[t]], idx[tris[t + 1]], idx[tris[t + 2]], nr);
        }
        this.commit(M, B.name, true);
        continue;
      }
      M.prism(B.footprint, B.base - 60, B.parapet, wall, true, B.roof, B.roofCol || S(92, 90, 86));
      const In = MeshB.clean(B.footprint), sgn = MeshB.signedArea(In) > 0 ? 1 : -1;
      for (let i = 0; i < In.length; ++i) {
        const a = In[i], b = In[(i + 1) % In.length], d = norm([b[0] - a[0], b[1] - a[1], 0]), out = [d[1] * sgn, -d[0] * sgn];
        const a2 = [a[0] - out[0] * 30, a[1] - out[1] * 30], b2 = [b[0] - out[0] * 30, b[1] - out[1] * 30];
        M.quad([b2[0], b2[1], B.roof], [a2[0], a2[1], B.roof], [a2[0], a2[1], B.parapet], [b2[0], b2[1], B.parapet], [-out[0], -out[1], 0], wall);
        M.quad([a[0], a[1], B.parapet], [b[0], b[1], B.parapet], [b2[0], b2[1], B.parapet], [a2[0], a2[1], B.parapet], UP, Trim);
        const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
        if (L < 400 || !B.windows) continue;
        const cols = Math.floor((L - 150) / 300), on = [out[0], out[1], 0];
        for (let zf = B.base + 480; zf + 170 < B.roof - 120; zf += 380) for (let c = 0; c < cols; ++c) {
          const ax = (L - (cols - 1) * 300) * 0.5 + c * 300, q = [a[0] + d[0] * ax + out[0] * 2, a[1] + d[1] * ax + out[1] * 2], h = [d[0] * 55, d[1] * 55];
          M.quad([q[0] - h[0], q[1] - h[1], zf], [q[0] + h[0], q[1] + h[1], zf], [q[0] + h[0], q[1] + h[1], zf + 170], [q[0] - h[0], q[1] - h[1], zf + 170], on, WindowDark);
        }
      }
      this.commit(M, B.name, true);
    }
  }

  buildDepository(B) {
    const C = this.C, T = C.ts;
    if (!T || T.floors.length < 7) return;
    const SE = T.se, U = T.u, N = T.n;
    let LS = 2960, LE = 3020, maxU = 0, maxN = 0;
    for (const p of B.footprint) { maxU = Math.max(maxU, (p[0] - SE[0]) * U[0] + (p[1] - SE[1]) * U[1]); maxN = Math.max(maxN, -((p[0] - SE[0]) * N[0] + (p[1] - SE[1]) * N[1])); }
    if (maxU > 2000) LS = maxU; if (maxN > 2000) LE = maxN;
    if (T.lenS > 2000) LS = T.lenS; if (T.lenE > 2000) LE = T.lenE;
    const Fl = T.floors, Base = B.base - 60, Roof = B.roof, Top = B.parapet, F6 = Fl[5], F7 = Fl[6];
    const a2 = (p, q) => [p[0] + q[0], p[1] + q[1]], m2 = (p, s) => [p[0] * s, p[1] * s];
    const At = (along, out) => [SE[0] + U[0] * along + N[0] * out, SE[1] + U[1] * along + N[1] * out];
    const V3 = (p, z) => [p[0], p[1], z];
    const NS = [N[0], N[1], 0], NE = [-U[0], -U[1], 0], U3 = [U[0], U[1], 0], neg = (v) => [-v[0], -v[1], -v[2]];
    const M = new MeshB();
    const A0 = T.sniperAlong - T.winW * 0.5, A1 = T.sniperAlong + T.winW * 0.5;
    const Z0 = F6 + T.sill, Z1 = F6 + T.sill + T.sashOpen, ZW = Z0 + T.winH;
    const southQuad = (a0, a1, z0, z1) => M.quad(V3(At(a0, 0), z0), V3(At(a1, 0), z0), V3(At(a1, 0), z1), V3(At(a0, 0), z1), NS, Brick);
    southQuad(0, A0, Base, Top); southQuad(A1, LS, Base, Top); southQuad(A0, A1, Base, Z0); southQuad(A0, A1, ZW, Top);
    const SW = At(LS, 0), NEc = a2(SE, m2(N, -LE)), NW = a2(SW, m2(N, -LE));
    M.quad(V3(NEc, Base), V3(SE, Base), V3(SE, Top), V3(NEc, Top), NE, Brick);
    M.quad(V3(SW, Base), V3(NW, Base), V3(NW, Top), V3(SW, Top), neg(NE), Brick);
    M.quad(V3(NW, Base), V3(NEc, Base), V3(NEc, Top), V3(NW, Top), neg(NS), Brick);
    M.polygon([SE, SW, NW, NEc], Roof, true, S(96, 92, 86));
    const Ins = 30;
    const In = [At(Ins, -Ins), At(LS - Ins, -Ins), a2(a2(SW, m2(N, -(LE - Ins))), m2(U, -Ins)), a2(a2(SE, m2(N, -(LE - Ins))), m2(U, Ins))];
    for (let i = 0; i < 4; ++i) {
      const a = In[i], b = In[(i + 1) % 4], mid = m2(a2(a, b), 0.5), ctr = m2(a2(In[0], In[2]), 0.5), inw = norm([ctr[0] - mid[0], ctr[1] - mid[1], 0]);
      M.quad(V3(a, Roof), V3(b, Roof), V3(b, Top), V3(a, Top), inw, Brick);
    }
    const band = (z0, z1, out, col) => {
      const c0 = At(-out, out), c1 = At(LS + out, out), c2 = a2(a2(SW, m2(U, out)), m2(N, -(LE + out))), c3 = a2(a2(SE, m2(U, -out)), m2(N, -(LE + out)));
      M.prism([c0, c1, c2, c3], z0, z1, col, true, z1, col);
    };
    band(Roof - 70, Roof - 20, 22, Trim);
    band(F7 - 25, F7 - 5, 8, Trim);
    const Faces = [{ o: SE, d: U, out: N, len: LS, south: true }, { o: SW, d: m2(N, -1), out: U, len: LE }, { o: NW, d: m2(U, -1), out: m2(N, -1), len: LS }, { o: NEc, d: N, out: m2(U, -1), len: LE }];
    const Bay = Faces[0].len / 7;
    const fp = (F, al, out) => [F.o[0] + F.d[0] * al + F.out[0] * out, F.o[1] + F.d[1] * al + F.out[1] * out];
    for (const F of Faces) {
      const bayF = F.len / 7, On = [F.out[0], F.out[1], 0];
      for (let b = 0; b < 7; ++b) {
        const ctr = (b + 0.5) * bayF;
        { const q = fp(F, ctr, 2), h = m2(F.d, bayF * 0.33); M.quad(V3(a2(q, m2(h, -1)), Fl[0] + 40), V3(a2(q, h), Fl[0] + 40), V3(a2(q, h), Fl[0] + 340), V3(a2(q, m2(h, -1)), Fl[0] + 340), On, WindowDark); }
        for (let f = 1; f < 7; ++f) for (let w = -1; w <= 1; w += 2) {
          const al = ctr + w * (T.winW * 0.5 + T.mullion * 0.5), zs = Fl[f] + T.sill, zt = zs + (f === 6 ? T.winH * 0.8 : T.winH);
          const q = fp(F, al, 2), h = m2(F.d, T.winW * 0.5), mh = m2(h, -1);
          if (F.south && f === 5 && Math.abs(al - T.sniperAlong) < 5) {
            const g = fp(F, al, 0), lo = a2(g, m2(F.out, -8)), up = a2(g, m2(F.out, -4)), hs2 = m2(F.d, T.winW * 0.5 - 2.5), sashH = T.winH * 0.5;
            M.quad(V3(a2(lo, mh), Z1 + 7), V3(a2(lo, h), Z1 + 7), V3(a2(lo, h), zt), V3(a2(lo, mh), zt), On, S(60, 70, 78));
            const Frame = S(210, 205, 190);
            M.beam(V3(a2(lo, mh), Z1 + 3.5), V3(a2(lo, h), Z1 + 3.5), 2.5, 3.5, Frame);
            M.beam(V3(a2(lo, mh), Z1 + sashH - 2), V3(a2(lo, h), Z1 + sashH - 2), 2.5, 2, Frame);
            M.beam(V3(a2(up, mh), zs + sashH + 2), V3(a2(up, h), zs + sashH + 2), 2.5, 2, Frame);
            M.beam(V3(a2(up, mh), zt - 2.5), V3(a2(up, h), zt - 2.5), 2.5, 2.5, Frame);
            for (const sd of [-1, 1]) {
              M.beam(V3(a2(lo, m2(hs2, sd)), Z1), V3(a2(lo, m2(hs2, sd)), Z1 + sashH), 2.5, 2.5, Frame);
              M.beam(V3(a2(up, m2(hs2, sd)), zs + sashH), V3(a2(up, m2(hs2, sd)), zt), 2.5, 2.5, Frame);
            }
            continue;
          }
          M.quad(V3(a2(q, mh), zs), V3(a2(q, h), zs), V3(a2(q, h), zt), V3(a2(q, mh), zt), On, WindowDark);
          const o1 = m2(F.out, 1);
          M.beam(V3(a2(a2(q, mh), o1), (zs + zt) * 0.5), V3(a2(a2(q, h), o1), (zs + zt) * 0.5), 1.5, 2, S(200, 196, 184));
        }
      }
    }
    // the sixth floor inside
    const Wt = T.wall, InWall = S(200, 194, 180), Reveal = S(150, 140, 125), DayGlass = S(196, 212, 222);
    const innerQuad = (a0, a1, z0, z1) => M.quad(V3(At(a1, -Wt), z0), V3(At(a0, -Wt), z0), V3(At(a0, -Wt), z1), V3(At(a1, -Wt), z1), neg(NS), InWall);
    innerQuad(Wt, A0, F6, F7); innerQuad(A1, LS - Wt, F6, F7); innerQuad(A0, A1, F6, Z0); innerQuad(A0, A1, ZW, F7);
    M.quad(V3(At(A0, 0), Z0), V3(At(A1, 0), Z0), V3(At(A1, -Wt), Z0), V3(At(A0, -Wt), Z0), UP, Reveal);
    M.quad(V3(At(A1, 0), ZW), V3(At(A0, 0), ZW), V3(At(A0, -Wt), ZW), V3(At(A1, -Wt), ZW), DOWN, Reveal);
    M.quad(V3(At(A0, -Wt), Z0), V3(At(A0, 0), Z0), V3(At(A0, 0), ZW), V3(At(A0, -Wt), ZW), U3, Reveal);
    M.quad(V3(At(A1, 0), Z0), V3(At(A1, -Wt), Z0), V3(At(A1, -Wt), ZW), V3(At(A1, 0), ZW), neg(U3), Reveal);
    const iSE = At(Wt, -Wt), iSW = At(LS - Wt, -Wt), iNW = a2(a2(SW, m2(N, -(LE - Wt))), m2(U, -Wt)), iNE = a2(a2(SE, m2(N, -(LE - Wt))), m2(U, Wt));
    const wallq = (p0, p1, nin) => M.quad(V3(p0, F6), V3(p1, F6), V3(p1, F7), V3(p0, F7), nin, InWall);
    wallq(iSW, iNW, neg(U3)); wallq(iNW, iNE, NS); wallq(iNE, iSE, U3);
    M.polygon([iSE, iSW, iNW, iNE], F6, true, S(120, 96, 70));
    M.polygon([iSE, iSW, iNW, iNE], F7 - 30, false, S(205, 200, 188));
    for (const F of Faces) {
      const bayF = F.len / 7, In3 = [-F.out[0], -F.out[1], 0];
      for (let b = 0; b < 7; ++b) for (let w = -1; w <= 1; w += 2) {
        const al = (b + 0.5) * bayF + w * (T.winW * 0.5 + T.mullion * 0.5);
        if (F.south && Math.abs(al - T.sniperAlong) < 5) continue;
        const q = fp(F, al, -(Wt + 1)), h = m2(F.d, T.winW * 0.5), mh = m2(h, -1), zs = F6 + T.sill, zt = zs + T.winH * 0.8;
        M.quad(V3(a2(q, h), zs), V3(a2(q, mh), zs), V3(a2(q, mh), zt), V3(a2(q, h), zt), In3, DayGlass);
      }
    }
    const Carton = S(170, 138, 96), boxRot = rotBasis(0, Math.atan2(U[1], U[0]) / D2R, 0);
    const cartonAt = (along, in2, zb, h, wa = 46, wn = 33) => { const c = At(along, -in2); M.box([c[0], c[1], zb + h * 0.5], [wa * 0.5, wn * 0.5, h * 0.5], boxRot, Carton); };
    const restTop = F6 + T.sill + T.sashOpen * 0.6 - 8;
    cartonAt(T.sniperAlong, Wt + 18, F6, (restTop - F6) * 0.5);
    cartonAt(T.sniperAlong, Wt + 18, F6 + (restTop - F6) * 0.5, (restTop - F6) * 0.5, 40, 30);
    cartonAt(T.sniperAlong + 25, Wt + 95, F6, 42, 46, 46);
    for (let k = 0; k < 6; ++k) { cartonAt(60 + k * 50, Wt + 260, F6, 140, 48, 36); cartonAt(60 + k * 50, Wt + 300, F6, 140, 48, 36); }
    for (let k = 0; k < 4; ++k) cartonAt(Bay * 1.45, Wt + 60 + k * 50, F6, 140, 36, 48);
    this.commit(M, 'Texas School Book Depository', true);
    // soft light inside the sixth floor so the nest is not black
    const lp = At(Bay * 0.9, -Wt - 180), fill = new THREE.PointLight(0xfff4e0, 6e5, 1200, 2);
    fill.position.set(lp[0], lp[1], F6 + 210); this.root.add(fill);
    // the Hertz sign on the roof (time/temperature display, 1963)
    const H = new MeshB(), hc = At(LS * 0.62, -560);
    H.box([hc[0], hc[1], Roof + 420], [560, 12, 150], boxRot, S(24, 24, 24));
    for (const a of [-480, 0, 480]) { const l = a2(hc, m2(U, a)); H.beam([l[0], l[1], Roof], [l[0], l[1], Roof + 280], 8, 8, S(60, 60, 60)); }
    this.commit(H, 'Hertz sign', true);
    const tp = a2(hc, m2(N, 14));
    this.root.add(textQuad('Hertz', [tp[0], tp[1], Roof + 420], NS, 620, 230, '#ffd600', 'italic bold 64px Georgia, serif'));
  }

  buildProps() {
    const C = this.C;
    for (const P of C.props) {
      const M = new MeshB();
      let col = true;
      const K = P.kind;
      if (K === 'extrude') { const c = P.mat === 'granite' ? S(150, 140, 134) : S(206, 200, 184); M.prism(P.footprint, P.base - 40, P.top, c, true, P.top, c); }
      else if (K === 'pool') { M.prism(P.footprint, P.base - 30, P.top, S(196, 190, 176), false, 0, Concrete); M.polygon(P.footprint, P.top - 12, true, Water); }
      else if (K === 'fence') M.fence(P.pts, P.h, 8, Wood);
      else if (K === 'bridge') {
        const hw = P.width * 0.5;
        for (let i = 0; i + 1 < P.pts.length; ++i) {
          const zc = (P.deckTop + P.deckBottom) * 0.5, A = [P.pts[i][0], P.pts[i][1], zc], B = [P.pts[i + 1][0], P.pts[i + 1][1], zc];
          M.beam(A, B, hw, (P.deckTop - P.deckBottom) * 0.5, S(156, 150, 140));
          const d = norm([B[0] - A[0], B[1] - A[1], 0]); let r = [-d[1], d[0], 0]; if (r[0] < 0) r = mul(r, -1);
          const ra = madd(A, r, hw - 10), rb = madd(B, r, hw - 10), zr = (P.deckTop + P.railTop) * 0.5;
          M.beam([ra[0], ra[1], zr], [rb[0], rb[1], zr], 10, (P.railTop - P.deckTop) * 0.5, S(150, 144, 134));
        }
      }
      else if (K === 'box') { M.box(add(P.pos, [0, 0, P.size[2] * 0.5]), mul(P.size, 0.5), rotBasis(0, P.yaw, 0), propColor(P, Brick)); col = P.collide; }
      else if (K === 'slab' || K === 'platform') { const c = propColor(P, S(150, 146, 136)); M.prism(P.footprint, P.base, P.top, c, true, P.top, c); col = P.collide; }
      else if (K === 'bleachers') {
        const Q = rotBasis(0, P.yaw, 0), Fw = Q[0], Rt = Q[1], c = propColor(P, S(178, 180, 182)), Dark = S(96, 98, 100), W = Math.max(P.width, 100), rows = Math.max(P.rows, 1);
        for (let r = 0; r < rows; ++r) {
          const back = r * P.tread, top = P.pos[2] + (r + 1) * P.rise, ctr = madd(P.pos, Fw, -(back + P.tread * 0.5));
          M.box([ctr[0], ctr[1], top - 4], [P.tread * 0.5, W * 0.5, 4], Q, c);
          M.box(madd([ctr[0], ctr[1], (top + P.pos[2]) * 0.5], Fw, -P.tread * 0.45), [3, W * 0.5, (top - P.pos[2]) * 0.5], Q, Dark);
        }
        const railZ = P.pos[2] + rows * P.rise + 100, RB = madd(P.pos, Fw, -rows * P.tread);
        M.beam(madd([RB[0], RB[1], railZ], Rt, -W * 0.5), madd([RB[0], RB[1], railZ], Rt, W * 0.5), 3, 3, Dark);
        for (const s of [-0.5, -0.25, 0, 0.25, 0.5]) { const pb = madd(RB, Rt, W * s); M.beam([pb[0], pb[1], P.pos[2]], [pb[0], pb[1], railZ], 3, 3, Dark); }
        col = P.collide;
      }
      else if (K === 'pole' || K === 'cylinder') { M.cylinder(P.pos, add(P.pos, [0, 0, P.h]), P.radius > 0 ? P.radius : 8, propColor(P, S(120, 120, 120)), K === 'pole' ? 8 : 20, true); col = P.collide; }
      else if (K === 'rail') {
        const c = propColor(P, S(150, 152, 154)), H = P.h > 0 ? P.h : 110;
        for (let i = 0; i + 1 < P.pts.length; ++i) {
          const A = P.pts[i], B = P.pts[i + 1], n = Math.max(1, Math.ceil(dist2d(A, B) / 300));
          for (let k = 0; k <= n; ++k) { if (k === 0 && i > 0) continue; const q = lerp(A, B, k / n); M.beam(q, add(q, [0, 0, H]), 2.5, 2.5, c); }
          for (const z of [H, H * 0.12]) M.beam(add(A, [0, 0, z]), add(B, [0, 0, z]), 1.8, 1.8, c);
        }
        col = false;
      }
      else if (K === 'canopy') {
        const c = propColor(P, S(236, 236, 232));
        M.prism(P.footprint, P.top - 12, P.top, c, true, P.top, c);
        for (const cn of P.footprint) M.beam([cn[0], cn[1], P.base], [cn[0], cn[1], P.top - 12], 3, 3, S(140, 140, 140));
        col = P.collide;
      }
      this.commit(M, P.name, col);
    }
    for (const Sg of C.signs) {
      const M = new MeshB(), R = rotBasis(0, Sg.yaw, 0), Ax = R[0], Ay = R[1], mid = add(Sg.pos, [0, 0, Sg.bottom + Sg.h * 0.5]);
      M.box(mid, [Sg.w * 0.5, 3, Sg.h * 0.5], R, S(26, 96, 58));
      for (const s of [-0.38, 0.38]) { const base = madd(madd(Sg.pos, Ax, Sg.w * s), Ay, -4); M.beam(base, add(base, [0, 0, Sg.bottom + Sg.h]), 4, 4, S(120, 120, 120)); }
      this.commit(M, Sg.name, true);
      for (const side of [-1, 1]) this.root.add(textQuad('STEMMONS FREEWAY\nKEEP RIGHT', madd(mid, Ay, 4 * side), mul(Ay, side), Sg.w * 0.92, Sg.h * 0.8, '#ffffff'));
    }
  }

  buildTrees() {
    const C = this.C;
    let total = 0; for (const Tr of C.trees) total += Tr.leaves.length;
    this.stats.leaves = total; this.stats.trees = C.trees.length;
    if (!total) return;
    const wood = new MeshB(), detail = total > 2500 && this.opts.lowDetail ? 0 : 1;
    const { P, F } = icosphere(detail), sp = new MeshB();
    for (const p of P) sp.add(p, p, [1, 1, 1]);
    for (const f of F) sp.tri(f[0], f[1], f[2], add(add(P[f[0]], P[f[1]]), P[f[2]]));
    const inst = new THREE.InstancedMesh(sp.geometry(), new THREE.MeshLambertMaterial(), total);
    inst.geometry.deleteAttribute('color');
    const m4 = new THREE.Matrix4(), col = new THREE.Color();
    let n = 0;
    C.trees.forEach((Tr, ti) => {
      const rng = new RandomStream(1963 + ti);
      let minZ = Infinity;
      for (const L of Tr.leaves) {
        const tint = rng.range(0.82, 1.15), r = L[3] * 1.02;
        m4.set(r, 0, 0, L[0], 0, r, 0, L[1], 0, 0, r, L[2], 0, 0, 0, 1);
        inst.setMatrixAt(n, m4); inst.setColorAt(n, col.setRGB(Leaf[0] * tint, Leaf[1] * tint, Leaf[2] * tint)); ++n;
        minZ = Math.min(minZ, L[2] - (ti === 0 && Tr.name === 'oak tree' ? 0 : L[3] * 0.5));
      }
      const base = Tr.pos;
      wood.cylinder(add(base, [0, 0, -30]), [base[0], base[1], minZ + 120], Tr.trunk, Bark, 10, false);
      for (let k = 0; k < 5; ++k) {
        const ang = k * 72 + 20 + ti * 17, tip = madd([base[0], base[1], minZ + 150], rotVec(35, ang), Tr.radius * 0.75);
        wood.cylinder([base[0], base[1], minZ - 40], tip, Math.max(Tr.trunk * 0.35, 5), Bark, 8, false);
      }
    });
    inst.instanceMatrix.needsUpdate = true; inst.instanceColor.needsUpdate = true;
    inst.matrixAutoUpdate = false; inst.frustumCulled = false; inst.castShadow = true; inst.receiveShadow = false; inst.name = 'leaves';
    this.root.add(inst);
    this.mesh(wood, true, false).name = 'trunks';
  }

  buildCrowds() {
    const C = this.C, bodies = [], heads = [];
    for (const Cr of C.crowds) {
      const rng = new RandomStream(Cr.seed);
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const p of Cr.area) { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); }
      const sp = 100 / Math.sqrt(Math.max(Cr.perM2, 0.02));
      for (let y = y0 + sp * 0.5; y < y1; y += sp) for (let x = x0 + sp * 0.5; x < x1; x += sp) {
        const q = [x + rng.range(-0.4, 0.4) * sp, y + rng.range(-0.4, 0.4) * sp];
        if (!pointInPoly(Cr.area, q)) continue;
        const z = Cr.z >= 0 ? Cr.z : C.groundZ(q[0], q[1]);
        const h = Cr.h * rng.range(0.92, 1.06) * (Cr.seated ? 0.72 : 1), shade = 0.86 * rng.range(0.8, 1);
        bodies.push([q[0], q[1], z, Cr.seated ? 21 : 19, h * 0.8, shade]);
        heads.push([q[0], q[1], z + h * 0.9, shade]);
      }
    }
    this.stats.crowd = bodies.length;
    if (!bodies.length) return;
    const cyl = new MeshB(); cyl.cylinder([0, 0, 0], [0, 0, 1], 1, [1, 1, 1], 6, true, 0.82);
    const hd = new MeshB(); hd.sphere([0, 0, 0], 1, [1, 1, 1], 0);
    const mat = new THREE.MeshLambertMaterial();
    const A = new THREE.InstancedMesh(cyl.geometry(), mat, bodies.length), B = new THREE.InstancedMesh(hd.geometry(), mat, heads.length);
    A.geometry.deleteAttribute('color'); B.geometry.deleteAttribute('color');
    const m4 = new THREE.Matrix4(), col = new THREE.Color();
    bodies.forEach((b, k) => { m4.set(b[3], 0, 0, b[0], 0, b[3], 0, b[1], 0, 0, b[4], b[2], 0, 0, 0, 1); A.setMatrixAt(k, m4); A.setColorAt(k, col.setRGB(b[5], b[5], b[5] * 0.977)); });
    heads.forEach((b, k) => { m4.set(11, 0, 0, b[0], 0, 11, 0, b[1], 0, 0, 11, b[2], 0, 0, 0, 1); B.setMatrixAt(k, m4); B.setColorAt(k, col.setRGB(b[3], b[3], b[3] * 0.977)); });
    for (const I of [A, B]) { I.matrixAutoUpdate = false; I.frustumCulled = false; I.castShadow = true; I.receiveShadow = false; I.instanceMatrix.needsUpdate = true; I.instanceColor.needsUpdate = true; this.root.add(I); }
    A.name = 'crowd bodies'; B.name = 'crowd heads';
  }

  // ---- sight lines (SLScene::FoliageBlocks / ViewFromMuzzle)
  foliageBlocks(A, B) {
    for (const Tr of this.C.trees) {
      if (segPointDist(A, B, [Tr.pos[0], Tr.pos[1], Tr.top - Tr.radius * 1.2]) > Tr.radius * 2.5) continue;
      for (const L of Tr.leaves) if (segPointDist(A, B, L) < L[3]) return Tr.name;
    }
    return null;
  }
  /** {view: 'clear' | 'foliage' | 'structure' | 'window', what} for the straight line from one point to another. */
  viewFrom(from, to) {
    const hit = traceSegment(this.colliders, from, to);
    if (hit) return { view: hit.name.includes('Depository') ? 'window' : 'structure', what: hit.name };
    const tree = this.foliageBlocks(from, to);
    if (tree) return { view: 'foliage', what: tree };
    return { view: 'clear', what: '' };
  }
  trace(from, to) { return traceSegment(this.colliders, from, to); }
}
