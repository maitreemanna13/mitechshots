"""Chapter: Unstructured data pipelines, parsing and chunking (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/doc_ingest (Python standard library).
Documents are written as extracted text so the lab needs no PDF library. Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'unstructured-ingestion',
    'title': 'Unstructured Data Pipelines: Parsing, Cleaning and Chunking PDFs, HTML and Markdown',
    'description': 'Turn PDFs, web pages and Markdown into clean, structured, well-chunked text, and measure how '
                   'chunking choices decide whether answers can be found.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-18', 'reviewed': '2026-12-18',
    'versions': 'Python 3.10 (standard library). PDF extraction with pypdf shown as an untested snippet.',
    'lab_minutes': 45,
    'prerequisites': ['RAG fundamentals (this module).', 'Python for data engineering (Module 1) helps.'],
    'objectives': [
        'Describe what goes wrong when raw extracted text is indexed.',
        'Remove headers, footers and page breaks, repair hyphenation and rebuild paragraphs.',
        'Parse HTML and Markdown into structured elements with heading paths.',
        'Keep tables meaningful by carrying column names with each row.',
        'Compare chunking strategies by whether answers survive intact and are retrieved.',
    ],
    'why': '<p>Corvane Engineering\'s knowledge lives in PDF manuals, intranet runbooks and Markdown architecture notes. The first assistant prototype indexed raw extracted text. Answers about the filter backwash sequence came back cut in half, page footers appeared in answers, and alarm codes lost their meaning when the table header ended up in a different chunk.</p>'
           '<p>The lab takes three documents through a proper pipeline. Cleaning removes the repeated header on 3 of 3 pages, page footers, the HTML navigation, cookie banner and footer, and rejoins a sentence split across a page break. Ten questions test whether every fact an answer needs sits in one chunk. Fixed 40-word chunks of raw text keep 5 of 10 answers intact and 7 chunks carry boilerplate. Overlap or sentence splitting reach 7. Cleaning first reaches 9. Structure-aware chunks, grouped by heading with tables kept whole, reach 10 of 10 with no boilerplate.</p>',
    'roles': ['Data Engineer', 'AI Application Developer', 'Data Architect'],
    'outcomes': ['A parsing and cleaning pipeline.', 'Structure-aware chunking.', 'A way to measure chunking.'],
    'concepts': {
        'simple': ul(
            '<strong>Parsing</strong>: turning a file (PDF, HTML, Word) into text plus structure such as headings, lists and tables.',
            '<strong>Boilerplate</strong>: repeated text that is not content, such as headers, footers, menus and cookie banners.',
            '<strong>Chunking</strong>: splitting text into pieces for retrieval.',
            '<strong>Element</strong>: a parsed unit with a type (heading, paragraph, table, list item) and its place in the document.'),
        'intermediate': '''
<p><strong>PDFs are layout, not text.</strong> Extraction gives lines in reading order (usually), with headers and footers on every page, words hyphenated at line ends, sentences split across pages, and tables flattened into spaced columns. Clean before chunking: drop lines that repeat across pages, join hyphenated words, rebuild paragraphs, detect tables. Scanned PDFs need OCR (chapter 7).</p>
<p><strong>HTML has structure you can use.</strong> Headings, paragraphs, lists and tables are explicit; navigation, scripts, banners and footers are not content. Parse the tags, skip boilerplate regions, and keep the heading hierarchy as a path ("Runbook: filter high headloss &gt; Checks").</p>
<p><strong>Tables need their headers.</strong> A row such as "FB-07 &nbsp; Turbidity above 1 NTU &nbsp; Repeat backwash" makes sense only with its column names. Store each row as "Code: FB-07; Meaning: ...; Action: ...", or keep the whole table in one chunk with its title.</p>''',
        'advanced': '''
<p><strong>Chunking strategies.</strong> Fixed-size chunks are simple but cut sentences, lists and tables anywhere. Overlap reduces cuts at the cost of duplicates. Sentence chunks keep sentences whole but separate facts that belong together, such as two checklist items. Structure-aware chunks follow the document\'s own sections, carry the heading path as context, and keep tables and lists together, splitting only when a section is too long.</p>
<p><strong>Measure, do not guess.</strong> Write questions whose answers you know, list the phrases each answer needs, and count how often they sit together in one chunk and in the top results. In the lab, cleaning alone moves fixed chunks from 7 to 9 of 10; structure gets the last one.</p>
<p><strong>Metadata travels with chunks.</strong> Document id, title, heading path, page, type, owner, date and permissions (chapter 8) are attached at parse time. They power filters, citations ("FB-200 manual, page 2") and deletion (chapter 9).</p>''',
        'architect': '''
<p><strong>The pipeline is a data product.</strong> Store raw files, parsed elements and chunks separately, each versioned, so you can re-chunk without re-parsing and re-parse without re-collecting. Track parser and chunker versions in chunk metadata.</p>
<p><strong>Parser choice.</strong> Library parsers (pypdf, PyMuPDF), layout-aware toolkits (Unstructured) and managed services (Amazon Textract and others) trade cost, quality and control. Test them on your own worst documents: scanned pages, multi-column layouts, complex tables.</p>
<p><strong>Quality checks.</strong> Monitor empty pages, unusual character rates, boilerplate in chunks, chunk size distribution and parse failures by source. Quarantine documents that fail rather than indexing garbage (Module 14).</p>''',
    },
    'diagrams': [
        {'id': 'stages', 'title': 'From file to chunk',
         'caption': 'Raw files become clean elements with heading paths, then chunks with metadata.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="fc-t fc-d" class="dg">
<title id="fc-t">Ingestion stages</title>
<desc id="fc-d">PDF, HTML and Markdown files are extracted, cleaned of headers, footers and boilerplate, parsed into elements with heading paths and tables with headers, and chunked by structure with metadata.</desc>
<rect class="dg-box" x="10" y="20" width="100" height="30"/><text class="dg-txt" x="20" y="40">PDF</text>
<rect class="dg-box" x="10" y="60" width="100" height="30"/><text class="dg-txt" x="20" y="80">HTML</text>
<rect class="dg-box" x="10" y="100" width="100" height="30"/><text class="dg-txt" x="20" y="120">Markdown</text>
<rect class="dg-box" x="150" y="45" width="120" height="60"/><text class="dg-txt" x="160" y="70">extract, clean</text><text class="dg-mut" x="160" y="90">headers, hyphens</text>
<rect class="dg-box" x="310" y="45" width="130" height="60"/><text class="dg-txt" x="320" y="70">elements</text><text class="dg-mut" x="320" y="90">heading path, tables</text>
<rect class="dg-acc" x="480" y="45" width="150" height="60"/><text class="dg-txt" x="490" y="70">chunks + metadata</text><text class="dg-mut" x="490" y="90">doc, path, page</text>
<g class="dg-line"><line x1="110" y1="35" x2="150" y2="75"/><line x1="110" y1="75" x2="150" y2="75"/><line x1="110" y1="115" x2="150" y2="75"/><line x1="270" y1="75" x2="310" y2="75"/><line x1="440" y1="75" x2="480" y2="75"/></g>
<text class="dg-mut" x="150" y="150">keep raw, elements and chunks separately, versioned</text></svg>'''},
        {'id': 'strategies', 'title': 'Answers kept intact by strategy',
         'caption': 'Ten questions; all phrases each answer needs must sit in one chunk.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="cs-t cs-d" class="dg">
<title id="cs-t">Chunking strategy results</title>
<desc id="cs-d">Fixed 40 words: 5 of 10. Fixed with overlap: 7. Sentences: 7. Cleaned then fixed with overlap: 9. Structure-aware: 10.</desc>
<text class="dg-txt" x="10" y="30">fixed 40 words</text><rect class="dg-box" x="230" y="17" width="150" height="18"/><text class="dg-mut" x="390" y="31">5/10</text>
<text class="dg-txt" x="10" y="62">fixed, overlap 10</text><rect class="dg-box" x="230" y="49" width="210" height="18"/><text class="dg-mut" x="450" y="63">7/10</text>
<text class="dg-txt" x="10" y="94">sentences</text><rect class="dg-box" x="230" y="81" width="210" height="18"/><text class="dg-mut" x="450" y="95">7/10</text>
<text class="dg-txt" x="10" y="126">cleaned, fixed, overlap</text><rect class="dg-box" x="230" y="113" width="270" height="18"/><text class="dg-mut" x="510" y="127">9/10</text>
<text class="dg-txt" x="10" y="158">structure-aware</text><rect class="dg-acc" x="230" y="145" width="300" height="18"/><text class="dg-mut" x="540" y="159">10/10</text></svg>'''},
    ],
    'lab': {
        'goal': 'Clean and structure three document formats, then compare five chunking strategies on ten questions.',
        'setup': '<p>Python 3.10 or later; standard library only. The PDF is given as extracted page text so no PDF library is needed. Corvane Engineering is fictional.</p>',
        'steps': [
            '<strong>Run</strong> <code>python ingest_lab.py</code>. Which five answers do fixed 40-word chunks lose, and why?',
            '<strong>Change</strong> the fixed size to 80 words. Do more answers survive? What happens to retrieval precision?',
            '<strong>Add</strong> a fourth page whose header differs slightly ("Confidential - draft"). Does header detection still work?',
            '<strong>Set</strong> <code>max_words</code> in <code>structure_chunks</code> to 20 and find what breaks.',
            '<strong>Add</strong> a question whose answer spans two sections, and decide how chunking should handle it.',
        ],
        'code': [
            tested('ingest.py: sources, cleaning, HTML and Markdown parsing, chunkers, evaluation', 'doc_ingest/ingest.py'),
            tested('ingest_lab.py', 'doc_ingest/ingest_lab.py', 'doc_ingest/ingest_lab'),
            tested('test_ingest.py', 'doc_ingest/test_ingest.py'),
        ],
        'verify': ul('Header found on 3 of 3 pages and removed.', 'No navigation, cookie banner, footer or script in parsed HTML.', 'Intact answers: 5, 7, 7, 9 and 10 of 10.', 'Structure-aware chunks contain no boilerplate.'),
        'extend': ul('Add a Word document parsed with a library of your choice.', 'Split long sections with overlap inside the section only.'),
    },
    'scenarios': [
        {'id': 'sc-half', 'title': 'Half an answer about the backwash', 'industry': 'Utilities', 'kind': 'Quality', 'context': 'Raw PDF text in fixed 500-character chunks.', 'architecture': 'No cleaning.', 'volume': '800 manuals.',
         'problem': 'Answers stop mid-sentence and quote page footers.', 'symptoms': ul('"Page 1 of 3" in answers.', 'Missing steps.'), 'impact': 'Operators distrust the assistant.',
         'investigation': ol('Read failing chunks.', 'Measure intact answers.'), 'root_cause': 'Boilerplate and blind chunk boundaries.', 'mitigation': 'Bigger chunks.',
         'solution': 'Clean headers, footers and hyphens; chunk by structure; measure with known questions.',
         'steps': ol('Cleaner.', 'Structure parser.', 'Evaluation set.'),
         'code': snippet('Extract PDF text page by page with pypdf (untested)', '''from pypdf import PdfReader

def pages(path):
    reader = PdfReader(path)
    for number, page in enumerate(reader.pages, start=1):
        yield number, page.extract_text() or ""      # empty text often means a scanned page: send to OCR''', 'python', 'untested'),
         'alternatives': ul('Layout-aware parsing service.'), 'tradeoffs': 'Parser upkeep.', 'validation': 'Intact-answer rate.', 'monitoring': 'Boilerplate rate in chunks.',
         'interview': '"Clean before you chunk, and chunk by structure."'},
        {'id': 'sc-table', 'title': 'Alarm codes without meaning', 'industry': 'Utilities', 'kind': 'Tables', 'context': 'Alarm tables flattened to text.', 'architecture': 'Rows separated from headers.', 'volume': 'Hundreds of codes.',
         'problem': 'Assistant cannot say what FB-07 means.', 'symptoms': ul('Rows retrieved without column names.'), 'impact': 'Wrong actions.',
         'investigation': ol('Inspect table chunks.'), 'root_cause': 'Header and rows in different chunks.', 'mitigation': 'Manual lookup.',
         'solution': 'Detect tables; write each row with column names; keep small tables whole.',
         'steps': ol('Detect.', 'Render rows.', 'Test.'), 'code': snippet('Row with headers', '''"; ".join(f"{h}: {v}" for h, v in zip(header, row))''', 'python', 'illustrative'),
         'alternatives': ul('Load tables into a database and route queries (chapter 1).'), 'tradeoffs': 'Longer chunks.', 'validation': 'Table questions.', 'monitoring': 'Table parse failures.',
         'interview': '"A table row without its header is just numbers."'},
        {'id': 'sc-nav', 'title': 'The menu in every answer', 'industry': 'Utilities', 'kind': 'Boilerplate', 'context': 'Intranet pages indexed with tags stripped.', 'architecture': 'Regex tag removal.', 'volume': '3,000 pages.',
         'problem': '"Home | Runbooks | Manuals | Contact" retrieved for many questions.', 'symptoms': ul('Navigation text in citations.'), 'impact': 'Noise and wasted tokens.',
         'investigation': ol('Search chunks for menu text.'), 'root_cause': 'No boilerplate removal.', 'mitigation': 'Stop-list.',
         'solution': 'Parse HTML; skip nav, footer, scripts and banners; keep main content with heading paths.',
         'steps': ol('HTML parser.', 'Skip regions.', 'Check.'), 'code': snippet('Skip regions', '''SKIP = {"nav", "footer", "script", "style", "head"}''', 'python', 'illustrative'),
         'alternatives': ul('Export content from the CMS directly.'), 'tradeoffs': 'Site-specific rules.', 'validation': 'Boilerplate count zero.', 'monitoring': 'Duplicate chunk text.',
         'interview': '"Use the structure the HTML already gives you."'},
    ],
    'questions': [
        Q(1, 'E', 'boiler', 'Conceptual', 'What is boilerplate in documents?', 'Repeats.', 'Repeated non-content text: headers, footers, menus, banners, legal notices.', 'Cleaning.', 'Content.', 'Indexing menus.', 'Remove.'),
        Q(2, 'E', 'pdf', 'Conceptual', 'Name three problems of raw PDF text.', 'Layout.', 'Headers and footers on each page, hyphenated words, sentences split across pages, flattened tables.', 'Parsing.', 'None.', 'Indexing raw text.', 'Clean.', '#lab'),
        Q(3, 'E', 'path', 'Multiple choice', 'What does a heading path add to a chunk?', 'Context.', 'The section context, such as "Runbook: filter high headloss > Checks", for retrieval and citation.', 'Chunking.', 'Nothing.', 'Context-free chunks.', 'Path.', '#lab',
          options=['Section context for retrieval and citation', 'A security label', 'A random id', 'The page count'], answer=0),
        Q(4, 'E', 'table', 'Conceptual', 'How do you keep a table row meaningful in a chunk?', 'Headers.', 'Write the column names with each value, or keep the table whole.', 'Tables.', 'Drop tables.', 'Orphan rows.', 'Headers.', '#lab'),
        Q(5, 'I', 'fixed', 'Scenario', 'Why did fixed 40-word chunks keep only 5 of 10 answers?', 'Boundaries.', 'Chunks cut through sentences, lists and tables, and raw text had headers between parts of a sentence.', 'Chunking.', 'Too few words.', 'Blind boundaries.', 'Structure.', '#lab'),
        Q(6, 'I', 'sentence', 'Scenario', 'Sentence chunks keep sentences whole. Why did they still fail?', 'Grouping.', 'Facts that belong together (two checklist items, a table) end up in separate chunks.', 'Chunking.', 'They did not.', 'Over-splitting.', 'Group by section.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Find header lines that repeat on most pages.', 'Count.', "from collections import Counter\ndef headers(pages):\n    first = Counter(p.splitlines()[0] for p in pages)\n    return {line for line, n in first.items() if n >= len(pages) - 1}", 'Cleaning.', 'Hard-code.', 'Missing variants.', 'Frequency.', '#lab',
          output="{'CORVANE ENGINEERING | FB-200 Filter Backwash Manual | Confidential'}"),
        Q(8, 'I', 'coding2', 'Coding', 'Check that all phrases an answer needs are in one chunk.', 'All.', "def intact(chunk_text, phrases):\n    t = ' '.join(chunk_text.split())\n    return all(p in t for p in phrases)", 'Evaluation.', 'Any phrase.', 'Partial answers counted.', 'All phrases.', '#lab',
          output='structure-aware: 10 of 10 intact'),
        Q(9, 'A', 'measure', 'Scenario', 'How would you choose a chunk size?', 'Measure.', 'Build questions with known answer phrases, measure intact answers and retrieval for several strategies and sizes, and pick the best trade-off.', 'Method.', 'Copy a default.', 'Guessing.', 'Evaluate.', '#lab'),
        Q(10, 'A', 'scanned', 'Scenario', 'Some PDFs return empty text. What now?', 'OCR.', 'They are likely scanned images; route them to OCR, check quality, and flag low-confidence pages.', 'Parsing.', 'Skip.', 'Silent gaps.', 'OCR route.', '#concepts'),
        Q(11, 'A', 'store', 'Scenario', 'Why store raw files, elements and chunks separately?', 'Rebuild.', 'So you can change chunking without re-parsing and change parsers without re-collecting, with versions for each.', 'Architecture.', 'Space.', 'Single-stage pipelines.', 'Layers.', '#concepts'),
        Q(12, 'A', 'quality', 'Scenario', 'Which quality checks belong in an ingestion pipeline?', 'Checks.', 'Empty pages, odd character rates, boilerplate in chunks, chunk size spread, parse failures by source, duplicates.', 'Quality.', 'None.', 'Indexing garbage.', 'Quarantine.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Corvane\'s document ingestion pipeline.', 'Stages.', 'Collect with change detection; store raw; parse by type (PDF, OCR, HTML, Markdown, Office); clean; elements with heading paths and tables; structure-aware chunks with metadata; quality checks and quarantine; versioned outputs.', 'Synthesis.', 'One script.', 'No quality gates.', 'Layered pipeline.', '#concepts'),
        Q(14, 'X', 'cross', 'Open-ended', 'An answer needs facts from two sections. How do you handle it?', 'Options.', 'Retrieve several chunks (k > 1), add parent-section or neighbour expansion, or create summary chunks for documents.', 'Design.', 'Giant chunks.', 'One-chunk assumption.', 'Expansion.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Library parser, layout toolkit or managed service?', 'Fit.', 'Test on your hardest documents; weigh quality, cost per page, data residency and control; keep outputs in your own element format to stay portable.', 'Decision.', 'Cheapest.', 'Untested choice.', 'Bake-off.', '#concepts'),
    ],
    'mistakes': [
        M('Indexing raw extracted text', 'Fast.', 'Boilerplate and broken sentences.', 'Clean and structure first.', 'Quick prototypes.'),
        M('One chunk size for everything', 'Simple.', 'Cuts tables and lists.', 'Structure-aware chunking.', 'Uniform prose.'),
        M('Dropping tables', 'Hard to parse.', 'Lost facts.', 'Rows with headers.', 'Decorative tables.'),
        M('No way to re-chunk', 'Single pass.', 'Costly changes.', 'Store layers separately.', 'None.')],
    'decision': {'intro': 'Which chunking for which content?', 'rows': [
        ('Manuals with sections', 'Structure-aware', 'Keeps context.'),
        ('Long uniform prose', 'Fixed size with overlap', 'Simple.'),
        ('Tables', 'Rows with headers or whole table', 'Meaning.'),
        ('Short FAQs', 'One chunk per entry', 'Natural unit.')]},
    'assessment': {
        'quiz': [
            Z('Fix', 'Intact answers with fixed 40 words?', ['5 of 10', '10 of 10', '7 of 10', '9 of 10'], 'Blind cuts.'),
            Z('Clean', 'Intact with cleaned text, fixed with overlap?', ['9 of 10', '5 of 10', '7 of 10', '10 of 10'], 'Cleaning helps.'),
            Z('Struct', 'Intact with structure-aware chunks?', ['10 of 10', '9 of 10', '7 of 10', '5 of 10'], 'Sections.'),
            Z('Boil', 'Boilerplate chunks with structure-aware?', ['0', '7', '9', '3'], 'Cleaned.'),
            Z('Head', 'Pages with the repeated header?', ['3 of 3', '1 of 3', '2 of 3', '0'], 'Frequency.'),
            Z('Row', 'How are table rows stored?', ['With column names', 'As raw columns', 'Dropped', 'As images'], 'Meaning.')],
        'assignment': '<p>Take three real documents of different formats. Clean and parse them into elements, chunk them two ways, write eight questions with answer phrases, and report intact-answer rates.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: cleaning 3, elements 2, chunking comparison 3, report 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Clean before chunking.', 'Use document structure.', 'Keep table headers with rows.', 'Carry heading paths and metadata.', 'Measure intact answers.', 'Store raw, elements and chunks separately.'],
        'terms': [('Boilerplate', 'Repeated non-content.'), ('Element', 'Typed parsed unit.'), ('Heading path', 'Section context.'), ('Overlap', 'Shared words between chunks.'), ('Quarantine', 'Hold failed documents.')],
        'configs': [('clean_pdf', 'ingest.py', 'Header, footer, hyphen repair'), ('parse_html', 'ingest.py', 'Skip boilerplate'), ('structure_chunks', 'ingest.py', 'max_words'), ('QUESTIONS', 'ingest.py', 'Answer phrases')],
        'practices': ['Test on worst documents.', 'Version parsers and chunkers.', 'Monitor boilerplate rate.', 'Quarantine failures.'],
        'talking': ['Clean, structure, then chunk.', 'Tables need headers.', 'Measure, do not guess.']},
    'references': [
        {'title': 'pypdf documentation', 'url': 'https://pypdf.readthedocs.io/en/stable/', 'version': 'current', 'note': 'Pure-Python PDF text extraction.'},
        {'title': 'PyMuPDF documentation', 'url': 'https://pymupdf.readthedocs.io/en/latest/', 'version': 'current', 'note': 'Fast PDF parsing with layout.'},
        {'title': 'Unstructured open-source overview', 'url': 'https://docs.unstructured.io/open-source/introduction/overview', 'version': 'current', 'note': 'Element-based parsing toolkit.'},
        {'title': 'Python html.parser', 'url': 'https://docs.python.org/3/library/html.parser.html', 'version': '3.x', 'note': 'Standard-library HTML parsing used in the lab.'},
        {'title': 'Amazon Textract', 'url': 'https://aws.amazon.com/textract/', 'version': 'current', 'note': 'Managed OCR and table extraction.'}],
}
