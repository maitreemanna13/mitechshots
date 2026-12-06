// MiTechShots feedback API: shared "Was this helpful?" votes, stored in Cloudflare D1.
//
//   GET  /v1/feedback?id=<content id>&vid=<anonymous id>   -> { id, up, down, mine }
//   POST /v1/feedback  { id, vote: 'up'|'down'|null, vid, comment? }   (optional Authorization: Bearer <Clerk session token>)
//                                                           -> { id, up, down, mine }   (vote null removes the vote)
//   GET  /v1/stats                                          -> aggregate counts per content item (no visitor data)
//   GET  /v1/health
//   Readership analytics (views, engaged reads, learning actions): see src/analytics.js
//
// Content ids, types and technologies come from the site's own list (SITE/assets/feedback-ids.json), so unknown ids are
// refused and the type cannot be spoofed. Anonymous ids are stored only as salted hashes. No database credentials reach the
// browser: the page talks to this Worker, and only the Worker has the D1 binding.

import * as A from './analytics.js';

const ID_RE = /^[a-z0-9][a-z0-9-]{0,159}$/;
const VID_RE = /^[A-Za-z0-9_-]{16,64}$/;
const LIMITS = { ip: 30, who: 12 };          // writes per minute
const HDR_JSON = { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' };

let catalog = null, catalogAt = 0, jwks = null, jwksAt = 0;

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    const cors = corsHeaders(req, env);
    if (req.method === 'OPTIONS') return new Response(null, { status: cors ? 204 : 403, headers: cors || {} });
    try {
      if (url.pathname === '/v1/health') return json({ ok: true }, 200, cors);
      if (url.pathname === '/v1/feedback' && req.method === 'GET') return await getCounts(req, url, env, cors);
      if (url.pathname === '/v1/feedback' && req.method === 'POST') return await postVote(req, env, ctx, cors);
      if (url.pathname === '/v1/stats' && req.method === 'GET') return await stats(env, cors);
      if (url.pathname === '/v1/events' && req.method === 'POST') return await A.postEvents(req, env, ctx, cors, H);
      if (url.pathname === '/v1/counts' && req.method === 'GET') return await A.getCounts(url, env, cors, H);
      if (url.pathname === '/v1/trending' && req.method === 'GET') return await A.trending(env, cors, H);
      if (url.pathname === '/v1/admin/report' && req.method === 'GET') return await A.report(req, url, env, cors, H);
      return json({ error: 'not_found' }, 404, cors);
    } catch (e) {
      log('unhandled', { path: url.pathname, method: req.method, err: String((e && e.stack) || e) });
      return json({ error: 'server_error' }, 500, cors);
    }
  },
};

// ------------------------------------------------------------------ helpers
function json(obj, status, cors) {
  return new Response(JSON.stringify(obj), { status, headers: Object.assign({}, HDR_JSON, cors || {}) });
}
function log(at, detail) { console.error(JSON.stringify(Object.assign({ at, t: new Date().toISOString() }, detail))); }
function origins(env) { return (env.ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean); }
function corsHeaders(req, env) {
  const o = req.headers.get('Origin');
  if (!o) return {};                                   // same-origin or server-side callers (no CORS headers needed)
  if (!origins(env).includes(o)) return null;
  return { 'Access-Control-Allow-Origin': o, 'Vary': 'Origin', 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
           'Access-Control-Allow-Headers': 'Content-Type, Authorization', 'Access-Control-Max-Age': '600' };
}
async function sha(s) {
  const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
}
function b64urlBytes(s) {
  s = s.replace(/-/g, '+').replace(/_/g, '/'); while (s.length % 4) s += '=';
  return Uint8Array.from(atob(s), c => c.charCodeAt(0));
}

// the site's list of content ids: { id: [type, technology] }, cached for five minutes
async function loadCatalog(env) {
  if (catalog && Date.now() - catalogAt < 300000) return catalog;
  const r = await fetch(env.SITE.replace(/\/$/, '') + '/assets/feedback-ids.json', { cf: { cacheTtl: 300 } });
  if (!r.ok) throw new Error('catalogue HTTP ' + r.status);
  catalog = await r.json(); catalogAt = Date.now();
  return catalog;
}

