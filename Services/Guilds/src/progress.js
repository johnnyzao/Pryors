// Online progress: money, police file, heat, stolen file and burning. Rules in Docs/Wipe.md.
//
// Only match servers with a key say what happened in the city (/v1/match/...). Players read their profile and ask for
// the actions of the menu (/v1/progress...), which are checked here. Every write goes through commit().
import { b64url, encoder, fromB64url, json, randomId, readBody, refuse, sha256 } from './common.js';
import { openCity } from './cities.js';

// Example values, for testing.
export const HEAT = [[500_000, 0], [1_500_000, 10], [3_000_000, 20], [Infinity, 35]]; // sold up to, percent kept
export const RANSOM_CAP = 25;       // percent of the owner's credits
export const RANSOM_LOST = 50;      // percent of the ransom that leaves the game
export const POLICE_REWARD = 5000;
export const VISIT_SECONDS = 600;   // without a save, the visit is over
export const LOST_SECONDS = 86400;
export const GROUND_SECONDS = 1800;
export const RENT_FREE_SECONDS = 7 * 86400;
export const THEMES = ['ghost', 'driver'];
// The same as Core/PryorsRecordRules.h and Core/PryorsTrustRules.h.
export const CHARGES = 24, TROPHIES = 12;
// The first sheet of a file with a theme has its own eight charges. In the city they come after the common ones, theme by theme.
export const THEME_CHARGES = 8, THEME_CARS = 5, FIVE_CARS = 35;
export const COUNTED = { houses: [8, 10], alarms: [3, 10], jobs: [17, 10] }; // charge, how many
const FAME_PER_CHARGE = 500, CREDITS_PER_FAME = 100;
const TRUST_STEP = 2, TRUST_LIMIT = 30;
const MOST = 2_000_000_000;
// Purchase and research terms in persisted firearm design order.
const WEAPON_TERMS = [
    [4500, 6000, 14000], [12000, 20000, 45000], [16000, 12000, 28000], [50000, 40000, 90000],
    [18000, 16000, 34000], [14000, 14000, 31000], [4000, 5000, 11000], [28000, 32000, 68000],
    [16000, 24000, 56000], [2500, 4000, 8000], [20000, 15000, 35000], [85000, 65000, 135000],
    [125000, 80000, 170000],
];
const WEAPON_MAGAZINES = [30, 12, 6, 5, 30, 32, 12, 32, 7, 6, 50, 60, 200];
const WEAPON_MAGAZINE_ADDS = [10, 6, 2, 2, 15, 13, 4, 18, 2, 0, 15, 15, 0];
const weaponMagazine = (design, level) => WEAPON_MAGAZINES[design] + (level >= 2 ? WEAPON_MAGAZINE_ADDS[design] : 0);
const weaponPrice = (design, level) => Math.floor(WEAPON_TERMS[design][0] * (100 + 15 * level) / 100);
const dayNumber = now => Math.floor(now / 86400);
const weaponRecord = item => item && whole(item.design, 0, 12) && whole(item.level, 0, 2) &&
    (item.loaded === -1 || whole(item.loaded, 0, weaponMagazine(item.design, item.level))) && typeof item.carried === 'boolean';
function weaponSnapshot(list) {
    if (!Array.isArray(list) || list.length > 45 || list.some(item =>
        !item || !whole(item.design, 0, 12) || !whole(item.level, 0, 2) ||
        !(item.loaded === -1 || whole(item.loaded, 0, weaponMagazine(item.design, item.level))) ||
        (item.carried !== undefined && typeof item.carried !== 'boolean')))
        refuse(400, 'Invalid weapons.', 'invalid_weapons');
    return list.map(({ design, level, loaded }) => ({ design, level, loaded, carried: true }));
}
function carriedWeapons(p) { return p.doc.weapons.filter(item => item.carried); }
function storedWeapons(p) { return p.doc.weapons.filter(item => !item.carried); }
// Six cells per row, two cells per firearm. The kit stores the backpack type in field six.
const packLimit = p => [9, 15, 15, 18, 21, 27][Number(p.doc.kit.split(',')[5])] ?? 9;
function settleWeapons(p) {
    const stored = storedWeapons(p), field = carriedWeapons(p);
    const count = Math.max(Math.min(field.length, packLimit(p)), field.length - (30 - stored.length));
    if (count > 27) refuse(409, 'The weapon pack is full.', 'weapon_pack_full', { ended: [p.player_id] });
    p.doc.weapons = [...field.slice(0, count), ...stored, ...field.slice(count).map(item => ({ ...item, carried: false }))];
}
function researchOf(p) {
    if (!Array.isArray(p.doc.weaponResearch) || p.doc.weaponResearch.length !== 13 ||
        !p.doc.weaponResearch.every(n => whole(n, 0, 3))) p.doc.weaponResearch = Array(13).fill(0);
    return p.doc.weaponResearch;
}
function stockDays(p) {
    if (!Array.isArray(p.doc.mythicPurchaseDay) || p.doc.mythicPurchaseDay.length !== 2 ||
        !p.doc.mythicPurchaseDay.every(n => Number.isSafeInteger(n) && n >= -1)) p.doc.mythicPurchaseDay = [-1, -1];
    return p.doc.mythicPurchaseDay;
}
function weaponView(p, now) {
    const research = Array.isArray(p.doc.weaponResearch) && p.doc.weaponResearch.length === 13 &&
        p.doc.weaponResearch.every(n => whole(n, 0, 3)) ? p.doc.weaponResearch : Array(13).fill(0);
    const purchases = Array.isArray(p.doc.mythicPurchaseDay) && p.doc.mythicPurchaseDay.length === 2 ? p.doc.mythicPurchaseDay : [-1, -1];
    return {
        weaponRevision: p.stamp,
        weaponResearch: research.map((known, design) => known || p.doc.weapons?.some(item => item.design === design) ? Math.max(known, 1) : 0),
        mythicSoldOut: purchases.map(day => day === dayNumber(now)),
        weapons: Array.isArray(p.doc.weapons) ? p.doc.weapons.map(item => ({ ...item })) : [],
    };
}

