"""Chapter: Compression, encoding and Bloom filters (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/encoding. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'compression-encoding-bloom',
    'title': 'Compression, Encoding and Bloom Filters',
    'description': 'How dictionary, run-length, delta and bit-packing encodings shrink columns, where general '
                   'compression fits, and how Bloom filters skip files.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library: zlib, hashlib). Parquet encodings as described in its specification.',
    'lab_minutes': 35,
    'prerequisites': ['Columnar file formats (this module).'],
    'objectives': [
        'Explain dictionary, run-length, delta and bit-packing encodings and when each helps.',
        'Explain why sort order changes encoded size.',
        'Place general compression codecs after encoding and choose between them.',
        'Explain how a Bloom filter answers "definitely not here" or "maybe here".',
        'Size a Bloom filter from a target false-positive rate.',
    ],
    'why': '<p>Calder Mutual\'s claims table had a four-value status column stored as text in every row, sorted claim ids stored as full numbers, and lookups by policy id that opened every file to find one policy. Each was a small waste repeated millions of times.</p>'
           '<p>The lab measures the fixes on 100,000 rows. A dictionary turns 650,062 bytes of status text into 25,026 bytes. Run-length encoding makes it bigger in load order (75,100 runs) but only 4 runs once sorted. Delta encoding turns sorted ids into a column of ones that packs into 1 bit per row. A Bloom filter with 10 bits per key answers "not in this file" for all but about 0.85% of absent keys, close to what the formula predicts, and never misses a key that is present.</p>',
    'roles': ['Data Engineer', 'Database Engineer', 'Data Architect'],
    'outcomes': ['Encodings you can recognise and reason about.', 'A codec choice.', 'A Bloom filter sizing rule.'],
    'concepts': {
        'simple': ul(
            '<strong>Encoding</strong>: a cheaper way to write values that uses what you know about them (few distinct values, runs, small steps).',
            '<strong>Compression</strong>: a general algorithm (zlib/gzip, Snappy, LZ4, Zstandard) that finds repeated bytes.',
            '<strong>Dictionary encoding</strong>: store each distinct value once and a small code per row.',
            '<strong>Run-length encoding (RLE)</strong>: store a value and how many times it repeats.',
            '<strong>Bloom filter</strong>: a small bit array that says a key is definitely absent or possibly present.'),
        'intermediate': '''
<p><strong>Dictionary encoding</strong> fits columns with few distinct values: status, region, country, product code. Four statuses need 2 bits per row, so 100,000 rows take 25,000 bytes of codes plus a tiny dictionary. Parquet tries dictionary encoding first and falls back to plain encoding when the dictionary grows too large.</p>
<p><strong>Run-length encoding</strong> needs runs. In load order the status changes most rows, so the lab makes 75,100 runs and RLE is larger than plain text. Sorted, there are 4 runs and the column takes 42 bytes. Parquet combines RLE with bit-packing for dictionary codes, so sorting helps the codes too.</p>
<p><strong>Delta encoding and bit-packing</strong> fit integers and timestamps that change in small steps. Sorted claim ids differ by 1, so after delta encoding every value fits in 1 bit. Random amounts up to 49,999 still need 16 bits each: bit-packing helps (200,000 bytes against 578,590 as text) but delta does not.</p>''',
        'advanced': '''
<p><strong>Compression on top.</strong> General codecs work on the encoded bytes. In the lab zlib turns the status text into 47,126 bytes, which is still larger than the dictionary encoding (25,026) before any compression. Encode first, then compress. Codecs trade CPU for size: Snappy and LZ4 favour speed, gzip and Zstandard favour ratio, and Zstandard offers levels. Measure on your data and your query pattern rather than trusting a general ranking.</p>
<p><strong>Bloom filters.</strong> Adding a key sets k bits chosen by hashing. A lookup checks the same k bits: if any is 0 the key is definitely absent; if all are 1 it may be present. The false-positive rate is about (1 - e<sup>-kn/m</sup>)<sup>k</sup> for m bits, n keys and k hashes, and the best k is about (m/n)·ln 2. In the lab 10 bits per key give 0.85% measured against 0.82% from the formula. False negatives never happen.</p>
<p><strong>Where they are used.</strong> LSM engines keep a Bloom filter per file so point reads skip files that cannot hold the key. Parquet can store Bloom filters per column chunk for equality filters on high-cardinality columns, where min/max statistics are useless because every chunk spans the whole range. Lakehouse tools use them for the same reason, and joins can use them to drop rows early.</p>''',
        'architect': '''
<p><strong>Layout decides size.</strong> Sorting by low-cardinality columns first (region, status) creates long runs; then dates or ids inside them give small deltas. The same rows can differ several-fold in size by order alone. Size affects storage, scan time and network transfer.</p>
<p><strong>Choosing a codec.</strong> Hot, frequently scanned tables often favour fast decompression; archives favour ratio. Many teams settle on Snappy or Zstandard for Parquet. Change one table, measure bytes and query time, then roll out.</p>
<p><strong>Choosing Bloom filters.</strong> Add them for columns used in equality lookups that are high cardinality and not the sort key (policy id, customer id, device id). Do not add them for range filters, low-cardinality columns (dictionary and statistics do better) or columns nobody filters on. Size them from a target false-positive rate and the expected distinct count per file.</p>
<p><strong>Data engineering links.</strong> Kafka producers compress batches; Spark and warehouses choose Parquet codecs; data transfer costs follow compressed size. Encodings also matter in memory: engines can often filter dictionary codes without decoding the strings.</p>''',
    },
    'diagrams': [
        {'id': 'enc', 'title': 'Four encodings on the lab columns',
         'caption': 'From the lab, 100,000 rows. Sizes in bytes before general compression.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="en9-t en9-d" class="dg">
<title id="en9-t">Encoded sizes</title>
<desc id="en9-d">Status column: plain 650,062 bytes, dictionary 25,026, RLE in load order 788,498, RLE sorted 42. Claim id: plain 800,000, delta plus 1-bit packing 12,500. Amount: plain 578,590, 16-bit packing 200,000.</desc>
<g class="dg-txt"><text x="10" y="24">status</text><text x="10" y="134">claim_id</text><text x="10" y="184">amount</text></g>
<rect class="dg-warn" x="120" y="12" width="400" height="16" rx="2"/><rect class="dg-acc" x="120" y="34" width="15" height="16" rx="2"/><rect class="dg-warn" x="120" y="56" width="485" height="16" rx="2"/><rect class="dg-acc" x="120" y="78" width="2" height="16" rx="1"/>
<rect class="dg-warn" x="120" y="122" width="492" height="16" rx="2"/><rect class="dg-acc" x="120" y="144" width="8" height="16" rx="1"/>
<rect class="dg-warn" x="120" y="172" width="356" height="16" rx="2"/><rect class="dg-acc" x="120" y="194" width="123" height="12" rx="2"/>
<g class="dg-mut"><text x="528" y="25">plain 650,062</text><text x="142" y="47">dictionary 25,026</text><text x="300" y="69">RLE, load order 788,498</text><text x="130" y="91">RLE sorted: 42</text>
<text x="300" y="135">plain 800,000</text><text x="136" y="157">delta + 1-bit: 12,500</text><text x="484" y="185">plain 578,590</text><text x="250" y="204">16-bit: 200,000</text></g></svg>'''},
        {'id': 'bloom', 'title': 'A Bloom filter',
         'caption': 'From the lab. Absent keys are rejected unless all their bits happen to be set.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="bl-t bl-d" class="dg">
<title id="bl-t">Bloom filter lookups</title>
<desc id="bl-d">A key added to the filter sets three bits. Looking up a present key finds all its bits set: maybe present, then read the file. An absent key with a zero bit is definitely absent: skip the file. Rarely an absent key finds all bits set by other keys: a false positive, 0.85 percent at 10 bits per key in the lab.</desc>
<g class="dg-line"><line x1="100" y1="40" x2="190" y2="80"/><line x1="100" y1="40" x2="310" y2="80"/><line x1="100" y1="40" x2="430" y2="80"/></g>
<rect class="dg-box" x="160" y="80" width="400" height="26" rx="3"/>
<g class="dg-txt"><text x="10" y="40">add P0000042</text><text x="172" y="98">0 1 0 0 1 0 0 0 1 0 1 0 0 1 0 1 0 0 1 0</text></g>
<rect class="dg-acc" x="10" y="130" width="190" height="50" rx="6"/><rect class="dg-box" x="220" y="130" width="190" height="50" rx="6"/><rect class="dg-warn" x="430" y="130" width="200" height="50" rx="6"/>
<g class="dg-txt"><text x="22" y="150">a bit is 0</text><text x="232" y="150">all bits 1, key added</text><text x="442" y="150">all bits 1 by chance</text></g>
<g class="dg-mut"><text x="22" y="170">definitely absent: skip</text><text x="232" y="170">maybe: read the file</text><text x="442" y="170">false positive: 0.85%</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Measure encoded sizes on realistic columns and test a Bloom filter against its formula.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Sizes are counted by simple rules (text plus a separator, 4-byte run counts); real formats differ in detail.</p>',
        'steps': [
            '<strong>Read</strong> <code>colenc.py</code>. For each encoding, say what property of the data it relies on.',
            '<strong>Run</strong> <code>python encoding_lab.py</code>. Why is RLE larger than plain text in load order?',
            '<strong>Sort</strong> the status column by region first, then status. How many runs now?',
            '<strong>Encode</strong> claim dates as days since 2026-01-01 with delta and bit-packing. How many bits per row?',
            '<strong>Compress</strong> the dictionary codes with zlib. Is encode-then-compress smaller than compress alone?',
            '<strong>Size</strong> a Bloom filter for 1% false positives on 1 million keys using the formula, then check it in the lab.',
        ],
        'code': [
            tested('colenc.py: dictionary, RLE, delta, bit-packing', 'encoding/colenc.py'),
            tested('bloom.py: Bloom filter', 'encoding/bloom.py'),
            tested('encoding_lab.py', 'encoding/encoding_lab.py', 'encoding/encoding_lab'),
            tested('test_encoding.py', 'encoding/test_encoding.py'),
        ],
        'verify': ul('Status: dictionary 25,026 bytes; RLE 75,100 runs unsorted, 4 sorted.', 'Claim id: delta values all 1; 12,500 bytes packed.', 'Bloom filter at 10 bits per key: 0.85% false positives (formula 0.82%), no false negatives.'),
        'extend': ul('Add a counting Bloom filter that supports deletes.', 'Try other codecs from the standard library (bz2, lzma) and compare.'),
    },
    'scenarios': [
        {'id': 'sc-sort', 'title': 'Half the storage by sorting', 'industry': 'Insurance', 'kind': 'Sort order', 'context': 'Claim events were written in arrival order.', 'architecture': 'Parquet tables in a lakehouse.', 'volume': 'Illustrative.',
         'problem': 'Files were larger and scans slower than expected.', 'symptoms': ul('Dictionary codes in short runs.', 'Low compression on status and region.'), 'impact': 'Storage and scan costs.',
         'investigation': ol('Rewrote one partition sorted by region, status and date; compared sizes.'), 'root_cause': 'Random order broke runs.', 'mitigation': 'None needed.',
         'solution': 'Compaction rewrites each partition sorted by low-cardinality columns first, then date.',
         'steps': ol('Choose sort keys.', 'Sort during compaction.', 'Measure size and scans.'), 'code': snippet('Sort within partitions on rewrite (Spark SQL)', '''INSERT OVERWRITE silver.claims PARTITION (claim_month = '2026-03')
SELECT claim_id, policy_id, claim_date, region, status, amount
FROM silver.claims
WHERE claim_month = '2026-03'
SORT BY region, status, claim_date;''', 'sql', 'untested'),
         'alternatives': ul('Clustering features of the table format.'), 'tradeoffs': 'Sort cost on rewrite.', 'validation': 'Same rows, smaller files.', 'monitoring': 'Bytes per row.',
         'interview': '"Order is free compression."'},
        {'id': 'sc-lookup', 'title': 'Opening every file for one policy', 'industry': 'Insurance', 'kind': 'Point lookups', 'context': 'Support staff looked up all claims for one policy id.', 'architecture': 'Parquet sorted by claim date.', 'volume': 'Illustrative.',
         'problem': 'Each lookup scanned the whole table.', 'symptoms': ul('Min/max on policy id spanned everything.'), 'impact': 'Slow support screens.',
         'investigation': ol('Checked statistics for policy_id.'), 'root_cause': 'High-cardinality equality filter on an unsorted column.', 'mitigation': 'A cached extract.',
         'solution': 'Bloom filters on policy_id per file, plus a small operational lookup table for the support screen.',
         'steps': ol('Enable Bloom filters for the column.', 'Size for expected keys per file.', 'Measure files skipped.'), 'code': snippet('Parquet Bloom filter option (Spark, untested here)', '''df.write \\
  .option("parquet.bloom.filter.enabled#policy_id", "true") \\
  .option("parquet.bloom.filter.expected.ndv#policy_id", "200000") \\
  .parquet("s3://lake/silver/claims/")''', 'python', 'untested'),
         'alternatives': ul('Sort by policy id in a second copy.', 'Serve lookups from a database.'), 'tradeoffs': 'Filter size per file.', 'validation': 'Files read per lookup.', 'monitoring': 'Lookup latency.',
         'interview': '"Min and max cannot help when every file spans everything."'},
        {'id': 'sc-codec', 'title': 'Changing codec without measuring', 'industry': 'Media', 'kind': 'Codec choice', 'context': 'A team switched all tables to the highest compression level.', 'architecture': 'Parquet with a general codec.', 'volume': 'Illustrative.',
         'problem': 'Storage fell slightly; write jobs became much slower.', 'symptoms': ul('CPU-bound writers.'), 'impact': 'Missed load windows.',
         'investigation': ol('Measured size and time per codec on a sample.'), 'root_cause': 'Trading lots of CPU for little size.', 'mitigation': 'Rolled back hot tables.',
         'solution': 'A codec per table class (hot or archive), chosen by measured size and write and read time.',
         'steps': ol('Sample.', 'Measure.', 'Choose per class.'), 'code': snippet('Codec setting (Spark)', '''spark.conf.set("spark.sql.parquet.compression.codec", "zstd")''', 'python', 'untested'),
         'alternatives': ul('Higher levels only for archives.'), 'tradeoffs': 'Size versus CPU.', 'validation': 'Job times and sizes.', 'monitoring': 'Write duration.',
         'interview': '"Measure the codec on your data."'},
    ],
    'questions': [
        Q(1, 'E', 'dict', 'Conceptual', 'When does dictionary encoding help?', 'Few distinct values.', 'When a column has few distinct values: each is stored once and rows hold small codes (2 bits for 4 values).', 'Low cardinality.', 'Plain encoding for unique values.', 'Using it on unique ids.', 'Few values, small codes.'),
        Q(2, 'E', 'rle', 'Multiple choice', 'Why was RLE larger than plain text for the status column in load order?', 'Runs.', 'The value changed most rows, so there were 75,100 runs, each costing a value and a count.', 'RLE needs long runs.', 'Sort first.', 'Assuming RLE always shrinks data.', 'No runs, no gain.', '#lab',
          options=['Values changed most rows, so runs were short', 'The dictionary was too big', 'zlib was applied twice', 'The column was numeric'], answer=0),
        Q(3, 'E', 'delta', 'Conceptual', 'What makes delta encoding effective?', 'Small steps.', 'Values that change by small amounts, such as sorted ids or timestamps: differences are small and pack into few bits.', 'Sorted numeric data.', 'Bit-packing alone.', 'Using delta on random values.', 'Small differences, few bits.'),
        Q(4, 'E', 'bloom', 'Conceptual', 'What can a Bloom filter tell you?', 'Two answers.', 'That a key is definitely absent, or possibly present. It never misses a present key but can wrongly say "maybe" for an absent one.', 'Skip files cheaply.', 'An index.', 'Treating "maybe" as "yes".', 'No means no; maybe means check.'),
        Q(5, 'I', 'sql', 'SQL', 'Table claims(claim_id, region, status). Return each column\'s distinct count, to find dictionary candidates.', 'Count distinct.', "SELECT 'claim_id' AS col, COUNT(DISTINCT claim_id) AS distinct_values FROM claims\nUNION ALL\nSELECT 'region', COUNT(DISTINCT region) FROM claims\nUNION ALL\nSELECT 'status', COUNT(DISTINCT status) FROM claims;", 'Low counts are candidates.', 'Engine statistics tables.', 'Guessing.', 'Measure cardinality.', '#lab',
          output='With 6 claims in 2 regions and 3 statuses: claim_id 6, region 2, status 3.'),
        Q(6, 'I', 'coding', 'Coding', 'Write rle_decode(runs) that turns [(value, count), ...] back into a list.', 'Expand.', 'def rle_decode(runs):\n    out = []\n    for value, count in runs:\n        out.extend([value] * count)\n    return out', 'Decoding is simple and fast.', 'itertools.repeat.', 'Off-by-one counts.', 'Expand each run.', '#lab',
          output="[('a', 3), ('b', 1)] gives ['a', 'a', 'a', 'b']."),
        Q(7, 'I', 'order', 'Scenario', 'How does sort order change file size?', 'Runs and deltas.', 'Sorting by low-cardinality columns creates long runs for RLE and dictionary codes, and sorting numbers gives small deltas; the same rows can shrink a lot.', 'Encodings rely on order.', 'Clustering.', 'Ignoring order when writing.', 'Order is free compression.', '#scenarios'),
        Q(8, 'I', 'codec', 'Technology selection', 'How would you choose between Snappy and Zstandard for a hot table?', 'Measure.', 'Write a sample with each, measure size, write time and query time on typical queries; pick the best balance for the table\'s use.', 'Trade CPU for size.', 'Per table class.', 'Choosing by reputation.', 'Measure on your data.', '#scenarios'),
        Q(9, 'A', 'size', 'Architecture design', 'Size a Bloom filter for 1 million keys per file at about 1% false positives.', 'Formula.', 'About 9.6 bits per key, so roughly 9.6 million bits (about 1.2 MB), with k = 7 hashes; check by measuring.', 'm/n ≈ -ln(p)/(ln 2)².', 'Use the library\'s sizing.', 'Guessing a size.', 'About 10 bits per key for 1%.', '#concepts'),
        Q(10, 'A', 'which', 'Scenario', 'Which columns deserve Bloom filters in a claims table: claim_date, status, policy_id, amount?', 'Equality, high cardinality.', 'policy_id: high cardinality, used for equality lookups, not the sort key. Not claim_date (sorted, ranges), status (low cardinality), or amount (ranges).', 'Match the filter type.', 'Secondary copy sorted by policy.', 'Adding filters to every column.', 'Equality on high cardinality.', '#concepts'),
        Q(11, 'A', 'encodefirst', 'Debugging', 'zlib on raw status text gave 47,126 bytes; the dictionary gave 25,026. What should the pipeline do?', 'Both.', 'Encode first, then compress the encoded bytes; encodings exploit structure that general compression only partly finds.', 'Layered.', 'Rely on the format\'s defaults.', 'Compression alone.', 'Encode, then compress.', '#lab'),
        Q(12, 'A', 'lsm', 'Scenario', 'Why do LSM engines keep Bloom filters per file?', 'Point reads.', 'A point read would otherwise check many runs; the filter lets it skip files that cannot hold the key, cutting read amplification.', 'Fewer probes.', 'Larger compaction.', 'Expecting help for range scans.', 'Skip files for point reads.', '#concepts'),
        Q(13, 'X', 'fp', 'Open-ended', 'Why did measured false positives differ slightly from the formula?', 'Approximation.', 'The formula assumes independent, uniform bit choices and large m; real hashing and a finite sample of 50,000 absent keys give small differences. Expect closeness, not equality.', 'Statistics.', 'More samples.', 'Treating the formula as exact.', 'Close, not equal.', '#lab'),
        Q(14, 'X', 'predicate', 'Open-ended', 'How can an engine filter dictionary-encoded data without decoding it?', 'Codes.', 'Translate the predicate into codes (status = \'paid\' becomes code 1) and compare integers; if the value is not in the dictionary, skip the chunk entirely.', 'Work on codes.', 'Decode then filter.', 'Assuming filters need strings.', 'Filter on codes.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Plan encoding, compression and Bloom filters for a 2-billion-row claims events table.', 'Layered plan.', 'Parquet with default dictionary and RLE; sort within partitions by region, status, then event time; delta for timestamps and ids; a measured codec choice; Bloom filters on policy_id; regular compaction; publish bytes per row and files skipped per lookup.', 'Layout plus measurement.', 'Rely only on defaults.', 'Changing many settings at once.', 'Order, encode, compress, measure.', '#lab'),
    ],
    'mistakes': [
        M('Ignoring sort order', 'Arrival order is easy.', 'Short runs, large files.', 'Sort on rewrite.', 'Tiny tables.'),
        M('Treating "maybe" as "yes"', 'Misreading Bloom filters.', 'Wrong results.', 'Always check the file.', 'None.'),
        M('Bloom filters on range columns', 'More filters seem better.', 'Wasted space.', 'Equality, high cardinality only.', 'None.'),
        M('Maximum compression everywhere', 'Smallest files.', 'Slow jobs.', 'Measure per table class.', 'Cold archives.')],
    'decision': {'intro': 'Which technique for which column?', 'rows': [
        ('Few distinct values', 'Dictionary', 'Small codes.'),
        ('Long runs after sorting', 'RLE', 'Value plus count.'),
        ('Sorted numbers or times', 'Delta plus bit-packing', 'Small differences.'),
        ('Equality on high cardinality', 'Bloom filter', 'Skip files.'),
        ('Everything', 'A measured codec', 'Size versus CPU.')]},
    'assessment': {
        'quiz': [
            Z('Dict', 'Dictionary-encoded size of the status column?', ['25,026 bytes', '650,062 bytes', '42 bytes', '788,498 bytes'], 'From the lab.'),
            Z('Runs', 'Runs in the sorted status column?', ['4', '75,100', '100,000', '1'], 'One per value.'),
            Z('Delta', 'Bits per row for delta-encoded sorted ids?', ['1', '16', '23', '32'], 'All differences are 1.'),
            Z('FN', 'How many false negatives did the Bloom filter give?', ['0', 'About 1%', 'About 15%', 'It depends on k'], 'Never.'),
            Z('FP', 'Measured false positives at 10 bits per key?', ['0.85%', '14.57%', '2.19%', '0.06%'], 'Close to 0.82%.'),
            Z('Order', 'Which comes first in a format pipeline?', ['Encoding, then compression', 'Compression, then encoding', 'Only compression', 'Only encoding'], 'Encode first.')],
        'assignment': '<p>Take one table you own. Measure the distinct count of each column, the current sort order and the codec. Propose a sort order, codec and any Bloom filters, estimate the effect with the lab model, and if possible rewrite one partition and compare size and query time.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: analysis 3, proposal 3, measurement 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Dictionary for few values.', 'RLE needs runs; sort first.', 'Delta plus bit-packing for sorted numbers.', 'Encode, then compress.', 'Bloom: no means no, maybe means check.'],
        'terms': [('Dictionary encoding', 'Distinct values plus codes.'), ('RLE', 'Value and repeat count.'), ('Delta encoding', 'Differences between neighbours.'), ('Bit-packing', 'Just enough bits per value.'), ('False positive', 'A "maybe" for an absent key.')],
        'configs': [('spark.sql.parquet.compression.codec', 'Spark', 'Parquet codec'), ('parquet.bloom.filter.enabled#col', 'Parquet writer', 'Bloom filter per column'), ('bits per key', 'Bloom sizing', 'About 10 for 1%')],
        'practices': ['Sort on rewrite.', 'Measure codecs.', 'Bloom filters only where they help.'],
        'talking': ['Order is free compression.', 'Min and max cannot help when every file spans everything.', 'Measure the codec on your data.']},
    'references': [
        {'title': 'Apache Parquet: encodings', 'url': 'https://parquet.apache.org/docs/file-format/data-pages/encodings/', 'version': 'current', 'note': 'Dictionary, RLE and bit-packing hybrid, delta encodings.'},
        {'title': 'Apache Parquet: compression', 'url': 'https://parquet.apache.org/docs/file-format/data-pages/compression/', 'version': 'current', 'note': 'Supported codecs.'},
        {'title': 'Apache Parquet: Bloom filter', 'url': 'https://parquet.apache.org/docs/file-format/bloomfilter/', 'version': 'current', 'note': 'Per-column Bloom filters.'},
        {'title': 'RocksDB: Bloom filter', 'url': 'https://github.com/facebook/rocksdb/wiki/RocksDB-Bloom-Filter', 'version': 'current', 'note': 'Bloom filters in an LSM engine.'},
        {'title': 'Python: zlib', 'url': 'https://docs.python.org/3/library/zlib.html', 'version': '3.x', 'note': 'The compression used in the lab.'}],
}
