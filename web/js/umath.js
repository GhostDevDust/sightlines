// Vector / rotation helpers in the Unreal frame the case data uses: cm, X east, Y south, Z up (left-handed).
// Rotations follow Unreal's FRotator (pitch, yaw, roll in degrees) and FQuat conventions so the C++ ports are 1:1.
export const D2R = Math.PI / 180, R2D = 180 / Math.PI;
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
export const madd = (a, b, s) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const len = (a) => Math.hypot(a[0], a[1], a[2]);
export const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
export const dist2d = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
export const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
export const neg = (a) => [-a[0], -a[1], -a[2]];
export function norm(a) { const l = len(a); return l > 1e-8 ? [a[0] / l, a[1] / l, a[2] / l] : [0, 0, 0]; }
export const clamp = (v, a, b) => Math.min(Math.max(v, a), b);
export const mix = (a, b, t) => a + (b - a) * t;
export function deltaAngle(a, b) { let d = (b - a) % 360; if (d > 180) d -= 360; if (d < -180) d += 360; return d; }

/** FRotator -> the three axis vectors (X forward, Y right, Z up) of that rotation. */
export function rotBasis(pitch, yaw, roll = 0) {
  const SP = Math.sin(pitch * D2R), CP = Math.cos(pitch * D2R), SY = Math.sin(yaw * D2R), CY = Math.cos(yaw * D2R), SR = Math.sin(roll * D2R), CR = Math.cos(roll * D2R);
  return [[CP * CY, CP * SY, SP], [SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP], [-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP]];
}
export const IDENT = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
/** FVector::Rotation(): pitch and yaw (degrees) of a direction. */
export function dirRot(d) { return { yaw: Math.atan2(d[1], d[0]) * R2D, pitch: Math.atan2(d[2], Math.hypot(d[0], d[1])) * R2D }; }
export const dirBasis = (d) => { const r = dirRot(d); return rotBasis(r.pitch, r.yaw, 0); };
export const rotVec = (pitch, yaw) => rotBasis(pitch, yaw, 0)[0];
/** Basis applied to a local vector. */
export const bapply = (B, v) => [B[0][0] * v[0] + B[1][0] * v[1] + B[2][0] * v[2], B[0][1] * v[0] + B[1][1] * v[1] + B[2][1] * v[2], B[0][2] * v[0] + B[1][2] * v[1] + B[2][2] * v[2]];
/** Inverse (transpose) of an orthonormal basis applied to a vector. */
export const bunapply = (B, v) => [dot(B[0], v), dot(B[1], v), dot(B[2], v)];
/** A then-after-B composition: the basis of "apply B first, then A". */
export const bmul = (A, B) => [bapply(A, B[0]), bapply(A, B[1]), bapply(A, B[2])];
export const btrans = (B) => [[B[0][0], B[1][0], B[2][0]], [B[0][1], B[1][1], B[2][1]], [B[0][2], B[1][2], B[2][2]]];
/** Transform {B, p}: position. */
export const xpos = (X, v) => add(X.p, bapply(X.B, v));
export const xinv = (X, v) => bunapply(X.B, sub(v, X.p));

// quaternions [x, y, z, w]
export function qmul(a, b) {
  const [ax, ay, az, aw] = a, [bx, by, bz, bw] = b;
  return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz];
}
export function qrot(q, v) {
  const [x, y, z, w] = q;
  const tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]);
  return [v[0] + w * tx + (y * tz - z * ty), v[1] + w * ty + (z * tx - x * tz), v[2] + w * tz + (x * ty - y * tx)];
}
export const qinv = (q) => [-q[0], -q[1], -q[2], q[3]];
export function qaxis(axis, deg) { const a = norm(axis), s = Math.sin(deg * D2R / 2); return [a[0] * s, a[1] * s, a[2] * s, Math.cos(deg * D2R / 2)]; }
export function qbetween(a, b) {
  const w = 1 + dot(a, b);
  if (w < 1e-6) { const ax = Math.abs(a[0]) > Math.abs(a[2]) ? [-a[1], a[0], 0] : [0, -a[2], a[1]]; const n = norm(ax); return [n[0], n[1], n[2], 0]; }
  const c = cross(a, b), l = Math.hypot(c[0], c[1], c[2], w);
  return [c[0] / l, c[1] / l, c[2] / l, w / l];
}
export const qbasis = (q) => [qrot(q, [1, 0, 0]), qrot(q, [0, 1, 0]), qrot(q, [0, 0, 1])];

/** sRGB 0-255 -> linear rgb (the scene's vertex colours are linear). */
export function S(r, g, b) { const f = (c) => { c /= 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }; return [f(r), f(g), f(b)]; }

/** Unreal's FRandomStream, so seeded scatter (crowds, leaf tints) matches the desktop build's method. */
export class RandomStream {
  constructor(seed) { this.seed = seed | 0; this.f = new Float32Array(1); this.u = new Uint32Array(this.f.buffer); }
  frand() { this.seed = (Math.imul(this.seed, 196314165) + 907633515) | 0; this.u[0] = 0x3F800000 | ((this.seed >>> 0) >>> 9); return this.f[0] - 1; }
  range(a, b) { return a + (b - a) * this.frand(); }
}

export function pointInPoly(P, q) {
  let inside = false;
  for (let i = 0, j = P.length - 1; i < P.length; j = i++)
    if (((P[i][1] > q[1]) !== (P[j][1] > q[1])) && (q[0] < (P[j][0] - P[i][0]) * (q[1] - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0])) inside = !inside;
  return inside;
}
export function segPointDist(A, B, P) {
  const AB = sub(B, A), t = clamp(dot(sub(P, A), AB) / Math.max(dot(AB, AB), 1e-6), 0, 1);
  return dist(madd(A, AB, t), P);
}