const fresh = () => ({
    theme: '', charges: {}, counts: {}, cars: [], trust: {}, shelf: {}, marks: [], paid: [], payments: 0,
    kit: '', carried: [], house: [], safe: [], housePhase: 0, plan: null, lostAt: 0, rentFreeUntil: 0,
    weaponResearch: Array(13).fill(0), mythicPurchaseDay: [-1, -1], weapons: [],
});

// Share kept by the wharf over a whole file. A sale pays the difference, so splitting it saves nothing.
function keptUpTo(sold) {
    let kept = 0, from = 0;
    for (const [to, percent] of HEAT) {
        if (sold <= from) break;
        kept += (Math.min(sold, to) - from) * percent;
        from = to;
    }
    return Math.floor(kept / 100);
}
export const wharfShare = (sold, amount) => keptUpTo(sold + amount) - keptUpTo(sold);

// Wallet of the match without the credits, as FBase::Encode writes it: credits, hauls, arrests, deliveries, equipment...
const validKit = kit => typeof kit === 'string' && /^0(,\d{1,20}){3}((,\d{1,20}){5,7})?$/.test(kit);
const whole = (value, min, max) => Number.isSafeInteger(value) && value >= min && value <= max;
const today = now => { const d = new Date(now * 1000); return (d.getUTCMonth() + 1) * 100 + d.getUTCDate(); };

// Items are { k: kind, n: how many }, one line per kind.
function items(list) {
    if (!Array.isArray(list) || list.length > 200) refuse(400, 'Invalid items.', 'invalid_items');
    const total = new Map();
    for (const item of list) {
        if (!whole(item?.k, 0, 65535) || !whole(item?.n, 1, 1_000_000)) refuse(400, 'Invalid items.', 'invalid_items');
        total.set(item.k, (total.get(item.k) ?? 0) + item.n);
    }
    return [...total].sort((a, b) => a[0] - b[0]).map(([k, n]) => ({ k, n }));
}

// PryorsStreet::Pack omits trailing fields. Also accept the older HideArm boundary.
const validStreet = bytes => Array.isArray(bytes) && [21, 25, 26, 39].includes(bytes.length) &&
    bytes[0] <= 1 && bytes.every(n => whole(n, 0, 255));

const visiting = (p, now) => !!p.visit_id && p.visit_saved + VISIT_SECONDS > now;

function toStation(p) {
    Object.assign(p, { file_state: 'station', file_holder: null, file_price: 0, file_until: 0 });
    p.doc.lostAt = 0;
}
// What time alone changed since the last write.
function settle(p, now, inVisit = visiting(p, now)) {
    if (p.file_until && p.file_until <= now) toStation(p);
    if (p.file_state === 'carried' && !inVisit) toStation(p);
}
const houseLocked = p => p.file_state === 'carried' || p.file_state === 'home';

async function load(env, id) {
    const read = () => env.DB.prepare('SELECT * FROM profiles WHERE player_id=?').bind(id).first();
    let row = await read();
    if (!row) {
        await env.DB.prepare('INSERT OR IGNORE INTO profiles (player_id,doc,stamp) SELECT id,?,? FROM players WHERE id=?')
            .bind(JSON.stringify(fresh()), randomId('s'), id).run();
        row = await read();
        if (!row) refuse(404, 'That player is not known.', 'player_unknown');
    }
    return { ...row, doc: { ...fresh(), ...JSON.parse(row.doc) }, moves: [] };
}

function pay(p, amount, reason, kept = 0) {
    if (p.credits + amount < 0) refuse(409, 'Not enough credits.', 'no_credits');
    // The game has the same limit. What does not fit is lost.
    const real = Math.min(amount, MOST - p.credits);
    p.credits += real;
    p.moves.push({ amount: real, kept, balance: p.credits, reason });
}

