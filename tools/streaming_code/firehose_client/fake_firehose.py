"""An in-memory stand-in for an Amazon Data Firehose stream with an S3 destination, for local tests.

It follows the documented behaviour that the examples depend on:
- put_record / put_record_batch take {'Data': bytes}; a record is at most 1,000 KiB and a batch at most
  500 records or 4 MiB (an over-limit request is rejected as a whole, like the real service);
- put_record_batch can fail individual records (ErrorCode ServiceUnavailableException or InternalFailure)
  while the call itself succeeds, reporting them in FailedPutCount and RequestResponses (same order);
- records are concatenated without delimiters and written as one S3 object when either buffering hint is
  reached first (size in MiB or interval in seconds);
- object keys are <prefix>YYYY/MM/dd/HH/<stream>-<version>-YYYY-MM-dd-HH-mm-ss-<id> in UTC.

Failures are injected through `fail`: one set of record indexes per put_record_batch call, in call order.
"""
from datetime import datetime, timedelta, timezone

MAX_RECORD = 1000 * 1024
MAX_BATCH_RECORDS = 500
MAX_BATCH_BYTES = 4 * 1024 * 1024


class ClientError(Exception):
    def __init__(self, code, message=''):
        super().__init__(f'{code}: {message}')
        self.response = {'Error': {'Code': code, 'Message': message}}


class FakeFirehose:
    def __init__(self, name='bank-txn-to-s3', size_mb=5, interval_s=300, prefix='', fail=None,
                 start=datetime(2026, 12, 1, 10, 0, 0, tzinfo=timezone.utc)):
        self.name, self.size, self.interval, self.prefix = name, size_mb * 1024 * 1024, interval_s, prefix
        self.fail = list(fail or [])
        self.now = start
        self.buffer, self.buffer_started = [], None
        self.objects = {}                               # S3 key -> bytes
        self._ids = 0
        self.calls = []                                 # (api, record count) per request

    # ---- producer API -------------------------------------------------------------------------------
    def put_record(self, DeliveryStreamName, Record):
        self._check(DeliveryStreamName, [Record])
        self.calls.append(('PutRecord', 1))
        return {'RecordId': self._accept(Record['Data']), 'Encrypted': False}

    def put_record_batch(self, DeliveryStreamName, Records):
        self._check(DeliveryStreamName, Records)
        if len(Records) > MAX_BATCH_RECORDS or sum(len(r['Data']) for r in Records) > MAX_BATCH_BYTES:
            raise ClientError('InvalidArgumentException', 'batch over 500 records or 4 MiB')
        self.calls.append(('PutRecordBatch', len(Records)))
        failing = self.fail.pop(0) if self.fail else set()
        responses = []
        for i, r in enumerate(Records):
            if i in failing:
                responses.append({'ErrorCode': 'ServiceUnavailableException', 'ErrorMessage': 'Slow down.'})
            else:
                responses.append({'RecordId': self._accept(r['Data'])})
        return {'FailedPutCount': len(failing & set(range(len(Records)))), 'Encrypted': False,
                'RequestResponses': responses}

    # ---- delivery to S3 -----------------------------------------------------------------------------
    def advance(self, seconds):
        """Move the clock; deliver the buffer if its interval has passed."""
        self.now += timedelta(seconds=seconds)
        if self.buffer and (self.now - self.buffer_started).total_seconds() >= self.interval:
            self._flush('interval')

    def _accept(self, data):
        if not self.buffer:
            self.buffer_started = self.now
        self.buffer.append(data)
        self._ids += 1
        if sum(len(d) for d in self.buffer) >= self.size:
            self._flush('size')
        return f'rec-{self._ids:04d}'

    def _flush(self, reason):
        t = self.now
        key = (f'{self.prefix}{t:%Y/%m/%d/%H}/{self.name}-1-{t:%Y-%m-%d-%H-%M-%S}-'
               f'{len(self.objects) + 1:04d}')
        self.objects[key] = b''.join(self.buffer)
        self.flushes = getattr(self, 'flushes', []) + [(key, len(self.buffer), reason)]
        self.buffer, self.buffer_started = [], None

    @staticmethod
    def _check(name, records):
        if not name:
            raise ClientError('ResourceNotFoundException', 'no stream name')
        for r in records:
            if not isinstance(r.get('Data'), (bytes, bytearray)):
                raise ClientError('InvalidArgumentException', 'Data must be bytes')
            if len(r['Data']) > MAX_RECORD:
                raise ClientError('InvalidArgumentException', 'record larger than 1,000 KiB')
