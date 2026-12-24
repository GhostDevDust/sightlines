// Re-copies the case data and the rifle models from the Unreal project into the web build.
// Run after a case is rebuilt:  node sync.mjs
import { copyFileSync, mkdirSync, readdirSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const data = join(here, '..', 'Content', 'Data');
const copies = [
  [join(data, 'JFK', 'case.json'), join(here, 'cases', 'jfk.json')],
  [join(data, 'Butler', 'case.json'), join(here, 'cases', 'butler.json')],
];
for (const f of readdirSync(join(data, 'Models')))
  if (/\.(bin|json)$/.test(f)) copies.push([join(data, 'Models', f), join(here, 'models', f)]);
for (const [from, to] of copies) {
  mkdirSync(dirname(to), { recursive: true });
  copyFileSync(from, to);
  console.log(`${(statSync(to).size / 1024).toFixed(0).padStart(6)} KB  ${to}`);
}
