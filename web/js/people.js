// People and vehicles: a port of Source/Sightlines/SLActors.cpp. The Unreal build poses Epic's mannequin; here the same
// skeleton (bone positions read from that asset) is posed with the same rotations, so body landmarks (head, eyes,
// right ear, upper back...) land where the desktop build puts them, and a plain jointed figure is drawn over the bones.
import * as THREE from 'three';
import { BONES } from './skeleton.js';
import { MeshB } from './mesh.js';
import { ueMatrix } from './scene.js';
import { add, sub, mul, madd, dot, cross, norm, lerp, len, dist2d, clamp, deltaAngle, rotBasis, bapply, bunapply, bmul, qmul, qrot, qinv, qaxis, qbetween, IDENT, R2D } from './umath.js';

const Fwd = [0, 1, 0], Up = [0, 0, 1], LeftAx = [1, 0, 0];
const YAW_M90 = rotBasis(0, -90, 0);
const PRONE_B = bmul(rotBasis(-90, 0, 0), rotBasis(0, -90, 0));

class Skel {
  constructor() {
    this.idx = {}; this.par = []; this.q = []; this.t = [];
    BONES.forEach((b, i) => { this.idx[b[0]] = i; this.par.push(b[1]); this.q.push(b[2].slice()); this.t.push(b[3].slice()); });
    this.dirty = true;
  }
  solve() {
    if (!this.dirty) return;
    this.Q = []; this.P = [];
    for (let i = 0; i < this.par.length; ++i) {
      const p = this.par[i];
      if (p < 0) { this.Q.push(this.q[i]); this.P.push(this.t[i]); }
      else { this.Q.push(qmul(this.Q[p], this.q[i])); this.P.push(add(this.P[p], qrot(this.Q[p], this.t[i]))); }
    }
    this.dirty = false;
  }
  loc(name) { this.solve(); return this.P[this.idx[name]]; }
  rot(name) { this.solve(); return this.Q[this.idx[name]]; }
  setRot(name, q) { const i = this.idx[name]; this.solve(); this.q[i] = this.par[i] < 0 ? q : qmul(qinv(this.Q[this.par[i]]), q); this.dirty = true; }
  rotBone(name, axis, deg) { this.setRot(name, qmul(qaxis(axis, deg), this.rot(name))); }
  /** Rotate bone about axis by +/-deg, whichever moves child further along want. */
  rotToward(bone, child, axis, deg, want) {
    const c0 = this.loc(child);
    this.rotBone(bone, axis, deg); const c1 = this.loc(child);
    this.rotBone(bone, axis, -2 * deg); const c2 = this.loc(child);
    if (dot(sub(c1, c0), want) > dot(sub(c2, c0), want)) this.rotBone(bone, axis, 2 * deg);
  }
  aimBone(bone, child, want) {
    const cur = norm(sub(this.loc(child), this.loc(bone))), w = norm(want);
    if (len(cur) < 0.5 || len(w) < 0.5) return;
    this.setRot(bone, qmul(qbetween(cur, w), this.rot(bone)));
  }
}

const isSit = (p) => p === 'sit' || p === 'sit_car' || p === 'rider';
export function parsePose(s) { return ['sit', 'sit_car', 'kneel', 'crouch', 'prone', 'podium', 'hand_ear', 'fist_up', 'rider', 'board'].includes(s) ? s : 'stand'; }