const guard = (env, condition, ...params) =>
    env.DB.prepare(`INSERT INTO guard (ok) SELECT EXISTS (${condition})`).bind(...params);

// Writes everything or nothing. work() runs again from a new reading when somebody else wrote first.
async function commit(env, now, source, work) {
    for (let attempt = 0; attempt < 8; ++attempt) {
        const seen = new Map();
        const get = async id => {
            if (!seen.has(id)) seen.set(id, await load(env, id));
            return seen.get(id);
        };
        const { result, extra = [], done } = await work(get);
        if (done) return result;
        const statements = [...extra];
        for (const p of seen.values()) {
            const oldStamp = p.stamp;
            const stamp = randomId('s');
            p.stamp = stamp;
            statements.push(
                env.DB.prepare(`UPDATE profiles SET credits=?,sold=?,fame=?,number=?,doc=?,file_state=?,file_holder=?,file_price=?,
                    file_until=?,visit_id=?,visit_server=?,visit_seq=?,visit_saved=?,stamp=? WHERE player_id=? AND stamp=?`)
                    .bind(p.credits, p.sold, p.fame, p.number, JSON.stringify(p.doc), p.file_state, p.file_holder, p.file_price,
                        p.file_until, p.visit_id, p.visit_server, p.visit_seq, p.visit_saved, stamp, p.player_id, oldStamp),
                guard(env, 'SELECT 1 FROM profiles WHERE player_id=? AND stamp=?', p.player_id, stamp),
                ...p.moves.map(m => env.DB.prepare('INSERT INTO movements (player_id,amount,kept,balance,reason,source,at) VALUES (?,?,?,?,?,?,?)')
                    .bind(p.player_id, m.amount, m.kept, m.balance, m.reason, source, now)));
        }
        statements.push(env.DB.prepare('DELETE FROM guard'));
        try {
            await env.DB.batch(statements);
            return typeof result === 'function' ? result() : result;
        } catch (error) {
            if (!/constraint/i.test(String(error?.message))) throw error;
        }
    }
    refuse(503, 'The service is busy. Try again.', 'busy');
}

function view(p, now) {
    const { plan, lostAt, street, mythicPurchaseDay, weaponResearch, weapons, ...doc } = p.doc;
    return {
        credits: p.credits, sold: p.sold, fame: p.fame, number: p.number, ...doc, plan,
        ...weaponView(p, now),
        heat: HEAT.find(([to]) => p.sold < to)[1],
        file: { state: p.file_state, price: p.file_price, until: p.file_until },
        houseLocked: houseLocked(p), visiting: visiting(p, now), choosing: choosing(p), now,
    };
}

// ---- What happened in the city -------------------------------------------------------------------------------------

// From the second file on, the first sheet waits for the theme.
const choosing = p => p.number > 1 && !p.doc.theme && !Object.keys(p.doc.charges).some(place => place < THEME_CHARGES);

// Place of a charge in this file, or -1 when it belongs to another theme.
function placeOf(p, charge) {
    if (charge < THEME_CHARGES) return p.doc.theme || choosing(p) ? -1 : charge;
    if (charge < CHARGES) return charge;
    return p.doc.theme && p.doc.theme === THEMES[Math.floor((charge - CHARGES) / THEME_CHARGES)] ? (charge - CHARGES) % THEME_CHARGES : -1;
}
function prove(p, proven, now) {
    const charge = placeOf(p, proven);
    if (charge < 0 || p.doc.charges[charge]) return;
    p.doc.charges[charge] = today(now);
    p.fame += FAME_PER_CHARGE;
}
const canKeep = (p, trophy) => !!p.doc.shelf[trophy] && !p.doc.shelf[trophy].file;
const complete = p => Object.keys(p.doc.charges).length === CHARGES;

