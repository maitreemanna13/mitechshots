// MiTechShots readership analytics: page views, engaged reads and learning actions, stored in the same D1 database as the
// feedback votes. See migrations/0002_analytics.sql for the tables.
//
//   POST /v1/events    text/plain JSON { vid, sid, src: {ref, us, um, uc}, tok?, ev: [{k, c, n?, s?, d?}] }  -> { ok, n }
//                      (text/plain so browsers send it without a CORS preflight, and navigator.sendBeacon can carry it)
//   GET  /v1/counts?ids=a,b,c                    -> { a: {views, reads, likes, bookmarks, quiz_starts, quiz_done}, ... }
//   GET  /v1/trending                            -> { enough, items: [{id, title, url, tech, mins, views, reads}] } (last 7 days)
//   GET  /v1/admin/report?from&to&group&tech&type&id   (Authorization: Bearer <ADMIN_KEY>, or a Clerk admin)
//
// What keeps the counts honest:
//   - every event has a deduplication key (the events primary key): a view or engaged read counts once per page per 30-minute
//     session, a roadmap start once per visitor, other actions once per client event id (so retries never count twice);
//     the counters are only incremented when the event row was actually inserted (changes() = 1, in the same transaction);
//   - content ids, types and technologies come from the site catalogue, never from the browser;
//   - crawlers and automation (user agent), Do Not Track, administrators and unknown origins are not counted;
//   - rate limits: 60 requests a minute per network address, and at most 10 counted views of one page per address per day.

const KINDS = { view: 'views', read: 'reads', share: 'shares', quiz_start: 'quiz_starts', quiz_done: 'quiz_done',
                bookmark: null, unbookmark: null, roadmap: null, resume: null, end: null };
const BOT_RE = /bot|crawl|spider|slurp|mediapartners|headless|lighthouse|pagespeed|gtmetrix|pingdom|uptime|monitor|preview|facebookexternalhit|embedly|whatsapp|telegram|curl|wget|python|axios|node-fetch|okhttp|httpclient|java\/|go-http|libwww|phantom|selenium|puppeteer|playwright/i;
const NONCE_RE = /^[A-Za-z0-9_-]{8,40}$/;
const TREND_TYPES = ['guide', 'post', 'dailyq', 'question', 'roadmap', 'cert', 'challenge'];
const memo = new Map();                       // small per-isolate cache for the public read endpoints

function cached(key, ttl, make) {
  const hit = memo.get(key);
  if (hit && Date.now() - hit.at < (typeof ttl === 'function' ? ttl(hit.v) : ttl)) return Promise.resolve(hit.v);
  return make().then(v => { memo.set(key, { at: Date.now(), v }); if (memo.size > 500) memo.delete(memo.keys().next().value); return v; });
}
function clean(s, n) { return String(s || '').replace(/[^\w.\-]/g, '').slice(0, n).toLowerCase(); }
function device(ua) {
  if (/iPad|Tablet|PlayBook|Silk|Android(?!.*Mobile)/i.test(ua)) return 'tablet';
  if (/Mobi|iPhone|iPod|Android|Windows Phone/i.test(ua)) return 'mobile';
  return 'desktop';
}
// where the session came from: utm_source wins (shared links carry it), then the referrer's host
export function source(ref, utmSource, site) {
  const host = clean(ref, 100).replace(/^www\./, '');
  const us = clean(utmSource, 40);
  if (us) return us === 'linkedin' || us === 'lnkd' ? 'linkedin' : us;
  if (!host) return 'direct';
  if (site && host === site) return 'internal';
  if (/(^|\.)google\.[a-z.]+$/.test(host)) return 'google';
  if (/(^|\.)(linkedin\.com|lnkd\.in)$/.test(host)) return 'linkedin';
  if (/(^|\.)(bing\.com|duckduckgo\.com|yahoo\.[a-z.]+|ecosia\.org|yandex\.[a-z.]+|baidu\.com|search\.brave\.com)$/.test(host)) return 'other-search';
  if (/(^|\.)(t\.co|twitter\.com|x\.com|facebook\.com|instagram\.com|reddit\.com|whatsapp\.com|telegram\.org|youtube\.com|medium\.com)$/.test(host)) return 'social';
  return 'referral';
}

