"""Copy-on-write against merge-on-read for row-level updates, as arithmetic on stated assumptions.

Copy-on-write (Delta and Iceberg defaults, Hudi COW tables): every data file containing an updated row is rewritten
in full. Merge-on-read (Iceberg delete files, Hudi MOR log files, Delta deletion vectors plus new rows): only the
changed rows and a record of what they replace are written; readers merge them until compaction rewrites the files.

Assumptions: updates in a batch are spread evenly, one data file per updated row until every file is touched; each
batch writes one change file per data file it touches; a reader must merge every data file that has pending
changes. Counts are rows and files, not bytes or seconds: what each approach must do, not how fast an engine is.
"""


def touched(updates, files):
    return min(updates, files)


def simulate(files, rows_per_file, updates_per_batch, batches, mode, compact_every=None):
    """Returns dict(written, files_per_read, merged_rows_per_read), the last two as the worst case over the run.

    written: rows written by updates, and by compaction for merge-on-read
    files_per_read: data files plus pending change files a full-table reader opens
    merged_rows_per_read: rows in data files that have pending changes, which a reader must reconcile
    """
    written = change_files = 0
    dirty = 0                         # data files with pending changes
    worst_files, worst_merge = files, 0
    for b in range(1, batches + 1):
        t = touched(updates_per_batch, files)
        if mode == 'cow':
            written += t * rows_per_file
        else:
            written += updates_per_batch * 2          # new row versions plus a delete record per old row
            change_files += t
            dirty = min(files, dirty + t) if updates_per_batch < files else files
            worst_files = max(worst_files, files + change_files)
            worst_merge = max(worst_merge, dirty * rows_per_file)
            if compact_every and b % compact_every == 0:
                written += dirty * rows_per_file      # compaction rewrites the files with pending changes
                change_files = dirty = 0
    return {'written': written, 'files_per_read': worst_files, 'merged_rows_per_read': worst_merge}