// Clerk session token (RS256 JWT) -> user id, or null when absent or invalid (the vote then counts as anonymous)
async function clerkUser(req, env) {
  const h = req.headers.get('Authorization') || '';
  return h.startsWith('Bearer ') ? clerkToken(h.slice(7), env) : null;
}
async function clerkToken(token, env) {
  if (!token || !env.CLERK_ISSUER) return null;
  try {
    const [hb, pb, sb] = token.split('.');
    const head = JSON.parse(new TextDecoder().decode(b64urlBytes(hb)));
    const body = JSON.parse(new TextDecoder().decode(b64urlBytes(pb)));
    if (head.alg !== 'RS256') return null;
    const now = Math.floor(Date.now() / 1000);
    if (body.iss !== env.CLERK_ISSUER || !body.sub || (body.exp && body.exp < now - 30) || (body.nbf && body.nbf > now + 30)) return null;
    if (body.azp && !origins(env).includes(body.azp)) return null;
    if (!jwks || Date.now() - jwksAt > 3600000) {
      const r = await fetch(env.CLERK_JWKS_URL || env.CLERK_ISSUER + '/.well-known/jwks.json', { cf: { cacheTtl: 3600 } });
      jwks = (await r.json()).keys || []; jwksAt = Date.now();
    }
    const jwk = jwks.find(k => k.kid === head.kid);
    if (!jwk) return null;
    const key = await crypto.subtle.importKey('jwk', jwk, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
    const ok = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, b64urlBytes(sb), new TextEncoder().encode(hb + '.' + pb));
    return ok ? String(body.sub).slice(0, 80) : null;
  } catch (e) { return null; }
}

// what the analytics module needs from here
const H = { json, log, sha, ID_RE, VID_RE, loadCatalog, clerkToken };

async function who(req, env, vid) {
  const user = await clerkUser(req, env);
  const anon = vid ? 'a:' + await sha((env.VID_SALT || '') + ':' + vid) : null;
  return { key: user ? 'u:' + user : anon, user, anon };
}

async function counts(env, id, key) {
  const rows = await env.DB.prepare(
    "SELECT COALESCE(SUM(vote = 'up'), 0) AS up, COALESCE(SUM(vote = 'down'), 0) AS down, " +
    "(SELECT vote FROM feedback WHERE content_id = ?1 AND visitor = ?2) AS mine FROM feedback WHERE content_id = ?1"
  ).bind(id, key || '').first();
  return { id, up: rows.up, down: rows.down, mine: rows.mine || null };
}

// fixed one-minute windows; returns false when a limit is exceeded
async function allowed(env, ctx, keys) {
  const win = Math.floor(Date.now() / 60000);
  const res = await env.DB.batch(keys.map(([k]) => env.DB.prepare(
    'INSERT INTO rate (k, win, n) VALUES (?1, ?2, 1) ON CONFLICT (k) DO UPDATE SET n = CASE WHEN win = ?2 THEN n + 1 ELSE 1 END, win = ?2 RETURNING n'
  ).bind(k, win)));
  if (Math.random() < 0.02) ctx.waitUntil(env.DB.prepare('DELETE FROM rate WHERE win < ?1').bind(win - 5).run());
  return res.every((r, i) => r.results[0].n <= keys[i][1]);
}

// ------------------------------------------------------------------ handlers
async function getCounts(req, url, env, cors) {
  if (cors === null) return json({ error: 'origin_not_allowed' }, 403, null);
  const id = url.searchParams.get('id') || '', vid = url.searchParams.get('vid') || '';
  if (!ID_RE.test(id)) return json({ error: 'bad_id' }, 400, cors);
  const w = await who(req, env, VID_RE.test(vid) ? vid : '');
  const c = await counts(env, id, w.key);
  // signed in, but voted earlier while signed out on this browser: show that vote
  if (!c.mine && w.user && w.anon) c.mine = (await counts(env, id, w.anon)).mine;
  return json(c, 200, cors);
}