// fixed-window limits: [[key, limit, window ms]] -> true when every one is within its limit
async function limits(env, ctx, rules) {
  if (!rules.length) return [];
  const now = Date.now();
  const res = await env.DB.batch(rules.map(([k, , ms]) => env.DB.prepare(
    'INSERT INTO rate (k, win, n) VALUES (?1, ?2, 1) ON CONFLICT (k) DO UPDATE SET n = CASE WHEN win = ?2 THEN n + 1 ELSE 1 END, win = ?2 RETURNING n'
  ).bind(k, Math.floor(now / ms))));
  if (Math.random() < 0.02) ctx.waitUntil(env.DB.prepare('DELETE FROM rate WHERE win < ?1 AND k NOT LIKE ?2')
    .bind(Math.floor(now / 60000) - 5, 'v:%').run().then(() => env.DB.prepare('DELETE FROM rate WHERE k LIKE ?1 AND win < ?2')
    .bind('v:%', Math.floor(now / 86400000) - 1).run()));
  return res.map((r, i) => r.results[0].n <= rules[i][1]);
}

export async function postEvents(req, env, ctx, cors, h) {
  if (cors === null || !req.headers.get('Origin')) return h.json({ error: 'origin_not_allowed' }, 403, cors || null);
  const raw = await req.text();
  if (raw.length > 8000) return h.json({ error: 'too_large' }, 413, cors);
  let b; try { b = JSON.parse(raw); } catch (e) { return h.json({ error: 'bad_json' }, 400, cors); }
  const ua = req.headers.get('User-Agent') || '';
  // not counted, but answered normally so automated clients get nothing to probe
  if (!ua || BOT_RE.test(ua) || req.headers.get('DNT') === '1' || req.headers.get('Sec-GPC') === '1') return h.json({ ok: true, n: 0 }, 200, cors);
  const vid = String(b.vid || ''), sid = String(b.sid || '');
  const evs = Array.isArray(b.ev) ? b.ev.slice(0, 20) : [];
  if (!h.VID_RE.test(vid) || !h.VID_RE.test(sid) || !evs.length) return h.json({ error: 'bad_request' }, 400, cors);

  let cat;
  try { cat = await h.loadCatalog(env); } catch (e) { h.log('catalogue', { err: String(e) }); return h.json({ error: 'unavailable' }, 503, cors); }
  const user = typeof b.tok === 'string' && b.tok.length < 4000 ? await h.clerkToken(b.tok, env) : null;
  if (user && (env.ADMIN_USERS || '').split(',').map(s => s.trim()).includes(user)) return h.json({ ok: true, n: 0, admin: true }, 200, cors);

  const salt = env.VID_SALT || '';
  const visitor = 'a:' + await h.sha(salt + ':' + vid), session = await h.sha(salt + ':s:' + vid + ':' + sid);
  const ip = await h.sha(salt + ':ip:' + (req.headers.get('CF-Connecting-IP') || 'local'));
  const s = b.src || {};
  const site = (env.SITE || '').replace(/^https?:\/\/(www\.)?/, '').replace(/\/.*$/, '');
  const src = source(s.ref, s.us, site);
  const now = new Date(), ts = now.toISOString(), day = ts.slice(0, 10), dev = device(ua);

  // validate, then decide each event's deduplication key
  const ok = [];
  for (const e of evs) {
    const k = String(e.k || ''), c = String(e.c || '');
    if (!(k in KINDS) || !h.ID_RE.test(c) || !cat[c]) continue;
    const n = String(e.n || '');
    let key;
    if (k === 'view' || k === 'read' || k === 'end') key = `${visitor}|${session}|${c}|${k === 'end' ? 'view' : k}`;
    else if (k === 'roadmap') key = `${visitor}|${c}|roadmap`;
    else if (NONCE_RE.test(n)) key = `${visitor}|${n}`;
    else continue;
    ok.push({ k, c, meta: cat[c], id: (await h.sha(key)).slice(0, 40),
              secs: Math.max(0, Math.min(3600, Math.round(+e.s || 0))), depth: Math.max(0, Math.min(100, Math.round(+e.d || 0))) });
  }
  if (!ok.length) return h.json({ ok: true, n: 0 }, 200, cors);

  const views = [...new Set(ok.filter(e => e.k === 'view').map(e => e.c))];
  const pass = await limits(env, ctx, [['e:' + ip, +env.RATE_EVENTS || 60, 60000], ...views.map(c => ['v:' + ip + ':' + c, +env.RATE_VIEWS || 10, 86400000])]);
  if (!pass[0]) { h.log('rate_limited', { kind: 'events' }); return h.json({ error: 'rate_limited' }, 429, Object.assign({ 'Retry-After': '60' }, cors)); }
  const blocked = new Set(views.filter((c, i) => !pass[i + 1]));

  const DB = env.DB, st = [];
  st.push(DB.prepare('INSERT INTO visitors (visitor, first_day) VALUES (?1, ?2) ON CONFLICT (visitor) DO NOTHING').bind(visitor, day));
  const insert = e => DB.prepare(
    'INSERT INTO events (id, kind, content_id, content_type, tech, day, ts, visitor, session, user_id, source, ref, utm_source, utm_medium, utm_campaign, device, secs, depth) ' +
    'VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13, ?14, ?15, ?16, ?17, ?18) ON CONFLICT (id) DO NOTHING'
  ).bind(e.id, e.k, e.c, e.meta[0], e.meta[1] || '', day, ts, visitor, session, user, src, clean(s.ref, 100).replace(/^www\./, ''),
         clean(s.us, 40), clean(s.um, 40), clean(s.uc, 60), dev, e.secs, e.depth);
  // the counter moves only if the statement just before it inserted (or deleted) a row
  const bump = (c, col, by) => DB.prepare(
    `INSERT INTO totals (content_id, ${col}) SELECT ?1, MAX(?2, 0) WHERE changes() = 1 ` +
    `ON CONFLICT (content_id) DO UPDATE SET ${col} = MAX(0, ${col} + ?2)`).bind(c, by);
  let n = 0;
  for (const e of ok) {
    if (e.k === 'view' && blocked.has(e.c)) continue;
    if (e.k === 'end') {                         // the reader left: keep the longest active time and deepest scroll of that view
      st.push(DB.prepare('UPDATE events SET secs = MAX(secs, ?2), depth = MAX(depth, ?3) WHERE id = ?1').bind(e.id, e.secs, e.depth));
      n++; continue;
    }
    if (e.k === 'bookmark' || e.k === 'unbookmark') {
      st.push(e.k === 'bookmark'
        ? DB.prepare('INSERT INTO marks (content_id, visitor, created_at) VALUES (?1, ?2, ?3) ON CONFLICT DO NOTHING').bind(e.c, visitor, ts)
        : DB.prepare('DELETE FROM marks WHERE content_id = ?1 AND visitor = ?2').bind(e.c, visitor));
      st.push(bump(e.c, 'bookmarks', e.k === 'bookmark' ? 1 : -1));
      st.push(insert(e)); n++; continue;
    }
    st.push(insert(e));
    if (KINDS[e.k]) st.push(bump(e.c, KINDS[e.k], 1));
    n++;
  }
  try {
    await DB.batch(st);                          // one transaction
  } catch (err) {
    h.log('events_failed', { err: String(err), n: ok.length });
    return h.json({ error: 'write_failed' }, 500, cors);
  }
  return h.json({ ok: true, n }, 200, cors);
}

