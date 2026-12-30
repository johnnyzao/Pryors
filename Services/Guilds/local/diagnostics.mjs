import { randomUUID } from 'node:crypto';

const run = randomUUID();
const started = performance.now();

export function diagnostic(path, status) {
    const area = /^\/v1\/(match|progress|cities|identity|guilds|squads)(?:\/|$)/.exec(path);
    return {
        run,
        seconds: Math.floor((performance.now() - started) / 1000),
        event: area?.[1] ?? 'service',
        status: Number.isInteger(status) && status >= 100 && status <= 599 ? status : 500,
    };
}
