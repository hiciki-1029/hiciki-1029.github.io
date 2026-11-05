/** Regenerate Ciki share cards from current rendered page metadata; no browser required. */
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
for (const [bin, args] of [
  [process.execPath, [path.join(root, 'node_modules/astro/astro.js'), 'build']],
  ['python3', [path.join(root, 'scripts/render-og.py')]],
  [process.execPath, [path.join(root, 'scripts/check-og.mjs')]],
]) {
  const result = spawnSync(bin, args, { cwd: root, stdio: 'inherit' });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status ?? 1);
}