export async function getCounts(url, env, cors, h) {
  if (cors === null) return h.json({ error: 'origin_not_allowed' }, 403, null);
  const ids = [...new Set((url.searchParams.get('ids') || '').split(',').filter(x => h.ID_RE.test(x)))].slice(0, 50);
  if (!ids.length) return h.json({ error: 'bad_ids' }, 400, cors);
  const out = await cached('c:' + ids.join(','), 20000, async () => {
    const q = ids.map((_, i) => '?' + (i + 1)).join(',');
    const [t, f] = await env.DB.batch([
      env.DB.prepare(`SELECT content_id AS id, views, reads, bookmarks, quiz_starts, quiz_done FROM totals WHERE content_id IN (${q})`).bind(...ids),
      env.DB.prepare(`SELECT content_id AS id, SUM(vote = 'up') AS likes FROM feedback WHERE content_id IN (${q}) GROUP BY content_id`).bind(...ids),
    ]);
    const r = {};
    ids.forEach(id => { r[id] = { views: 0, reads: 0, likes: 0, bookmarks: 0, quiz_starts: 0, quiz_done: 0 }; });
    t.results.forEach(x => { Object.assign(r[x.id], { views: x.views, reads: x.reads, bookmarks: x.bookmarks, quiz_starts: x.quiz_starts, quiz_done: x.quiz_done }); });
    f.results.forEach(x => { r[x.id].likes = x.likes; });
    return r;
  });
  return h.json(out, 200, cors);
}