const events = {
    sale(p, { amount }) {
        if (!whole(amount, 1, MOST)) refuse(400, 'Invalid amount.');
        const kept = wharfShare(p.sold, amount);
        p.fame += Math.floor((p.sold + amount) / CREDITS_PER_FAME) - Math.floor(p.sold / CREDITS_PER_FAME);
        p.sold += amount;
        pay(p, amount - kept, 'sale', kept);
    },
    reward(p, { amount, reason }) {
        if (!whole(amount, 1, MOST) || !validReason(reason)) refuse(400, 'Invalid reward.');
        pay(p, amount, reason);
    },
    spend(p, { amount, reason }) {
        if (!whole(amount, 1, MOST) || !validReason(reason)) refuse(400, 'Invalid purchase.');
        pay(p, -amount, reason);
    },
    charge(p, { charge }, now) {
        if (!whole(charge, 0, CHARGES + THEMES.length * THEME_CHARGES - 1)) refuse(400, 'Invalid charge.');
        prove(p, charge, now);
    },
    count(p, { what, n }, now) {
        if (!['houses', 'alarms', 'jobs', 'heists', 'caught'].includes(what) || !whole(n, 1, 1000)) refuse(400, 'Invalid count.');
        const total = p.doc.counts[what] = (p.doc.counts[what] ?? 0) + n;
        if (COUNTED[what] && total >= COUNTED[what][1]) prove(p, COUNTED[what][0], now);
    },
    // Got away from a robbery at the wheel of this model. The driver's file counts different ones, night after night.
    getaway(p, { car }, now) {
        if (!whole(car, 0, 999)) refuse(400, 'Invalid car.');
        if (p.doc.theme !== 'driver' || p.doc.cars.includes(car) || p.doc.cars.length >= THEME_CARS) return;
        p.doc.cars.push(car);
        if (p.doc.cars.length === THEME_CARS) prove(p, FIVE_CARS, now);
    },
    // Last car driven: model * 16 + colour + 1.
    seen(p, { car }) {
        if (!whole(car, 1, 9999)) refuse(400, 'Invalid car.');
        p.doc.counts.car = car;
    },
    trust(p, { who, done }) {
        if (typeof who !== 'string' || !/^[a-z]{2,16}$/.test(who) || typeof done !== 'boolean') refuse(400, 'Invalid trust.');
        p.doc.trust[who] = Math.min(TRUST_LIMIT, Math.max(0, (p.doc.trust[who] ?? 0) + (done ? TRUST_STEP : -TRUST_STEP)));
    },
    trophy(p, { trophy }, now) {
        if (!whole(trophy, 0, TROPHIES - 1)) refuse(400, 'Invalid object.');
        p.doc.shelf[trophy] ??= { day: today(now), file: 0 };
    },
    // The owner opens the cabinet of the station.
    file_take(p) {
        if (p.file_state !== 'station') refuse(409, 'The file is not at the station.', 'file_state');
        if (!complete(p)) refuse(409, 'The file is not complete.', 'file_incomplete');
        if (!p.doc.plan || !canKeep(p, p.doc.plan.keep)) refuse(409, 'Choose what to keep first.', 'no_plan');
        p.file_state = 'carried';
    },
    // Reached the basement with it.
    file_home(p) {
        if (p.file_state !== 'carried') refuse(409, 'The player does not have the file.', 'file_state');
        p.file_state = 'home';
    },
    // Whoever carried it fell.
    async file_drop(p, { owner }, now, get) {
        const o = await fileOf(p, owner, now, get);
        o.doc.lostAt ||= now;
        Object.assign(o, { file_state: 'ground', file_holder: null, file_price: 0,
            file_until: Math.min(now + GROUND_SECONDS, o.doc.lostAt + LOST_SECONDS) });
    },
    async file_pick(p, { owner }, now, get) {
        const o = await get(owner);
        if (o !== p) settle(o, now);
        if (o.file_state !== 'ground') refuse(409, 'The file is not on the ground.', 'file_state');
        if (o === p) {
            Object.assign(o, { file_state: 'carried', file_until: 0 });
            o.doc.lostAt = 0;
        } else {
            Object.assign(o, { file_state: 'held', file_holder: p.player_id, file_price: 0, file_until: o.doc.lostAt + LOST_SECONDS });
        }
    },
    // Gone from the ground with whatever it was in. Any player of the match can report it.
    async file_lost(p, { owner }, now, get) {
        const o = await get(owner);
        if (o !== p) settle(o, now);
        if (o.file_state !== 'ground') refuse(409, 'The file is not on the ground.', 'file_state');
        toStation(o);
    },
    // Arrested, or handed in. Only somebody else's file gives a reward.
    async file_police(p, { owner, arrested }, now, get) {
        const o = await fileOf(p, owner, now, get);
        toStation(o);
        if (o !== p && !arrested) pay(p, POLICE_REWARD, 'file_reward');
    },
};
const validReason = r => typeof r === 'string' && /^[a-z_]{2,24}$/.test(r);

// The file of "owner", which this player must have.
async function fileOf(p, owner, now, get) {
    const o = owner === undefined ? p : await get(owner);
    if (o !== p) settle(o, now);
    const has = o === p ? o.file_state === 'carried' : o.file_state === 'held' && o.file_holder === p.player_id;
    if (!has) refuse(409, 'The player does not have that file.', 'file_state');
    return o;
}

// ---- Match servers -------------------------------------------------------------------------------------------------

async function matchServer(request, env) {
    const match = /^Match ([A-Za-z0-9_-]{43})$/.exec(request.headers.get('authorization') || '');
    const server = match && await env.DB.prepare('SELECT * FROM match_servers WHERE key_hash=? AND revoked=0').bind(await sha256(match[1])).first();
    if (!server) refuse(401, 'This match server is not known.', 'server_unknown');
    return server;
}

