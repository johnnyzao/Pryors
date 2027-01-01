// node --test Services/Guilds/test/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { webcrypto } from 'node:crypto';
import { spawn } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { openD1 } from '../local/d1.mjs';
import { handle } from '../src/guilds.js';
import * as rules from '../src/progress.js';

const root = fileURLToPath(new URL('../../..', import.meta.url));
const challenge = 'ab'.repeat(16);

function client(send) {
    let saves = 0;
    const api = {
        async player(alias) {
            const r = await send('POST', '/v1/players', { alias });
            assert.equal(r.status, 201, JSON.stringify(r.body));
            return { ...r.body, auth: 'Bearer ' + r.body.secret, seq: 0 };
        },
        async enter(p, key) {
            const { ticket } = (await send('POST', '/v1/identity/ticket', { challenge }, p.auth)).body;
            const r = await send('POST', '/v1/match/visits', { ticket, challenge }, 'Match ' + key);
            if (r.status === 200) Object.assign(p, { visit: r.body.visit, seq: r.body.seq, key });
            return r;
        },
        entry: (p, rest) => ({ player: p.id, visit: p.visit, seq: ++p.seq, ...rest }),
        saveAll: (key, players, id = 'save-' + String(++saves).padStart(6, '0')) => send('POST', '/v1/match/save', { id, players }, 'Match ' + key),
        save: (p, events, rest) => api.saveAll(p.key, [api.entry(p, { events, ...rest })]),
        async ok(p, events, rest) {
            const r = await api.save(p, events, rest);
            assert.equal(r.status, 200, JSON.stringify(r.body));
            return r.body.players[0];
        },
        me: async p => (await send('GET', '/v1/progress', null, p.auth)).body,
        ask: (p, path, body) => send('POST', '/v1/progress' + path, body, p.auth),
        send,
    };
    return api;
}

async function service() {
    const pair = await webcrypto.subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify']);
    const env = { DB: openD1(':memory:'), SIGNING_KEY: JSON.stringify(await webcrypto.subtle.exportKey('jwk', pair.privateKey)), clock: 1_800_000_000 };
    env.now = () => env.clock;
    let peer = 0;
    const api = client(async (method, path, body, authorization) => {
        const headers = { 'x-pryors-peer': `10.0.0.${++peer}` };
        if (authorization) headers.authorization = authorization;
        const response = await handle(new Request('http://s' + path, { method, headers, body: body ? JSON.stringify(body) : undefined }), env);
        return { status: response.status, body: await response.json() };
    });
    return { env, ...api, key: await rules.addMatchServer(env, 'one', env.clock), other: await rules.addMatchServer(env, 'two', env.clock) };
}

const allCharges = Array.from({ length: rules.CHARGES }, (_, charge) => ({ t: 'charge', charge }));
const themed = theme => Array.from({ length: rules.THEME_CHARGES }, (_, i) => ({ t: 'charge', charge: rules.CHARGES + rules.THEMES.indexOf(theme) * rules.THEME_CHARGES + i }));
// A player in the city with everything proven, two objects and the plan made.
async function ready(s, alias, credits = 0) {
    const p = await s.player(alias);
    await s.enter(p, s.key);
    await s.ok(p, [...allCharges, { t: 'trophy', trophy: 3 }, { t: 'trophy', trophy: 5 }, ...(credits ? [{ t: 'reward', amount: credits, reason: 'test' }] : [])]);
    assert.equal((await s.ask(p, '/plan', { keep: 3 })).status, 200);
    return p;
}
function check(DB) {
    const wrong = DB.raw.prepare(`SELECT player_id FROM profiles p WHERE credits<>(SELECT COALESCE(SUM(amount),0) FROM movements WHERE player_id=p.player_id)
        OR credits<>COALESCE((SELECT balance FROM movements WHERE player_id=p.player_id ORDER BY id DESC LIMIT 1),0)`).all();
    assert.deepEqual(wrong, [], 'the balance is the sum of its movements');
    assert.equal(DB.raw.prepare('SELECT COUNT(*) AS n FROM guard').get().n, 0);
}

test('heat: the share grows with the file and splitting a sale saves nothing', () => {
    assert.equal(rules.wharfShare(0, 500_000), 0);
    assert.equal(rules.wharfShare(500_000, 1_000_000), 100_000);
    assert.equal(rules.wharfShare(400_000, 200_000), 10_000);
    assert.equal(rules.wharfShare(3_000_000, 100_000), 35_000);
    let sold = 0, kept = 0;
    while (sold < 4_000_000) { kept += rules.wharfShare(sold, 1_237); sold += 1_237; }
    assert.equal(kept, rules.wharfShare(0, sold));
});

test('numbers match the rules of the game', () => {
    const cpp = readFileSync(join(root, 'Source/Pryors/Core/PryorsRecordRules.h'), 'utf8');
    const list = name => new RegExp(`enum ${name} : int\\s*\\{([^}]*)\\}`).exec(cpp)[1].split(',').map(n => n.trim());
    const charges = list('ECharge');
    assert.equal(charges.indexOf('ChargeCount'), rules.CHARGES);
    assert.equal(list('ETrophy').indexOf('TrophyCount'), rules.TROPHIES);
    assert.deepEqual(['houses', 'alarms', 'jobs'].map(k => charges[rules.COUNTED[k][0]]), ['TenHouses', 'TenAlarms', 'TenJobs']);
    assert.equal(Number(/Many=(\d+)/.exec(cpp)[1]), rules.COUNTED.jobs[1]);
    const themes = list('EThemeCharge').map(n => n.split('=')[0]);
    assert.equal(rules.CHARGES + themes.indexOf('FiveCars'), rules.FIVE_CARS);
    assert.equal(rules.CHARGES + themes.indexOf('EveryCharge'), rules.CHARGES + rules.THEMES.length * rules.THEME_CHARGES);
    assert.equal(Number(/GetawayCars=(\d+)/.exec(cpp)[1]), rules.THEME_CARS);
});