export async function trending(env, cors, h) {
  if (cors === null) return h.json({ error: 'origin_not_allowed' }, 403, null);
  const minViews = +env.TREND_MIN_VIEWS || 3, need = 5;
  // 10 minutes when there is a list; 2 minutes while there is not enough data yet, so it appears soon after there is
  const out = await cached('trending', v => (v.enough ? 600000 : 120000), async () => {
    const since = new Date(Date.now() - 7 * 86400000).toISOString().slice(0, 10);
    const r = await env.DB.prepare(
      `SELECT content_id AS id, SUM(kind = 'view') AS views, SUM(kind = 'read') AS reads FROM events ` +
      `WHERE day >= ?1 AND kind IN ('view', 'read') AND content_type IN (${TREND_TYPES.map(t => `'${t}'`).join(',')}) ` +
      'GROUP BY content_id HAVING views >= ?2 ORDER BY views DESC, reads DESC LIMIT ?3').bind(since, minViews, need).all();
    let cat = {};
    try { cat = await h.loadCatalog(env); } catch (e) {}
    const items = r.results.filter(x => cat[x.id]).map(x => ({ id: x.id, views: x.views, reads: x.reads, type: cat[x.id][0], tech: cat[x.id][1] || '',
      title: cat[x.id][2] || x.id, url: cat[x.id][3] || '', mins: cat[x.id][4] || 0 }));
    return { enough: items.length >= need, items, since, min_views: minViews };
  });
  return h.json(out, 200, cors);
}

// ------------------------------------------------------------------ administrator report
async function isAdmin(req, env, h) {
  const a = req.headers.get('Authorization') || '';
  if (!a.startsWith('Bearer ')) return false;
  const tok = a.slice(7);
  if (env.ADMIN_KEY && env.ADMIN_KEY.length >= 24 && (await h.sha('k:' + tok)) === (await h.sha('k:' + env.ADMIN_KEY))) return true;
  const user = tok.split('.').length === 3 ? await h.clerkToken(tok, env) : null;
  return !!user && (env.ADMIN_USERS || '').split(',').map(s => s.trim()).includes(user);
}

