import math

import pytest

import tilecull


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


def _tc(n=16):
    return tilecull.TileCull(n)


def _boxes(n=16):
    return [(float(i % 4), float(i // 4), float(i % 4) + 1.0, float(i // 4) + 1.0) for i in range(n)]

CASES = [
    ("build_bool", lambda: isinstance(_tc().build(_boxes()), bool)),
    ("depth_positive", lambda: (_tc().build(_boxes()), _tc().depth())[1] >= 1),
    ("cull_list", lambda: (_tc().build(_boxes()), isinstance(_tc().cull((0.0, 0.0, 4.0, 4.0)), list))[1]),
    ("cull_all", lambda: (_tc().build(_boxes()), len(_tc().cull((0.0, 0.0, 4.0, 4.0))))[1] == 16),
    ("cull_none", lambda: (_tc().build(_boxes()), _tc().cull((9.0, 9.0, 10.0, 10.0)))[1] == []),
    ("cull_subset", lambda: (_tc().build(_boxes()), _tc().cull((0.0, 0.0, 1.0, 1.0)))[1] == [0]),
    ("cull_sorted", lambda: (_tc().build(_boxes()), _tc().cull((0.0, 0.0, 4.0, 4.0)) == sorted(_tc().cull((0.0, 0.0, 4.0, 4.0))))[1]),
    ("visited_less", lambda: (_tc().build(_boxes()), _tc().cull((0.0, 0.0, 1.0, 1.0)), _tc().visited())[2] < 16),
    ("bad_leaf", lambda: (_tc().build(_boxes()), _raises(lambda: tilecull.TileCull(0)))[1]),
    ("bad_count", lambda: (_tc().build(_boxes()), _raises(lambda: _tc().build(_boxes(7))))[1]),
    ("bad_box", lambda: (_tc().build(_boxes()), _raises(lambda: _tc().build([(1.0, 0.0, 0.0, 1.0)] * 16)))[1]),
    ("bad_frustum", lambda: (_tc().build(_boxes()), _raises(lambda: _tc().cull((1.0, 0.0, 0.0, 1.0))))[1]),
    ("empty_boxes", lambda: (tilecull.TileCull(16).build([]), tilecull.TileCull(16).cull((0.0, 0.0, 1.0, 1.0)) == [])[1]),
    ("deterministic", lambda: (_tc().build(_boxes()), _tc().cull((0.0, 0.0, 4.0, 4.0)) == _tc().cull((0.0, 0.0, 4.0, 4.0)))[1]),
    ("perf_64k", lambda: _under(lambda: ([_tc(65536).build([(0.0, 0.0, 1.0, 1.0)] * 65536)] and [_tc(65536).cull((0.0, 0.0, 2.0, 2.0))] and 1), 0.3)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
