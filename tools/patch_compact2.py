p = 'build_site.py'
s = open(p, encoding='utf-8').read()
pairs = [
 ('<span class="note-chip" style="left: 6%; bottom: 110px;">', '<span class="note-chip" style="left: 5%; bottom: 22px;">'),
 ('<span class="note-chip" style="right: 6%; bottom: 58px;">', '<span class="note-chip" style="right: 5%; bottom: 22px;">'),
 ('.hero h1 { font-size: clamp(40px, 4.8vw, 70px); line-height: 1; margin: 12px 0 0; }', '.hero h1 { font-size: clamp(40px, 4.6vw, 66px); line-height: 1; margin: 12px 0 0; text-wrap: balance; }'),
 ('.hero-art .plinth { position: absolute;', '.hero-art .plinth { display: none; position: absolute;'),
]
for a, b in pairs:
    assert a in s or b in s, a[:50]
    s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('ok')