/** ASLPerson::ApplyPose. Returns the pose mesh's relative transform and the back / head points (mesh space). */
function applyPose(sk, pose) {
  const rel = { B: YAW_M90, p: [0, 0, 0] };
  const sit = isSit(pose);
  for (const s of ['_l', '_r']) {
    const ua = 'upperarm' + s, la = 'lowerarm' + s, hand = 'hand' + s;
    sk.rotToward(ua, la, Fwd, 50, [0, 0, -1]);
    if (pose === 'rider') { sk.rotToward(ua, la, LeftAx, 45, Fwd); sk.rotToward(la, hand, LeftAx, 35, Fwd); }
    else if (sit) { sk.rotToward(ua, la, LeftAx, 18, Fwd); sk.rotToward(la, hand, LeftAx, 65, Fwd); }
    else if (pose === 'board') sk.rotToward(la, hand, LeftAx, 40, Fwd);
  }
  if (pose === 'podium') for (const s of ['_l', '_r']) { sk.rotToward('upperarm' + s, 'lowerarm' + s, LeftAx, 22, Fwd); sk.rotToward('lowerarm' + s, 'hand' + s, LeftAx, 72, Fwd); }
  else if (pose === 'hand_ear') {
    sk.aimBone('upperarm_r', 'lowerarm_r', [-0.55, 0.55, 0.05]);
    const ear = add(sk.loc('head'), [-9, 2, 11]);
    sk.aimBone('lowerarm_r', 'hand_r', sub(ear, sk.loc('lowerarm_r')));
    sk.rotToward('lowerarm_l', 'hand_l', LeftAx, 40, Fwd);
  }
  else if (pose === 'fist_up') { sk.aimBone('upperarm_r', 'lowerarm_r', [-0.38, 0.22, 0.90]); sk.aimBone('lowerarm_r', 'hand_r', [-0.06, 0.18, 1]); }
  if (sit) for (const s of ['_l', '_r']) { sk.rotToward('thigh' + s, 'calf' + s, LeftAx, 88, Fwd); sk.rotToward('calf' + s, 'foot' + s, LeftAx, 85, [0, 0, -1]); }
  else if (pose === 'crouch') {
    for (const s of ['_l', '_r']) { sk.rotToward('thigh' + s, 'calf' + s, LeftAx, 100, Fwd); sk.rotToward('calf' + s, 'foot' + s, LeftAx, 125, [0, -1, 0]); }
    sk.rotToward('spine_01', 'neck_01', LeftAx, 28, Fwd);
    sk.rotBone('head', LeftAx, 22);
    rel.p = [0, 0, -Math.min(sk.loc('foot_l')[2], sk.loc('foot_r')[2]) + 9];
  }
  else if (pose === 'prone') {
    for (let s = 0; s < 2; ++s) {
      const L = s === 0 ? 1 : -1, sx = s === 0 ? '_l' : '_r';
      sk.aimBone('upperarm' + sx, 'lowerarm' + sx, [0.40 * L, 0.55, 0.73]);
      sk.aimBone('lowerarm' + sx, 'hand' + sx, s === 0 ? [-0.55, -0.40, 0.73] : [0.72, -0.50, 0.48]);
      sk.aimBone('thigh' + sx, 'calf' + sx, [0.16 * L, 0, -1]);
    }
    sk.rotToward('spine_03', 'neck_01', LeftAx, 10, [0, -1, 0]);
    sk.rotToward('neck_01', 'head', LeftAx, 25, [0, -1, 0]);
    sk.rotBone('head', LeftAx, 30);
  }
  else if (pose === 'kneel') {
    for (const s of ['_l', '_r']) { sk.rotToward('thigh' + s, 'calf' + s, LeftAx, 15, Fwd); sk.rotToward('calf' + s, 'foot' + s, LeftAx, 95, [0, -1, 0]); }
    rel.p = [0, 0, -Math.min(sk.loc('calf_l')[2], sk.loc('calf_r')[2]) + 6];
  }
  const backCS = add(sk.loc('neck_01'), [-5, -10, -6]);
  let headCS = add(sk.loc('head'), [0, 3, 9]);
  if (pose === 'sit') rel.p = [0, 0, -sk.loc('pelvis')[2] + 8];
  if (pose === 'prone') { rel.B = PRONE_B; const H = bapply(PRONE_B, sk.loc('head')); rel.p = [-H[0], -H[1], 13]; }
  return { rel, backCS, headCS };
}

