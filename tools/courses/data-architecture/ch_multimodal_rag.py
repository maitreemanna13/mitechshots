"""Chapter: Multimodal RAG (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/multimodal_rag (Python standard library).
Document-parsing, vision-captioning and multimodal-embedding calls appear as untested snippets.
Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'multimodal-rag',
    'title': 'Multimodal RAG: Tables, Diagrams, Images and Scanned Documents',
    'description': 'Index tables with their headers, describe diagrams with a vision model, repair OCR identifiers, '
                   'and measure answers per source type.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Parsing, captioning and multimodal embedding services shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['Unstructured data pipelines: PDFs, parsing and chunking (this module).', 'Hybrid search and reranking (this module).'],
    'objectives': [
        'Explain why plain text extraction loses tables, images and scanned pages.',
        'Serialise table rows with their headers so each value keeps its meaning.',
        'Choose between captioning images, multimodal embeddings and multi-vector retrieval.',
        'Repair OCR errors in identifiers without corrupting ordinary words, and flag low-quality scans.',
        'Evaluate retrieval and answers separately for each source type.',
    ],
    'why': '<p>A large share of Corvane Engineering\'s knowledge is not prose: specification tables, piping diagrams and scanned work orders. A text-only pipeline handles them silently and badly. Tables become a row of numbers with no headers. A diagram becomes a file name. A scan turns "P-210" into "P-21O".</p>'
           '<p>The lab runs 36 questions, 12 per source type, through the same retriever and a strict reader that answers only when the text states the fact. With text-only extraction the reader answers 0 of 12 table questions, 0 of 12 diagram questions and 7 of 12 scan questions. The structure-aware pipeline (rows with headers, image captions, identifier repair) answers 12, 11 and 12. The one miss is real: the captioner left out a small label on 3 of 30 diagrams. That is why image descriptions need their own quality check.</p>',
    'roles': ['AI Application Developer', 'Data Engineer', 'Document Processing Engineer', 'Data Architect'],
    'outcomes': ['A per-source ingestion design for tables, images and scans.', 'An evaluation split by source type.', 'An OCR quality and repair step.'],
    'concepts': {
        'simple': ul(
            '<strong>Multimodal RAG</strong>: retrieval over more than plain text: tables, charts, diagrams, photos, scanned pages, sometimes audio and video.',
            '<strong>Table serialisation</strong>: turning each row into a sentence or key-value line that repeats the column headers.',
            '<strong>Image captioning</strong>: a vision-language model writes a text description of an image so it can be searched with text.',
            '<strong>OCR</strong>: optical character recognition turns a scanned page into text, with errors such as 0 read as O.',
            '<strong>Multi-vector retrieval</strong>: search a short description, but hand the original object (table, image) to the model that answers.'),
        'intermediate': '''
<p><strong>Tables.</strong> Detect tables during parsing (layout-aware PDF parsers, HTML table tags, spreadsheet sources) and keep them out of the prose chunker. Serialise each row with the headers: "Pump P-201 specification: max pressure 4 bar, flow 110 m3/h, ...". Large tables can also be loaded into a database and queried with SQL by a tool; the RAG index then holds a description of the table, not its cells.</p>
<p><strong>Images.</strong> Two routes. Caption: a vision model describes each image once at indexing time, and the caption is indexed as text (one model call per image; 30 in the lab). Multimodal embedding: embed images and text into one vector space and search images with text queries directly. Captions are easier to inspect and filter; multimodal embeddings avoid caption errors but are harder to debug.</p>
<p><strong>Scans.</strong> OCR quality varies by page. Keep the engine\'s confidence per page, repair predictable confusions in identifier-shaped tokens, and send low-confidence pages to a better engine or to people.</p>''',
        'advanced': '''
<p><strong>Multi-vector pattern.</strong> Store a retrieval unit (caption, table summary, row text) that points to the original object. At answer time, pass the original to a multimodal model: the image itself, or the table as Markdown. Retrieval stays text-based and cheap, while the answer is grounded in the source rather than in a lossy description.</p>
<p><strong>Targeted OCR repair.</strong> Mapping O to 0 everywhere would turn "Okafor" into "0kafor". The lab applies the mapping only inside tokens shaped like identifiers (prefix, dash, 3 to 4 characters). With a 35% misread rate per digit, scan answers rise from 7 to 12 of 12; at 60% from 3 to 12. Validate repaired ids against a master list where one exists.</p>
<p><strong>Evaluate per source type.</strong> An overall score hides a missing modality: here a pipeline could score 58% overall while answering no table questions. Build questions for each type and track them separately, including abstentions, which show where the reader saw no usable evidence.</p>''',
        'architect': '''
<p><strong>Route by source, not by file type.</strong> A PDF can hold prose, tables, drawings and scanned pages. Parse into typed elements first, then send each element type down its own path: prose to chunking, tables to row serialisation or a database, figures to captioning, scans to OCR with confidence. Record the element type and page as metadata for filters and citations.</p>
<p><strong>Cost and latency.</strong> Vision calls and layout parsing are the expensive steps. Run them once at ingestion, cache by content hash, and re-run only when the document or the model version changes. Answer-time multimodal calls (passing images to the model) cost more tokens than text, so pass the original only for the top one or two hits.</p>
<p><strong>Governance.</strong> Images can contain personal data (faces, names on badges, handwritten notes). Apply the same classification and access rules to captions and OCR text as to the source file, and keep the link from every derived text back to its source.</p>''',
    },
    'diagrams': [
        {'id': 'routes', 'title': 'One document, three ingestion paths',
         'caption': 'Parse into typed elements, then give each type its own path into the same index.',
         'svg': '''<svg viewBox="0 0 660 180" role="img" aria-labelledby="mr-t mr-d" class="dg">
<title id="mr-t">Ingestion paths by element type</title>
<desc id="mr-d">A document is parsed into tables, figures and scanned pages. Tables are serialised row by row with headers, figures are captioned by a vision model, and scans are OCR'd with identifier repair. All go into one index with metadata linking back to the source.</desc>
<rect class="dg-box" x="10" y="70" width="100" height="40"/><text class="dg-txt" x="20" y="95">document</text>
<rect class="dg-box" x="140" y="70" width="80" height="40"/><text class="dg-txt" x="150" y="95">parse</text>
<rect class="dg-acc" x="250" y="15" width="200" height="40"/><text class="dg-txt" x="260" y="40">table: rows with headers</text>
<rect class="dg-acc" x="250" y="70" width="200" height="40"/><text class="dg-txt" x="260" y="95">figure: vision caption</text>
<rect class="dg-acc" x="250" y="125" width="200" height="40"/><text class="dg-txt" x="260" y="150">scan: OCR, repair ids</text>
<rect class="dg-box" x="490" y="70" width="160" height="40"/><text class="dg-txt" x="500" y="88">index + source link</text><text class="dg-mut" x="500" y="104">type, page, file</text>
<g class="dg-line"><line x1="110" y1="90" x2="140" y2="90"/><line x1="220" y1="90" x2="250" y2="35"/><line x1="220" y1="90" x2="250" y2="90"/><line x1="220" y1="90" x2="250" y2="145"/><line x1="450" y1="35" x2="490" y2="90"/><line x1="450" y1="90" x2="490" y2="90"/><line x1="450" y1="145" x2="490" y2="90"/></g></svg>'''},
        {'id': 'results', 'title': 'Correct answers per source type',
         'caption': 'Out of 12 questions per type, same retriever and reader.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="mx-t mx-d" class="dg">
<title id="mx-t">Answers by pipeline and source</title>
<desc id="mx-d">Tables: naive 0, structured 12. Diagrams: naive 0, structured 11. Scans: naive 7, structured 12.</desc>
<text class="dg-txt" x="10" y="30">tables</text><rect class="dg-box" x="120" y="18" width="2" height="14"/><rect class="dg-acc" x="120" y="34" width="300" height="14"/><text class="dg-mut" x="430" y="44">naive 0, structured 12</text>
<text class="dg-txt" x="10" y="75">diagrams</text><rect class="dg-box" x="120" y="63" width="2" height="14"/><rect class="dg-acc" x="120" y="79" width="275" height="14"/><text class="dg-mut" x="430" y="89">naive 0, structured 11</text>
<text class="dg-txt" x="10" y="120">scans</text><rect class="dg-box" x="120" y="108" width="175" height="14"/><rect class="dg-acc" x="120" y="124" width="300" height="14"/><text class="dg-mut" x="430" y="134">naive 7, structured 12</text></svg>'''},
        {'id': 'multivector', 'title': 'Multi-vector retrieval',
         'caption': 'Search the description, answer from the original.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="mv-t mv-d" class="dg">
<title id="mv-t">Multi-vector retrieval</title>
<desc id="mv-d">A question is matched against captions and table summaries. The hit carries a link to the original image or table, which is passed to a multimodal model with the question.</desc>
<rect class="dg-box" x="10" y="40" width="100" height="40"/><text class="dg-txt" x="20" y="65">question</text>
<rect class="dg-box" x="140" y="40" width="150" height="40"/><text class="dg-txt" x="150" y="65">search captions</text>
<rect class="dg-acc" x="320" y="40" width="150" height="40"/><text class="dg-txt" x="330" y="65">fetch original</text>
<rect class="dg-box" x="500" y="40" width="130" height="40"/><text class="dg-txt" x="510" y="65">vision model</text>
<g class="dg-line"><line x1="110" y1="60" x2="140" y2="60"/><line x1="290" y1="60" x2="320" y2="60"/><line x1="470" y1="60" x2="500" y2="60"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Index specification tables, piping diagrams and scanned work orders with a text-only and a structure-aware pipeline, and measure answers per source type.',
        'setup': '<p>Python 3.10 or later, standard library only. The sources are generated: 24 table rows, 30 diagrams described by their true content, 30 work orders. The captioner stands in for a vision model and misses small labels 60% of the time; the OCR step misreads digits in identifiers as look-alike letters at a set rate. Both pipelines use the same keyword retriever (top 3) and the same strict reader, which abstains unless the text states the fact.</p>',
        'steps': [
            '<strong>Run</strong> <code>python mmrag_lab.py</code>. Why does the reader abstain on every naive table question even though the right page is retrieved?',
            '<strong>Change</strong> the naive table chunks to include a header line once per page. Does the reader do better? Why is it still fragile?',
            '<strong>Lower</strong> the captioner miss rate to 0 and then raise it to 1. How does diagram accuracy follow?',
            '<strong>Break</strong> <code>fix_ocr</code> so it applies to every token. Which answers go wrong?',
            '<strong>Add</strong> an OCR confidence per page and route pages below a threshold to a review list.',
        ],
        'code': [
            tested('mmrag.py: sources, OCR, captioner, two pipelines, retriever and reader', 'multimodal_rag/mmrag.py'),
            tested('mmrag_lab.py', 'multimodal_rag/mmrag_lab.py', 'multimodal_rag/mmrag_lab'),
            tested('test_mmrag.py', 'multimodal_rag/test_mmrag.py'),
        ],
        'verify': ul('Naive pipeline: 0/12 tables, 0/12 diagrams, 7/12 scans.', 'Structure-aware: 12/12, 11/12, 12/12.',
                     'Captions missed a small label on 3 of 30 diagrams.', 'Scans: naive 12, 9, 7, 3 correct at misread rates 0, 0.1, 0.35, 0.6; repaired 12 at every rate.'),
        'extend': ul('Load the specification table into SQLite and answer table questions through a SQL tool instead of retrieval.',
                     'Add a second caption pass that lists every text label in the image and measure the misses again.'),
    },
    'scenarios': [
        {'id': 'sc-tables', 'title': 'Numbers without headers', 'industry': 'Energy', 'kind': 'Tables', 'context': 'An assistant over equipment datasheets in PDF.', 'architecture': 'Text extraction, 800-token chunks.', 'volume': '40,000 datasheets.',
         'problem': 'Answers quote the wrong rating, for example flow instead of pressure.', 'symptoms': ul('Cited chunks are rows of bare numbers.', 'Errors concentrated on table questions.'), 'impact': 'Wrong ratings used in maintenance planning.',
         'investigation': ol('Split evaluation by source element.', 'Inspect chunks from tables.'), 'root_cause': 'Tables flattened to cell text; values lost their column headers.', 'mitigation': 'Tell the model to abstain when the column is unclear.',
         'solution': 'Layout-aware parsing; tables serialised per row with headers; large tables loaded into a database behind a SQL tool.',
         'steps': ol('Table detection.', 'Row serialisation.', 'SQL tool for big tables.', 'Per-type evaluation.'),
         'code': snippet('Row serialisation from a parsed table (untested)', '''def rows_as_text(table, title):
    headers = [h.strip() for h in table.header]
    for row in table.rows:
        pairs = ", ".join(f"{h} {v}" for h, v in zip(headers[1:], row[1:]))
        yield f"{title} {row[0]}: {pairs}."''', 'python', 'untested'),
         'alternatives': ul('Markdown tables as single chunks for small tables.'), 'tradeoffs': 'More chunks; better precision.', 'validation': 'Table question accuracy.', 'monitoring': 'Share of chunks from tables.',
         'interview': '"A value without its header is just a number. Keep the header with every row."'},
        {'id': 'sc-drawings', 'title': 'The drawings nobody could search', 'industry': 'Water', 'kind': 'Images', 'context': 'Engineers ask where isolation valves and bypasses are.', 'architecture': 'Text-only RAG; drawings indexed by file name.', 'volume': '12,000 P&ID drawings.',
         'problem': 'Questions about layout never retrieve a drawing.', 'symptoms': ul('Zero image hits in logs.', 'Engineers search shared drives instead.'), 'impact': 'Time lost; the assistant is ignored for design work.',
         'investigation': ol('Count indexed text per drawing.', 'Sample questions about drawings.'), 'root_cause': 'Images contributed no text.', 'mitigation': 'Index drawing titles from the document register.',
         'solution': 'Caption every drawing with a vision model listing components and labels, index captions with a link to the image, and pass the image to a multimodal model for the top hit.',
         'steps': ol('Caption prompt.', 'Batch captioning.', 'Caption quality sample.', 'Multi-vector answer path.'),
         'code': snippet('Captioning prompt for engineering drawings (untested)', '''Describe this piping and instrumentation diagram for search.
List every equipment tag (pumps P-xxx, valves V-xxx, instruments) exactly as printed.
State how they are connected and name features such as bypasses, relief valves,
drains, strainers and flow meters. Do not guess tags you cannot read; write "unreadable".''', 'text', 'untested'),
         'alternatives': ul('Multimodal embeddings without captions.'), 'tradeoffs': 'Vision cost per drawing.', 'validation': 'Tag recall of captions against the drawing register.', 'monitoring': 'Unreadable tag rate.',
         'interview': '"I index a description, keep the link, and show the model the original."'},
        {'id': 'sc-ocr', 'title': 'Work orders that could not be found by number', 'industry': 'Rail', 'kind': 'Scans', 'context': 'Decades of scanned maintenance records.', 'architecture': 'Default OCR, text indexed as is.', 'volume': '2 million pages.',
         'problem': 'Searching by work order or asset number misses records.', 'symptoms': ul('Ids with O and l in place of 0 and 1.', 'Old scans worse.'), 'impact': 'Audits cannot trace maintenance history.',
         'investigation': ol('Sample ids against the asset master.', 'Measure misread rate by scan year.'), 'root_cause': 'OCR confusions in identifiers.', 'mitigation': 'Fuzzy search on ids.',
         'solution': 'Repair look-alike characters inside identifier-shaped tokens, validate against the master list, re-OCR low-confidence pages with a better engine.',
         'steps': ol('Identifier patterns.', 'Repair and validate.', 'Confidence routing.', 'Re-index.'),
         'code': snippet('Calling a document analysis service and keeping confidence (untested)', '''import boto3

textract = boto3.client("textract")
resp = textract.analyze_document(Document={"S3Object": {"Bucket": b, "Name": key}},
                                 FeatureTypes=["TABLES"])
lines = [(blk["Text"], blk["Confidence"]) for blk in resp["Blocks"] if blk["BlockType"] == "LINE"]
low = [t for t, c in lines if c < 80]     # route to review or a second engine''', 'python', 'untested'),
         'alternatives': ul('Manual transcription for high-value records.'), 'tradeoffs': 'Re-OCR cost.', 'validation': 'Id match rate against master.', 'monitoring': 'Confidence distribution per batch.',
         'interview': '"OCR errors are predictable in identifiers; repair them there and only there."'},
    ],
    'questions': [
        Q(1, 'E', 'loss', 'Conceptual', 'What does plain text extraction lose from tables and images?', 'Structure.', 'Tables lose the link between values and headers; images contribute nothing beyond a file name or alt text.', 'Foundations.', 'Nothing.', 'Assuming text covers it.', 'Structure is meaning.'),
        Q(2, 'E', 'row', 'Conceptual', 'How should a table row be written for retrieval?', 'Headers.', 'As one line per row that repeats the column headers next to each value, with the table title and row key.', 'Tables.', 'Cells joined by spaces.', 'Dropping headers.', 'Key-value text.'),
        Q(3, 'E', 'caption', 'Multiple choice', 'What does captioning an image at indexing time give you?', 'Text.', 'A searchable text description produced once per image by a vision model.', 'Images.', 'A smaller image.', 'Confusing with compression.', 'Searchable text.', '#concepts',
          options=['A searchable text description', 'A compressed image', 'An OCR of the file name', 'A thumbnail'], answer=0),
        Q(4, 'E', 'ocr', 'Conceptual', 'Why do OCR errors hurt identifier search more than word search?', 'Exact match.', 'Identifiers must match exactly; one misread character breaks the match, while a misread word often still shares most of its letters or has synonyms.', 'Scans.', 'They do not.', 'Ignoring ids.', 'Exact strings.'),
        Q(5, 'I', 'abstain', 'Scenario', 'The right table page is retrieved but the reader abstains. Why?', 'Headers.', 'The page holds numbers without headers, so the reader cannot tell which number is the pressure. Serialise rows with headers.', 'Tables.', 'Retriever failure.', 'Blaming retrieval.', 'Readability of evidence.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that repairs look-alike letters only inside identifiers such as P-21O.', 'Pattern.', "import re\nFIX = {'O': '0', 'o': '0', 'l': '1', 'I': '1', 'S': '5', 'B': '8'}\ndef fix_ocr(text):\n    def fix(m):\n        return m.group(1) + '-' + ''.join(FIX.get(c, c) for c in m.group(2))\n    return re.sub(r'\\b([A-Z]{1,2})-([0-9OolISB]{3,4})\\b', fix, text)", 'OCR repair.', 'Global replace.', 'Changing names like Okafor.', 'Scoped repair.', '#lab',
          output='scan, structured: ... pump P-210.'),
        Q(7, 'I', 'multivector', 'Conceptual', 'What is multi-vector retrieval?', 'Two forms.', 'Index a short representation (caption, summary, row text) for search, keep a link to the original, and give the original to the answering model.', 'Patterns.', 'Several embeddings per word.', 'Answering from the caption only.', 'Search small, answer from source.', '#concepts'),
        Q(8, 'I', 'pertype', 'Scenario', 'Overall accuracy is 58%. Why split the evaluation by source type?', 'Hidden zeros.', 'An overall score can hide a source type at zero; per-type scores show which ingestion path is broken.', 'Evaluation.', 'Overall is enough.', 'One number.', 'Per type.', '#lab'),
        Q(9, 'A', 'captionmiss', 'Scenario', 'Diagram accuracy is 11 of 12 and the miss is a small label. How do you improve and monitor captions?', 'Recall of tags.', 'Prompt the model to list every printed tag, run a second pass on dense drawings or tiles, compare caption tags with the drawing register, and track the missing-tag rate.', 'Quality.', 'Accept it.', 'No caption metric.', 'Tag recall.', '#lab'),
        Q(10, 'A', 'mmembed', 'Technology selection', 'Captions or multimodal embeddings for 12,000 drawings?', 'Inspectable.', 'Captions are inspectable, filterable and work with existing text search, at one vision call per image; multimodal embeddings avoid caption errors but are harder to debug and to combine with keyword search. Many teams use captions for search and pass the image at answer time.', 'Decision.', 'Always embeddings.', 'No evaluation.', 'Measure both.', '#concepts'),
        Q(11, 'A', 'bigtable', 'Architecture design', 'A 2-million-row parts table must be answerable. RAG or SQL?', 'Size.', 'Load it into a database and give the model a SQL or API tool; index a description of the table so the router knows it exists. Row chunks at that size waste index space and cannot aggregate.', 'Design.', 'Embed every row.', 'Aggregates by retrieval.', 'Tool for tables.', '#concepts'),
        Q(12, 'A', 'cost', 'Scenario', 'Captioning costs one vision call per image. How do you control it on re-ingestion?', 'Cache.', 'Cache captions by image content hash and model version; recaption only new or changed images or after a model upgrade decided by evaluation.', 'Cost.', 'Recaption nightly.', 'No cache key.', 'Hash plus version.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design ingestion for PDFs mixing prose, tables, drawings and scanned annexes.', 'Typed elements.', 'Layout parsing into typed elements with page numbers; prose to chunker; tables to rows or a database; figures to captions with source links; scans to OCR with confidence, id repair and review routing; one index with type metadata; per-type evaluation; caching by hash and model version.', 'Synthesis.', 'One extractor for all.', 'No per-type checks.', 'Route by element.', '#concepts'),
        Q(14, 'X', 'privacy', 'Open-ended', 'Photos from site inspections may show people. What changes in the pipeline?', 'Classification.', 'Classify images for personal data before captioning, redact or exclude, apply the source access rules to captions, and keep captions from naming people.', 'Governance.', 'Captions are harmless.', 'Ignoring derived text.', 'Same controls as source.', '#concepts'),
        Q(15, 'X', 'debug', 'Debugging', 'Scan accuracy dropped after an OCR engine upgrade. How do you find out why?', 'Compare.', 'Run old and new engines on a fixed sample, compare identifier match rates against the master list and per-character confusions, and check whether the repair patterns still fit the new error profile.', 'Operations.', 'Roll back blindly.', 'No fixed sample.', 'Regression set.', '#concepts'),
    ],
    'mistakes': [
        M('Flattening tables into text', 'Default extractor behaviour.', 'Numbers without meaning.', 'Rows with headers or a database.', 'Tiny tables in prose.'),
        M('Indexing images by file name', 'Text pipeline reused.', 'Images never retrieved.', 'Caption or multimodal embedding.', 'Decorative images.'),
        M('Global OCR character replacement', 'Quick fix.', 'Corrupted names and words.', 'Repair inside identifier patterns only.', 'None.'),
        M('One overall accuracy number', 'Simple dashboard.', 'A missing modality stays hidden.', 'Evaluate per source type.', 'Single-type corpora.'),
        M('Recaptioning everything on each run', 'Simple pipeline.', 'High vision cost.', 'Cache by hash and model version.', 'Model upgrades.')],
    'decision': {'intro': 'Which path for which content?', 'rows': [
        ('Small tables inside documents', 'Row serialisation with headers', 'Each value keeps its meaning.'),
        ('Large tables or aggregates', 'Database plus SQL tool', 'Exact and complete.'),
        ('Diagrams and photos', 'Vision captions with source links', 'Searchable and inspectable.'),
        ('Visual similarity search', 'Multimodal embeddings', 'No caption needed.'),
        ('Scanned pages', 'OCR with confidence and identifier repair', 'Predictable errors.')]},
    'assessment': {
        'quiz': [
            Z('Naive', 'Naive pipeline table answers?', ['0 of 12', '12 of 12', '7 of 12', '11 of 12'], 'Headers lost.'),
            Z('Struct', 'Structure-aware diagram answers?', ['11 of 12', '12 of 12', '0 of 12', '7 of 12'], 'One caption miss.'),
            Z('Misses', 'Diagrams where the captioner missed a small label?', ['3 of 30', '0 of 30', '12 of 30', '30 of 30'], 'Small labels.'),
            Z('OCR', 'Naive scan answers at misread rate 0.6?', ['3 of 12', '12 of 12', '7 of 12', '0 of 12'], 'Identifiers broken.'),
            Z('Calls', 'Vision calls at indexing time for 30 diagrams?', ['30', '1', '0', '300'], 'One per image.'),
            Z('Repair', 'Where should OCR repair apply?', ['Inside identifier-shaped tokens', 'Every token', 'Only names', 'Nowhere'], 'Scoped repair.')],
        'assignment': '<p>Take 20 mixed documents from your domain (or extend the lab). Build questions per source type, ingest them with a text-only and a structure-aware path, and report accuracy and abstentions per type. Recommend the ingestion design and estimate the vision and parsing cost for the full corpus.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: per-type evaluation 4, design 3, cost estimate 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Parse into typed elements first.', 'Tables: rows with headers, or a database.', 'Images: captions with source links, or multimodal embeddings.', 'Scans: OCR confidence and scoped identifier repair.', 'Evaluate per source type, count abstentions.', 'Cache vision output by hash and model version.'],
        'terms': [('Serialisation', 'Writing a row as text with its headers.'), ('Captioning', 'Vision model text description.'), ('Multi-vector', 'Search a summary, answer from the original.'), ('OCR confidence', 'Engine certainty per word or line.'), ('Abstention', 'The reader declines without evidence.')],
        'configs': [('COLUMNS', 'mmrag.py', 'Table headers'), ('caption', 'mmrag.py', 'Vision model stand-in'), ('ocr_rate', 'mmrag.py build', 'OCR misread rate'), ('fix_ocr', 'mmrag.py', 'Identifier repair rule')],
        'practices': ['Per-type question sets.', 'Source link on every derived text.', 'Review queue for low-confidence pages.', 'Same access rules for derived text.'],
        'talking': ['Most enterprise knowledge is not prose.', 'Describe for search, answer from the source.', 'Repair errors where they are predictable.']},
    'references': [
        {'title': 'Unstructured documentation: partitioning', 'url': 'https://docs.unstructured.io/open-source/core-functionality/partitioning', 'version': 'current', 'note': 'Element types from PDFs and images.'},
        {'title': 'Amazon Textract developer guide', 'url': 'https://docs.aws.amazon.com/textract/latest/dg/what-is.html', 'version': 'current', 'note': 'OCR, tables and confidence scores.'},
        {'title': 'Radford et al.: Learning Transferable Visual Models From Natural Language Supervision (CLIP)', 'url': 'https://arxiv.org/abs/2103.00020', 'version': '2021', 'note': 'Joint image-text embeddings.'},
        {'title': 'Faysse et al.: ColPali: Efficient Document Retrieval with Vision Language Models', 'url': 'https://arxiv.org/abs/2407.01449', 'version': '2024', 'note': 'Retrieving page images directly.'},
        {'title': 'Tesseract OCR documentation', 'url': 'https://tesseract-ocr.github.io/tessdoc/', 'version': 'current', 'note': 'Open-source OCR engine.'}],
}
