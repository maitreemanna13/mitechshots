// Checks the code tokenizer of tools/guide_ui.py on small samples. Run from the repository root: node tools/test_guide_ui.mjs
import { readFileSync } from 'node:fs';
import assert from 'node:assert';
const py = readFileSync(new URL('./guide_ui.py', import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const js = py.split("HIGHLIGHT_JS = r'''")[1].split("\n'''\n")[0];
export const { detect, tokens } = new Function(js + '; return { detect: detect, tokens: tokens };')();
const show = (t, lang) => tokens(t, lang).map(([a, b, k]) => k + ':' + t.slice(a, b));

assert.deepEqual(show('x = "a # b"  # real', 'python'), ['str:"a # b"', 'com:# real']);
assert.deepEqual(show('"""doc\nif"""\nreturn f(1)', 'python'), ['str:"""doc\nif"""', 'kw:return', 'fn:f', 'num:1']);
assert.deepEqual(show("select 'it''s -- x' -- c", 'sql'), ['kw:select', "str:'it''s -- x'", 'com:-- c']);
assert.deepEqual(show('{"a": "b", "n": 1.5, "t": true}', 'json'), ['key:"a"', 'str:"b"', 'key:"n"', 'num:1.5', 'key:"t"', 'kw:true']);
assert.deepEqual(show('url: http://h/#x # c', 'yaml'), ['key:url', 'com:# c']);
assert.deepEqual(show('aws s3 ls --region $R # go', 'bash'), ['key:--region', 'key:$R', 'com:# go']);
assert.deepEqual(show('acks=all\n# c', 'ini'), ['key:acks', 'com:# c']);
assert.equal(detect('import json\nprint(1)'), 'python');
assert.equal(detect('# rows\ndf.filter(a)\ndf.drop(b)'), 'python');
assert.equal(detect('SELECT a\nFROM t;'), 'sql');
assert.equal(detect('{"a": 1}'), 'json');
assert.equal(detect("select\n  {{ key }} as k\nfrom {{ ref('a') }}"), 'sql');
assert.equal(detect("SET hive.x = 1;\nSET hive.y = 2;"), 'sql');
assert.equal(detect('version: 2\nmodels:\n  - name: x'), 'yaml');
assert.equal(detect('source --> broker\nsome plain text'), null);
assert.equal(detect('A ──▶ B'), null);
// pieces never overlap and stay inside the text
for (const l of ['python', 'sql', 'java', 'bash', 'hcl', 'yaml', 'json', 'properties']) {
  const t = py.slice(0, 4000); let at = 0;
  for (const [a, b] of tokens(t, l)) { assert(a >= at && b > a && b <= t.length); at = b; }
}
console.log('guide_ui tokenizer: all checks passed');