const MARKS = [
  ['head', 'head', null, [0, 3, 9]], ['eyes', 'head', null, [0, 9, 10]], ['face', 'head', null, [0, 11, 7]], ['head_top', 'head', null, [0, 2, 21]],
  ['ear_right', 'head', null, [-8.5, 0.5, 11]], ['ear_left', 'head', null, [8.5, 0.5, 11]], ['chest', 'spine_05', null, [0, 13, -6]],
  ['chest_left_front', 'spine_05', null, [9, 12, -8]], ['chest_right_front', 'spine_05', null, [-9, 12, -8]], ['abdomen', 'spine_02', null, [0, 13, 0]],
  ['upper_back', 'spine_05', null, [0, -12, -4]], ['arm_right', 'upperarm_r', 'lowerarm_r', [0, 0, 0]], ['arm_left', 'upperarm_l', 'lowerarm_l', [0, 0, 0]],
  ['forearm_right', 'lowerarm_r', 'hand_r', [0, 0, 0]], ['forearm_left', 'lowerarm_l', 'hand_l', [0, 0, 0]], ['hand_right', 'hand_r', null, [0, 0, 0]],
  ['hand_left', 'hand_l', null, [0, 0, 0]], ['pelvis', 'pelvis', null, [0, 0, 0]],
];

/** ASLPerson::LandmarkCS: the car occupants' wound points, mesh space. */
function landmarkCS(sk, mark, backCS) {
  const B = (n) => sk.loc(n);
  switch (mark) {
    case 'back': return backCS;
    case 'throat': return add(B('neck_01'), [0, 7, 3]);
    case 'head_entry': return add(B('head'), [-2.5, -9.5, 3]);
    case 'head_exit': return add(B('head'), [-7.5, 2, 9]);
    case 'back_right': return add(B('spine_05'), [-13, -8, -4]);
    case 'chest_right': return add(B('spine_03'), [-7, 12, -2]);
    case 'thigh_left': { const knee = B('calf_l'), hip = B('thigh_l'); return add(madd(knee, norm(sub(hip, knee)), 14), [0, 0, 7]); }
  }
  return null;
}

let refQ = null;
function standRef() {
  if (refQ) return refQ;
  const sk = new Skel(); applyPose(sk, 'stand');
  refQ = {}; for (const m of MARKS) refQ[m[1]] = sk.rot(m[1]);
  return refQ;
}