test('a player alone cannot write progress', async () => {
    const s = await service();
    const p = await s.player('Batota');
    for (const auth of [undefined, p.auth, 'Match ' + 'x'.repeat(43)]) {
        assert.equal((await s.send('POST', '/v1/match/save', { id: 'save-false', players: [] }, auth)).status, 401);
    }
    await s.enter(p, s.key);
    // A proof changed, for another connection, or out of time.
    const { ticket } = (await s.send('POST', '/v1/identity/ticket', { challenge }, p.auth)).body;
    const open = (t, c = challenge) => s.send('POST', '/v1/match/visits', { ticket: t, challenge: c }, 'Match ' + s.key);
    assert.equal((await open('A' + ticket)).status, 401);
    assert.equal((await open(ticket, 'cd'.repeat(16))).status, 401);
    s.env.clock += 61;
    assert.equal((await open(ticket)).status, 401);
    s.env.DB.raw.exec("UPDATE match_servers SET revoked=1 WHERE name='one'");
    assert.equal((await s.save(p, [{ t: 'reward', amount: 5, reason: 'test' }])).status, 401, 'a revoked server writes nothing');
    assert.equal((await s.me(p)).credits, 0);
});

test('a repeated save changes nothing, and its number cannot be reused', async () => {
    const s = await service();
    const p = await s.player('Repete');
    await s.enter(p, s.key);
    const entry = s.entry(p, { events: [{ t: 'sale', amount: 1000 }] });
    const all = await Promise.all(Array.from({ length: 6 }, () => s.saveAll(s.key, [entry], 'same-number')));
    assert.deepEqual(all.map(r => r.status), Array(6).fill(200));
    assert.ok(all.every(r => r.body.save === 'same-number'));
    assert.equal(all.filter(r => r.body.repeated).length, 5);
    const me = await s.me(p);
    assert.deepEqual([me.credits, me.sold, me.fame], [1000, 1000, 10]);
    assert.equal((await s.saveAll(s.key, [{ ...entry, seq: 2 }], 'same-number')).body.code, 'save_reused');
    assert.equal((await s.saveAll(s.key, [entry], 'older-one')).body.code, 'old_save');
    check(s.env.DB);
});

test('Porto keys survive a server change and a used copy stays spent', async () => {
    const s = await service();
    const p = await s.player('Keeper');
    const carried = [102, 103, 104, 105, 181, 182, 183, 184, 185, 186].map(k => ({ k, n: 2 }));
    assert.equal((await s.enter(p, s.key)).status, 200);
    await s.ok(p, [], { carried, close: true });
    const next = await s.enter(p, s.other);
    assert.deepEqual(next.body.profile.carried, carried);
    const remaining = carried.map(({ k }) => ({ k, n: 1 }));
    const departure = [s.entry(p, { carried: remaining, close: true })];
    for (let retry = 0; retry < 2; retry++) {
        assert.equal((await s.saveAll(s.other, departure, 'save-porto-trip')).status, 200);
    }
    const last = await s.enter(p, s.key);
    assert.deepEqual(last.body.profile.carried, remaining);
    assert.equal((await s.me(p)).credits, 0);
});

test('one match at a time', async () => {
    const s = await service();
    const p = await s.player('Duplo');
    const both = await Promise.all([s.enter({ ...p }, s.key), s.enter({ ...p }, s.other)]);
    assert.deepEqual(both.map(r => r.status).sort(), [200, 409]);
    const first = both[0].status === 200 ? s.key : s.other, second = first === s.key ? s.other : s.key;
    await s.enter(p, first);
    await s.ok(p, [{ t: 'reward', amount: 10, reason: 'test' }], { carried: [{ k: 65, n: 2 }] });
    // The match dies. After the wait another one takes the last save, and the old one can no longer write.
    s.env.clock += rules.VISIT_SECONDS;
    const old = { ...p };
    const again = await s.enter(p, second);
    assert.equal(again.status, 200);
    assert.deepEqual(again.body.profile.carried, [{ k: 65, n: 2 }]);
    const late = await s.save(old, [{ t: 'reward', amount: 99, reason: 'test' }]);
    assert.deepEqual([late.body.code, late.body.ended], ['visit_ended', [p.id]]);
    assert.equal((await s.me(p)).credits, 10);
});

test('a late save counts while nobody else opened the visit', async () => {
    const s = await service();
    const p = await s.player('Tarde');
    await s.enter(p, s.key);
    s.env.clock += rules.VISIT_SECONDS * 3;
    assert.equal((await s.ok(p, [{ t: 'sale', amount: 700 }])).credits, 700);
});

test('the balance never goes below zero, and one refusal undoes the whole save', async () => {
    const s = await service();
    const a = await s.player('Pobre'), b = await s.player('Vizinho');
    await s.enter(a, s.key); await s.enter(b, s.key);
    const r = await s.saveAll(s.key, [s.entry(b, { events: [{ t: 'reward', amount: 50, reason: 'test' }], carried: [{ k: 1, n: 1 }] }),
        s.entry(a, { events: [{ t: 'reward', amount: 5, reason: 'test' }, { t: 'spend', amount: 6, reason: 'shop' }] })]);
    assert.equal(r.body.code, 'no_credits');
    assert.deepEqual([(await s.me(a)).credits, (await s.me(b)).credits, (await s.me(b)).carried], [0, 0, []]);
    assert.throws(() => s.env.DB.raw.prepare('UPDATE profiles SET credits=-1').run(), /constraint/i);
    await s.ok(b, [{ t: 'reward', amount: 50, reason: 'test' }]);
    assert.throws(() => s.env.DB.raw.prepare('UPDATE movements SET amount=1').run(), /never edited/);
    assert.throws(() => s.env.DB.raw.prepare('DELETE FROM movements').run(), /never deleted/);
});

