import math

import pytest

import occwindow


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


def _o():
    return occwindow.OccWindow(4, 2, 1)

CASES = [
    ("issue_int", lambda: isinstance(_o().issue(0), int)),
    ("issue_zero", lambda: _o().issue(0) == 0),
    ("collect_true", lambda: (_o().issue(0), _o().collect(0, 0, True))[1] is True),
    ("read_tuple", lambda: (_o().issue(0), _o().collect(0, 0, True), _o().read(0))[2] == (0, True)),
    ("read_none", lambda: _o().read(0) is None),
    ("late_window_ok", lambda: (_o().issue(0), _o().collect(3, 0, True), _o().late())[2] == 0),
    ("late_window_exceeded", lambda: (_o().issue(0), _o().collect(9, 0, True), _o().late())[2] == 1),
    ("expire_frees", lambda: ([_o().issue(0) for _ in range(4)], _o().expire(9))[1] >= 1),
    ("exhaust", lambda: ([_o().issue(0) for _ in range(4)], _o().issue(0))[1] == -1),
    ("frame_regress", lambda: (_o().issue(5), _raises(lambda: _o().issue(1)))[1]),
    ("slot_oob", lambda: (_o().issue(0), _raises(lambda: _o().collect(0, 9, True)))[1]),
    ("visible_bool", lambda: (_o().issue(0), _raises(lambda: _o().collect(0, 0, 1)))[1]),
    ("bad_ttl", lambda: (_o().issue(0), _raises(lambda: occwindow.OccWindow(4, 0, 1)))[1]),
    ("bad_jitter", lambda: (_o().issue(0), _raises(lambda: occwindow.OccWindow(4, 2, -1)))[1]),
    ("perf_100k", lambda: _under(lambda: [(_o().issue(i), _o().expire(i)) for i in range(100000)], 0.2)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
