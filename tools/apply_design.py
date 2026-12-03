"""Splice the new design into build_site.py (idempotent)."""
import design_parts as D
p = 'build_site.py'
s = open(p, encoding='utf-8').read()
if 'GUIDE_PAL = dict(' in s:
    raise SystemExit('already applied')

def between(start, end):
    i = s.index(start); j = s.index(end, i)
    return i, j

# constants after TRACKS palette definitions
i = s.index("TOKENS = ['page'")
i = s.index('\n', i) + 1
s = s[:i] + D.CONSTS + s[i:]

# neutrals: old ink/muted on guide pages map to the new ink/muted
s = s.replace("INK, MUTED = '#1f1a2e', '#4b4760'\nPINK_NEUTRALS = {'#2b1e25': INK, '#5e4a55': MUTED}",
              "INK, MUTED = '#2f2619', '#66594a'\nPINK_NEUTRALS = {'#2b1e25': INK, '#5e4a55': MUTED, '#1f1a2e': INK, '#4b4760': MUTED}")
assert "'#1f1a2e': INK" in s

# icons
s = s.replace(" 'menu': '<path d=\"M4 6h16M4 12h16M4 18h16\"/>',\n",
              " 'menu': '<path d=\"M4 6h16M4 12h16M4 18h16\"/>',\n"
              " 'code': '<path d=\"M8 6l-6 6 6 6\"/><path d=\"M16 6l6 6-6 6\"/>',\n"
              " 'check': '<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M8 12.5l2.8 2.8L16.5 9\"/>',\n"
              " 'layers': '<path d=\"M12 3l9 5-9 5-9-5z\"/><path d=\"M3 13l9 5 9-5\"/>',\n"
              " 'book': '<path d=\"M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z\"/><path d=\"M4 19V5\"/><path d=\"M9 7h6\"/>',\n", 1)
assert "'book':" in s

# track css vars
i, j = between('def track_css_vars():', "SITE_CSS = '''")
s = s[:i] + D.TRACK_VARS + '\n' + s[j:]

# site css
i = s.index("SITE_CSS = '''"); j = s.index("'''\n\nSITE_JS", i) + 4
s = s[:i] + D.SITE_CSS.strip() + '\n' + s[j:]

# page chrome, cards, home, track pages
i, j = between('def head(title, desc', '# ---------------------------------------------------------------- guide pages (bundled)')
s = s[:i] + D.CHROME + s[j:]

# guide css and nav
i, j = between('def guide_css(t):', 'ALL_PALETTES = ')
s = s[:i] + D.GUIDE + s[j:]

# all guides use one palette; remember it so reruns map it to itself
s = s.replace("ALL_PALETTES = [PINK] + [t['pal'] for t in TRACKS]", "ALL_PALETTES = [PINK] + [t['pal'] for t in TRACKS] + [GUIDE_PAL]")
s = s.replace("    tpl = recolor(tpl, src, t['pal'])\n",
              "    tpl = recolor(tpl, src, GUIDE_PAL)\n"
              "    # mark the contents box so it can become a sidebar\n"
              "    tpl = re.sub(r'<div(?: id=\"mt-toc\")? (style=\"background: [^\"]*; border-radius: 20px; padding: 24px 28px; margin-bottom: 48px;\")>',\n"
              "                 r'<div id=\"mt-toc\" \\1>', tpl, count=1)\n")
s = s.replace("    outer_a, outer_b = recolor(s2[:m2.start()], src, t['pal']), recolor(s2[m2.end():], src, t['pal'])",
              "    outer_a, outer_b = recolor(s2[:m2.start()], src, GUIDE_PAL), recolor(s2[m2.end():], src, GUIDE_PAL)")
assert "recolor(tpl, src, GUIDE_PAL)" in s and "recolor(s2[:m2.start()], src, GUIDE_PAL)" in s
open(p, 'w', encoding='utf-8').write(s)
print('design applied')