test('a failure in the middle of a write leaves nothing behind', async () => {
    const s = await service();
    const p = await ready(s, 'Falha', 9000);
    await s.ok(p, [{ t: 'file_take' }, { t: 'file_home' }], { close: true });
    const before = await s.me(p);
    s.env.DB.raw.exec("CREATE TRIGGER broken BEFORE INSERT ON movements BEGIN SELECT RAISE(ABORT,'disk'); END");
    const log = console.error; console.error = () => {};
    try { assert.ok((await s.ask(p, '/burn', { number: 1 })).status >= 500); } finally { console.error = log; }
    assert.deepEqual(await s.me(p), before);
    assert.equal(s.env.DB.raw.prepare('SELECT COUNT(*) AS n FROM burned').get().n, 0);
    s.env.DB.raw.exec('DROP TRIGGER broken');
    assert.equal((await s.ask(p, '/burn', { number: 1 })).status, 200);
    check(s.env.DB);
});

test('the wallet of the match never brings credits', async () => {
    const s = await service();
    const p = await s.player('Carteira');
    await s.enter(p, s.key);
    for (const kit of ['5,0,0,0', '0,0,0', '0,0,0,0,1', "0,0,0,0'", 7]) assert.equal((await s.save(p, [], { kit })).status, 400);
    await s.ok(p, [{ t: 'seen', car: 21 }], { kit: '0,1,0,0,2,0,1,9223372036854775807,0' });
    const me = await s.me(p);
    assert.deepEqual([me.credits, me.kit, me.counts.car], [0, '0,1,0,0,2,0,1,9223372036854775807,0', 21]);
});

test('weapon purchases, research, upgrades and daily mythical stock are authoritative', async () => {
    const s = await service();
    const p = await ready(s, 'Arsenal', 800_000);
    const initial = await s.me(p);
    assert.equal(initial.weaponRevision.length > 0, true);
    assert.deepEqual(initial.weaponResearch, Array(13).fill(0));
    assert.deepEqual(initial.mythicSoldOut, [false, false]);
    const post = async (action, design, level, index) => {
        const state = await s.me(p);
        return s.ask(p, '/weapon', { action, design, level, index, revision: state.weaponRevision });
    };
    assert.equal((await s.ask(p, '/weapon', { action: 'buy', design: 12, level: 0, revision: initial.weaponRevision })).body.code, 'in_match');
    s.env.clock += rules.VISIT_SECONDS + 1;

    const bought = await post('buy', 12, 0);
    assert.equal(bought.status, 200);
    assert.equal(bought.body.credits, 675_000);
    assert.equal((await s.save(p, [], { weapons: [] })).body.code, 'visit_ended');
    assert.equal(bought.body.weapons[0].carried, false);
    assert.equal(bought.body.weaponResearch[12], 1);
    assert.deepEqual(bought.body.mythicSoldOut, [false, true]);
    const duplicate = await s.ask(p, '/weapon', { action: 'buy', design: 12, level: 0, revision: initial.weaponRevision });
    assert.equal(duplicate.body.code, 'weapon_revision', 'a retried request cannot charge twice');
    assert.equal((await post('buy', 12, 0)).body.code, 'weapon_sold_out');
    assert.equal((await post('buy', 12, 1)).body.code, 'weapon_research_required');

    const enhanced = await post('research', 12, 1);
    assert.equal(enhanced.status, 200);
    assert.equal(enhanced.body.credits, 595_000);
    assert.equal(enhanced.body.weaponResearch[12], 2);
    s.env.clock += 86400;
    const enhancedCopy = await post('buy', 12, 1);
    assert.equal(enhancedCopy.status, 200);
    assert.equal(enhancedCopy.body.weapons.length, 2);
    assert.equal(enhancedCopy.body.weapons[1].level, 1);
    const masterwork = await post('research', 12, 2);
    assert.equal(masterwork.status, 200);
    assert.equal(masterwork.body.weaponResearch[12], 3);
    const upgraded = await post('upgrade', 12, 2, 0);
    assert.equal(upgraded.status, 200);
    assert.equal(upgraded.body.weapons[0].level, 2);
    const packed = await post('pack', 12, 2, 0);
    assert.equal(packed.status, 200);
    assert.equal(packed.body.weapons[0].carried, true);
    const stored = await post('store', 12, 2, 0);
    assert.equal(stored.status, 200);
    assert.equal(stored.body.weapons[0].carried, false);

    const lb6 = await post('buy', 11, 0);
    assert.equal(lb6.status, 200, 'the other mythical model has independent stock');
    assert.deepEqual(lb6.body.mythicSoldOut, [true, true]);
    check(s.env.DB);
});

test('Porto handoff, unsold departure and dock sale reconcile both visits exactly once', async () => {
    const s = await service();
    const a = await s.player('Harbour'), b = await s.player('Estuary');
    await s.enter(a, s.key);
    await s.enter(b, s.key);
    const gun = { design: 0, level: 1, loaded: 7 };
    const cargo = [{ k: 64, n: 1 }], watch = [{ k: 65, n: 1 }];
    await s.ok(a, [], { weapons: [gun], carried: [...cargo, ...watch] });
    await s.ok(b, [{ t: 'sale', amount: 500_000 }]);
    const exchange = [s.entry(a, { weapons: [], carried: cargo, close: true }),
        s.entry(b, { weapons: [gun], carried: watch })];
    for (let i = 0; i < 2; ++i) assert.equal((await s.saveAll(s.key, exchange, 'linked-handoff')).status, 200);
    const left = await s.me(a), right = await s.me(b);
    assert.deepEqual([left.weapons, left.carried, left.credits, left.sold, left.visiting], [[], cargo, 0, 0, false]);
    assert.deepEqual([right.weapons, right.carried, right.credits], [[{ ...gun, carried: true }], watch, 500_000]);
    const sale = [s.entry(b, { carried: [], events: [{ t: 'sale', amount: 950 }], close: true })];
    for (let i = 0; i < 2; ++i) assert.equal((await s.saveAll(s.key, sale, 'dock-sale')).status, 200);
    const back = (await s.enter(b, s.other)).body.profile;
    assert.deepEqual([back.carried, back.weapons, back.sold, back.credits], [[], right.weapons, 500_950, 500_855]);
    assert.deepEqual((await s.enter(a, s.other)).body.profile.carried, cargo);
    check(s.env.DB);
});

