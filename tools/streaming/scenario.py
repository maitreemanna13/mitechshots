"""Layout shared by the 35 production scenarios (brief section 12)."""
from ui import *

V = '12 December 2026'
ALL = []                                   # (number, id, title, group, first symptom) for the index table


def ol(items):
    return '<ol style="font-size: 16px; line-height: 1.8; padding-left: 24px;">' + ''.join(f'<li>{i}</li>' for i in items) + '</ol>'


def _h4(x):
    return f'<h4 style="font-size: 15px; color: {RUST_DARK}; margin: 20px 0 6px;">{x}</h4>'


def scenario(n, sid, title, group, *, context, symptoms, logs, causes, steps, root, now, fix, conf, prevent, monitor, why, answer,
             change=None, lang='properties', change_lang='python'):
    """Every field of the brief is required; change (code) is optional. conf and change are (text, status) or text."""
    ALL.append((n, sid, title, group, symptoms[0]))
    b = [f'<h3 id="{sid}" style="font-size: 21px; color: {RUST_DARK}; margin: 46px 0 8px; scroll-margin-top: 80px;">{n}. {title}</h3>',
         _h4('Business context'), p(context), _h4('Symptoms'), ul(symptoms), _h4('Logs and metrics'), out(logs, 'Simulated evidence'),
         _h4('Possible causes'), ul(causes), _h4('Investigation'), ol(steps), callout('Root cause', root, 'warn'),
         _h4('Immediate mitigation'), p(now), _h4('Permanent solution'), p(fix), _h4('Configuration changes')]
    b.append(code(conf, 'illustrative', lang, 'settings to change') if '\n' in conf or '=' in conf else p(conf))
    if change:
        b += [_h4('Code changes'), code(change, 'static' if change_lang == 'python' else 'illustrative', change_lang, 'the fix')]
    b += [_h4('Prevention'), ul(prevent), _h4('Monitoring'), ul(monitor), _h4('The architect\'s view'), p(why),
          f'<details style="border: 1px solid {BORDER}; border-radius: 14px; padding: 12px 18px; margin: 14px 0; background: #fffdf9;">'
          f'<summary style="cursor: pointer; font-weight: 700; color: {RUST};">Interview-ready answer</summary>'
          f'<div style="font-size: 15px; line-height: 1.7; margin-top: 8px;">{answer}</div></details>']
    return ''.join(b)