/** The plain figure drawn over a posed skeleton, in the actor's frame (X forward, Y right, Z up; origin at the feet). */
function figureMesh(sk, rel) {
  const M = new MeshB(), W = [1, 1, 1], J = (n) => sk.loc(n);
  const loft = (rings, sides = 10) => {
    const base = M.v.length / 3;
    rings.forEach((r) => { for (let s = 0; s <= sides; ++s) { const th = 2 * Math.PI * s / sides, cu = Math.cos(th), sw = Math.sin(th); const off = add(mul(r.u, cu * r.ru), mul(r.w, sw * r.rw)); M.add(add(r.c, off), norm(add(mul(r.u, cu / r.ru), mul(r.w, sw / r.rw))), W); } });
    for (let k = 0; k + 1 < rings.length; ++k) for (let s = 0; s < sides; ++s) {
      const a = base + k * (sides + 1) + s, b = a + 1, c = a + sides + 1, d = c + 1;
      const want = sub(lerp(M.vert(a), M.vert(b), 0.5), rings[k].c);
      M.tri(a, b, d, want); M.tri(a, d, c, want);
    }
    for (const e of [0, rings.length - 1]) { const r = rings[e], nr = e ? norm(sub(r.c, rings[e - 1].c)) : norm(sub(r.c, rings[1].c)), c0 = M.add(r.c, nr, W), o = base + e * (sides + 1); for (let s = 0; s < sides; ++s) M.tri(c0, o + s, o + s + 1, nr); }
  };
  // torso: elliptical sections up the spine, widest across the hips and the shoulders
  const hipAx = norm(sub(J('thigh_l'), J('thigh_r'))), shAx = norm(sub(J('upperarm_l'), J('upperarm_r')));
  const ring = (c, tan, lat, ru, rw) => { const w = norm(cross(tan, lat)), u = norm(cross(w, tan)); return { c, u, w, ru, rw }; };
  const pel = J('pelvis'), s2 = J('spine_02'), s4 = J('spine_04'), s5 = J('spine_05'), nk = J('neck_01'), hd = J('head');
  const t0 = norm(sub(s2, pel)), t1 = norm(sub(s5, s4)), tn = norm(sub(hd, nk));
  loft([ring(madd(pel, t0, -9), t0, hipAx, 12, 8.5), ring(madd(pel, t0, -2), t0, hipAx, 16.5, 10.5), ring(s2, t0, hipAx, 14, 9.5), ring(s4, t1, shAx, 16.5, 11),
    ring(lerp(s4, s5, 0.75), t1, shAx, 18.5, 10.5), ring(lerp(s5, nk, 0.45), t1, shAx, 15, 9), ring(lerp(s5, nk, 0.95), t1, shAx, 6.5, 6)]);
  M.cylinder(lerp(s5, nk, 0.8), madd(hd, tn, 2), 5.2, W, 8, false);
  M.sphere(add(hd, qrot(sk.rot('head'), qrot(qinv(standRef().head), [0, 2.5, 9.5]))), 10.6, W, 1);
  for (const s of ['_l', '_r']) {
    const sh = J('upperarm' + s), el = J('lowerarm' + s), ha = J('hand' + s), fing = madd(ha, norm(sub(ha, el)), 7);
    M.sphere(sh, 6.4, W, 0); M.cylinder(sh, el, 5.3, W, 8, false, 4.4); M.sphere(el, 4.5, W, 0); M.cylinder(el, ha, 4.3, W, 8, false, 3.4);
    M.sphere(lerp(ha, fing, 0.55), 4.6, W, 0);
    const hip = J('thigh' + s), kn = J('calf' + s), an = J('foot' + s), ball = J('ball' + s);
    M.sphere(hip, 8.6, W, 0); M.cylinder(hip, kn, 8.3, W, 8, false, 6.1); M.sphere(kn, 6.2, W, 0); M.cylinder(kn, an, 5.9, W, 8, false, 4.2);
    M.sphere(an, 4.6, W, 0); const toe = madd(ball, norm(sub(ball, an)), 7); M.cylinder(madd(an, [0, 0, -1], 3), toe, 4.6, W, 8, true, 3.6);
  }
  const out = new MeshB(); out.append(M, rel);
  return out.geometry();
}

// every pose is computed once and shared: geometry, the mesh's relative transform, and the landmarks (actor frame)
const poseCache = new Map();
export function poseInfo(pose, headYaw = 0) {
  const key = pose + '|' + Math.round(headYaw);
  if (poseCache.has(key)) return poseCache.get(key);
  const sk = new Skel(), R = applyPose(sk, pose);
  if (Math.abs(headYaw) > 1e-4 && pose !== 'prone') {
    sk.rotBone('neck_02', Up, headYaw * 0.4); sk.rotBone('head', Up, headYaw * 0.6);
    R.headCS = add(sk.loc('head'), qrot(qmul(sk.rot('head'), qinv(standRef().head)), [0, 3, 9]));
  }
  const ref = standRef(), marks = {}, X = (cs) => add(R.rel.p, bapply(R.rel.B, cs));
  for (const [mark, bone, bone2, off] of MARKS) {
    let cs = add(sk.loc(bone), qrot(qmul(sk.rot(bone), qinv(ref[bone])), off));
    if (bone2) cs = lerp(cs, sk.loc(bone2), 0.5);
    marks[mark] = X(cs);
  }
  marks.back = X(R.backCS);
  for (const m of ['throat', 'back_right', 'chest_right']) marks[m] = X(landmarkCS(sk, m, R.backCS));
  const car = {}; for (const m of ['back', 'throat', 'head_entry', 'head_exit', 'back_right', 'chest_right', 'thigh_left']) car[m] = X(landmarkCS(sk, m, R.backCS));
  const info = { key, pose, rel: R.rel, backActor: X(R.backCS), headActor: X(R.headCS), marks, carMarks: car, geometry: figureMesh(sk, R.rel), sk };
  poseCache.set(key, info);
  return info;
}