test('match weapon snapshots preserve storage and auto-store on close', async () => {
    const s = await service();
    const p = await ready(s, 'ArsenalSave', 100_000);
    s.env.clock += rules.VISIT_SECONDS + 1;
    const buy = async (design) => {
        const state = await s.me(p);
        return s.ask(p, '/weapon', { action: 'buy', design, level: 0, revision: state.weaponRevision });
    };
    assert.equal((await buy(0)).status, 200);
    assert.equal((await buy(1)).status, 200);
    const snapshot = Array.from({ length: 34 }, (_, i) => ({ design: i % 13, level: i % 3, loaded: i % 2 ? -1 : 3 }));
    const before = await s.me(p);
    assert.equal((await s.enter(p, s.key)).status, 200);
    const wrong = await s.save(p, [], { weapons: Array.from({ length: 46 }, () => snapshot[0]) });
    assert.equal(wrong.status, 400);
    const active = await s.save(p, [], { weapons: snapshot.slice(0, 5) });
    assert.equal(active.status, 200);
    let state = await s.me(p);
    assert.equal(state.weapons.filter(item => !item.carried).length, 2, 'stored weapons are untouched during the match');
    assert.equal(state.weapons.filter(item => item.carried).length, 5);
    const closed = await s.save(p, [], { weapons: snapshot, close: true });
    assert.equal(closed.status, 200);
    state = await s.me(p);
    assert.equal(state.weapons.length, 36);
    assert.equal(state.weapons.filter(item => !item.carried).length, 27);
    assert.equal(state.weapons.filter(item => item.carried).length, 9);
    assert.equal(state.weapons[0].design, snapshot[0].design, 'duplicates and match order are preserved');
    assert.equal(before.weapons.length, 2);
    check(s.env.DB);
});

test('one order receipt, a legacy close and an explicit field loss preserve the locker', async () => {
    const s = await service();
    const p = await s.player('Ledger');
    await s.enter(p, s.key);
    await s.ok(p, [{ t: 'reward', amount: 100_000, reason: 'test' }], { close: true });
    const before = await s.me(p);
    const order = { action: 'buy', design: 0, level: 0, revision: before.weaponRevision };
    // Drop the reply. Refresh first and reconcile the debit and the copy with the ledger.
    await s.ask(p, '/weapon', order);
    const refreshed = await s.me(p);
    assert.notEqual(refreshed.weaponRevision, order.revision);
    assert.equal(refreshed.weapons.length, 1);
    const purchases = s.env.DB.raw.prepare("SELECT amount FROM movements WHERE reason='weapon_purchase'").all();
    assert.equal(purchases.length, 1);
    assert.equal(before.credits + purchases[0].amount, refreshed.credits);
    assert.equal((await s.ask(p, '/weapon', order)).body.code, 'weapon_revision');
    await s.enter(p, s.key);
    const field = { design: 1, level: 1, loaded: 3 };
    await s.ok(p, [], { weapons: [field] });
    await s.ok(p, [], { close: true });
    const legacy = (await s.enter(p, s.key)).body.profile;
    assert.deepEqual(legacy.weapons, [...refreshed.weapons, { ...field, carried: true }]);
    await s.ok(p, [], { weapons: [], close: true });
    const after = await s.me(p);
    assert.deepEqual(after.weapons, refreshed.weapons);
    assert.equal(after.credits, refreshed.credits);
    check(s.env.DB);
});

test('burn clears weapon research and weapons while preserving today’s mythical stock', async () => {
    const s = await service();
    const p = await ready(s, 'ArsenalBurn', 500_000);
    await s.ok(p, [{ t: 'file_take' }, { t: 'file_home' }], { close: true });
    const post = async (action, design, level) => {
        const state = await s.me(p);
        return s.ask(p, '/weapon', { action, design, level, revision: state.weaponRevision });
    };
    assert.equal((await post('buy', 12, 0)).status, 200);
    assert.equal((await post('research', 12, 1)).status, 200);
    assert.equal((await s.ask(p, '/burn', { number: 1 })).status, 200);
    const burned = await s.me(p);
    assert.equal(burned.weapons.length, 0);
    assert.deepEqual(burned.weaponResearch, Array(13).fill(0));
    assert.deepEqual(burned.mythicSoldOut, [false, true]);
    const sameDay = await s.ask(p, '/weapon', { action: 'buy', design: 12, level: 0, revision: burned.weaponRevision });
    assert.equal(sameDay.body.code, 'weapon_sold_out');
    s.env.clock += 86400;
    assert.deepEqual((await s.me(p)).mythicSoldOut, [false, false]);
});

test('counts prove their charges once', async () => {
    const s = await service();
    const p = await s.player('Conta');
    await s.enter(p, s.key);
    await s.ok(p, [{ t: 'count', what: 'houses', n: 9 }]);
    assert.deepEqual((await s.me(p)).charges, {});
    await s.ok(p, [{ t: 'count', what: 'houses', n: 1 }, { t: 'charge', charge: rules.COUNTED.houses[0] }]);
    const me = await s.me(p);
    assert.deepEqual(Object.keys(me.charges), [String(rules.COUNTED.houses[0])]);
    assert.equal(me.fame, 500);
    await s.ok(p, [{ t: 'trust', who: 'ksum', done: true }, { t: 'trust', who: 'ksum', done: false }, { t: 'trust', who: 'ksum', done: false }]);
    assert.equal((await s.me(p)).trust.ksum, 0);
});

