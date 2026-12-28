import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFileSync, mkdtempSync, rmSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { openD1 } from '../Services/Guilds/local/d1.mjs';
import { addMatchServer } from '../Services/Guilds/src/progress.js';

const root = fileURLToPath(new URL('../', import.meta.url));
const header = readFileSync(join(root, 'Source/Pryors/Gameplay/PryorsWeaponPrices.h'), 'utf8');
const prices = [...header.matchAll(/\{(\d+),(\d+),(\d+)\}/g)].map(m => m.slice(1).map(Number));
assert.equal(prices.length, 13);
mkdirSync(join(root, 'output'), { recursive: true });
const folder = mkdtempSync(join(root, 'output', 'weapon-sync-'));
const port = 20000 + Math.floor(Math.random() * 20000);
let child;
async function start() {
    child = spawn(process.execPath, [join(root, 'Services/Guilds/local/server.mjs'), '--port', port, '--data', folder],
        { windowsHide: true, stdio: ['ignore', 'pipe', 'inherit'] });
    await new Promise((ok, fail) => {
        child.stdout.on('data', data => /guild service on/.test(data) && ok());
        child.once('exit', () => fail(Error('Service startup failed')));
    });
}
async function stop() {
    if (!child || child.exitCode !== null || child.signalCode) return;
    const exited = once(child, 'exit');
    child.kill();
    await exited;
}
let auth;
async function request(path, body, authorization = auth, expected = 200) {
    const response = await fetch('http://127.0.0.1:' + port + '/v1/' + path, {
        method: body ? 'POST' : 'GET', headers: authorization ? { authorization } : {},
        body: body && JSON.stringify(body)
    });
    const data = await response.json();
    if (expected) assert.equal(response.status, expected, path + ' ' + data.code);
    return data;
}
try {
    await start();
    const DB = openD1(join(folder, 'guilds.sqlite'));
    const match = 'Match ' + await addMatchServer({ DB }, 'armoury', Math.floor(Date.now()/1000));
    DB.close();
    const player = await request('players', { alias: 'Armourer' }, undefined, 201);
    auth = 'Bearer ' + player.secret;
    async function enter() {
        const challenge = 'ad'.repeat(16);
        const { ticket } = await request('identity/ticket', { challenge });
        return request('match/visits', { ticket, challenge }, match);
    }
    const save = (v, changes) => request('match/save', { id: crypto.randomUUID(), players: [
        { player: player.id, visit: v.visit, seq: v.seq + 1, close: true, ...changes }
    ] }, match);
    let balance = 3000000;
    await save(await enter(), { events: [{ t: 'reward', amount: balance, reason: 'test' }] });
    let profile = await request('progress');
    const order = (action, design, level, index, expected) => request('progress/weapon',
        { action, design, level, index, revision: profile.weaponRevision }, auth, expected);
    for (const [design, [price, first, second]] of prices.entries()) {
        if (!design) {
            const results = await Promise.all([order('buy', 0, 0, undefined, 0), order('buy', 0, 0, undefined, 0)]);
            assert.equal(results.filter(r => r.code === 'weapon_revision').length, 1);
            profile = await request('progress');
        } else profile = await order('buy', design, 0);
        balance -= price;
        assert.equal(profile.credits, balance);
        for (const level of [1, 2]) {
            profile = await order('research', design, level);
            balance -= level === 1 ? first : second;
            assert.equal(profile.credits, balance);
            profile = await order('upgrade', design, level, design);
            balance -= price * 15 / 100;
            assert.equal(profile.credits, balance);
            assert.equal(profile.weapons[design].level, level);
        }
    }
    assert.equal(profile.weapons[0].loaded, 30, 'a larger magazine does not create ammunition');
    profile = await order('pack', 12, 2, 12);
    const visit = await enter();
    assert.equal(visit.profile.weapons.filter(w => w.carried).length, 1);
    await save(visit, { weapons: [{ design: 12, level: 2, loaded: 73 }] });
    await stop();
    await start();
    profile = await request('progress');
    assert.equal(profile.credits, balance);
    assert.deepEqual(profile.weaponResearch, Array(13).fill(3));
    assert.deepEqual(profile.mythicSoldOut, [true, true]);
    assert.equal(profile.weapons.length, 13);
    assert.equal(profile.weapons.find(w => w.design === 12).loaded, 73);
    for (const d of [11, 12]) assert.equal((await order('buy', d, 2, undefined, 409)).code, 'weapon_sold_out');
    console.log('PASS HTTP: concurrent order, 13 purchases, 26 research and upgrade steps, match, restart and stock.');
} finally {
    await stop();
    rmSync(folder, { recursive: true, force: true });
}
