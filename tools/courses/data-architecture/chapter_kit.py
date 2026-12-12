"""Short constructors for the repeated shapes in a chapter (see course_schema.py for the rules)."""

LEVELS = {'E': 'Easy', 'I': 'Intermediate', 'A': 'Advanced', 'X': 'Expert'}


def Q(n, level, tag, fmt, q, hint, solution, why, alternatives, mistakes, interview, related='#concepts', **extra):
    return dict(id=f'q{n}', level=LEVELS[level], tags=tag.split(), format=fmt, q=q, hint=hint, solution=solution, why=why,
                alternatives=alternatives, mistakes=mistakes, interview=interview, related=related.split(), **extra)


def M(title, why, detect, instead, caveat):
    return dict(title=title, why=why, detect=detect, instead=instead, caveat=caveat)


def Z(topic, q, options, explain, answer=0):
    """A quiz question. The build spreads the position of the right answer."""
    return dict(topic=topic, q=q, options=options, explain=explain, answer=answer)


def ul(*items):
    return '<ul>' + ''.join(f'<li>{i}</li>' for i in items) + '</ul>'


def ol(*items):
    return '<ol>' + ''.join(f'<li>{i}</li>' for i in items) + '</ol>'


def tested(title, file, output=None, lang='python'):
    d = dict(title=title, lang=lang, status='tested', file=file)
    if output:
        d['output'] = output
    return d


def snippet(title, src, lang='sql', status='illustrative'):
    return dict(title=title, lang=lang, status=status, src=src)
