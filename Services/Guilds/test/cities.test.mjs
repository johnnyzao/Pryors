// node --test Services/Guilds/test/*.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { webcrypto } from 'node:crypto';
import { openD1 } from '../local/d1.mjs';
import { handle } from '../src/guilds.js';
import { addMatchServer, VISIT_SECONDS } from '../src/progress.js';
import { OPEN_SECONDS } from '../src/cities.js';

const challenge = 'cd'.repeat(16);

async function service() {
    const pair = await webcrypto.subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify']);
    const env = { DB: openD1(':memory:'), SIGNING_KEY: JSON.stringify(await webcrypto.subtle.exportKey('jwk', pair.privateKey)), clock: 1_800_000_000 };
    env.now = () => env.clock;
    let peer = 0;
    const send = async (path, body, authorization) => {
        const headers = { 'x-pryors-peer': `10.0.0.${++peer}`, ...(authorization && { authorization }) };
        const r = await handle(new Request('http://s' + path, { method: 'POST', headers, body: JSON.stringify(body) }), env);
        return { status: r.status, body: await r.json() };
    };
    return {
        env, send, one: await addMatchServer(env, 'one', env.clock), two: await addMatchServer(env, 'two', env.clock),
        open: (key, rest) => send('/v1/match/city', { city: 'portogaia', address: '10.1.1.1:7777', players: 0, room: 24, version: '1', ...rest }, 'Match ' + key),
        join: (p, city = 'portogaia', version = '1') => send('/v1/cities/join', { city, version }, 'Bearer ' + p.secret),
        player: async alias => (await send('/v1/players', { alias })).body,
        async visit(p, key) {
            const { ticket } = (await send('/v1/identity/ticket', { challenge }, 'Bearer ' + p.secret)).body;
            assert.equal((await send('/v1/match/visits', { ticket, challenge }, 'Match ' + key)).status, 200);
        },
    };
}
const refused = (r, status, code) => assert.deepEqual([r.status, r.body.code], [status, code]);

test('map status is private, versioned and never reserves the last seat', async () => {
    const s = await service(), p = await s.player('Rui');
    const status = (version = '1') => s.send('/v1/cities/status', { city: 'portogaia', version }, 'Bearer ' + p.secret);
    assert.equal((await s.send('/v1/cities/status', {})).status, 401);
    refused(await status(), 404, 'city_closed');
    await s.open(s.one, { players: 23 });
    refused(await status('2'), 409, 'city_version');
    for (let i = 0; i < 3; i++) assert.deepEqual((await status()).body, { players: 23, room: 24 });
    assert.equal((await s.join(p)).status, 200);
    assert.deepEqual((await status()).body, { players: 24, room: 24 });
    await s.open(s.two, { players: 4, room: 18 });
    assert.deepEqual((await status()).body, { players: 24, room: 24 });
    const other = await s.player('Other');
    assert.deepEqual((await s.send('/v1/cities/status', { city: 'portogaia', version: '1' }, 'Bearer ' + other.secret)).body,
        { players: 4, room: 18 });
    s.env.clock += OPEN_SECONDS;
    refused(await status(), 404, 'city_closed');
});

test('a city is open only while its server says so', async () => {
    const s = await service(), p = await s.player('Rui');
    refused(await s.join(p), 404, 'city_closed');
    assert.equal((await s.open(s.one)).status, 200);
    assert.deepEqual((await s.join(p)).body, { address: '10.1.1.1:7777' });
    refused(await s.join(p, 'marina'), 404, 'city_closed');
    refused(await s.join(p, 'portogaia', '2'), 409, 'city_version');
    s.env.clock += OPEN_SECONDS;
    refused(await s.join(p), 404, 'city_closed');
});

test('the fullest server with a place comes first, and a place is held', async () => {
    const s = await service(), p = await s.player('Rui');
    await s.open(s.one, { players: 22 });
    await s.open(s.two, { players: 3, address: '10.1.1.2:7777' });
    const got = [];
    for (const guest of [p, await s.player('Second'), await s.player('Third')]) got.push((await s.join(guest)).body.address);
    assert.deepEqual(got, ['10.1.1.1:7777', '10.1.1.1:7777', '10.1.1.2:7777']);
    await s.open(s.two, { players: 24, address: '10.1.1.2:7777' });
    refused(await s.join(await s.player('Fourth')), 409, 'city_full');
    await s.open(s.one, { players: 23 });
    assert.equal((await s.join(p)).status, 200);
});

test('an open visit goes back to its own server', async () => {
    const s = await service(), p = await s.player('Rui');
    await s.open(s.one, { players: 9 });
    await s.open(s.two, { players: 1, address: '10.1.1.2:7777' });
    await s.visit(p, s.two);
    assert.equal((await s.join(p)).body.address, '10.1.1.2:7777');
    await s.open(s.two, { city: 'marina', address: '10.1.1.2:7777' });
    refused(await s.join(p), 409, 'in_match');
    s.env.clock += VISIT_SECONDS;
    await s.open(s.one);
    assert.equal((await s.join(p)).body.address, '10.1.1.1:7777');
});

test('only a known server opens a city, and only with valid values', async () => {
    const s = await service(), p = await s.player('Rui');
    refused(await s.open('x'.repeat(43)), 401, 'server_unknown');
    for (const wrong of [{ city: 'porto' }, { address: '10.1.1.300:7777' }, { address: '10.1.1.1:0' }, { address: 'http://x' }, { players: -1 },
        { room: 0 }, { room: 1.5 }, { version: 'a b' }]) refused(await s.open(s.one, wrong), 400, 'invalid_city');
    await s.open(s.one);
    await s.env.DB.prepare('UPDATE match_servers SET revoked=1').run();
    refused(await s.join(p), 404, 'city_closed');
    assert.equal((await s.send('/v1/cities/join', { city: 'marina', version: '1' })).status, 401);
    assert.equal((await s.join(p, 'casa')).status, 400);
});

test('concurrent retries hold one place until the next population count', async () => {
    const s = await service(), a = await s.player('First'), b = await s.player('Second');
    await s.open(s.one, { room: 2 });
    const results = await Promise.all([s.join(a), s.join(a), s.join(b)]);
    assert.deepEqual(results.map(r => r.status), [200, 200, 200]);
    assert.equal((await s.join(a)).status, 200);
    assert.equal(s.env.DB.raw.prepare('SELECT players FROM open_cities').get().players, 2);
    await s.open(s.one, { room: 2, players: 1 });
    assert.equal(s.env.DB.raw.prepare('SELECT COUNT(*) AS n FROM city_holds').get().n, 0);
    assert.equal((await s.join(b)).status, 200);
});
