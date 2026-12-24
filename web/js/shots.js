// The documented bullet paths: a port of ASLScene::ResolveWaypoint / ComputeDocShots. Each bullet of each official
// reconstruction is resolved once into fixed lines, placed where the people and cars were at that moment. Nothing is
// drawn that the case data does not give.
import { dist, lerp, xpos } from './umath.js';

export function resolveWaypoint(G, W, t) {
  const C = G.C;
  if (W.at === 'muzzle') return { p: C.muzzle, ok: true, car: -1 };
  if (W.at === 'knoll') return { p: C.knollPoint, ok: true, car: -1 };
  if (W.at === 'world') return { p: W.p, ok: true, car: -1 };
  for (let vi = 0; vi < G.vehicles.length; ++vi) {
    const V = G.vehicles[vi];
    let L = null;
    if (W.at === 'car') { if (V.def.id === W.car) L = W.p; }
    else if (W.at === 'person') L = (V.landmarks[W.who] || {})[W.mark] || null;
    if (!L) continue;
    return { p: xpos(V.transformAt(t), L), ok: true, car: vi };
  }
  if (W.at === 'person') {
    const P = G.findPerson(W.who), L = P ? P.landmarkAt(t, W.mark) : null;
    if (L) return { p: [L[0] + W.p[0], L[1] + W.p[1], L[2] + W.p[2]], ok: true, car: -1 };
  }
  return { p: [0, 0, 0], ok: false, car: -1 };
}

export function computeDocShots(G) {
  const C = G.C, out = [], V = 60000;      // ~2,000 ft/s: only used to draw the flight progressively
  C.scenarios.forEach((Sc, si) => Sc.bullets.forEach((X, bi) => {
    const D = { scenario: si, index: bi, id: X.id, label: X.label, notes: X.notes, tag: X.tag || `bullet ${bi + 1}`, from: X.from || 'window', band0: X.band0, band1: X.band1, band: X.band,
      undetermined: !X.timed, show: true, ghostCar: -1, lines: [], result: '', viewAtFire: '', warnings: [] };
    D.tImpact = D.undetermined ? -1000 : C.tAtFrame(X.impactFrame);
    let tRef = D.undetermined ? (X.appear ? C.tAtFrame(X.appearFrame) : C.tEnd()) : D.tImpact;
    const cd = X.drag > 0 ? X.drag : C.dragPerCm, v0 = (X.mv > 0 ? X.mv : C.muzzleVelFps) * 30.48;
    const flight = (d) => (Math.exp(cd * d) - 1) / (cd * v0);
    const resolve = (t, log) => {
      const L = { P: [], T: [], note: [], dashed: [] };
      for (const wp of X.path) {
        const r = resolveWaypoint(G, wp, t);
        L.P.push(r.p);
        if (D.ghostCar < 0 && r.car >= 0 && !D.undetermined) D.ghostCar = r.car;
        L.note.push(wp.note);
        if (log && !r.ok && wp.at !== 'lerp') D.warnings.push(`could not place ${wp.at} ${wp.who} ${wp.mark}`);
      }
      X.path.forEach((wp, k) => { if (wp.at === 'lerp' && L.P[wp.a] && L.P[wp.b]) L.P[k] = lerp(L.P[wp.a], L.P[wp.b], wp.lerpT); });
      return L;
    };
    const fireKnown = X.fireT > -1e8;
    let main;
    if (fireKnown) { main = resolve(X.fireT, false); if (main.P.length >= 2) { D.tImpact = X.fireT + flight(dist(main.P[0], main.P[1])); tRef = D.tImpact; } }
    D.tRef = tRef;
    main = resolve(tRef, true);
    if (main.P.length < 2) return;
    D.tFire = D.undetermined ? tRef : (fireKnown ? X.fireT : D.tImpact - flight(dist(main.P[0], main.P[1])));
    main.T.push(D.tFire);
    for (let k = 1; k < main.P.length; ++k) { main.T.push(main.T[k - 1] + dist(main.P[k - 1], main.P[k]) / V); main.dashed.push(X.path[k].dashed); }
    for (let k = main.note.length - 1; k >= 1; --k) if (main.note[k]) { D.result = main.note[k]; break; }
    D.lines.push(main);
    for (const Br of X.branches) {
      if (!main.P[Br.from]) continue;
      const L = { P: [main.P[Br.from]], T: [main.T[Br.from]], note: [''], dashed: [] };
      for (const wp of Br.path) {
        const q = resolveWaypoint(G, wp, tRef).p;
        L.T.push(L.T[L.T.length - 1] + dist(L.P[L.P.length - 1], q) / V);
        L.P.push(q); L.note.push(wp.note); L.dashed.push(wp.dashed);
      }
      D.lines.push(L);
    }
    const fromShooter = D.from === 'window' || (C.stage && X.path.length && X.path[0].at === 'muzzle');
    if (fromShooter && !D.undetermined) {
      const v = G.world.viewFrom(C.muzzle, C.stage ? G.targetHeadAt(D.tFire) : G.targetBackAt(D.tFire));
      D.viewAtFire = v.view === 'clear' ? 'clear' : (v.view === 'window' ? 'outside the window opening' : 'blocked by ' + (/^(a|the) /.test(v.what) ? v.what : 'the ' + v.what));
    }
    out.push(D);
  }));
  return out;
}
