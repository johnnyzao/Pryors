// Shared by the guild and the progress modules.
export class Refusal extends Error {
    constructor(status, message, code, more) { super(message); Object.assign(this, { status, code, more }); }
}
export const refuse = (status, message, code, more) => { throw new Refusal(status, message, code, more); };

export const encoder = new TextEncoder();
export function b64url(bytes) {
    let text = '';
    for (const b of bytes) text += String.fromCharCode(b);
    return btoa(text).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
export function fromB64url(text) {
    return Uint8Array.from(atob(text.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
}
export function randomId(prefix, length = 12) {
    const alphabet = 'abcdefghijkmnpqrstuvwxyz23456789';
    const bytes = crypto.getRandomValues(new Uint8Array(length));
    return prefix + Array.from(bytes, b => alphabet[b % alphabet.length]).join('');
}
export async function sha256(text) {
    const digest = await crypto.subtle.digest('SHA-256', encoder.encode(text));
    return Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, '0')).join('');
}
export function json(status, body) {
    return new Response(JSON.stringify(body), {
        status,
        headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' },
    });
}
export async function readBody(request, max = 2048) {
    if (request.method !== 'POST' && request.method !== 'PATCH') return {};
    const text = await request.text();
    if (text.length > max) refuse(413, 'Request too large.');
    if (!text) return {};
    let body;
    try { body = JSON.parse(text); } catch { refuse(400, 'Invalid request.'); }
    if (!body || typeof body !== 'object' || Array.isArray(body)) refuse(400, 'Invalid request.');
    return body;
}
