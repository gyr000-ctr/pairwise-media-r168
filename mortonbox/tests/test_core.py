import math

import pytest

import mortonbox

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


IT = [(0, 0, 'a'), (1, 1, 'b'), (2, 2, 'c'), (3, 0, 'd')]


def _m():
    return mortonbox.MortonBox(4)

CASES = [
    ('encode_int', lambda: isinstance(_m().encode(0, 0), int)),
    ('encode_zero', lambda: _m().encode(0, 0) == 0),
    ('query_list', lambda: isinstance(_m().box_query(IT, 0, 0, 3, 3), list)),
    ('query_all', lambda: (_m().box_query(IT, 0, 0, 3, 3), sorted(_m().box_query(IT, 0, 0, 3, 3)))[1] == ['a', 'b', 'c', 'd']),
    ('query_narrow', lambda: _m().box_query(IT, 0, 0, 0, 0) == ['a']),
    ('query_matches_scan', lambda: (_m().box_query(IT, 1, 1, 2, 2), sorted(t for x, y, t in IT if 1 <= x <= 2 and 1 <= y <= 2))[1]),
    ('query_outside', lambda: _m().box_query(IT, 0, 3, 0, 3) == []),
    ('intervals_bound', lambda: (_m().intervals(0, 0, 3, 3), _m().intervals(0, 0, 3, 3) <= 16)[1]),
    ('sort_sorted', lambda: (_m().sort_keys(IT), [k for k, _ in _m().sort_keys(IT)] == sorted(k for k, _ in _m().sort_keys(IT)))[1]),
    ('negative_coord', lambda: (_m().encode(0, 0), _raises(lambda: _m().encode(-1, 0)))[1]),
    ('bool_coord', lambda: (_m().encode(0, 0), _raises(lambda: _m().encode(True, 0)))[1]),
    ('coord_range', lambda: (_m().encode(0, 0), _raises(lambda: _m().encode(16, 0)))[1]),
    ('box_reversed', lambda: (_m().encode(0, 0), _raises(lambda: _m().box_query(IT, 3, 0, 1, 2)))[1]),
    ('bad_bits', lambda: (_m().encode(0, 0), _raises(lambda: mortonbox.MortonBox(0)))[1]),
    ('perf_100k', lambda: _under(lambda: ([_m().sort_keys([(i % 16, (i // 16) % 16, 't%d' % i) for i in range(100000)])] and [_m().box_query(IT, 0, 0, 3, 3)] and 1), 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