/** Walking / jogging figure at a phase of the stride (0-1): the legs follow the distance covered. */
const WALK_STEPS = 24;
function walkGeometry(step, jog) {
  const key = (jog ? 'jog' : 'walk') + step;
  if (poseCache.has(key)) return poseCache.get(key);
  const sk = new Skel(); applyPose(sk, 'stand');
  const ph = 2 * Math.PI * step / WALK_STEPS, a = Math.sin(ph), c = Math.cos(ph);
  const A = jog ? 36 : 24, K = jog ? 78 : 42, B = jog ? 34 : 17, elbow = jog ? 75 : 14;
  sk.rotBone('thigh_l', LeftAx, A * a); sk.rotBone('calf_l', LeftAx, -(6 + K * Math.max(0, c)));
  sk.rotBone('thigh_r', LeftAx, -A * a); sk.rotBone('calf_r', LeftAx, -(6 + K * Math.max(0, -c)));
  sk.rotBone('upperarm_l', LeftAx, -B * a); sk.rotBone('lowerarm_l', LeftAx, elbow);
  sk.rotBone('upperarm_r', LeftAx, B * a); sk.rotBone('lowerarm_r', LeftAx, elbow);
  if (jog) sk.rotBone('spine_01', LeftAx, 8);
  const low = Math.min(sk.loc('foot_l')[2] - 8.24, sk.loc('foot_r')[2] - 8.24, sk.loc('ball_l')[2] - 0.75, sk.loc('ball_r')[2] - 0.75);
  const g = figureMesh(sk, { B: YAW_M90, p: [0, 0, -low] });
  poseCache.set(key, g);
  return g;
}

const matWhite = new THREE.MeshLambertMaterial({ color: new THREE.Color().setRGB(0.86, 0.86, 0.84) });
const matRed = new THREE.MeshLambertMaterial({ color: new THREE.Color().setRGB(0.80, 0.02, 0.02) });
function figure(info, target) {
  const m = new THREE.Mesh(info.geometry || info, target ? matRed : matWhite);
  m.matrixAutoUpdate = false; m.castShadow = true; m.receiveShadow = false; m.frustumCulled = false;
  return m;
}

