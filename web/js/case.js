// Case data: one reconstructed event, loaded unchanged from cases/<id>.json (the file the Unreal build reads from
// Content/Data/<case>/case.json). Field names and defaults follow Source/Sightlines/SLCase.cpp.
import { clamp, mix, norm } from './umath.js';

const num = (o, k, d = 0) => (o && typeof o[k] === 'number' ? o[k] : d);
const str = (o, k) => (o && typeof o[k] === 'string' ? o[k] : '');
const v3 = (o, k) => (o && Array.isArray(o[k]) && o[k].length >= 3 ? [o[k][0], o[k][1], o[k][2]] : [0, 0, 0]);
const has = (o, k) => !!o && Object.prototype.hasOwnProperty.call(o, k);
const srgb = (a) => { const f = (c) => { c = (c & 255) / 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }; return [f(a[0]), f(a[1]), f(a[2]), a.length > 3 ? a[3] : 1]; };
const scol = (o, k) => (o && Array.isArray(o[k]) && o[k].length >= 3 ? srgb(o[k]) : null);

export class Case {
  constructor(root) {
    const R = this.raw = root;
    this.id = str(R, 'id'); this.title = str(R, 'title'); this.subtitle = str(R, 'subtitle'); this.notes = str(R, 'notes');
    this.clockNote = str(R, 'clock_note');
    this.stage = false; this.fps = 18.3; this.frame0 = 133;
    this.rates = []; this.spans = []; this.spots = []; this.sunTrack = []; this.checks = [];
    this.targetWho = ''; this.targetLabel = 'the President'; this.shooterWho = ''; this.shooterPlace = '';
    this.hasFilm = false; this.filmName = ''; this.filmNote = ''; this.filmLookWho = ''; this.filmCam = [0, 0, 0]; this.filmFov = 26;
    this.stepS = 0; this.clock0 = 0; this.clockZone = ''; this.clockRef = '';
    const St = R.stage;
    if (St) {
      this.stage = true; this.fps = 1; this.frame0 = 0;
      this.clock0 = num(St, 'clock0_s'); this.clockZone = str(St, 'zone'); this.clockRef = str(St, 'ref');
      this.timeStart = num(St, 't_start', -600); this.timeEnd = num(St, 't_end', 300); this.timeStartAt = num(St, 't_start_at', this.timeStart);
      this.stepS = num(St, 'step_s', 0.1);
      this.rates = (St.rates || []).slice();
      this.targetWho = str(St, 'target'); this.shooterWho = str(St, 'shooter');
      if (has(St, 'target_label')) this.targetLabel = str(St, 'target_label');
      this.shooterPlace = str(St, 'shooter_place');
      for (const o of St.spans || []) this.spans.push({ t0: num(o, 't0'), t1: num(o, 't1'), label: str(o, 'label'), color: o.color || [82, 77, 56, 0.85] });
      for (const o of St.spots || []) this.spots.push({ name: str(o, 'name'), who: str(o, 'who'), pos: v3(o, 'pos'), dist: num(o, 'dist_cm', 2000) });
      this.sunTrack = (St.sun_track || []).map((a) => a.slice());
      for (const o of St.checks || []) this.checks.push({ what: str(o, 'what'), src: str(o, 'src'), t: num(o, 't'), docFt: num(o, 'doc_ft'), fromWho: str(o, 'from_who'), fromMark: str(o, 'from_mark'), toWho: str(o, 'to_who'), toMark: str(o, 'to_mark'), fromP: has(o, 'from_p') ? v3(o, 'from_p') : null, toP: has(o, 'to_p') ? v3(o, 'to_p') : null });
      if (St.film) { const F = St.film; this.hasFilm = true; this.filmName = str(F, 'name'); this.filmNote = str(F, 'note'); this.filmLookWho = str(F, 'look_who'); this.filmCam = v3(F, 'pos'); this.filmFov = num(F, 'fov', 26); }
    }
    const T = R.terrain || {};
    this.terrOrigin = T.origin ? [T.origin[0], T.origin[1]] : [0, 0];
    this.terrCell = num(T, 'cell_cm', 200); this.nx = num(T, 'nx') | 0; this.ny = num(T, 'ny') | 0;
    this.terrZ = Float32Array.from(T.z_cm || []);
    this.streets = (R.streets || []).map((o) => ({ name: str(o, 'name'), pts: o.pts || [], width: num(o, 'width_cm', 1200), walkL: num(o, 'walk_left_cm'), walkR: num(o, 'walk_right_cm') }));
    this.grass = R.grass || [];
    this.buildings = (R.buildings || []).map((o) => ({ key: str(o, 'key'), name: str(o, 'name'), mat: str(o, 'mat'), note: str(o, 'note'), footprint: o.footprint || [], base: num(o, 'base_cm'), roof: num(o, 'roof_cm'), parapet: num(o, 'parapet_cm'), tops: o.tops_cm || [], roofFaces: o.roof_faces || [], windows: has(o, 'windows') ? !!o.windows : true, wallCol: scol(o, 'wall_color'), roofCol: scol(o, 'roof_color') }));
    this.props = (R.props || []).map((o) => ({ name: str(o, 'name'), kind: str(o, 'kind'), mat: str(o, 'mat'), note: str(o, 'note'), footprint: o.footprint || [], pts: (o.pts || []).map((p) => [p[0] || 0, p[1] || 0, p[2] || 0]), pos: v3(o, 'pos'), size: v3(o, 'size_cm'), yaw: num(o, 'yaw'), base: num(o, 'base_cm'), top: num(o, 'top_cm'), h: num(o, 'h_cm'), deckTop: num(o, 'deck_top_cm'), deckBottom: num(o, 'deck_bottom_cm'), railTop: num(o, 'rail_top_cm'), width: num(o, 'width_cm'), rows: num(o, 'rows') | 0, rise: num(o, 'rise_cm', 40), tread: num(o, 'tread_cm', 60), radius: num(o, 'radius_cm'), color: scol(o, 'color'), collide: has(o, 'collide') ? !!o.collide : true }));
    this.signs = (R.signs || []).map((o) => ({ name: str(o, 'name'), note: str(o, 'note'), pos: v3(o, 'pos'), yaw: num(o, 'yaw'), w: num(o, 'w_cm', 100), h: num(o, 'h_cm', 100), bottom: num(o, 'bottom_cm', 180) }));
    this.people = (R.people || []).map((o) => {
      const P = { who: str(o, 'who'), pose: str(o, 'pose'), note: str(o, 'note'), label: str(o, 'label'), pos: v3(o, 'pos'), yaw: num(o, 'yaw'), target: !!o.target, height: num(o, 'height_cm'), track: [] };
      if (Array.isArray(o.track)) {
        let lastPose = P.pose || 'stand';
        for (const ko of o.track) {
          const K = { t: num(ko, 't'), pos: [0, 0, 0], groundZ: true };
          const pa = ko.pos;
          if (Array.isArray(pa) && pa.length >= 2) { K.pos = [pa[0], pa[1], pa.length > 2 ? pa[2] : 0]; K.groundZ = pa.length < 3; }
          else if (P.track.length) { const L = P.track[P.track.length - 1]; K.pos = L.pos.slice(); K.groundZ = L.groundZ; }
          K.yaw = has(ko, 'yaw') ? num(ko, 'yaw') : (P.track.length ? P.track[P.track.length - 1].yaw : P.yaw);
          K.pose = str(ko, 'pose') || lastPose; lastPose = K.pose;
          K.hidden = !!ko.hidden; K.est = !!ko.est; K.note = str(ko, 'note'); K.headYaw = num(ko, 'head_yaw');
          P.track.push(K);
        }
        P.track = P.track.map((k, i) => [k, i]).sort((a, b) => a[0].t - b[0].t || a[1] - b[1]).map((a) => a[0]);
        if (P.track.length) { P.pos = P.track[0].pos.slice(); P.yaw = P.track[0].yaw; }
      }
      return P;
    });
    this.vehicles = (R.vehicles || []).map((o) => ({ id: str(o, 'id'), name: str(o, 'name'), model: str(o, 'model'), gap: num(o, 'gap_cm'), lat: num(o, 'lat_cm'), len: num(o, 'len_cm', 500), wid: num(o, 'wid_cm', 200), wheelbase: num(o, 'wheelbase_cm', num(o, 'len_cm', 500) * 0.6), color: Array.isArray(o.color) ? o.color.slice(0, 3) : [0, 0, 0], seats: (o.seats || []).map((s) => ({ who: str(s, 'who'), x: num(s, 'x'), y: num(s, 'y'), jump: !!s.jump, stand: !!s.stand, rider: !!s.rider, target: !!s.target })) }));
    this.events = (R.events || []).map((o) => ({ frame: typeof o.frame === 'number' ? Math.trunc(o.frame) : -1, t: num(o, 't'), clock: str(o, 'clock'), text: str(o, 'text'), src: str(o, 'src'), kind: str(o, 'kind') }));
    this.survey = (R.survey || []).map((o) => ({ frame: num(o, 'frame') | 0, stationFt: num(o, 'station_ft'), k: v3(o, 'k'), angle: num(o, 'angle_deg'), losFt: num(o, 'los_ft') }));
    this.kAboveRoad = num(R, 'k_above_road_cm', 112.6); this.kRight = num(R, 'k_right_cm', 95); this.laneOffset = num(R, 'lane_offset_cm', 0);
    // Texas School Book Depository detail
    const Ts = R.tsbd;
    this.ts = null;
    if (Ts) {
      const u = Ts.u_face_south || [1, 0], n = Ts.n_out_south || [0, 1], se = Ts.se_corner || [0, 0];
      this.ts = { se: [se[0], se[1]], u: norm([u[0], u[1], 0]).slice(0, 2), n: norm([n[0], n[1], 0]).slice(0, 2), floors: Ts.floors_cm || [], bay: num(Ts, 'bay_cm', 420), winW: num(Ts, 'win_w_cm', 94), mullion: num(Ts, 'mullion_cm', 40), sill: num(Ts, 'sill_above_floor_cm', 64), winH: num(Ts, 'win_h_cm', 207), sashOpen: num(Ts, 'sash_open_cm', 41), wall: num(Ts, 'wall_cm', 50), sniperAlong: num(Ts, 'sniper_window_along_cm', 144), lenS: num(Ts, 'len_s_cm'), lenE: num(Ts, 'len_e_cm') };
    }
    const Sh = R.shooter || {};
    this.muzzle = v3(Sh, 'muzzle'); this.aimYaw = num(Sh, 'aim_yaw'); this.eyeBack = num(Sh, 'eye_back_cm', 78); this.eyeUp = num(Sh, 'eye_up_cm', 6);
    this.shooterRig = str(Sh, 'rig') || 'window'; this.shooterEye = has(Sh, 'eye') ? v3(Sh, 'eye') : null; this.shooterNote = str(Sh, 'note');
    this.aimYawLimit = num(Sh, 'aim_yaw_limit', 80); this.pitchMin = num(Sh, 'pitch_min', -75); this.pitchMax = num(Sh, 'pitch_max', 30);
    this.rifleShow = Array.isArray(Sh.rifle_show) && Sh.rifle_show.length >= 2 ? [Sh.rifle_show[0], Sh.rifle_show[1]] : [-1e9, 1e9];
    this.shooterHudNote = str(Sh, 'hud_note');
    const Rf = Sh.rifle || {};
    this.rifleName = str(Rf, 'name'); this.sightsNote = str(Rf, 'sights_note'); this.rifleNote = str(Rf, 'note'); this.muzzleVelFps = num(Rf, 'muzzle_velocity_fps', 2165);
    this.sights = (Rf.sights || []).slice(); this.rifleModel = str(Rf, 'model') || 'carcano_c2766';
    this.dragPerCm = num(Rf, 'drag_per_cm', 2.344e-5);
    const Sc = Rf.scope || {};
    this.scopeName = str(Sc, 'name'); this.scopeMag = num(Sc, 'magnification', 4); this.scopeTrueFov = num(Sc, 'true_fov_deg', 3.437);
    // motorcade path and motion
    const Pa = R.path || {};
    this.path = (Pa.pts || []).map((p) => [p[0], p[1], p[2] || 0]);
    this.pathCum = new Float64Array(this.path.length);
    for (let i = 1; i < this.path.length; ++i) this.pathCum[i] = this.pathCum[i - 1] + Math.hypot(this.path[i][0] - this.path[i - 1][0], this.path[i][1] - this.path[i - 1][1]);
    const M = R.timeline_motion;
    this.motionDt = 0.05; this.motionT0 = -42; this.limoD = [];
    if (M) { this.motionDt = num(M, 'dt', 0.05); this.motionT0 = num(M, 't0', -42); this.fps = num(M, 'fps', 18.3); this.frame0 = num(M, 'frame0', 133) | 0; this.limoD = M.limo_d_cm || []; }
    this.sunElevation = num(R.sun, 'elevation', 37); this.sunAzimuth = num(R.sun, 'azimuth', 185);
    this.zapruderCam = R.zapruder ? v3(R.zapruder, 'pos') : [0, 0, 0];
    this.knollPoint = v3(R, 'knoll_point');
    this.viewpoints = (R.viewpoints || []).map((o) => {
      const P = { name: str(o, 'name'), note: str(o, 'note'), look: str(o, 'look'), fov: num(o, 'fov', 55), eye: [0, 0, 0], eyeOnTarget: false, eyeWho: '', lookWho: '', lookAt: [0, 0, 0] };
      if (typeof o.eye === 'string') { if (o.eye.startsWith('person:')) P.eyeWho = o.eye.slice(7); else P.eyeOnTarget = true; } else P.eye = v3(o, 'eye');
      if (P.look.startsWith('person:')) { P.lookWho = P.look.slice(7); P.look = 'person'; }
      if (has(o, 'look_at')) { P.lookAt = v3(o, 'look_at'); if (!P.look) P.look = 'point'; }
      return P;
    });
    const wp = (o) => ({ at: str(o, 'at'), who: str(o, 'who'), mark: str(o, 'mark'), car: str(o, 'car'), note: str(o, 'note'), p: v3(o, 'p'), a: num(o, 'a', -1) | 0, b: num(o, 'b', -1) | 0, lerpT: num(o, 't', 0.5), dashed: !!o.dashed });
    this.scenarios = (R.scenarios || []).map((o) => ({
      name: str(o, 'name'), summary: str(o, 'summary'), src: str(o, 'src'),
      bullets: (o.bullets || []).map((b) => {
        const X = { id: str(b, 'id'), label: str(b, 'label'), from: str(b, 'from'), tag: str(b, 'tag'), impactFrame: -1, appearFrame: -1, band0: -1, band1: -1, timed: false, appear: false, band: false, mv: num(b, 'mv_fps'), drag: num(b, 'drag_per_cm'), fireT: -1e9 };
        if (typeof b.impact_frame === 'number') { X.impactFrame = b.impact_frame; X.timed = true; }
        if (typeof b.appear_frame === 'number') { X.appearFrame = b.appear_frame; X.appear = true; }
        if (Array.isArray(b.band) && b.band.length >= 2) { X.band0 = b.band[0]; X.band1 = b.band[1]; X.band = true; }
        if (typeof b.impact_t === 'number') { X.impactFrame = this.frameAt(b.impact_t); X.timed = true; }
        if (typeof b.appear_t === 'number') { X.appearFrame = this.frameAt(b.appear_t); X.appear = true; }
        if (Array.isArray(b.band_t) && b.band_t.length >= 2) { X.band0 = this.frameAt(b.band_t[0]); X.band1 = this.frameAt(b.band_t[1]); X.band = true; }
        if (typeof b.fire_t === 'number') { X.fireT = b.fire_t; X.timed = true; if (!has(b, 'impact_t')) X.impactFrame = this.frameAt(b.fire_t); }
        X.path = (b.path || []).map(wp);
        X.branches = (b.branches || []).map((r) => ({ from: num(r, 'from') | 0, path: (r.path || []).map(wp) }));
        X.notes = (b.notes || []).slice();
        return X;
      }),
    }));
    this.trees = [];
    const leaves = (L) => (L || []).filter((q) => q.length >= 4);
    if (R.oak) { const lv = leaves(R.oak.leaves); if (lv.length) this.trees.push({ name: 'oak tree', note: str(R.oak, 'note'), pos: v3(R.oak, 'pos'), top: num(R.oak, 'top_cm'), radius: num(R.oak, 'radius_cm', 300), trunk: 32, leaves: lv }); }
    for (const o of R.trees || []) { const lv = leaves(o.leaves); if (lv.length) this.trees.push({ name: str(o, 'name') || 'tree', note: str(o, 'note'), pos: v3(o, 'pos'), top: num(o, 'top_cm'), radius: num(o, 'radius_cm', 300), trunk: num(o, 'trunk_cm', 25), leaves: lv }); }
    this.crowds = (R.crowds || []).filter((o) => (o.area || []).length >= 3).map((o) => ({ name: str(o, 'name'), note: str(o, 'note'), area: o.area, perM2: num(o, 'per_m2', 1), h: num(o, 'h_cm', 172), z: num(o, 'z_cm', -1), seed: num(o, 'seed', 1) | 0, seated: !!o.seated, faceYaw: num(o, 'face_yaw'), yawJitter: num(o, 'yaw_jitter', 30) }));
    if (!this.rates.length) this.rates = this.stage ? [0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60, 300] : [0.1, 0.25, 0.5, 1, 2];
    if (!this.hasFilm && (this.zapruderCam[0] || this.zapruderCam[1] || this.zapruderCam[2])) { this.hasFilm = true; this.filmName = "Abraham Zapruder's position on the pedestal"; this.filmCam = this.zapruderCam; this.filmFov = 26; }
  }
  tStart() { return this.stage ? this.timeStart : this.motionT0; }
  tEnd() { return this.stage ? this.timeEnd : this.motionT0 + this.motionDt * Math.max(0, this.limoD.length - 1); }
  frameAt(t) { return this.frame0 + t * this.fps; }
  tAtFrame(f) { return (f - this.frame0) / this.fps; }
  eventT(e) { return e.frame >= 0 ? this.tAtFrame(e.frame) : e.t; }
  eventTimed(e) { return e.frame >= 0 || (this.stage && e.kind !== 'day' && e.t >= this.tStart() && e.t <= this.tEnd()); }
  step() { return this.stepS > 0 ? this.stepS : 1 / this.fps; }
  clockAt(t, decimals = 0) {
    const p2 = (n) => String(n).padStart(2, '0');
    if (!this.stage) { const sec = Math.floor(1800 + t); return `~12:${p2(Math.floor(sec / 60))}:${p2(sec % 60)} pm`; }
    let s = (((this.clock0 + t) % 86400) + 86400) % 86400;
    const scale = Math.pow(10, decimals);
    s = Math.floor(s * scale + 1e-6) / scale;
    const whole = Math.floor(s), h24 = Math.floor(whole / 3600), m = Math.floor(whole / 60) % 60, sc = whole % 60, h12 = h24 % 12 === 0 ? 12 : h24 % 12;
    let out = `${h12}:${p2(m)}:${p2(sc)}`;
    const frac = Math.floor((s - whole) * scale + 1e-6);
    if (decimals === 1) out += '.' + frac; else if (decimals >= 2) out += '.' + p2(frac);
    return out + (h24 < 12 ? ' am' : ' pm');
  }
  sunAt(t) {
    const S = this.sunTrack;
    if (!S.length) return [this.sunElevation, this.sunAzimuth];
    if (t <= S[0][0]) return [S[0][1], S[0][2]];
    for (let i = 0; i + 1 < S.length; ++i) if (t <= S[i + 1][0]) { const a = (t - S[i][0]) / Math.max(S[i + 1][0] - S[i][0], 1e-3); return [mix(S[i][1], S[i + 1][1], a), mix(S[i][2], S[i + 1][2], a)]; }
    return [S[S.length - 1][1], S[S.length - 1][2]];
  }
  groundZ(x, y) {
    const NX = this.nx, NY = this.ny, Z = this.terrZ;
    if (NX < 2 || NY < 2) return 0;
    const fi = (x - this.terrOrigin[0]) / this.terrCell, fj = (this.terrOrigin[1] - y) / this.terrCell;
    const i0 = clamp(Math.floor(fi), 0, NX - 2), j0 = clamp(Math.floor(fj), 0, NY - 2);
    const tx = clamp(fi - i0, 0, 1), ty = clamp(fj - j0, 0, 1);
    const a = mix(Z[j0 * NX + i0], Z[j0 * NX + i0 + 1], tx), b = mix(Z[(j0 + 1) * NX + i0], Z[(j0 + 1) * NX + i0 + 1], tx);
    return mix(a, b, ty);
  }
  /** Point on the motorcade path at 2-D distance d; wantDir: also the heading over a 3 m chord. */
  pathPoint(d, wantDir = false) {
    const P = this.path, C = this.pathCum, N = P.length;
    if (N < 2) return { p: [0, 0, 0], dir: [1, 0, 0] };
    let i = 0;
    if (d <= 0) i = 0; else if (d >= C[N - 1]) i = N - 2;
    else { let lo = 0, hi = N - 1; while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (C[mid] <= d) lo = mid; else hi = mid; } i = lo; }
    const segLen = Math.max(C[i + 1] - C[i], 1e-3), t = (d - C[i]) / segLen, A = P[i], B = P[i + 1];
    let dir = norm([B[0] - A[0], B[1] - A[1], 0]);
    let p = [A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, 0];
    if (d < 0) p = [A[0] + dir[0] * d, A[1] + dir[1] * d, 0];
    if (d > C[N - 1]) p = [B[0] + dir[0] * (d - C[N - 1]), B[1] + dir[1] * (d - C[N - 1]), 0];
    p[2] = this.groundZ(p[0], p[1]);
    if (wantDir) {
      const p0 = this.pathPoint(d - 150).p, p1 = this.pathPoint(d + 150).p, s = [p1[0] - p0[0], p1[1] - p0[1], 0];
      if (Math.hypot(s[0], s[1]) > 1e-4) dir = norm(s);
    }
    return { p, dir };
  }
  limoDAt(t) {
    const L = this.limoD;
    if (L.length < 2) return 0;
    const f = (t - this.motionT0) / this.motionDt, i = clamp(Math.floor(f), 0, L.length - 2), a = clamp(f - i, 0, 1);
    return mix(L[i], L[i + 1], a);
  }
}