// The proof of identity that the guild service gave the player for the challenge of this connection.
async function provenPlayer(env, ticket, challenge, now) {
    const wrong = () => refuse(401, 'Invalid proof of identity.', 'invalid_proof');
    if (typeof ticket !== 'string' || typeof challenge !== 'string' || !/^[a-fA-F0-9]{32}$/.test(challenge)) wrong();
    const [body, signature, more] = ticket.split('.');
    if (!body || !signature || more !== undefined) wrong();
    let proof;
    try {
        const { kty, crv, x } = JSON.parse(env.SIGNING_KEY);
        const key = await crypto.subtle.importKey('jwk', { kty, crv, x }, { name: 'Ed25519' }, false, ['verify']);
        if (await crypto.subtle.verify({ name: 'Ed25519' }, key, fromB64url(signature), encoder.encode(body))) {
            proof = JSON.parse(new TextDecoder().decode(fromB64url(body)));
        }
    } catch { /* refused below */ }
    if (proof?.v !== 2 || proof.c !== challenge || !(proof.e > now)) wrong();
    return proof.id;
}

export async function matchRoute(request, env, path, now) {
    const server = await matchServer(request, env);
    const body = await readBody(request, 262144);
    if (request.method === 'POST' && path === '/v1/match/visits') return json(200, await openVisit(env, server, body, now));
    if (request.method === 'POST' && path === '/v1/match/save') return json(200, await save(env, server, body, now));
    if (request.method === 'POST' && path === '/v1/match/city') return json(200, await openCity(env, server, body, now));
    refuse(404, 'Unknown request.');
}

async function openVisit(env, server, body, now) {
    const id = await provenPlayer(env, body.ticket, body.challenge, now);
    return commit(env, now, 'visit', async get => {
        const p = await get(id);
        if (visiting(p, now) && p.visit_server !== server.id) refuse(409, 'This player is in another match.', 'in_match');
        // Back to the same match before the visit ended: it goes on.
        if (!visiting(p, now)) {
            settle(p, now, false);
            if (p.visit_id) settleWeapons(p);
            Object.assign(p, { visit_id: randomId('v', 20), visit_server: server.id, visit_seq: 0 });
        }
        p.visit_saved = now;
        return { result: { visit: p.visit_id, seq: p.visit_seq, player: id, profile: view(p, now) } };
    });
}

// { id, players: [{ visit, seq, player, kit?, carried?, events?, close? }] }
// Players who exchanged items must come in the same message, or an item could exist twice after a crash.
async function save(env, server, body, now) {
    const { id, players } = body;
    if (typeof id !== 'string' || !/^[A-Za-z0-9_-]{8,64}$/.test(id) || !Array.isArray(players) || !players.length || players.length > 32 ||
        players.some(e => !e || typeof e.player !== 'string' || typeof e.visit !== 'string' || !whole(e.seq, 1, MOST) ||
            (e.kit !== undefined && !validKit(e.kit)) || (e.street !== undefined && !validStreet(e.street)) ||
            (e.events !== undefined && (!Array.isArray(e.events) || e.events.length > 200)) ||
            (e.weapons !== undefined && (!Array.isArray(e.weapons) || e.weapons.length > 45 || e.weapons.some(item =>
                !item || !whole(item.design, 0, 12) || !whole(item.level, 0, 2) ||
                !(item.loaded === -1 || whole(item.loaded, 0, weaponMagazine(item.design, item.level))) ||
                (item.carried !== undefined && typeof item.carried !== 'boolean'))))) ||
        new Set(players.map(e => e.player)).size !== players.length) refuse(400, 'Invalid save.');
    const key = server.id + ':' + id;
    const hash = await sha256(JSON.stringify(players));

    return commit(env, now, key, async get => {
        const known = await env.DB.prepare('SELECT hash FROM saves WHERE id=?').bind(key).first();
        if (known && known.hash !== hash) refuse(409, 'This save number was used for something else.', 'save_reused');

        const present = [];
        const gone = [];
        for (const entry of players) {
            const p = await get(entry.player);
            present.push([entry, p]);
            if (p.visit_id !== entry.visit || p.visit_server !== server.id) gone.push(entry.player);
        }
        const result = () => ({ players: present.map(([, p]) => ({ player: p.player_id, credits: p.credits, sold: p.sold,
            file: p.file_state, seq: p.visit_seq, ...weaponView(p, now) })) });
        if (known) return { done: true, result: { ...result(), repeated: true } };
        // The match drops these and sends the rest again, with another number.
        if (gone.length) refuse(409, 'These visits have ended.', 'visit_ended', { ended: gone });

        for (const [entry, p] of present) {
            if (entry.seq <= p.visit_seq) refuse(409, 'A newer save already exists.', 'old_save', { ended: [entry.player] });
            settle(p, now, true);
            p.visit_seq = entry.seq;
            p.visit_saved = now;
            if (entry.street !== undefined) p.doc.street = entry.street;
            if (entry.kit !== undefined) p.doc.kit = entry.kit;
            if (entry.carried !== undefined) p.doc.carried = await blame(entry.player, () => items(entry.carried));
            if (entry.weapons !== undefined) {
                const incoming = await blame(entry.player, () => weaponSnapshot(entry.weapons));
                p.doc.weapons = [...storedWeapons(p), ...incoming];
                for (const item of incoming) p.doc.weaponResearch[item.design] = Math.max(p.doc.weaponResearch[item.design] ?? 0, 1);
            }
        }
        const ignored = [];
        for (const [entry, p] of present) {
            for (const event of entry.events ?? []) await blame(entry.player, async () => {
                if (!event || !Object.hasOwn(events, event.t)) refuse(400, 'Unknown event.');
                if (event.owner !== undefined ? typeof event.owner !== 'string' : event.t === 'file_pick' || event.t === 'file_lost') refuse(400, 'Invalid player.');
                try {
                    await events[event.t](p, event, now, get);
                } catch (error) {
                    // A file whose time ended meanwhile must not cost the player the rest of the save.
                    if (!event.t.startsWith('file_') || !FILE_REFUSALS.includes(error.code)) throw error;
                    ignored.push(event.owner ?? entry.player);
                }
            });
        }
        for (const [entry, p] of present) {
            if (!entry.close) continue;
            if (entry.weapons !== undefined) settleWeapons(p);
            // Leaving with one's own file in the backpack, without reaching the basement, returns it.
            if (p.file_state === 'carried') toStation(p);
            Object.assign(p, { visit_id: null, visit_server: null });
        }
        return { result: () => ({ ...result(), ignored }), extra: [
            env.DB.prepare('INSERT INTO saves (id,hash,at) VALUES (?,?,?)').bind(key, hash, now),
            guard(env, 'SELECT 1 FROM match_servers WHERE id=? AND revoked=0', server.id),
        ] };
    });
}

