"""Move the correct option of every single-answer question to a stable position derived from its id.

Wrong options keep their relative order, so %wrong lines stay aligned. Multi-response questions are left alone.
Run:  python tools/awscert/rebalance_answers.py [content-dir]   (idempotent; default: the awscert folder,
      e.g. tools/dbxcert for the Databricks courses)
"""
import glob, hashlib, io, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def fix(text):
    out, moved = [], 0
    for block in re.split(r'(?m)^(?=@@ )', text):
        m = re.match(r'@@ ([^|]+)\|[^|]*\|[^|]*\|[^|]*\|[^|]*\|\s*(single|multi)\s*\|', block)
        if not m or m.group(2) != 'single':
            out.append(block)
            continue
        qid = m.group(1).strip()
        lines = block.split('\n')
        i = lines.index('%o') + 1
        j = i
        while j < len(lines) and lines[j] and not lines[j].startswith('%'):
            j += 1
        opts = lines[i:j]
        assert len(opts) == 4 and sum(o.startswith('* ') for o in opts) == 1, qid
        right = next(o for o in opts if o.startswith('* '))
        wrong = [o for o in opts if not o.startswith('* ')]
        pos = int(hashlib.md5(qid.encode()).hexdigest(), 16) % 4
        new = wrong[:pos] + [right] + wrong[pos:]
        moved += new != opts
        lines[i:j] = new
        out.append('\n'.join(lines))
    return ''.join(out), moved


if __name__ == '__main__':
    root = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else HERE
    total = 0
    for p in sorted(glob.glob(os.path.join(root, 'questions', '*.txt')) + glob.glob(os.path.join(root, 'mocks', '*.txt'))):
        raw = io.open(p, encoding='utf-8', newline='').read()
        crlf = '\r\n' in raw
        new, n = fix(raw.replace('\r\n', '\n'))
        if n:
            io.open(p, 'w', encoding='utf-8', newline='').write(new.replace('\n', '\r\n') if crlf else new)
        total += n
        print(os.path.basename(p), n)
    print('moved', total, file=sys.stderr)