test('burning: what stays, what goes, and the next file', async () => {
    const s = await service();
    const p = await ready(s, 'Queima');
    await s.ok(p, [{ t: 'sale', amount: 2_000_000 }, { t: 'trust', who: 'ksum', done: true }], { carried: [{ k: 65, n: 3 }, { k: 9, n: 1 }], kit: '0,4,1,2,130,3,2,55,0,0,3', close: true });
    assert.equal((await s.ask(p, '/move', { from: 'carried', to: 'house', items: [{ k: 65, n: 1 }] })).status, 200);
    assert.equal((await s.ask(p, '/move', { from: 'carried', to: 'safe', items: [{ k: 65, n: 1 }] })).status, 200);
    assert.equal((await s.ask(p, '/burn', { number: 1 })).body.code, 'file_state', 'not before the theft');
    s.env.DB.raw.prepare('UPDATE profiles SET doc=json_set(doc,\'$.housePhase\',2) WHERE player_id=?').run(p.id);
    await s.enter(p, s.key);
    await s.ok(p, [{ t: 'file_take' }]);
    assert.equal((await s.ask(p, '/burn', { number: 1 })).body.code, 'in_match');
    await s.ok(p, [{ t: 'file_home' }], { close: true });
    assert.equal((await s.ask(p, '/move', { from: 'safe', to: 'carried', items: [{ k: 65, n: 1 }] })).body.code, 'house_locked');
    const before = await s.me(p);
    const both = await Promise.all([s.ask(p, '/burn', { number: 1 }), s.ask(p, '/burn', { number: 1 })]);
    assert.deepEqual(both.map(r => r.status).sort(), [200, 409], 'two presses burn one file');
    const after = await s.me(p);
    assert.deepEqual([after.credits, after.sold, after.heat, after.charges, after.trust, after.carried, after.house, after.safe], [0, 0, 0, {}, {}, [], [], []]);
    assert.deepEqual([after.number, after.fame, after.housePhase, after.theme, after.marks], [2, before.fame, 2, '', []]);
    assert.equal(after.kit, '0,4,1,2', 'the equipment goes and the history stays');
    assert.deepEqual(Object.keys(after.shelf), ['3']);
    assert.equal(after.shelf[3].file, 1);
    assert.equal(after.rentFreeUntil, s.env.clock + rules.RENT_FREE_SECONDS);
    assert.equal(after.file.state, 'station');
    // The second file waits for its theme, gives its mark, and an object kept before cannot be chosen again.
    assert.equal(after.choosing, true);
    assert.equal((await s.ask(p, '/theme', { theme: 'lone', number: 2 })).body.code, 'unknown_theme');
    assert.equal((await s.ask(p, '/theme', { theme: 'ghost', number: 1 })).body.code, 'already_burned');
    const chosen = await Promise.all(['ghost', 'ghost', 'driver'].map(theme => s.ask(p, '/theme', { theme, number: 2 })));
    assert.ok([200, 409].includes(chosen[0].status) && chosen[0].status === chosen[1].status && chosen[2].status !== chosen[0].status, 'one theme for each file');
    s.env.DB.raw.prepare('UPDATE profiles SET doc=json_set(doc,\'$.theme\',\'ghost\') WHERE player_id=?').run(p.id);
    await s.enter(p, s.key);
    await s.ok(p, [...allCharges, { t: 'trophy', trophy: 5 }]);
    assert.deepEqual(Object.keys((await s.me(p)).charges).length, 16, 'the common first sheet is not in this file');
    assert.equal((await s.ask(p, '/plan', { keep: 5 })).body.code, 'file_incomplete');
    await s.ok(p, themed('ghost'));
    assert.equal((await s.ask(p, '/plan', { keep: 3 })).body.code, 'cannot_keep');
    assert.equal((await s.ask(p, '/plan', { keep: 5 })).status, 200);
    await s.ok(p, [{ t: 'file_take' }, { t: 'file_home' }], { close: true });
    const last = (await s.ask(p, '/burn', { number: 2 })).body;
    assert.deepEqual([last.number, last.marks, last.theme, Object.keys(last.shelf)], [3, ['ghost'], '', ['3', '5']]);
    check(s.env.DB);
});

test('the theme decides which charges count, and five cars are counted night after night', async () => {
    const s = await service();
    const p = await s.player('Roda');
    await s.enter(p, s.key);
    await s.ok(p, [...themed('driver'), { t: 'getaway', car: 7 }]);
    assert.deepEqual([(await s.me(p)).charges, (await s.me(p)).cars, (await s.me(p)).choosing], [{}, [], false], 'the first file has no theme');
    s.env.DB.raw.prepare('UPDATE profiles SET number=2 WHERE player_id=?').run(p.id);
    await s.ok(p, [...allCharges.slice(0, 8), ...themed('ghost'), { t: 'count', what: 'alarms', n: 10 }]);
    assert.deepEqual([(await s.me(p)).charges, (await s.me(p)).choosing], [{}, true], 'the first sheet waits for the theme');
    const mine = (await s.ask(p, '/theme', { theme: 'driver', number: 2 })).body;
    assert.deepEqual([mine.theme, mine.choosing, mine.holding], ['driver', false, []]);
    await s.ok(p, [...allCharges.slice(0, 8), ...themed('ghost')]);
    assert.deepEqual((await s.me(p)).charges, {});
    for (const car of [7, 8, 8, 9, 10]) await s.ok(p, [{ t: 'getaway', car }]);
    assert.deepEqual((await s.me(p)).charges, {});
    await s.ok(p, [{ t: 'getaway', car: 11 }]);
    assert.deepEqual(Object.keys((await s.me(p)).charges), ['3']);
    assert.equal((await s.save(p, [{ t: 'charge', charge: 40 }])).status, 400);
    check(s.env.DB);
});

test('leaving, dying servers and arrest return the file and unlock the house', async () => {
    const s = await service();
    const p = await ready(s, 'Preso');
    const state = async () => { const me = await s.me(p); return [me.file.state, me.houseLocked]; };
    await s.ok(p, [{ t: 'file_take' }]);
    assert.deepEqual(await state(), ['carried', true]);
    await s.ok(p, [{ t: 'file_police', arrested: true }]);
    assert.deepEqual(await state(), ['station', false]);
    await s.ok(p, [{ t: 'file_take' }], { close: true });
    assert.deepEqual(await state(), ['station', false]);
    await s.enter(p, s.key);
    await s.ok(p, [{ t: 'file_take' }]);
    s.env.clock += rules.VISIT_SECONDS;
    assert.deepEqual(await state(), ['station', false]);
});