// Says whose entry was refused, so the match does not send away everybody in the same message.
async function blame(player, work) {
    try {
        return await work();
    } catch (error) {
        if (error.status && !error.more) error.more = { ended: [player] };
        throw error;
    }
}

const FILE_REFUSALS = ['file_state', 'file_incomplete', 'no_plan'];

export async function addMatchServer(env, name, now) {
    const key = b64url(crypto.getRandomValues(new Uint8Array(32)));
    await env.DB.prepare('INSERT INTO match_servers (id,name,key_hash,created_at) VALUES (?,?,?,?)')
        .bind(randomId('m'), name, await sha256(key), now).run();
    return key;
}

// ---- Menu of the player --------------------------------------------------------------------------------------------

const places = ['carried', 'house', 'safe'];

export async function playerRoute(env, method, path, player, body, now) {
    const action = method + ' ' + path.slice('/v1/progress'.length);
    const mine = async get => { const p = await get(player.id); settle(p, now); return p; };

    // Every answer is the whole profile, so the menu always shows what is true now.
    const profile = async () => {
        const p = await load(env, player.id);
        settle(p, now);
        if (p.visit_id && !visiting(p, now)) settleWeapons(p);
        const { results } = await env.DB.prepare(`SELECT p.id AS owner,p.alias,p.tag,f.number,f.file_price AS price,f.file_until AS until,f.credits
            FROM profiles f JOIN players p ON p.id=f.player_id WHERE f.file_holder=? AND f.file_until>? ORDER BY f.file_until,p.id`).bind(player.id, now).all();
        // Keep the last visit timestamp after logout. A new quarter resets eligibility, never wallets.
        const date = new Date(now * 1000);
        const start = Date.UTC(date.getUTCFullYear(), 3 * Math.floor(date.getUTCMonth() / 3), 1) / 1000;
        const { results: ranking } = await env.DB.prepare(`SELECT p.alias, p.tag, f.credits AS money, json_extract(f.doc, '$.street') AS portrait
            FROM profiles f JOIN players p ON p.id=f.player_id
            WHERE f.visit_saved>=? AND f.credits>0 ORDER BY f.credits DESC, f.player_id LIMIT 10`).bind(start).all();
        // The portrait and the winner come from the same database snapshot.
        const portrait = ranking[0]?.portrait ? JSON.parse(ranking[0].portrait) : null;
        for (const row of ranking) delete row.portrait;
        return json(200, { ...view(p, now), ranking, portrait, holding: results.map(({ credits, ...f }) => ({ ...f, most: cap(credits) })) });
    };
    if (action === 'GET ') return profile();
    if (action === 'POST /weapon') {
        const { action: move, design, level, revision, index } = body ?? {};
        if (!['buy', 'research', 'upgrade', 'pack', 'store'].includes(move) || !whole(design, 0, 12) ||
            !whole(level, 0, 2) || typeof revision !== 'string' ||
            (['upgrade', 'pack', 'store'].includes(move) && !whole(index, 0, 74)))
            refuse(400, 'Invalid weapon request.', 'invalid_weapon_request');
        await commit(env, now, 'weapon', async get => {
            const p = await mine(get);
            if (visiting(p, now)) refuse(409, 'Leave the city first.', 'in_match');
            if (revision !== p.stamp) refuse(409, 'Weapon inventory changed. Refresh and try again.', 'weapon_revision');
            // A delayed save from an expired visit cannot overwrite a subsequent menu order.
            if (p.visit_id) {
                settleWeapons(p);
                Object.assign(p, { visit_id: null, visit_server: null });
            }
            p.doc.weapons ??= [];
            p.doc.weaponResearch ??= Array(13).fill(0);
            p.doc.mythicPurchaseDay ??= [-1, -1];
            if (!Array.isArray(p.doc.weapons) || p.doc.weapons.length > 75 ||
                !p.doc.weapons.every(weaponRecord) || !Array.isArray(p.doc.weaponResearch) ||
                p.doc.weaponResearch.length !== 13 || !p.doc.weaponResearch.every(n => whole(n, 0, 3)) ||
                !Array.isArray(p.doc.mythicPurchaseDay) || p.doc.mythicPurchaseDay.length !== 2)
                refuse(409, 'Weapon profile needs repair.', 'weapon_profile_invalid');
            const research = researchOf(p);
            const weaponDay = stockDays(p);
            const weapons = p.doc.weapons;
            if (move === 'buy') {
                if (level && research[design] < level + 1) refuse(409, 'Research this level first.', 'weapon_research_required');
                if (storedWeapons(p).length >= 30) refuse(409, 'Weapon storage is full.', 'weapon_storage_full');
                if (design >= 11 && weaponDay[design - 11] === dayNumber(now)) refuse(409, 'That weapon is sold out today.', 'weapon_sold_out');
                const price = weaponPrice(design, level);
                pay(p, -price, 'weapon_purchase');
                weapons.push({ design, level, loaded: -1, carried: false });
                research[design] = Math.max(research[design], 1);
                if (design >= 11) weaponDay[design - 11] = dayNumber(now);
            } else if (move === 'research') {
                if (level < 1 || research[design] !== level) refuse(409, 'Research is not available yet.', 'weapon_research_order');
                pay(p, -WEAPON_TERMS[design][level], 'weapon_research');
                research[design] = level + 1;
            } else {
                const weapon = weapons[index];
                if (!weapon || weapon.design !== design || (move !== 'upgrade' && weapon.level !== level))
                    refuse(409, 'Weapon inventory changed. Refresh and try again.', 'weapon_revision');
                if (move === 'upgrade') {
                    if (weapon.level >= level || research[design] < level + 1)
                        refuse(409, 'Research this level first.', 'weapon_research_required');
                    pay(p, -(weaponPrice(design, level) - weaponPrice(design, weapon.level)), 'weapon_upgrade');
                    if (weapon.loaded === -1) weapon.loaded = weaponMagazine(design, weapon.level);
                    weapon.level = level;
                } else if (move === 'pack') {
                    if (weapon.carried) refuse(409, 'That weapon is already carried.', 'weapon_already_carried');
                    if (carriedWeapons(p).length >= packLimit(p)) refuse(409, 'The weapon slots are full.', 'weapon_slots_full');
                    weapon.carried = true;
                } else {
                    if (!weapon.carried) refuse(409, 'That weapon is already stored.', 'weapon_already_stored');
                    if (storedWeapons(p).length >= 30) refuse(409, 'Weapon storage is full.', 'weapon_storage_full');
                    weapon.carried = false;
                }
            }
            return {};
        });
        return profile();
    }
    // What stays, chosen when Ksum calls.
    if (action === 'POST /plan') {
        await commit(env, now, 'plan', async get => {
            const p = await mine(get);
            if (p.file_state !== 'station') refuse(409, 'The file has already left the station.', 'file_state');
            if (!complete(p)) refuse(409, 'The file is not complete.', 'file_incomplete');
            if (!whole(body.keep, 0, TROPHIES - 1) || !canKeep(p, body.keep)) refuse(409, 'That object cannot be kept.', 'cannot_keep');
            p.doc.plan = { keep: body.keep };
            return {};
        });
        return profile();
    }
    if (action === 'POST /burn') {
        await commit(env, now, 'burn', async get => {
            const p = await mine(get);
            if (visiting(p, now)) refuse(409, 'Leave the city first.', 'in_match');
            if (p.file_state !== 'home') refuse(409, 'The file is not in the basement.', 'file_state');
            // The page says which file it is burning, so an answer that got lost never burns the next one.
            if (body.number !== p.number) refuse(409, 'That file is already burned.', 'already_burned');
            const { moves, ...copy } = p;
            const extra = [env.DB.prepare('INSERT INTO burned (player_id,number,profile,at) VALUES (?,?,?,?)')
                .bind(p.player_id, p.number, JSON.stringify(copy), now)];
            const old = p.doc;
            const mythicPurchaseDay = [...stockDays(p)];
            // The page asks again. What the player sees at that moment is what stays.
            const keep = body.keep ?? old.plan.keep;
            if (!whole(keep, 0, TROPHIES - 1) || !canKeep(p, keep)) refuse(409, 'That object cannot be kept.', 'cannot_keep');
            const shelf = Object.fromEntries(Object.entries(old.shelf).filter(([, kept]) => kept.file));
            shelf[keep] = { day: old.shelf[keep].day, file: p.number };
            const marks = old.theme && !old.marks.includes(old.theme) ? [...old.marks, old.theme] : old.marks;
            if (p.credits) pay(p, -p.credits, 'burn', p.credits);
            // The equipment goes. The counts of hauls, arrests and deliveries are history and stay.
            p.doc = { ...fresh(), street: old.street, paid: old.paid, payments: old.payments,
                kit: old.kit.split(',').slice(0, 4).join(','), shelf, marks, mythicPurchaseDay,
                housePhase: old.housePhase, rentFreeUntil: now + RENT_FREE_SECONDS };
            p.sold = 0;
            ++p.number;
            toStation(p);
            return { extra };
        });
        return profile();
    }
    // The theme of the new file, once, before its first sheet has anything.
    if (action === 'POST /theme') {
        await commit(env, now, 'theme', async get => {
            const p = await mine(get);
            if (!THEMES.includes(body.theme)) refuse(400, 'Unknown theme.', 'unknown_theme');
            if (body.number !== p.number) refuse(409, 'That file is already burned.', 'already_burned');
            // The same answer again, because the first one got lost.
            if (p.doc.theme === body.theme) return {};
            if (!choosing(p)) refuse(409, 'This file already has its charges.', 'theme_chosen');
            p.doc.theme = body.theme;
            return {};
        });
        return profile();
    }
    // Between the backpack and the house. Nothing is created: the same items change place.
    if (action === 'POST /move') {
        const { from, to } = body;
        if (!places.includes(from) || !places.includes(to) || from === to) refuse(400, 'Invalid place.');
        const moved = items(body.items);
        await commit(env, now, 'move', async get => {
            const p = await mine(get);
            if (visiting(p, now)) refuse(409, 'Leave the city first.', 'in_match');
            if (to === 'carried' && houseLocked(p)) refuse(409, 'The house is locked until the file burns.', 'house_locked');
            const left = new Map(p.doc[from].map(i => [i.k, i.n]));
            for (const { k, n } of moved) {
                if ((left.get(k) ?? 0) < n) refuse(409, 'Those items are not there.', 'items_missing');
                left.set(k, left.get(k) - n);
            }
            p.doc[from] = [...left].filter(([, n]) => n).map(([k, n]) => ({ k, n }));
            p.doc[to] = items([...p.doc[to], ...moved]);
            return {};
        });
        return profile();
    }
    // Whoever holds the file asks a price.
    if (action === 'POST /ransom') {
        await commit(env, now, 'ransom', async get => {
            if (typeof body.owner !== 'string') refuse(400, 'Invalid player.');
            const o = await get(body.owner);
            settle(o, now);
            if (o.file_state !== 'held' || o.file_holder !== player.id) refuse(409, 'You do not have that file.', 'file_state');
            if (!whole(body.price, 1, cap(o.credits))) refuse(409, 'That price is too high.', 'price_cap');
            o.file_price = body.price;
            return {};
        });
        return profile();
    }
    // Whoever asked for the ransom has seen the money, up to that payment. One that arrived meanwhile stays.
    if (action === 'POST /ransom/seen') {
        if (!whole(body.last, 1, MOST)) refuse(400, 'Invalid payment.');
        await commit(env, now, 'ransom', async get => {
            const { doc } = await mine(get);
            doc.paid = doc.paid.filter(one => one.id > body.last);
            return {};
        });
        return profile();
    }
    // The owner pays the price they saw and gets the file in the basement.
    if (action === 'POST /ransom/pay') {
        await commit(env, now, 'ransom', async get => {
            const p = await mine(get);
            if (visiting(p, now)) refuse(409, 'Leave the city first.', 'in_match');
            if (p.file_state !== 'held' || !p.file_price) refuse(409, 'Nobody is asking for a ransom.', 'file_state');
            if (body.price !== p.file_price) refuse(409, 'The price has changed.', 'price_changed');
            const lost = Math.ceil(p.file_price * RANSOM_LOST / 100);
            const holder = await get(p.file_holder);
            pay(p, -p.file_price, 'ransom', lost);
            const gain = p.file_price - lost;
            if (gain) pay(holder, gain, 'ransom');
            const { alias } = await env.DB.prepare('SELECT alias FROM players WHERE id=?').bind(p.player_id).first();
            const id = holder.doc.payments = (holder.doc.payments ?? 0) + 1;
            const paid = holder.doc.paid = [...holder.doc.paid, { id, alias, amount: gain }];
            // The oldest ones become one, so no money goes unannounced.
            if (paid.length > 5) paid.splice(0, 2, { id: paid[1].id, alias: '', amount: paid[0].amount + paid[1].amount });
            toStation(p);
            p.file_state = 'home';
            return {};
        });
        return profile();
    }
    refuse(404, 'Unknown request.');
}
const cap = credits => Math.floor(credits * RANSOM_CAP / 100);
