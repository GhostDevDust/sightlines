// node check: landmarks against the Unreal build's numbers (no three.js rendering needed)
import { readFileSync } from 'node:fs';
globalThis.document = { createElement: () => ({ getContext: () => ({}) }) };
const { Case } = await import('../js/case.js');
const { Person, Vehicle, poseInfo } = await import('../js/people.js');
const THREE = await import('three');
const ft = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) / 30.48;
const B = new Case(JSON.parse(readFileSync(new URL('../cases/butler.json', import.meta.url))));
const g = new THREE.Group();
const ppl = B.people.map((d) => new Person(d, B, g)), find = (w) => ppl.find((p) => p.who === w);
const head = find('Trump').landmarkAt(0, 'head');
console.log('Butler t=0 muzzle->Trump head', ft(B.muzzle, head).toFixed(2), 'ft', (ft(B.muzzle, head) * 0.3048).toFixed(2), 'm', (Math.atan2(B.muzzle[2] - head[2], Math.hypot(head[0] - B.muzzle[0], head[1] - B.muzzle[1])) * 180 / Math.PI).toFixed(3), 'deg  (Unreal: 459.2 ft, 140.0 m, 0.55)');
console.log('H1 eyes -> Crooks head @15.4', ft(find('H1 sniper').landmarkAt(15.4, 'eyes'), find('Crooks').landmarkAt(15.4, 'head')).toFixed(1), 'ft (Unreal 556 / 185 yd)');
console.log('Local officer -> Crooks @5.89', (ft(find('Local officer').landmarkAt(5.89, 'eyes'), find('Crooks').landmarkAt(5.89, 'head')) / 3).toFixed(1), 'yd (Unreal 123)');
console.log('Crooks head @0', find('Crooks').landmarkAt(0, 'head'), 'eye', B.shooterEye, 'muzzle', B.muzzle);
const J = new Case(JSON.parse(readFileSync(new URL('../cases/jfk.json', import.meta.url))));
let ks = 0; for (const d of J.vehicles) for (const s of d.seats) if (s.target) ks = s.x;
const limo = new Vehicle(J.vehicles.find((v) => v.model === 'limo'), J, ks, g);
console.log('limo target back local', limo.targetBackLocal, '(Unreal -116, 60, 108.3)');
for (const f of [225, 200, 313]) { const t = J.tAtFrame(f), X = limo.transformAt(t), k = [0, 1, 2].map((a) => X.p[a] + X.B[0][a] * limo.targetBackLocal[0] + X.B[1][a] * limo.targetBackLocal[1] + X.B[2][a] * limo.targetBackLocal[2]);
  console.log('Z' + f, ft(J.muzzle, k).toFixed(2), 'ft', (Math.atan2(J.muzzle[2] - k[2], Math.hypot(k[0] - J.muzzle[0], k[1] - J.muzzle[1])) * 180 / Math.PI).toFixed(2), 'deg'); }
