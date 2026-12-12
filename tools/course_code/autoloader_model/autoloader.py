"""A model of Auto Loader's schema handling for JSON files, for learning without Databricks.

From the Databricks documentation for cloudFiles.schemaEvolutionMode:
- addNewColumns (default when no schema is given): new columns are added to the schema, then the stream stops with
  UnknownFieldException; after a restart it processes the file again with the new schema.
- rescue: the schema never changes and the stream does not stop; unknown columns go to _rescued_data.
- failOnNewColumns: the stream stops and stays stopped until the schema is changed or the file is removed.
- none (default when a schema is given): new columns are ignored; nothing is rescued unless a rescued data column is
  configured.
In every mode a value whose type does not match the schema goes to _rescued_data when that column exists (Auto Loader
adds it when it infers the schema), as a JSON object together with the source file path. Files already committed
are recorded in the checkpoint and never read again.
Schema inference for JSON makes every column a string unless cloudFiles.inferColumnTypes is true (infer_types).
Type widening, schema hints, nested data and type inference beyond int, double and string are left out.
"""
import json


class UnknownFieldException(Exception):
    pass


def kind(v):
    return 'int' if isinstance(v, bool) is False and isinstance(v, int) else (
        'double' if isinstance(v, float) else 'string')


def fits(expected, value):
    return value is None or kind(value) == expected or (expected == 'double' and kind(value) == 'int')


class Stream:
    def __init__(self, mode=None, schema=None, rescue=None, infer_types=False):
        self.infer_types = infer_types
        self.mode = mode or ('none' if schema else 'addNewColumns')
        self.schema = dict(schema) if schema else None
        self.rescue = (schema is None) if rescue is None else rescue
        self.committed, self.rows, self.stops = set(), [], 0

    def infer(self, records):
        schema = {}
        for r in records:
            for k, v in r.items():
                schema.setdefault(k, kind(v) if self.infer_types else 'string')
        return schema

    def process(self, path, records):
        """Processes one file. Raises UnknownFieldException when the mode requires the stream to stop."""
        if path in self.committed:
            return
        if self.schema is None:
            self.schema = self.infer(records)
        new = sorted({k for r in records for k in r} - set(self.schema))
        if new and self.mode in ('addNewColumns', 'failOnNewColumns'):
            if self.mode == 'addNewColumns':
                for k in new:
                    self.schema[k] = kind(next(r[k] for r in records if k in r)) if self.infer_types else 'string'
            self.stops += 1
            raise UnknownFieldException(f'{path}: new columns {new}')
        out = []
        for r in records:
            row, rescued = {}, {}
            for k, t in self.schema.items():
                v = r.get(k)
                if v is not None and t == 'string':
                    row[k] = v if isinstance(v, str) else json.dumps(v)
                elif fits(t, v):
                    row[k] = float(v) if t == 'double' and v is not None else v
                else:
                    row[k] = None
                    rescued[k] = v
            for k in r:
                if k not in self.schema:
                    rescued[k] = r[k]
            if self.rescue:
                row['_rescued_data'] = json.dumps(dict(rescued, _file_path=path)) if rescued else None
            out.append(row)
        self.rows += out
        self.committed.add(path)


def run(files, stream, restarts_allowed=5):
    """Feeds files in order, restarting after each stop like a job with retries. Returns the files left
    unprocessed when restarts are exhausted or the mode cannot recover."""
    pending = list(files)
    while pending:
        path, records = pending[0]
        try:
            stream.process(path, records)
            pending.pop(0)
        except UnknownFieldException:
            if stream.mode == 'failOnNewColumns' or stream.stops > restarts_allowed:
                return [p for p, _ in pending]
    return []
