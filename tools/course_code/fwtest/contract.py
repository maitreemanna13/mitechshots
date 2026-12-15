"""The same contract checks run against every reader plug-in."""


def returns_dicts(cls):
    rows, _ = cls('claims').read(None)
    return bool(rows) and all(isinstance(r, dict) for r in rows)


def same_keys(cls):
    rows, _ = cls('claims').read(None)
    return all(isinstance(r, dict) for r in rows) and len({tuple(sorted(r)) for r in rows}) == 1


def resumes_from_state(cls):
    reader = cls('claims')
    _, state = reader.read(None)
    again, _ = reader.read(state)
    return again == []                                  # nothing new at source, so nothing read again


def clear_error(cls):
    try:
        cls('no_such_source').read(None)
    except LookupError as e:
        return not isinstance(e, KeyError)              # KeyError is a LookupError, but not the agreed one
    except Exception:                                   # noqa: BLE001
        return False
    return False


CHECKS = [returns_dicts, same_keys, resumes_from_state, clear_error]
