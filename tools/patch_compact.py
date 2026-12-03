"""Cache-busting asset URLs and a more compact home and track layout."""
p = 'build_site.py'
s = open(p, encoding='utf-8').read()

def sub(a, b, n=1):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b, n)

if 'ASSET_V' not in s:
    sub('<link rel="stylesheet" href="assets/site.css">', '<link rel="stylesheet" href="assets/site.css?v={ASSET_V}">')
    sub('<script src="assets/site.js" defer></script>', '<script src="assets/site.js?v={ASSET_V}" defer></script>')
    i = s.index("# ---------------------------------------------------------------- page chrome")
    s = s[:i] + ("import hashlib\n# a content hash in asset URLs makes browsers fetch new CSS and JS after every change\n"
                 "ASSET_V = hashlib.md5((SITE_CSS + SITE_JS).encode('utf-8')).hexdigest()[:10]\n\n") + s[i:]

rep = {
 ".hero { padding: 40px 0 0; }": ".hero { padding: 28px 0 0; }",
 ".hero-grid { display: grid; grid-template-columns: 1fr 1.05fr; gap: 40px; align-items: stretch; }": ".hero-grid { display: grid; grid-template-columns: 1.1fr 1fr; gap: 36px; align-items: center; }",
 ".hero-copy { padding: 48px 0 64px; display: flex; flex-direction: column; justify-content: center; }": ".hero-copy { padding: 20px 0 36px; display: flex; flex-direction: column; justify-content: center; }",
 ".hero h1 { font-size: clamp(50px, 6.6vw, 104px); line-height: .95; margin: 18px 0 0; }": ".hero h1 { font-size: clamp(40px, 4.8vw, 70px); line-height: 1; margin: 12px 0 0; }",
 ".hero .lead { font-size: clamp(18px, 1.5vw, 21px); max-width: 560px; margin: 26px 0 30px; color: var(--muted); }": ".hero .lead { font-size: 18px; max-width: 560px; margin: 16px 0 22px; color: var(--muted); }",
 ".hero-actions { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; margin-top: 26px; }": ".hero-actions { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-top: 18px; }",
 ".stats { display: flex; flex-wrap: wrap; gap: 30px; margin-top: 38px; padding-top: 26px; border-top: 1px solid var(--line); }": ".stats { display: flex; flex-wrap: wrap; gap: 28px; margin-top: 24px; padding-top: 18px; border-top: 1px solid var(--line); }",
 ".stat strong { display: block; font-family: var(--serif); font-size: 36px; line-height: 1; font-weight: 800; }": ".stat strong { display: block; font-family: var(--serif); font-size: 30px; line-height: 1; font-weight: 800; }",
 ".hero-art { position: relative; min-height: 600px; border-radius: 300px 40px 40px 40px; background: var(--rust); overflow: hidden; }": ".hero-art { position: relative; min-height: 430px; border-radius: 200px 32px 32px 32px; background: var(--rust); overflow: hidden; }",
 ".hero-art .plinth { position: absolute; left: 50%; bottom: 70px; transform: translateX(-50%); width: 360px; height: 70px;": ".hero-art .plinth { position: absolute; left: 50%; bottom: 34px; transform: translateX(-50%); width: 300px; height: 56px;",
 ".code-card { position: absolute; left: 50%; top: 92px; transform: translateX(-50%) rotate(-3deg); width: min(470px, 82%);": ".code-card { position: absolute; left: 50%; top: 58px; transform: translateX(-50%) rotate(-3deg); width: min(430px, 80%);",
 ".code-card pre { margin: 0; padding: 20px 22px 24px; font: 500 14.5px/1.75": ".code-card pre { margin: 0; padding: 16px 20px 18px; font: 500 13.5px/1.6",
 ".badge { position: absolute; width: 150px; height: 150px;": ".badge { position: absolute; width: 124px; height: 124px;",
 ".band-item { display: flex; align-items: center; gap: 16px; padding: 26px 24px;": ".band-item { display: flex; align-items: center; gap: 14px; padding: 16px 20px;",
 ".band-item .ic { width: 50px; height: 50px;": ".band-item .ic { width: 42px; height: 42px;",
 ".section { padding: 84px 0; }": ".section { padding: 52px 0; }",
 ".section-split { display: grid; grid-template-columns: minmax(250px, 300px) 1fr; gap: 44px; align-items: start; }": ".section-split { display: grid; grid-template-columns: minmax(230px, 270px) 1fr; gap: 36px; align-items: start; }",
 ".section-intro h2 { font-size: clamp(34px, 3.4vw, 52px); line-height: 1.02; margin: 14px 0 0; }": ".section-intro h2 { font-size: clamp(30px, 2.8vw, 42px); line-height: 1.04; margin: 10px 0 0; }",
 ".section-head h2 { font-size: clamp(34px, 3.4vw, 52px); line-height: 1.02; margin: 12px 0 0; }": ".section-head h2 { font-size: clamp(30px, 2.8vw, 42px); line-height: 1.04; margin: 8px 0 0; }",
 ".section-head { display: flex; flex-wrap: wrap; align-items: end; justify-content: space-between; gap: 16px; margin-bottom: 30px; }": ".section-head { display: flex; flex-wrap: wrap; align-items: end; justify-content: space-between; gap: 16px; margin-bottom: 22px; }",
 ".tracks { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 22px; }": ".tracks { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; }",
 ".track-card .art { position: relative; height: 190px;": ".track-card .art { position: relative; height: 120px;",
 ".track-card .art svg { width: 76px; height: 76px; position: relative; }": ".track-card .art svg { width: 54px; height: 54px; position: relative; }",
 ".track-card .body { padding: 20px 22px 22px;": ".track-card .body { padding: 16px 20px 18px;",
 ".guides { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 22px; }": ".guides { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 18px; }",
 ".guide-card h3 { font-size: 25px; line-height: 1.12; margin: 0; }": ".guide-card h3 { font-size: 23px; line-height: 1.12; margin: 0; }",
 ".story { display: grid; grid-template-columns: 1.05fr 1fr 0.9fr; gap: 0; border-radius: 30px; overflow: hidden; min-height: 420px; }": ".story { display: grid; grid-template-columns: 1.1fr 1fr 0.8fr; gap: 0; border-radius: 26px; overflow: hidden; }",
 ".story-copy { background: var(--rust); color: #fff; padding: 52px 46px;": ".story-copy { background: var(--rust); color: #fff; padding: 36px 36px;",
 ".story-copy h2 { font-size: clamp(34px, 3.2vw, 50px); line-height: 1.02; margin: 14px 0 16px; }": ".story-copy h2 { font-size: clamp(28px, 2.6vw, 40px); line-height: 1.04; margin: 10px 0 12px; }",
 ".story-stats { background: var(--sand); padding: 46px 40px; display: grid; gap: 22px; align-content: center; }": ".story-stats { background: var(--sand); padding: 30px 32px; display: grid; gap: 14px; align-content: center; }",
 ".story-stats div { border-bottom: 1px solid var(--line); padding-bottom: 18px; }": ".story-stats div { border-bottom: 1px solid var(--line); padding-bottom: 12px; }",
 ".story-stats strong { display: block; font-family: var(--serif); font-size: 44px; line-height: 1; }": ".story-stats strong { display: block; font-family: var(--serif); font-size: 34px; line-height: 1; }",
 ".story-badge .badge { position: relative; width: 200px; height: 200px;": ".story-badge .badge { position: relative; width: 170px; height: 170px;",
 ".track-hero { padding: 34px 0 10px; }": ".track-hero { padding: 24px 0 0; }",
 ".track-hero h1 { font-size: clamp(48px, 6vw, 90px); line-height: .95; margin: 14px 0 0; }": ".track-hero h1 { font-size: clamp(40px, 4.6vw, 66px); line-height: 1; margin: 10px 0 0; }",
 ".track-hero p.lead { max-width: 620px; font-size: 19px; margin: 24px 0 0; color: var(--muted); }": ".track-hero p.lead { max-width: 620px; font-size: 18px; margin: 14px 0 0; color: var(--muted); }",
 ".track-hero .hero-art { min-height: 420px; background: var(--tile); }": ".track-hero .hero-art { min-height: 260px; background: var(--tile); border-radius: 130px 28px 28px 28px; }",
 ".track-hero .big-icon svg { width: 170px; height: 170px; }": ".track-hero .big-icon svg { width: 110px; height: 110px; }",
 ".site-footer { background: var(--sand); color: var(--ink); padding: 60px 0 30px; margin-top: 30px;": ".site-footer { background: var(--sand); color: var(--ink); padding: 44px 0 24px; margin-top: 20px;",
 ".site-header .container { display: flex; align-items: center; gap: 24px; min-height: 76px; }": ".site-header .container { display: flex; align-items: center; gap: 24px; min-height: 68px; }",
 "  .nav { display: none; position: absolute; top: 76px;": "  .nav { display: none; position: absolute; top: 68px;",
}
for a, b in rep.items():
    if b not in s:
        sub(a, b)

for a, b in (
    ('ring_badge("GOOD QUESTIONS · GOOD ANSWERS · ", 200, "chat")', 'ring_badge("GOOD QUESTIONS · GOOD ANSWERS · ", 170, "chat")'),
    ('ring_badge("LEARN BY DOING · LEARN WITH CARE · ")', 'ring_badge("LEARN BY DOING · LEARN WITH CARE · ", 124)'),
    ('ring_badge(t["short"].upper().replace(".", "") + " · STUDY GUIDES · ")', 'ring_badge(t["short"].upper().replace(".", "") + " · STUDY GUIDES · ", 124)'),
    ('<span class="note-chip" style="left: 8%; bottom: 190px;">', '<span class="note-chip" style="left: 6%; bottom: 110px;">'),
    ('<span class="note-chip" style="right: 7%; bottom: 120px;">', '<span class="note-chip" style="right: 6%; bottom: 58px;">'),
):
    if a in s:
        s = s.replace(a, b)
s = s.replace('<span class="badge" style="right: 28px; top: 26px;">', '<span class="badge" style="right: 20px; top: 18px;">')
open(p, 'w', encoding='utf-8').write(s)
print('patched')