export async function report(req, url, env, cors, h) {
  if (cors === null) return h.json({ error: 'origin_not_allowed' }, 403, null);
  if (!(await isAdmin(req, env, h))) return h.json({ error: 'not_authorised' }, 401, cors);
  const p = url.searchParams, D = /^\d{4}-\d\d-\d\d$/;
  const to = D.test(p.get('to') || '') ? p.get('to') : new Date().toISOString().slice(0, 10);
  const from = D.test(p.get('from') || '') ? p.get('from') : new Date(Date.now() - 29 * 86400000).toISOString().slice(0, 10);
  const group = { day: 'day', week: "date(day, '-' || ((CAST(strftime('%w', day) AS INTEGER) + 6) % 7) || ' days')", month: "substr(day, 1, 7)" }[p.get('group')] || 'day';
  const where = ['day BETWEEN ?1 AND ?2'], args = [from, to], fwhere = ['substr(updated_at, 1, 10) BETWEEN ?1 AND ?2'];
  [['tech', 'tech'], ['type', 'content_type'], ['id', 'content_id']].forEach(([k, col]) => {
    const v = (p.get(k) || '').slice(0, 160);
    if (v) { args.push(v); where.push(`${col} = ?${args.length}`); fwhere.push(`${col} = ?${args.length}`); }
  });
  const W = where.join(' AND '), FW = fwhere.join(' AND ');
  const DB = env.DB, q = sql => DB.prepare(sql).bind(...args);
  const res = await DB.batch([
    q(`SELECT SUM(kind = 'view') AS views, COUNT(DISTINCT CASE WHEN kind = 'view' THEN visitor END) AS visitors,
         COUNT(DISTINCT CASE WHEN kind = 'view' THEN session END) AS sessions, COUNT(DISTINCT user_id) AS accounts,
         SUM(kind = 'read') AS reads, ROUND(AVG(CASE WHEN kind = 'view' AND secs > 0 THEN secs END), 1) AS avg_secs,
         ROUND(AVG(CASE WHEN kind = 'view' AND depth > 0 THEN depth END), 1) AS avg_depth,
         SUM(kind = 'share') AS shares, SUM(kind = 'bookmark') AS bookmarks, SUM(kind = 'unbookmark') AS unbookmarks,
         SUM(kind = 'quiz_start') AS quiz_starts, SUM(kind = 'quiz_done') AS quiz_done, SUM(kind = 'roadmap') AS roadmaps,
         SUM(kind = 'resume') AS resume FROM events WHERE ${W}`),
    q(`SELECT COUNT(DISTINCT e.visitor) AS ret FROM events e JOIN visitors v ON v.visitor = e.visitor
         WHERE ${W.replace(/\b(day|tech|content_type|content_id) /g, 'e.$1 ')} AND e.kind = 'view' AND v.first_day < e.day`),
    q(`SELECT ${group} AS k, SUM(kind = 'view') AS views, SUM(kind = 'read') AS reads,
         COUNT(DISTINCT CASE WHEN kind = 'view' THEN visitor END) AS visitors FROM events WHERE ${W} GROUP BY k ORDER BY k`),
    q(`SELECT content_id AS id, content_type AS type, tech, SUM(kind = 'view') AS views, SUM(kind = 'read') AS reads,
         ROUND(AVG(CASE WHEN kind = 'view' AND secs > 0 THEN secs END), 0) AS avg_secs,
         ROUND(AVG(CASE WHEN kind = 'view' AND depth > 0 THEN depth END), 0) AS avg_depth,
         SUM(kind = 'bookmark') - SUM(kind = 'unbookmark') AS bookmarks, SUM(kind = 'share') AS shares,
         SUM(kind = 'quiz_start') AS quiz_starts, SUM(kind = 'quiz_done') AS quiz_done, SUM(kind = 'roadmap') AS roadmaps,
         SUM(kind = 'resume') AS resume FROM events WHERE ${W} GROUP BY content_id ORDER BY views DESC LIMIT 1000`),
    q(`SELECT content_id AS id, SUM(vote = 'up') AS likes, SUM(vote = 'down') AS dislikes FROM feedback WHERE ${FW} GROUP BY content_id`),
    q(`SELECT tech, SUM(kind = 'view') AS views, SUM(kind = 'read') AS reads,
         COUNT(DISTINCT CASE WHEN kind = 'view' THEN visitor END) AS visitors FROM events WHERE ${W} GROUP BY tech ORDER BY views DESC`),
    q(`SELECT source, COUNT(DISTINCT session) AS sessions, SUM(kind = 'view') AS views, SUM(kind = 'read') AS reads
         FROM events WHERE ${W} GROUP BY source ORDER BY sessions DESC`),
    q(`SELECT device, COUNT(DISTINCT session) AS sessions, SUM(kind = 'view') AS views FROM events WHERE ${W} GROUP BY device ORDER BY sessions DESC`),
    q(`SELECT utm_source, utm_medium, utm_campaign, COUNT(DISTINCT session) AS sessions, SUM(kind = 'view') AS views
         FROM events WHERE ${W} AND utm_campaign != '' GROUP BY 1, 2, 3 ORDER BY sessions DESC LIMIT 50`),
    DB.prepare('SELECT content_id AS id, views, reads, bookmarks FROM totals'),
  ]);
  const [k, ret, series, content, likes, techs, sources, devices, campaigns, totals] = res.map(r => r.results);
  return h.json({ from, to, group: p.get('group') || 'day', filters: { tech: p.get('tech') || '', type: p.get('type') || '', id: p.get('id') || '' },
                  kpi: Object.assign({}, k[0], { returning: ret[0].ret }), series, content, likes, techs, sources, devices, campaigns,
                  totals, at: new Date().toISOString() }, 200, cors);
}
