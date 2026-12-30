// Cities open for online play. Each match server says it is open and the map of the menu asks for a place.
// The player never sees an address or a list. Rules in Docs/Progress-Server.md.
import { refuse } from './common.js';
import { VISIT_SECONDS } from './progress.js';

export const CITIES = ['portogaia', 'marina'];
// The servers say it every 15 seconds. After three lost ones the city is closed.
export const OPEN_SECONDS = 50;

const count = (n, most) => Number.isInteger(n) && n >= 0 && n <= most;
const text = v => typeof v === 'string' && /^[A-Za-z0-9._-]{1,32}$/.test(v);
function endpoint(value) {
    const match = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3}):(\d{1,5})$/.exec(value);
    return !!match && match.slice(1, 5).every(n => n <= 255) && match[5] >= 1 && match[5] <= 65535;
}

export async function openCity(env, server, body, now) {
    const { city, address, players, room, version } = body;
    if (!CITIES.includes(city) || !endpoint(address) || !count(room, 200) || !room || !count(players, 200) || !text(version)) {
        refuse(400, 'Invalid city.', 'invalid_city');
    }
    await env.DB.prepare(`INSERT INTO open_cities (server_id,city,address,players,room,version,seen) VALUES (?,?,?,?,?,?,?)
        ON CONFLICT(server_id) DO UPDATE SET city=excluded.city,address=excluded.address,players=excluded.players,
        room=excluded.room,version=excluded.version,seen=excluded.seen`)
        .bind(server.id, city, address, players, room, version, now).run();
    return { ok: true };
}

async function eligibleCities(env, player, body, now) {
    const { city, version } = body;
    if (!CITIES.includes(city) || !text(version)) refuse(400, 'Invalid city.', 'invalid_city');
    const { results } = await env.DB.prepare(`SELECT o.*, h.player_id IS NOT NULL AS held
        FROM open_cities o JOIN match_servers m ON m.id=o.server_id
        LEFT JOIN city_holds h ON h.server_id=o.server_id AND h.player_id=?
        WHERE m.revoked=0 AND o.city=? AND o.seen>? ORDER BY held DESC,o.players DESC,o.server_id`).bind(player.id, city, now - OPEN_SECONDS).all();
    // A visit that did not close belongs to its server: only that one lets the player in.
    const visit = await env.DB.prepare('SELECT visit_server AS server FROM profiles WHERE player_id=? AND visit_id IS NOT NULL AND visit_saved>?')
        .bind(player.id, now - VISIT_SECONDS).first();
    let open = results;
    if (visit) {
        open = results.filter(o => o.server_id === visit.server);
        if (!open.length && results.length) refuse(409, 'This player is in another match.', 'in_match');
    }
    if (!open.length) refuse(404, 'No server has this city open.', 'city_closed');
    open = open.filter(o => o.version === version);
    if (!open.length) refuse(409, 'The city has another version.', 'city_version');
    return open;
}

// Preview the same automatic choice as joinCity without holding a seat or revealing an address.
export async function cityStatus(env, player, body, now) {
    const open = await eligibleCities(env, player, body, now);
    const { players, room } = open.find(row => row.held || row.players < row.room) ?? open[0];
    return { players, room };
}

export async function joinCity(env, player, body, now) {
    const open = await eligibleCities(env, player, body, now);
    // The fullest one with a place, so that players meet. The place is held until the server counts again.
    for (const { server_id, address } of open) {
        const [_, held] = await env.DB.batch([
            env.DB.prepare(`INSERT OR IGNORE INTO city_holds (server_id,player_id)
                SELECT server_id,? FROM open_cities WHERE server_id=? AND players<room AND city=? AND version=?
                AND address=? AND seen>? AND server_id IN (SELECT id FROM match_servers WHERE revoked=0)`)
                .bind(player.id, server_id, body.city, body.version, address, now - OPEN_SECONDS),
            env.DB.prepare('SELECT 1 FROM city_holds WHERE server_id=? AND player_id=?').bind(server_id, player.id),
        ]);
        if (held.results.length) return { address };
    }
    refuse(409, 'The city is full.', 'city_full');
}
