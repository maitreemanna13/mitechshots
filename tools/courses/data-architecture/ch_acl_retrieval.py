"""Chapter: Permission-aware retrieval (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/acl_retrieval (Python standard library).
OpenSearch document-level security, pgvector row-level security and a Bedrock metadata filter appear as untested
snippets. Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'access-controlled-retrieval',
    'title': 'Permission-aware Retrieval: No Leaks, No False Denials, No Stale ACLs',
    'description': 'Carry source permissions into the index, filter inside the search, expand nested groups, handle '
                   'ACL changes and protect caches.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. OpenSearch, PostgreSQL and Bedrock settings shown as untested snippets.',
    'lab_minutes': 50,
    'prerequisites': ['Hybrid search and reranking (this module).', 'Identity basics: users, groups and access control lists.'],
    'objectives': [
        'Explain why the retriever, not the prompt, must enforce document permissions.',
        'Copy source ACLs into the index and filter inside the search with the user\'s expanded principals.',
        'Measure leaks, false denials and short results for each enforcement strategy.',
        'Handle permission changes with re-sync and a live check, and know which failure each one fixes.',
        'Protect derived data: answer caches, summaries, logs and evaluation sets.',
    ],
    'why': '<p>An assistant over Corvane Engineering\'s documents puts HR salary reviews, finance forecasts and plant runbooks in one index. If retrieval ignores permissions, any question can surface any document, and telling the model "do not reveal restricted content" is not a control. The search itself must return only what the asking user may read, judged by the source system\'s permissions.</p>'
           '<p>The lab measures 8 users and 6 questions against the ideal answer: the top 10 among documents each user may read now. No filter leaks 294 documents. Post-filtering leaks none but withholds 154 readable ones and leaves 24 answers short. Pre-filtering with nested groups is exact. Forgetting nested groups causes 207 false denials. When the source revokes access on 30 documents, a stale index leaks 24; a live check with the source stops the leaks but cannot show 15 newly readable documents until re-sync. A cache keyed only by question serves 102 restricted documents to the wrong users.</p>',
    'roles': ['AI Application Developer', 'Security Architect', 'Data Engineer', 'Data Architect'],
    'outcomes': ['An enforcement design with leak and denial metrics.', 'A permission sync and live-check plan.', 'Rules for caches and derived data.'],
    'concepts': {
        'simple': ul(
            '<strong>ACL</strong>: the list of users and groups allowed to read a document, kept by the source system (SharePoint, Confluence, a file share).',
            '<strong>Principals</strong>: a user id plus every group that user belongs to, directly or through other groups.',
            '<strong>Leak</strong>: a chunk returned to someone who may not read its source document.',
            '<strong>False denial</strong>: a chunk the user may read but did not get.',
            '<strong>Pre-filter</strong>: only search chunks whose ACL overlaps the user\'s principals.'),
        'intermediate': '''
<p><strong>Copy permissions at ingestion.</strong> For every chunk, store the source document\'s allowed principals (and denied ones, if the source uses deny rules) as metadata. Resolve inheritance (folder or space permissions) at this point, so each chunk has an explicit list.</p>
<p><strong>Expand at query time.</strong> Look up the user\'s groups from the identity provider, including nested groups, and pass the full set to the search as a filter. In the lab, amara reaches eng-north, eng-all and everyone; without nested expansion she has only eng-north and misses many readable documents.</p>
<p><strong>Filter inside the search.</strong> Post-filtering the global top k is safe but starves users with narrow access: 24 of 48 answers came back short. Pre-filtering (or filtered ANN search) picks the top k among readable chunks.</p>''',
        'advanced': '''
<p><strong>Permissions change.</strong> Two kinds of change need different fixes. Revocations make the index too generous: a stale index leaked 24 documents. A live check (ask the source or a permissions cache whether the user can still read each candidate) stops leaks at the cost of one check per candidate (637 in the lab). Grants make the index too strict: only re-syncing ACLs into the index shows newly readable documents (15 false denials until then). Run incremental ACL sync from change events, plus a periodic full reconciliation.</p>
<p><strong>Derived data inherits permissions.</strong> Answers, summaries, conversation history, caches, evaluation sets and logs all contain retrieved content. Key caches by question and the user\'s group set (12 safe hits in the lab, against 102 leaked documents when keyed by question alone). Store logs with the strictest label of what they contain.</p>
<p><strong>Large group sets.</strong> Some users belong to hundreds of groups. Filters with thousands of terms slow searches; options include grouping principals into access tags at ingestion, partitioning indexes by sensitivity, or per-tenant indexes.</p>''',
        'architect': '''
<p><strong>Trust boundaries.</strong> The application must pass the authenticated user\'s identity to the retrieval service, never a user id taken from the prompt. Use service-to-service authentication and enforce the filter in the retrieval service, so every client (chat, API, agents) gets the same rules.</p>
<p><strong>Choose the enforcement point.</strong> Search engines with document-level security (OpenSearch, Elasticsearch) can apply a role\'s filter automatically. Databases can use row-level security. Managed knowledge bases accept metadata filters per query. Whatever the engine, test it with the leak and denial metrics before go-live and after every change.</p>
<p><strong>Audit and agents.</strong> Log which chunks reached each answer, with the user and the principals used. Agents that act on behalf of users must carry the user\'s identity through every tool call; an agent with a broad service account turns every user into an administrator.</p>''',
    },
    'diagrams': [
        {'id': 'flow', 'title': 'Where permissions are enforced',
         'caption': 'ACLs are copied at ingestion; principals are expanded and applied inside the search; a live check guards against revocations.',
         'svg': '''<svg viewBox="0 0 660 180" role="img" aria-labelledby="ac-t ac-d" class="dg">
<title id="ac-t">Permission-aware retrieval flow</title>
<desc id="ac-d">Source documents and their ACLs are ingested into the index with ACL metadata. At query time the user's identity is expanded to principals through the identity provider, the search filters by those principals, a live check confirms access with the source, and only then are chunks passed to the model.</desc>
<rect class="dg-box" x="10" y="20" width="130" height="40"/><text class="dg-txt" x="20" y="45">source + ACLs</text>
<rect class="dg-box" x="170" y="20" width="160" height="40"/><text class="dg-txt" x="180" y="45">index + ACL metadata</text>
<rect class="dg-box" x="10" y="110" width="130" height="40"/><text class="dg-txt" x="20" y="135">user identity</text>
<rect class="dg-box" x="170" y="110" width="160" height="40"/><text class="dg-txt" x="180" y="130">expand groups</text><text class="dg-mut" x="180" y="145">identity provider</text>
<rect class="dg-acc" x="360" y="65" width="120" height="40"/><text class="dg-txt" x="370" y="90">filtered search</text>
<rect class="dg-box" x="500" y="65" width="70" height="40"/><text class="dg-txt" x="508" y="90">live</text>
<rect class="dg-box" x="590" y="65" width="60" height="40"/><text class="dg-txt" x="598" y="90">LLM</text>
<g class="dg-line"><line x1="140" y1="40" x2="170" y2="40"/><line x1="140" y1="130" x2="170" y2="130"/><line x1="330" y1="40" x2="360" y2="85"/><line x1="330" y1="130" x2="360" y2="85"/><line x1="480" y1="85" x2="500" y2="85"/><line x1="570" y1="85" x2="590" y2="85"/></g></svg>'''},
        {'id': 'strategies', 'title': 'Leaks and false denials by strategy',
         'caption': '48 questions, top 10, compared with each user\'s ideal answer.',
         'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="as-t as-d" class="dg">
<title id="as-t">Enforcement strategy results</title>
<desc id="as-d">No filter: 294 leaks. Post-filter: 0 leaks, 154 false denials. Pre-filter: 0 and 0. Pre-filter without nested groups: 0 leaks, 207 false denials.</desc>
<text class="dg-txt" x="10" y="30">no filter</text><rect class="dg-box" x="230" y="18" width="294" height="16"/><text class="dg-mut" x="530" y="31">294 leaks</text>
<text class="dg-txt" x="10" y="65">post-filter</text><rect class="dg-box" x="230" y="53" width="154" height="16"/><text class="dg-mut" x="390" y="66">154 denials</text>
<text class="dg-txt" x="10" y="100">pre-filter, nested groups</text><rect class="dg-acc" x="230" y="88" width="3" height="16"/><text class="dg-mut" x="240" y="101">0 leaks, 0 denials</text>
<text class="dg-txt" x="10" y="135">pre-filter, flat groups</text><rect class="dg-box" x="230" y="123" width="207" height="16"/><text class="dg-mut" x="443" y="136">207 denials</text></svg>'''},
        {'id': 'changes', 'title': 'Revocations and grants need different fixes',
         'caption': 'A live check fixes leaks from revocations; re-sync fixes denials from grants.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="ch-t ch-d" class="dg">
<title id="ch-t">Handling ACL changes</title>
<desc id="ch-d">Stale index: 24 leaks, 39 denials. With live check: 0 leaks, 15 denials. After re-sync: 0 and 0.</desc>
<rect class="dg-box" x="10" y="35" width="180" height="50"/><text class="dg-txt" x="20" y="58">stale index</text><text class="dg-mut" x="20" y="75">24 leaks, 39 denials</text>
<rect class="dg-box" x="230" y="35" width="180" height="50"/><text class="dg-txt" x="240" y="58">+ live check</text><text class="dg-mut" x="240" y="75">0 leaks, 15 denials</text>
<rect class="dg-acc" x="450" y="35" width="180" height="50"/><text class="dg-txt" x="460" y="58">+ ACL re-sync</text><text class="dg-mut" x="460" y="75">0 leaks, 0 denials</text>
<g class="dg-line"><line x1="190" y1="60" x2="230" y2="60"/><line x1="410" y1="60" x2="450" y2="60"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Enforce document permissions in retrieval, then measure leaks, false denials, stale ACLs and cache leaks against each user\'s ideal answer.',
        'setup': '<p>Python 3.10 or later, standard library only. 300 documents on 6 topics carry ACLs that follow their topic (salary reviews to hr and exec, runbooks to engineering groups). 8 users belong to 9 groups, some nested. The ideal answer for a user is the top 10 among documents that user may read according to the source\'s current ACLs.</p>',
        'steps': [
            '<strong>Run</strong> <code>python acl_lab.py</code>. Why does post-filtering produce false denials but no leaks?',
            '<strong>Add</strong> a deny rule: contractors may never read supplier contracts even when a group grants them. Where must the rule be applied?',
            '<strong>Change</strong> <code>change_acls</code> to grant instead of revoke. Which strategy now shows the problem?',
            '<strong>Measure</strong> how the number of live checks grows with k, and propose a cheaper design.',
            '<strong>Name</strong> one user directly in an ACL and show why the question+groups cache key is then unsafe.',
        ],
        'code': [
            tested('acl.py: groups, corpus, index, strategies, evaluation, ACL changes and cache', 'acl_retrieval/acl.py'),
            tested('acl_lab.py', 'acl_retrieval/acl_lab.py', 'acl_retrieval/acl_lab'),
            tested('test_acl.py', 'acl_retrieval/test_acl.py'),
        ],
        'verify': ul('No filter: 294 leaks. Post-filter: 0 leaks, 154 false denials, 24 short.', 'Pre-filter: 0 and 0. Without nested groups: 207 false denials.',
                     'Stale index after 30 revocations: 24 leaks; live check: 0 leaks, 15 denials; re-sync: 0 and 0.',
                     'Cache keyed by question: 102 leaked documents; by question and groups: 0.'),
        'extend': ul('Add document-level deny lists and test that a deny always wins.', 'Replace the live check with a permissions cache with a 5-minute TTL and measure the leak window.'),
    },
    'scenarios': [
        {'id': 'sc-hr', 'title': 'Salary data in an engineering answer', 'industry': 'Utilities', 'kind': 'Leak', 'context': 'An internal assistant over SharePoint and Confluence.', 'architecture': 'One index, prompt tells the model to respect confidentiality.', 'volume': '1.4 million chunks.',
         'problem': 'An engineer received an answer quoting a salary review.', 'symptoms': ul('Citations to an HR site.', 'No access error anywhere.'), 'impact': 'Privacy incident and a paused rollout.',
         'investigation': ol('Trace chunks used in the answer.', 'Compare with the source ACL.'), 'root_cause': 'No permission filter in retrieval; the prompt instruction is not a control.', 'mitigation': 'Remove HR sources from the index.',
         'solution': 'Copy ACLs at ingestion, expand groups at query time, filter inside search, add leak tests to the release pipeline.',
         'steps': ol('ACL capture.', 'Group expansion.', 'Filtered search.', 'Leak test suite.'),
         'code': snippet('OpenSearch document-level security role (untested)', '''PUT _plugins/_security/api/roles/assistant_reader
{
  "index_permissions": [{
    "index_patterns": ["chunks"],
    "dls": "{\\"terms\\": {\\"acl\\": [${user.roles}]}}",
    "allowed_actions": ["read"]
  }]
}''', 'json', 'untested'),
         'alternatives': ul('Separate indexes per sensitivity level.'), 'tradeoffs': 'Filter cost per query.', 'validation': 'Leak tests with users of each group.', 'monitoring': 'Audit chunks against ACLs daily.',
         'interview': '"Permissions are enforced by the retriever with the user\'s identity, never by the prompt."'},
        {'id': 'sc-leaver', 'title': 'The leaver who could still search', 'industry': 'Financial services', 'kind': 'Stale ACL', 'context': 'A user moved from finance to operations.', 'architecture': 'ACLs synced into the index nightly.', 'volume': '200 permission changes a day.',
         'problem': 'The user still retrieved finance forecasts the next morning.', 'symptoms': ul('Index ACL differs from source.', 'Group cache 24 hours old.'), 'impact': 'Audit finding.',
         'investigation': ol('Compare index ACLs with source for changed documents.', 'Check group cache age.'), 'root_cause': 'Nightly sync and cached group memberships.', 'mitigation': 'Shorten group cache TTL.',
         'solution': 'Event-driven ACL and membership sync, live check on final candidates, and a reconciliation job with alerting on drift.',
         'steps': ol('Change events.', 'Live check.', 'Reconciliation.', 'Drift alert.'),
         'code': snippet('PostgreSQL row-level security for chunks (untested)', '''ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;
CREATE POLICY read_by_principal ON chunks FOR SELECT
USING (acl && string_to_array(current_setting('app.principals'), ','));

-- per request, set by the retrieval service from the verified identity
SET app.principals = 'u:amara,g:eng-north,g:eng-all,g:everyone';
SELECT id FROM chunks ORDER BY embedding <=> $1 LIMIT 10;''', 'sql', 'untested'),
         'alternatives': ul('Live check only, no index ACLs (slow).'), 'tradeoffs': 'Checks add latency.', 'validation': 'Revocation test: access gone within the SLA.', 'monitoring': 'ACL drift count.',
         'interview': '"Revocations need a live check; grants need a re-sync. I plan for both."'},
        {'id': 'sc-cache', 'title': 'The cache that shared answers', 'industry': 'Healthcare', 'kind': 'Derived data', 'context': 'An answer cache added to cut cost.', 'architecture': 'Cache keyed by normalised question.', 'volume': '40% cache hit rate.',
         'problem': 'A nurse saw an answer built from documents only doctors may read.', 'symptoms': ul('Cache hit across roles.', 'Citations the user cannot open.'), 'impact': 'Regulatory report.',
         'investigation': ol('Replay the cache key.', 'Compare principals of original and later user.'), 'root_cause': 'Cache key without the user\'s permission set.', 'mitigation': 'Disable the cache.',
         'solution': 'Key by question and a hash of the group set (or of the chunk ids plus a per-user access check); apply the same rules to summaries and logs.',
         'steps': ol('New cache key.', 'Access check on hit.', 'Purge old cache.', 'Review derived stores.'),
         'code': snippet('Bedrock knowledge base retrieve with a metadata filter (untested)', '''import boto3

kb = boto3.client("bedrock-agent-runtime")
resp = kb.retrieve(
    knowledgeBaseId=KB_ID,
    retrievalQuery={"text": question},
    retrievalConfiguration={"vectorSearchConfiguration": {
        "numberOfResults": 10,
        "filter": {"listContains": {"key": "acl", "value": "g:clinical-staff"}}}})''', 'python', 'untested'),
         'alternatives': ul('Cache retrieval results only, re-check access per hit.'), 'tradeoffs': 'Lower hit rate.', 'validation': 'Cross-role cache tests.', 'monitoring': 'Hits per group set.',
         'interview': '"Anything built from retrieved documents inherits their permissions, including caches."'},
    ],
    'questions': [
        Q(1, 'E', 'prompt', 'Conceptual', 'Why is "do not reveal confidential content" in the prompt not access control?', 'Control.', 'The model already saw the content and can be steered or mistaken; access control must prevent restricted chunks from reaching the context at all.', 'Foundations.', 'Models obey reliably.', 'Prompt as control.', 'Retriever enforces.'),
        Q(2, 'E', 'principals', 'Conceptual', 'What are a user\'s principals?', 'Groups.', 'The user id plus every group the user belongs to, including through nested groups.', 'Identity.', 'Only direct groups.', 'Ignoring nesting.', 'Full expansion.'),
        Q(3, 'E', 'post', 'Multiple choice', 'What goes wrong with post-filtering the top k?', 'Short.', 'Results come back short and readable documents are withheld when the user\'s access is narrow.', 'Filtering.', 'It leaks.', 'Thinking it is unsafe.', 'False denials.', '#lab',
          options=['Short results and false denials', 'It leaks restricted documents', 'It is slower than pre-filtering always', 'It ignores groups'], answer=0),
        Q(4, 'E', 'metrics', 'Conceptual', 'Define a leak and a false denial.', 'Two errors.', 'A leak returns a chunk the user may not read; a false denial withholds one the user may read and that belongs in the top k.', 'Evaluation.', 'Same thing.', 'Measuring only leaks.', 'Both directions.'),
        Q(5, 'I', 'nested', 'Debugging', 'Users report missing documents they can open in SharePoint. Leaks are zero. What do you check?', 'Expansion.', 'Whether group expansion follows nested groups and whether the index ACL includes inherited permissions; in the lab flat groups cause 207 false denials.', 'Identity.', 'Re-embed.', 'Blaming relevance.', 'Groups.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write nested group expansion given GROUPS: group -> members.', 'Fixed point.', "def expand(user):\n    found, frontier = {user}, {user}\n    while frontier:\n        nxt = {g for g, m in GROUPS.items() if m & frontier} - found\n        found |= nxt\n        frontier = nxt\n    return found", 'Identity.', 'One level only.', 'Infinite loop on cycles.', 'Track found set.', '#lab',
          output="amara reads through ['amara', 'eng-all', 'eng-north', 'everyone']"),
        Q(7, 'I', 'revoke', 'Scenario', 'A document is revoked in the source. What protects users until the next sync?', 'Live check.', 'A live access check on final candidates against the source or a short-TTL permissions cache.', 'Changes.', 'Nothing needed.', 'Trusting the index.', 'Check at query time.', '#lab'),
        Q(8, 'I', 'cache', 'Scenario', 'How should an answer cache be keyed?', 'Permissions.', 'By normalised question and a hash of the user\'s group set, or by user; never by question alone.', 'Derived data.', 'By question.', 'Ignoring identity.', 'Include principals.', '#lab'),
        Q(9, 'A', 'grant', 'Scenario', 'After a grant, the live check shows nothing new. Why?', 'Candidates.', 'The live check only confirms candidates the index returned; documents newly readable are filtered out by the stale index ACL until re-sync.', 'Changes.', 'Live check covers grants.', 'One mechanism for both.', 'Re-sync.', '#lab'),
        Q(10, 'A', 'scale', 'Architecture design', 'Some users have 800 groups. Filters are slow. Options?', 'Tags.', 'Map groups to fewer access tags at ingestion, partition indexes by sensitivity, cache expansions, or pre-compute per-tenant indexes; measure latency and correctness of each.', 'Performance.', 'Drop the filter.', 'Truncating group lists.', 'Reduce principals.', '#concepts'),
        Q(11, 'A', 'identity', 'Conceptual', 'Where should the user identity used for filtering come from?', 'Trust.', 'From the authenticated session, verified by the retrieval service; never from the prompt or a client-supplied field without verification.', 'Security.', 'From the question.', 'Trusting the client.', 'Verified identity.', '#concepts'),
        Q(12, 'A', 'agents', 'Scenario', 'An agent uses a service account with read access to everything. What is the risk?', 'Confused deputy.', 'Every user gains the service account\'s access through the agent. Pass the user\'s identity to tools and filter with it.', 'Agents.', 'None, the agent is internal.', 'Broad service accounts.', 'On-behalf-of identity.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design permission-aware retrieval for Corvane across SharePoint, Confluence and a file share.', 'End to end.', 'Connectors capture resolved ACLs per chunk; identity provider expansion with nested groups; filter inside search; event-driven ACL sync plus reconciliation; live check on final candidates; caches keyed with group hash; audit log of chunks per answer; leak and denial tests in CI.', 'Synthesis.', 'Prompt rules.', 'No sync plan.', 'Layered controls.', '#concepts'),
        Q(14, 'X', 'test', 'Open-ended', 'How do you prove to auditors that retrieval does not leak?', 'Evidence.', 'Synthetic users per group, a suite of questions targeting restricted content, leak and denial metrics on every release, daily reconciliation of index ACLs against sources, and audit logs linking answers to chunks and principals.', 'Assurance.', 'A policy document.', 'Manual spot checks.', 'Automated tests.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Engine document-level security, database row-level security, or application filters?', 'Enforcement point.', 'Engine or database enforcement is harder to bypass and applies to every client; application filters are flexible but every client must call them. Prefer enforcement in the data layer, with the application passing verified principals.', 'Decision.', 'Application only.', 'Duplicated logic per client.', 'Data layer.', '#concepts'),
    ],
    'mistakes': [
        M('Relying on the prompt for confidentiality', 'Easy to write.', 'Leaks under questioning.', 'Filter in retrieval.', 'None.'),
        M('Post-filtering the top k', 'Bolted on later.', 'Short results for narrow users.', 'Pre-filter inside search.', 'Broad access.'),
        M('Ignoring nested groups', 'Direct groups look enough.', 'False denials.', 'Expand to a fixed point.', 'Flat directories.'),
        M('Nightly ACL sync only', 'Simple batch job.', 'Revoked users keep access.', 'Events, live check, reconciliation.', 'Static permissions.'),
        M('Caches without identity in the key', 'Higher hit rate.', 'Cross-user leaks.', 'Key by group set.', 'Public content.')],
    'decision': {'intro': 'Which control for which risk?', 'rows': [
        ('Restricted content in a shared index', 'Pre-filter by expanded principals', 'Exact and fast.'),
        ('Frequent revocations', 'Live check on final candidates', 'Closes the leak window.'),
        ('Frequent grants', 'Event-driven ACL sync', 'Avoids false denials.'),
        ('Very large group sets', 'Access tags or partitioned indexes', 'Smaller filters.'),
        ('Caches and summaries', 'Key and label by permission set', 'Derived data inherits access.')]},
    'assessment': {
        'quiz': [
            Z('Leaks', 'Leaks with no filter in the lab?', ['294', '0', '24', '102'], 'Everything is searchable.'),
            Z('Post', 'False denials with post-filtering?', ['154', '0', '207', '15'], 'Top 10 mostly removed.'),
            Z('Nested', 'False denials without nested groups?', ['207', '154', '0', '39'], 'Missing inherited groups.'),
            Z('Stale', 'Leaks from a stale index after 30 revocations?', ['24', '0', '30', '294'], 'Old ACLs.'),
            Z('Live', 'False denials left after the live check?', ['15', '0', '39', '24'], 'Grants need re-sync.'),
            Z('Cache', 'Leaked documents with a question-only cache key?', ['102', '0', '42', '12'], 'Shared across users.')],
        'assignment': '<p>Design permission-aware retrieval for two sources you know. Document how ACLs are captured and resolved, how groups are expanded, where the filter runs, how revocations and grants propagate, and how caches and logs are protected. Provide a leak and denial test plan with synthetic users.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: capture and expansion 3, enforcement and changes 4, test plan 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Retrieval enforces permissions, not the prompt.', 'Copy resolved ACLs onto every chunk.', 'Expand nested groups from the identity provider.', 'Filter inside the search.', 'Revocations: live check. Grants: re-sync.', 'Derived data inherits permissions.'],
        'terms': [('ACL', 'Allowed principals for a resource.'), ('Principal', 'A user or group identity.'), ('Leak', 'Returned without permission.'), ('False denial', 'Withheld despite permission.'), ('Live check', 'Confirm access with the source at query time.')],
        'configs': [('GROUPS', 'acl.py', 'Group memberships'), ('nested', 'acl.py expand', 'Follow nested groups'), ('strategy', 'acl.py run', 'Enforcement method'), ('key', 'acl.py AnswerCache', 'Cache key scope')],
        'practices': ['Leak and denial tests in CI.', 'Event-driven ACL sync.', 'Audit chunks per answer.', 'User identity through agent tools.'],
        'talking': ['Two error types: leaks and false denials.', 'Revocations and grants need different fixes.', 'Caches are data too.']},
    'references': [
        {'title': 'OWASP Top 10 for Large Language Model Applications', 'url': 'https://owasp.org/www-project-top-10-for-large-language-model-applications/', 'version': '2025', 'note': 'Sensitive information disclosure and excessive agency.'},
        {'title': 'OpenSearch: document-level security', 'url': 'https://docs.opensearch.org/latest/security/access-control/document-level-security/', 'version': 'current', 'note': 'Role-based query filters.'},
        {'title': 'PostgreSQL: row security policies', 'url': 'https://www.postgresql.org/docs/current/ddl-rowsecurity.html', 'version': 'current', 'note': 'Row-level security.'},
        {'title': 'Amazon Bedrock: metadata filtering for knowledge bases', 'url': 'https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-config.html', 'version': 'current', 'note': 'Retrieval filters.'},
        {'title': 'Microsoft Graph: list transitive group memberships', 'url': 'https://learn.microsoft.com/en-us/graph/api/user-list-transitivememberof', 'version': 'v1.0', 'note': 'Nested group expansion.'}],
}
