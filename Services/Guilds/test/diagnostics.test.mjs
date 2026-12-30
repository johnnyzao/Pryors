import test from 'node:test';
import assert from 'node:assert/strict';
import { diagnostic } from '../local/diagnostics.mjs';

test('diagnostics share only a process reference, elapsed seconds, category and status', () => {
    const a = diagnostic('/v1/guilds/example?name=sample', 200);
    const b = diagnostic('/other/example', 413);
    assert.match(a.run, /^[0-9a-f-]{36}$/);
    assert.ok(Number.isInteger(a.seconds) && b.seconds >= a.seconds);
    assert.deepEqual(a, { run: a.run, seconds: a.seconds, event: 'guilds', status: 200 });
    assert.deepEqual(b, { run: a.run, seconds: b.seconds, event: 'service', status: 413 });
});