test('a lost file: ransom with a limit, half leaves the game, then it can burn', async () => {
    const s = await service();
    const a = await ready(s, 'Dono', 100_000), b = await s.player('Rival'), c = await s.player('Outro');
    await s.enter(b, s.key); await s.enter(c, s.key);
    await s.ok(a, [{ t: 'file_take' }]);
    assert.deepEqual((await s.save(b, [{ t: 'file_pick', owner: a.id }])).body.ignored, [a.id], 'nobody takes it from the hands');
    await s.ok(a, [{ t: 'file_drop' }]);
    // Two people grab it at once.
    const grabs = await Promise.all([b, c].map(p => s.save(p, [{ t: 'file_pick', owner: a.id }])));
    assert.deepEqual(grabs.map(r => r.body.ignored.length).sort(), [0, 1], 'only one gets it');
    const [holder, loser] = grabs[0].body.ignored.length ? [c, b] : [b, c];
    assert.equal((await s.me(a)).houseLocked, false);
    assert.equal((await s.me(holder)).holding[0].most, 25_000);
    assert.equal((await s.ask(loser, '/ransom', { owner: a.id, price: 10 })).body.code, 'file_state');
    assert.equal((await s.ask(holder, '/ransom', { owner: a.id, price: 25_001 })).body.code, 'price_cap');
    assert.equal((await s.ask(holder, '/ransom', { owner: a.id, price: 20_001 })).status, 200);
    assert.equal((await s.ask(a, '/ransom/pay', { price: 20_001 })).body.code, 'in_match', 'the match still shows the old balance');
    await s.save(a, [], { close: true });
    assert.equal((await s.ask(a, '/ransom/pay', { price: 1 })).body.code, 'price_changed');
    // Five payments the holder has not seen yet.
    const { doc } = await s.env.DB.prepare('SELECT doc FROM profiles WHERE player_id=?').bind(holder.id).first();
    const old = [1, 2, 3, 4, 5].map(id => ({ id, alias: 'Antigo', amount: id * 10 }));
    await s.env.DB.prepare('UPDATE profiles SET doc=? WHERE player_id=?').bind(JSON.stringify({ ...JSON.parse(doc), paid: old, payments: 5 }), holder.id).run();
    const paid = await Promise.all([1, 2].map(() => s.ask(a, '/ransom/pay', { price: 20_001 })));
    assert.deepEqual(paid.map(r => r.status).sort(), [200, 409], 'paid once');
    const me = await s.me(a);
    assert.deepEqual([me.credits, me.file.state, me.houseLocked], [79_999, 'home', true]);
    const gain = (await s.me(holder));
    assert.deepEqual([gain.credits, gain.holding], [10_000, []]);
    assert.deepEqual(gain.paid, [{ id: 2, alias: '', amount: 30 }, ...old.slice(2), { id: 6, alias: 'Dono', amount: 10_000 }], 'no money goes unannounced');
    assert.deepEqual((await s.ask(holder, '/ransom/seen', { last: 5 })).body.paid.map(one => one.id), [6], 'the one that arrived meanwhile stays');
    assert.equal((await s.ask(holder, '/ransom/seen', {})).status, 400);
    assert.equal((await s.ask(holder, '/ransom/seen', { last: 0 })).status, 400);
    assert.deepEqual((await s.ask(holder, '/ransom/seen', { last: 6 })).body.paid, []);
    assert.equal((await s.ask(a, '/burn', { number: 1 })).status, 200);
    check(s.env.DB);
});

test('a lost file goes back after a day, however many hands it passes', async () => {
    const s = await service();
    const a = await ready(s, 'Dona', 1000), b = await s.player('Mao1'), c = await s.player('Mao2');
    await s.enter(b, s.key); await s.enter(c, s.key);
    await s.ok(a, [{ t: 'file_take' }, { t: 'file_drop' }]);
    const lost = s.env.clock;
    await s.ok(b, [{ t: 'file_pick', owner: a.id }]);
    s.env.clock += 80_000;
    await s.ok(b, [{ t: 'file_drop', owner: a.id }]);
    await s.ok(c, [{ t: 'file_pick', owner: a.id }]);
    assert.equal((await s.me(a)).file.until, lost + rules.LOST_SECONDS);
    s.env.clock = lost + rules.LOST_SECONDS;
    assert.equal((await s.me(a)).file.state, 'station');
    assert.deepEqual((await s.me(c)).holding, []);
    const lateReward = (await s.save(c, [{ t: 'file_police', owner: a.id }, { t: 'reward', amount: 7, reason: 'test' }])).body;
    assert.deepEqual([lateReward.ignored, lateReward.players[0].credits], [[a.id], 7], 'no reward after that, and the rest counts');
    // Left on the ground, and handed in.
    await s.enter(a, s.key);
    await s.ok(a, [{ t: 'file_take' }, { t: 'file_drop' }]);
    s.env.clock += rules.GROUND_SECONDS;
    assert.equal((await s.me(a)).file.state, 'station');
    await s.enter(a, s.key); await s.enter(b, s.key);
    await s.ok(a, [{ t: 'file_take' }, { t: 'file_drop' }]);
    assert.equal((await s.ok(b, [{ t: 'file_pick', owner: a.id }, { t: 'file_police', owner: a.id }])).credits, rules.POLICE_REWARD);
    check(s.env.DB);
});

test('a refusal says whose entry it was, and the rest can go again', async () => {
    const s = await service();
    const a = await s.player('Gasta'), b = await s.player('Ganha');
    await s.enter(a, s.key); await s.enter(b, s.key);
    const spend = await s.save(a, [{ t: 'spend', amount: 5, reason: 'city' }]);
    assert.deepEqual([spend.body.code, spend.body.ended], ['no_credits', [a.id]]);
    assert.equal((await s.ok(b, [{ t: 'reward', amount: 5, reason: 'city' }])).credits, 5);
    check(s.env.DB);
});