export class Person {
  constructor(def, C, parent) {
    this.def = def; this.C = C; this.who = def.who; this.target = def.target || (!!C.targetWho && def.who === C.targetWho);
    this.tracked = def.track.length > 0; this.scale = this.tracked && def.height > 0 ? def.height / 178 : 1;
    this.pose = parsePose(def.pose); this.viewerHidden = false; this.present = true;
    this.info = poseInfo(this.tracked ? 'stand' : this.pose, 0);
    this.mesh = figure(this.info, def.target);
    parent.add(this.mesh);
    if (this.tracked) {
      const K = def.track; this.cum = new Float64Array(K.length);
      for (let i = 1; i < K.length; ++i) this.cum[i] = this.cum[i - 1] + (K[i - 1].hidden ? 0 : dist2d(K[i].pos, K[i - 1].pos));
      for (const k of K) poseInfo(parsePose(k.pose), k.headYaw);
    } else { this.X = { B: rotBasis(0, def.yaw, 0), p: def.pos }; ueMatrix(this.X.B, this.X.p, 1, this.mesh.matrix); }
  }
  segAt(t) {
    const K = this.def.track;
    if (!K.length || t < K[0].t) return -1;
    let lo = 0, hi = K.length - 1;
    if (t >= K[hi].t) return hi;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (K[mid].t <= t) lo = mid; else hi = mid; }
    return lo;
  }
  presentAt(t) { if (!this.tracked) return true; const i = this.segAt(t); return i >= 0 && !this.def.track[i].hidden; }
  poseAt(t) { if (!this.tracked) return { pose: this.pose, headYaw: 0 }; const k = this.def.track[Math.max(this.segAt(t), 0)]; return { pose: parsePose(k.pose), headYaw: k.headYaw }; }
  transformAt(t) {
    if (!this.tracked) return this.X;
    const K = this.def.track, C = this.C, i = Math.max(this.segAt(t), 0), A = K[i];
    const keyZ = (q) => (q.groundZ ? C.groundZ(q.pos[0], q.pos[1]) : q.pos[2]);
    let p = [A.pos[0], A.pos[1], keyZ(A)], yaw = A.yaw;
    if (i + 1 < K.length && t > A.t && !A.hidden) {
      const B = K[i + 1], al = clamp((t - A.t) / Math.max(B.t - A.t, 1e-3), 0, 1);
      const x = A.pos[0] + (B.pos[0] - A.pos[0]) * al, y = A.pos[1] + (B.pos[1] - A.pos[1]) * al;
      p = [x, y, A.groundZ && B.groundZ ? C.groundZ(x, y) : keyZ(A) + (keyZ(B) - keyZ(A)) * al];
      const dx = B.pos[0] - A.pos[0], dy = B.pos[1] - A.pos[1], ap = parsePose(A.pose);
      if (Math.hypot(dx, dy) > 60 && (ap === 'stand' || ap === 'crouch')) yaw = Math.atan2(dy, dx) * R2D;
      else yaw = A.yaw + deltaAngle(A.yaw, B.yaw) * al;
    }
    const Bs = rotBasis(0, yaw, 0), s = this.scale;
    return { B: [mul(Bs[0], s), mul(Bs[1], s), mul(Bs[2], s)], p, yaw };
  }
  updateAt(t) {
    if (!this.tracked) { this.mesh.visible = !this.viewerHidden; return; }
    this.present = this.presentAt(t);
    this.mesh.visible = this.present && !this.viewerHidden;
    if (!this.present) return;
    const X = this.transformAt(t);
    ueMatrix(X.B, X.p, 1, this.mesh.matrix);
    const { pose, headYaw } = this.poseAt(t), K = this.def.track, i = this.segAt(t);
    let speed = 0, walked = 0;
    if (i >= 0 && i + 1 < K.length && !K[i].hidden) {
      const A = K[i], B = K[i + 1], d = dist2d(A.pos, B.pos), dt = Math.max(B.t - A.t, 1e-3);
      speed = d / dt; walked = this.cum[i] + d * clamp((t - A.t) / dt, 0, 1);
    }
    let g;
    if (pose === 'stand' && speed > 25) {
      const jog = speed > 330, stride = (jog ? 250 : 150) * this.scale;
      g = walkGeometry(Math.floor((((walked / stride) % 1) + 1) % 1 * WALK_STEPS) % WALK_STEPS, jog);
    } else g = poseInfo(pose, headYaw).geometry;
    if (this.mesh.geometry !== g) this.mesh.geometry = g;
  }
  /** A body landmark in the world at time t; null if this figure has no such point. */
  landmarkAt(t, mark) {
    if (!this.tracked) { if (this.pose === 'stand') return null; const l = this.info.carMarks[mark]; return l ? add(this.X.p, bapply(this.X.B, l)) : null; }
    const { pose, headYaw } = this.poseAt(t), l = poseInfo(pose, headYaw).marks[mark];
    if (!l) return null;
    const X = this.transformAt(t);
    return add(X.p, bapply(X.B, l));
  }
}

// ---------------------------------------------------------------------------------------------------- vehicles

