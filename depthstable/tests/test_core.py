import math

import pytest

import depthstable


def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def _under(fn, limit):
    import time
    t0 = time.perf_counter()
    fn()
    return (time.perf_counter() - t0) <= limit


def _d():
    return depthstable.DepthStable(4, 2)

CASES = [
    ("add_int", lambda: isinstance(_d().add('a', 0.1), int)),
    ("order_empty", lambda: _d().order() == []),
    ("far_first", lambda: (_d().add('near', 0.1), _d().add('far', 0.9), _d().order())[2] == ['far', 'near']),
    ("stable_same", lambda: (_d().add('b', 0.5), _d().add('a', 0.5), _d().order())[2] == ['b', 'a']),
    ("overflow_counts", lambda: ([_d().add('p%d' % i, 0.1) for i in range(5)], _d().overflowed())[1] >= 1),
    ("overflow_still_ordered", lambda: ([_d().add('p%d' % i, 0.1) for i in range(5)], _d().order())[1] == ['p0', 'p1', 'p2', 'p3', 'p4']),
    ("bucket_sum", lambda: (_d().add('a', 0.1), _d().add('b', 0.9), sum(_d().bucket_count(i) for i in range(4)))[2] == 2),
    ("dup_name", lambda: (_d().add('a', 0.1), _raises(lambda: _d().add('a', 0.2)))[1]),
    ("nan_depth", lambda: (_d().add('a', 0.1), _raises(lambda: _d().add('b', float('nan'))))[1]),
    ("inf_depth", lambda: (_d().add('a', 0.1), _raises(lambda: _d().add('b', float('inf'))))[1]),
    ("bad_buckets", lambda: (_d().add('a', 0.1), _raises(lambda: depthstable.DepthStable(0, 2)))[1]),
    ("bad_cap", lambda: (_d().add('a', 0.1), _raises(lambda: depthstable.DepthStable(4, 0)))[1]),
    ("bucket_oob", lambda: (_d().add('a', 0.1), _raises(lambda: _d().bucket_count(9)))[1]),
    ("deterministic", lambda: (_d().add('a', 0.1), _d().order() == _d().order())[1]),
    ("perf_100k", lambda: _under(lambda: ([_d().add('p%d' % i, (i % 97) / 97.0) for i in range(100000)] and [_d().order()] and 1), 0.25)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