test('a file that disappears returns at once, and the object chosen at the fire is the one that stays', async () => {
    const s = await service();
    const a = await ready(s, 'Fogo');
    await s.ok(a, [{ t: 'trophy', trophy: 5 }, { t: 'file_take' }, { t: 'file_drop' }, { t: 'file_lost', owner: a.id }]);
    assert.equal((await s.me(a)).file.state, 'station');
    await s.ok(a, [{ t: 'file_take' }, { t: 'file_home' }], { close: true });
    assert.equal((await s.ask(a, '/burn', { number: 1, keep: 9 })).body.code, 'cannot_keep');
    assert.equal((await s.ask(a, '/burn', { number: 1, keep: 5 })).status, 200);
    assert.deepEqual(Object.keys((await s.me(a)).shelf), ['5']);
    check(s.env.DB);
});

test('moving items never creates any', async () => {
    const s = await service();
    const p = await s.player('Muda');
    await s.enter(p, s.key);
    await s.ok(p, [], { carried: [{ k: 7, n: 5 }] });
    assert.equal((await s.ask(p, '/move', { from: 'carried', to: 'house', items: [{ k: 7, n: 1 }] })).body.code, 'in_match');
    await s.ok(p, [], { close: true });
    const all = await Promise.all(Array.from({ length: 8 }, () => s.ask(p, '/move', { from: 'carried', to: 'house', items: [{ k: 7, n: 1 }] })));
    assert.equal(all.filter(r => r.status === 200).length, 5);
    assert.deepEqual([(await s.me(p)).carried, (await s.me(p)).house], [[], [{ k: 7, n: 5 }]]);
    for (const bad of [[{ k: 7, n: -1 }], [{ k: 7, n: 0.5 }], [{ k: 7, n: 3 }, { k: 7, n: 3 }], 'x']) {
        assert.ok((await s.ask(p, '/move', { from: 'house', to: 'safe', items: bad })).status >= 400);
    }
});

test('the real service killed in the middle of saves loses nothing it confirmed', { timeout: 60_000 }, async t => {
    const data = mkdtempSync(join(tmpdir(), 'pryors-progress-'));
    const port = 20_000 + Math.floor(Math.random() * 20_000);
    const start = async () => {
        const child = spawn(process.execPath, [join(root, 'Services/Guilds/local/server.mjs'), '--port', port, '--data', data], { stdio: ['ignore', 'pipe', 'inherit'] });
        await new Promise((ready, failed) => {
            child.stdout.on('data', d => /guild service on/.test(d) && ready());
            child.once('exit', () => failed(new Error('the service did not start')));
        });
        return child;
    };
    const kill = child => new Promise(done => { child.once('exit', done); child.kill('SIGKILL'); });
    let child = await start();
    try {
        const s = client(async (method, path, body, authorization) => {
            const r = await fetch(`http://127.0.0.1:${port}${path}`, { method, headers: authorization ? { authorization } : {}, body: body ? JSON.stringify(body) : undefined });
            return { status: r.status, body: await r.json() };
        });
        const DB = openD1(join(data, 'guilds.sqlite'));
        const key = await rules.addMatchServer({ DB }, 'real', 1);
        DB.close();
        const [a, b] = [await s.player('Primeiro'), await s.player('Segundo')];
        await s.enter(a, key); await s.enter(b, key);
        // One watch goes back and forth. Each message is sent again until it is confirmed, as a match server would.
        let watch = true, cut = 0, kept = 0;
        const rounds = 120, kills = new Set([25, 60, 95]);
        for (let i = 1; i <= rounds; ++i) {
            watch = !watch;
            const players = [s.entry(a, { events: [{ t: 'sale', amount: 10 }], carried: watch ? [{ k: 65, n: 1 }] : [] }),
                s.entry(b, { events: [{ t: 'reward', amount: 1, reason: 'test' }], carried: watch ? [] : [{ k: 65, n: 1 }] })];
            const send = () => s.saveAll(key, players, 'round-' + String(i).padStart(4, '0'));
            const first = send().catch(() => null);
            if (kills.has(i)) { await new Promise(r => setTimeout(r, i % 3)); await kill(child); child = await start(); }
            let r = await first;
            if (!r) { ++cut; r = await send(); if (r.body.repeated) ++kept; }
            assert.equal(r.status, 200, JSON.stringify(r.body));
        }
        t.diagnostic(`answers cut: ${cut}, already saved: ${kept}`);
        const [x, y] = [await s.me(a), await s.me(b)];
        assert.deepEqual([x.credits, y.credits], [rounds * 10, rounds]);
        assert.equal([...x.carried, ...y.carried].reduce((n, i) => n + i.n, 0), 1, 'still one watch');
        await kill(child);
        const after = openD1(join(data, 'guilds.sqlite'));
        check(after);
        after.close();
    } finally {
        if (child.exitCode === null && child.signalCode === null) await kill(child);
        rmSync(data, { recursive: true, force: true });
    }
});

test('most wanted follows current money across servers, logout and UTC quarter changes', async () => {
    const s = await service();
    s.env.clock = Date.UTC(2026, 11, 31, 23, 59, 50) / 1000;
    const a = await s.player('Ada'), b = await s.player('Alex');
    await s.enter(a, s.key);
    await s.enter(b, s.other);
    assert.deepEqual((await s.me(a)).ranking, []);
    await s.ok(a, [{ t: 'sale', amount: 800 }, ...allCharges]);
    await s.ok(b, [{ t: 'reward', amount: 900, reason: 'job' }]);
    const board = async p => (await s.me(p)).ranking.map(r => [r.alias, r.money]);
    assert.deepEqual(await board(a), [['Alex', 900], ['Ada', 800]]);
    await s.ok(b, [{ t: 'spend', amount: 200, reason: 'shop' }], { close: true });
    assert.deepEqual(await board(b), [['Ada', 800], ['Alex', 700]]);
    assert.deepEqual(await board(a), await board(b));
    s.env.clock += 10;
    assert.deepEqual(await board(a), []);
    await s.ok(a, []);
    assert.deepEqual(await board(b), [['Ada', 800]]);
    await s.enter(b, s.other);
    assert.deepEqual(await board(b), [['Ada', 800], ['Alex', 700]]);
});