async function postVote(req, env, ctx, cors) {
  if (cors === null || !req.headers.get('Origin')) return json({ error: 'origin_not_allowed' }, 403, cors || null);
  if (!(req.headers.get('Content-Type') || '').includes('application/json')) return json({ error: 'bad_content_type' }, 415, cors);
  const raw = await req.text();
  if (raw.length > 4000) return json({ error: 'too_large' }, 413, cors);
  let b; try { b = JSON.parse(raw); } catch (e) { return json({ error: 'bad_json' }, 400, cors); }
  const id = String(b.id || ''), vid = String(b.vid || ''), vote = b.vote === null ? null : String(b.vote || '');
  if (!ID_RE.test(id) || !VID_RE.test(vid) || !(vote === null || vote === 'up' || vote === 'down'))
    return json({ error: 'bad_request' }, 400, cors);
  const comment = typeof b.comment === 'string' ? b.comment.replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, 1000) || null : null;

  let cat;
  try { cat = await loadCatalog(env); } catch (e) { log('catalogue', { err: String(e) }); return json({ error: 'unavailable' }, 503, cors); }
  const meta = cat[id];
  if (!meta) return json({ error: 'unknown_id' }, 404, cors);

  const w = await who(req, env, vid);
  const ip = await sha((env.VID_SALT || '') + ':ip:' + (req.headers.get('CF-Connecting-IP') || 'local'));
  if (!(await allowed(env, ctx, [['ip:' + ip, +env.RATE_IP || LIMITS.ip], ['w:' + w.key, +env.RATE_WHO || LIMITS.who]]))) {
    log('rate_limited', { id });
    return json({ error: 'rate_limited' }, 429, Object.assign({ 'Retry-After': '60' }, cors));
  }

  const now = new Date().toISOString();
  const stmts = [];
  // a signed-in vote replaces this browser's earlier anonymous vote, so one person is not counted twice
  if (w.user && w.anon) stmts.push(env.DB.prepare('DELETE FROM feedback WHERE content_id = ?1 AND visitor = ?2').bind(id, w.anon));
  if (vote === null) {
    stmts.push(env.DB.prepare('DELETE FROM feedback WHERE content_id = ?1 AND visitor = ?2').bind(id, w.key));
  } else {
    // one atomic upsert on the (content_id, visitor) unique key: concurrent votes cannot overwrite each other's rows
    stmts.push(env.DB.prepare(
      'INSERT INTO feedback (content_id, content_type, tech, vote, visitor, user_id, comment, created_at, updated_at) ' +
      'VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?8) ' +
      'ON CONFLICT (content_id, visitor) DO UPDATE SET vote = excluded.vote, updated_at = excluded.updated_at, ' +
      'comment = COALESCE(excluded.comment, feedback.comment), user_id = COALESCE(excluded.user_id, feedback.user_id)'
    ).bind(id, meta[0], meta[1] || '', vote, w.key, w.user, comment, now));
  }
  try {
    await env.DB.batch(stmts);                       // one transaction
  } catch (e) {
    log('vote_failed', { id, vote, err: String(e) });
    return json({ error: 'write_failed' }, 500, cors);
  }
  return json(await counts(env, id, w.key), 200, cors);
}

async function stats(env, cors) {
  if (cors === null) return json({ error: 'origin_not_allowed' }, 403, null);
  const r = await env.DB.prepare(
    "SELECT content_id AS id, content_type AS type, tech, SUM(vote = 'up') AS up, SUM(vote = 'down') AS down, " +
    'SUM(comment IS NOT NULL) AS comments, MAX(updated_at) AS last FROM feedback GROUP BY content_id ORDER BY up + down DESC, id'
  ).all();
  return json({ items: r.results, at: new Date().toISOString() }, 200, cors);
}
