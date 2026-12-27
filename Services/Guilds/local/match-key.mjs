// Key of a match server: node Services/Guilds/local/match-key.mjs <name> [--revoke] [--data <folder>]
// The key is written beside the database and never shown. Only its hash is in the database.
import { writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { openD1 } from './d1.mjs';
import { addMatchServer } from '../src/progress.js';

const args = process.argv.slice(2);
const at = args.indexOf('--data');
const root = fileURLToPath(new URL('../../..', import.meta.url));
const data = resolve(at >= 0 ? args[at + 1] : join(root, 'Saved', 'GuildService'));
const name = args[0];
if (!/^[a-z0-9-]{2,32}$/.test(name ?? '') || name.startsWith('-')) {
    console.error('Give the server a name with small letters, numbers and -.');
    process.exit(1);
}
const env = { DB: openD1(join(data, 'guilds.sqlite')) };
if (args.includes('--revoke')) {
    const done = await env.DB.prepare('UPDATE match_servers SET revoked=1 WHERE name=? AND revoked=0').bind(name).run();
    console.log(done.meta.changes ? `Revoked: ${name}` : `No active server called ${name}`);
} else {
    const file = join(data, `match-${name}.key`);
    writeFileSync(file, await addMatchServer(env, name, Math.floor(Date.now() / 1000)), { mode: 0o600 });
    console.log(`Key written to ${file}`);
}
env.DB.close();