export class Vehicle {
  constructor(def, C, kSeatX, parent) {
    this.def = def; this.C = C; this.kSeatX = kSeatX; this.parts = [];
    this.group = new THREE.Group(); this.group.matrixAutoUpdate = false; parent.add(this.group);
    this.buildModel();
    const M = new MeshB();
    for (const b of this.parts) {
      const Bs = rotBasis(b.rot[0], b.rot[1], b.rot[2]);
      if (b.cyl) M.cylinder(madd(b.c, Bs[1], -b.h[1]), madd(b.c, Bs[1], b.h[1]), b.h[0], b.col, 14, true);
      else M.box(b.c, b.h, Bs, b.col);
    }
    const body = new THREE.Mesh(M.geometry(), new THREE.MeshLambertMaterial({ vertexColors: true }));
    body.matrixAutoUpdate = false; body.castShadow = true; body.frustumCulled = false; this.group.add(body);
    this.landmarks = {}; this.occupants = []; this.targetBackLocal = [0, 0, 0]; this.targetHeadLocal = [0, 0, 0]; this.targetMesh = null;
    const limo = def.model === 'limo';
    for (const S of def.seats) {
      const pose = S.rider ? 'rider' : (S.stand ? 'board' : 'sit_car'), info = poseInfo(pose, 0);
      let rel;
      if (pose === 'board') rel = [S.x, S.y, 36];
      else {
        let backZ = 108;
        if (limo) backZ = S.jump ? C.kAboveRoad - 8 : (S.x < 0 ? C.kAboveRoad : 110);
        if (pose === 'rider') backZ = 128;
        rel = sub([S.x, S.y, backZ], info.backActor);
      }
      const m = figure(info, S.target); ueMatrix(IDENT, rel, 1, m.matrix); this.group.add(m);
      const marks = this.landmarks[S.who] = {};
      for (const k in info.carMarks) marks[k] = add(rel, info.carMarks[k]);
      this.occupants.push({ who: S.who, target: S.target, mesh: m });
      if (S.target) { this.targetMesh = m; this.targetBackLocal = add(rel, info.backActor); this.targetHeadLocal = add(rel, info.headActor); }
    }
  }
  buildModel() {
    const D = this.def, L = D.len, W = D.wid, HL = L * 0.5, HW = W * 0.5;
    const Paint = D.color, Chrome = [0.55, 0.56, 0.58], Tire = [0.02, 0.02, 0.02], Seat = [0.05, 0.06, 0.1], Glass = [0.35, 0.42, 0.48];
    const Add = (part, c, h, col, solid = true, rot = [0, 0, 0], cyl = false) => this.parts.push({ part, c, h, col, solid, rot, cyl });
    if (D.model === 'moto') {
      Add('motorcycle', [0, 0, 62], [85, 18, 22], Paint);
      Add('motorcycle windshield', [60, 0, 105], [2, 30, 22], Glass, true, [-15, 0, 0]);
      for (const x of [-70, 72]) Add('motorcycle wheel', [x, 0, 34], [34, 7, 34], Tire, true, [0, 0, 0], true);
      Add('saddlebag', [-60, 24, 55], [20, 8, 14], Paint); Add('saddlebag', [-60, -24, 55], [20, 8, 14], Paint);
      return;
    }
    const frontAxle = HL - 90, rearAxle = frontAxle - D.wheelbase, wheelR = 38;
    for (const x of [frontAxle, rearAxle]) for (const s of [-1, 1]) Add('wheel', [x, s * (HW - 16), wheelR], [wheelR, 11, wheelR], Tire, true, [0, 0, 0], true);
    const limo = D.model === 'limo', Belt = limo ? 92 : 90, WindX = limo ? 130 : HL - 190, TrunkX = limo ? -165 : -HL + 120;
    for (const s of [-1, 1]) Add('side of the car', [0, s * (HW - 6), (Belt + 28) * 0.5], [HL - 4, 6, (Belt - 28) * 0.5], Paint);
    Add('hood', [(WindX + HL) * 0.5, 0, (Belt - 4 + 30) * 0.5], [(HL - WindX) * 0.5, HW - 12, (Belt - 4 - 30) * 0.5], Paint);
    Add('trunk', [(TrunkX - HL) * 0.5, 0, (Belt - 2 + 30) * 0.5], [(TrunkX + HL) * 0.5, HW - 12, (Belt - 2 - 30) * 0.5], Paint);
    Add('floor', [(WindX + TrunkX) * 0.5, 0, 33], [(WindX - TrunkX) * 0.5, HW - 12, 5], Seat);
    Add('front bumper', [HL + 4, 0, 42], [5, HW - 4, 7], Chrome); Add('rear bumper', [-HL - 4, 0, 42], [5, HW - 4, 7], Chrome);
    Add('windshield', [WindX - 8, 0, Belt + 21], [1.5, HW - 14, 21], Glass, true, [-28, 0, 0]);
    Add('windshield chrome', [WindX - 19, 0, Belt + 41], [2.5, HW - 12, 1.8], Chrome);
    if (D.model === 'sedan') { Add('roof', [-25, 0, 142], [110, HW - 10, 4], Paint); Add('windows', [-25, 0, 116], [108, HW - 9, 22], Glass); }
    const seatAt = (part, backX, depth, top, yc, halfW) => { Add(part, [backX + depth * 0.5, yc, (top + 38) * 0.5], [depth * 0.5, halfW, (top - 38) * 0.5], Seat, false); Add(part, [backX - 7, yc, top + 22], [7, halfW, 24], Seat, false); };
    if (limo) {
      seatAt('rear seat', -128, 55, 57, 0, HW - 14); seatAt('jump seat', -48, 38, 50, -48, 26); seatAt('jump seat', -48, 38, 50, 45, 26); seatAt('front seat', 38, 50, 52, 0, HW - 14);
      Add('grab bar', [-8, 0, 128], [2.5, HW - 8, 2.5], Chrome);
      for (const s of [-1, 1]) Add('grab bar', [-8, s * (HW - 8), 110], [2.5, 2.5, 18], Chrome);
      for (const s of [-1, 1]) { Add('flag staff', [HL - 40, s * (HW - 18), Belt + 20], [0.8, 0.8, 20], Chrome, false); Add('flag', [HL - 55, s * (HW - 18), Belt + 33], [15, 0.5, 9], s < 0 ? [0.6, 0.05, 0.05] : [0.05, 0.08, 0.3], false); }
    } else {
      const front = D.len * 0.5 - 230;
      seatAt('front seat', front - 10, 50, 52, 0, HW - 14); seatAt('rear seat', front - 120, 52, 55, 0, HW - 14);
      if (D.model === 'cadillac') { seatAt('jump seat', -8, 36, 50, -45, 24); seatAt('jump seat', -8, 36, 50, 45, 24); for (const s of [-1, 1]) Add('running board', [-10, s * (HW + 13), 34], [150, 14, 2.5], Chrome); }
    }
  }
  transformAt(t) {
    const C = this.C, D = this.def, d = C.limoDAt(t) - this.kSeatX + D.gap;
    const { p, dir } = C.pathPoint(d, true), right = [-dir[1], dir[0], 0];
    const P = madd(p, right, D.lat), hwb = Math.max(D.wheelbase * 0.5, 60);
    const F = madd(P, dir, hwb), Bk = madd(P, dir, -hwb), zf = C.groundZ(F[0], F[1]), zb = C.groundZ(Bk[0], Bk[1]);
    P[2] = (zf + zb) * 0.5;
    return { B: rotBasis(Math.atan2(zf - zb, 2 * hwb) * R2D, Math.atan2(dir[1], dir[0]) * R2D, 0), p: P };
  }
  updateAt(t) { const X = this.transformAt(t); ueMatrix(X.B, X.p, 1, this.group.matrix); }
  speedAt(t) { return (this.C.limoDAt(t + 0.05) - this.C.limoDAt(t - 0.05)) / 0.1; }
}