test('newspaper returns ten positive wallets, stable ties and only public fields', async () => {
    const s = await service();
    const players = [];
    for (let i = 0; i < 13; i++) {
        const p = await s.player('Reader' + i);
        await s.enter(p, s.key);
        const money = i >= 10 ? 2_000_000_000 : i;
        await s.ok(p, money ? [{ t: 'reward', amount: money, reason: 'job' }] : [], { close: true });
        players.push({ id: p.id, alias: p.alias, tag: p.tag, money });
        if (!i) assert.deepEqual((await s.me(p)).ranking, []);
        if (i === 12) {
            players.sort((a,b) => b.money - a.money || (a.id < b.id ? -1 : 1));
            assert.deepEqual((await s.me(p)).ranking, players.slice(0,10).map(({ id, ...row }) => row));
        }
    }
});

test('front page follows the winner and retains only a validated match appearance across logout', async () => {
    const s = await service();
    const a = await s.player('Reader'), b = await s.player('Runner');
    await s.enter(a, s.key);
    await s.enter(b, s.other);
    const raven = [1, ...Array(38).fill(0)], hush = Array(21).fill(0);
    await s.ok(a, [{ t: 'sale', amount: 800 }], { street: raven, close: true });
    assert.deepEqual((await s.me(b)).portrait, raven);
    await s.ok(b, [{ t: 'sale', amount: 900 }]);
    assert.equal((await s.me(a)).portrait, null);
    await s.ok(b, [], { street: hush });
    assert.deepEqual((await s.me(a)).portrait, hush);
    for (const street of [[], [1], Array(21).fill(256), [2, ...Array(20).fill(0)]]) {
        assert.equal((await s.save(b, [], { street })).status, 400);
    }
    const page = await s.me(a);
    assert.deepEqual(page.portrait, hush);
    assert.ok(!('street' in page) && page.ranking.every(r => !('portrait' in r)));
    await s.ok(b, [{ t: 'spend', amount: 200, reason: 'shop' }]);
    assert.deepEqual((await s.me(b)).portrait, raven);
});

test('online profiles are restored by identity across separate match visits', async () => {
    const s = await service();
    const a = await s.player('Harbour'), b = await s.player('Bridge');
    for (const [p, amount] of [[a, 11], [b, 22]]) {
        await s.enter(p, s.key);
        await s.ok(p, [{ t: 'reward', amount, reason: 'test' }], { close: true, carried: [{ k: 65, n: 1 }] });
    }
    for (const [p, amount] of [[b, 22], [a, 11]]) {
        const profile = await s.me(p);
        assert.equal(profile.credits, amount);
        const visit = await s.enter(p, s.other);
        assert.equal(visit.body.profile.credits, amount);
        assert.deepEqual(visit.body.profile.carried, profile.carried);
        assert.deepEqual(visit.body.profile.weaponResearch, profile.weaponResearch);
    }
});

test('recovery retires outstanding admission proofs and preserves the current visit', async () => {
    const s = await service(), p = await s.player('Return');
    await s.enter(p, s.key);
    const visit = p.visit;
    for (let i = 0; i < 2; i++) {
        const { ticket } = (await s.send('POST', '/v1/identity/ticket', { challenge }, p.auth)).body;
        const { code } = (await s.send('POST', '/v1/identity/recovery', {}, p.auth)).body;
        const restored = await s.send('POST', '/v1/identity/restore', { code });
        assert.equal(restored.status, 200);
        p.auth = 'Bearer ' + restored.body.secret;
        const previous = await s.send('POST', '/v1/match/visits', { ticket, challenge }, 'Match ' + s.key);
        assert.equal(previous.body.code, 'invalid_proof');
        assert.equal((await s.enter(p, s.key)).status, 200);
        assert.equal(p.visit, visit);
    }
});

test('menu ownership starts at successful transfer after visit expiry', async () => {
    const s = await service(), p = await s.player('Storage');
    await s.enter(p, s.key);
    const carried = [{ k: 7, n: 1 }];
    await s.ok(p, [], { carried });
    const move = { from: 'carried', to: 'house', items: carried };
    for (const [path, body] of [['/move', move], ['/burn', { number: 1 }], ['/ransom/pay', { price: 1 }],
        ['/weapon', { action: 'buy', design: 0, level: 0, revision: 'pending' }]]) {
        assert.equal((await s.ask(p, path, body)).body.code, 'in_match');
    }
    s.env.clock += rules.VISIT_SECONDS;
    assert.equal((await s.ask(p, '/move', move)).status, 200);
    assert.equal((await s.save(p, [], { carried })).body.code, 'visit_ended');
    const after = await s.me(p);
    assert.deepEqual([after.carried, after.house], [[], carried]);
});

test('restored snapshot recognises the whole confirmed exchange when its reply is lost', async t => {
    const s = await service();
    const folder = mkdtempSync(join(root, 'output', 'progress-restore-'));
    t.after(() => {
        s.env.DB.close();
        rmSync(folder, { recursive: true, force: true });
    });
    const a = await s.player('Source'), b = await s.player('Target');
    await s.enter(a, s.key);
    await s.enter(b, s.key);
    const item = [{ k: 65, n: 1 }];
    await s.ok(a, [], { carried: item });
    const group = [s.entry(a, { carried: [] }), s.entry(b, { carried: item,
        events: [{ t: 'reward', amount: 12, reason: 'test' }] })];
    const id = 'restore-group';
    assert.equal((await s.saveAll(s.key, group, id)).status, 200);
    const file = join(folder, 'snapshot.sqlite');
    s.env.DB.raw.prepare('VACUUM INTO ?').run(file);
    const restored = openD1(file);
    s.env.DB.close();
    s.env.DB = restored;
    const receipt = await s.saveAll(s.key, group, id);
    assert.equal(receipt.status, 200);
    assert.deepEqual([receipt.body.save, receipt.body.repeated], [id, true]);
    assert.deepEqual(receipt.body.players.map(row => row.player), [a.id, b.id]);
    const [left, right] = await Promise.all([s.me(a), s.me(b)]);
    assert.deepEqual([left.carried, right.carried, left.credits, right.credits], [[], item, 0, 12]);
    check(restored);
});
