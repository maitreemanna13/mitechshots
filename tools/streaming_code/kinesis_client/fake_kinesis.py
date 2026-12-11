"""An in-memory stand-in for the parts of the boto3 Kinesis client that the examples use.

It is NOT Amazon Kinesis. It exists so the producer and consumer logic on the page can run, with unit tests,
without an AWS account. It follows the documented behaviour the examples depend on:

- a partition key is MD5-hashed to a 128-bit integer, and the record goes to the open shard whose hash key
  range contains it;
- put_records answers per record, in request order, with SequenceNumber/ShardId or ErrorCode/ErrorMessage;
- get_shard_iterator supports TRIM_HORIZON, LATEST, AT_SEQUENCE_NUMBER and AFTER_SEQUENCE_NUMBER;
- an iterator older than five minutes raises ExpiredIteratorException;
- after a split or merge the parent shard is closed: reading it to the end returns NextShardIterator None and
  the ChildShards list.

Sequence numbers here are short decimal strings; real ones are opaque strings of up to 129 digits.
"""
import hashlib
import itertools

MAX_HASH = 2 ** 128 - 1
ITERATOR_TTL_SECONDS = 300


class ClientError(Exception):
    """Mimics botocore's ClientError closely enough for the examples: .response['Error']['Code']."""

    def __init__(self, code, message=''):
        super().__init__(f'{code}: {message}')
        self.response = {'Error': {'Code': code, 'Message': message}}


def hash_key(partition_key):
    return int(hashlib.md5(partition_key.encode('utf-8')).hexdigest(), 16)


class _Shard:
    def __init__(self, shard_id, start, end, parents=()):
        self.id, self.start, self.end, self.parents = shard_id, start, end, list(parents)
        self.records = []           # (sequence_number, partition_key, data)
        self.closed = False
        self.children = []


class FakeKinesis:
    def __init__(self, shard_count=1, clock=None):
        self._seq = itertools.count(1001)
        self._ids = itertools.count(0)
        self._iterators = {}
        self.clock = clock or (lambda: 0.0)
        self.throttle = []          # per put_records call: set of request indexes to reject, consumed in order
        self.shards = []
        step = (MAX_HASH + 1) // shard_count
        for i in range(shard_count):
            end = MAX_HASH if i == shard_count - 1 else (i + 1) * step - 1
            self.shards.append(_Shard(self._next_id(), i * step, end))

    # ---- helpers -------------------------------------------------------------------------------------------
    def _next_id(self):
        return f'shardId-{next(self._ids):012d}'

    def _shard(self, shard_id):
        for s in self.shards:
            if s.id == shard_id:
                return s
        raise ClientError('ResourceNotFoundException', shard_id)

    def _route(self, partition_key):
        h = hash_key(partition_key)
        return next(s for s in self.shards if not s.closed and s.start <= h <= s.end)

    def _append(self, partition_key, data):
        shard = self._route(partition_key)
        seq = str(next(self._seq))
        shard.records.append((seq, partition_key, data))
        return shard.id, seq

    def _iterator(self, shard_id, position):
        token = f'it-{len(self._iterators)}'
        self._iterators[token] = (shard_id, position, self.clock())
        return token

    # ---- producer API ----------------------------------------------------------------------------------------
    def put_record(self, StreamName, Data, PartitionKey, **_):
        shard_id, seq = self._append(PartitionKey, Data)
        return {'ShardId': shard_id, 'SequenceNumber': seq}

    def put_records(self, StreamName, Records, **_):
        if len(Records) > 500:
            raise ClientError('ValidationException', 'at most 500 records per request')
        reject = self.throttle.pop(0) if self.throttle else set()
        out, failed = [], 0
        for i, r in enumerate(Records):
            if i in reject:
                failed += 1
                out.append({'ErrorCode': 'ProvisionedThroughputExceededException',
                            'ErrorMessage': 'Rate exceeded for shard (fake)'})
            else:
                shard_id, seq = self._append(r['PartitionKey'], r['Data'])
                out.append({'ShardId': shard_id, 'SequenceNumber': seq})
        return {'FailedRecordCount': failed, 'Records': out}

    # ---- consumer API ----------------------------------------------------------------------------------------
    def list_shards(self, StreamName=None, **_):
        return {'Shards': [{'ShardId': s.id,
                            'ParentShardId': s.parents[0] if s.parents else None,
                            'AdjacentParentShardId': s.parents[1] if len(s.parents) > 1 else None,
                            'HashKeyRange': {'StartingHashKey': str(s.start), 'EndingHashKey': str(s.end)},
                            'SequenceNumberRange': {'EndingSequenceNumber': s.records[-1][0] if s.closed and s.records else None}}
                           for s in self.shards]}

    def get_shard_iterator(self, StreamName, ShardId, ShardIteratorType, StartingSequenceNumber=None, **_):
        shard = self._shard(ShardId)
        seqs = [r[0] for r in shard.records]
        if ShardIteratorType == 'TRIM_HORIZON':
            pos = 0
        elif ShardIteratorType == 'LATEST':
            pos = len(seqs)
        elif ShardIteratorType in ('AT_SEQUENCE_NUMBER', 'AFTER_SEQUENCE_NUMBER'):
            if StartingSequenceNumber not in seqs:
                raise ClientError('InvalidArgumentException', 'unknown sequence number')
            pos = seqs.index(StartingSequenceNumber) + (ShardIteratorType == 'AFTER_SEQUENCE_NUMBER')
        else:
            raise ClientError('InvalidArgumentException', ShardIteratorType)
        return {'ShardIterator': self._iterator(ShardId, pos)}

    def get_records(self, ShardIterator, Limit=10000, **_):
        if ShardIterator not in self._iterators:
            raise ClientError('InvalidArgumentException', 'unknown iterator')
        shard_id, pos, issued = self._iterators.pop(ShardIterator)
        if self.clock() - issued > ITERATOR_TTL_SECONDS:
            raise ClientError('ExpiredIteratorException', 'Iterator expired')
        shard = self._shard(shard_id)
        batch = shard.records[pos:pos + Limit]
        new_pos = pos + len(batch)
        resp = {'Records': [{'SequenceNumber': s, 'PartitionKey': k, 'Data': d} for s, k, d in batch],
                'MillisBehindLatest': 0}
        if shard.closed and new_pos >= len(shard.records):
            resp['NextShardIterator'] = None                      # end of a closed shard
            resp['ChildShards'] = [{'ShardId': c} for c in shard.children]
        else:
            resp['NextShardIterator'] = self._iterator(shard_id, new_pos)
        return resp

    # ---- resharding (the admin side; provisioned mode) -------------------------------------------------------
    def split_shard(self, StreamName, ShardToSplit, NewStartingHashKey, **_):
        parent = self._shard(ShardToSplit)
        mid = int(NewStartingHashKey)
        low = _Shard(self._next_id(), parent.start, mid - 1, [parent.id])
        high = _Shard(self._next_id(), mid, parent.end, [parent.id])
        parent.closed, parent.children = True, [low.id, high.id]
        self.shards += [low, high]
        return {}
