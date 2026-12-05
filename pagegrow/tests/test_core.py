import math

import pytest

import pagegrow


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


def _p():
    return pagegrow.PageGrow(4)

CASES = [
    ("alloc_int", lambda: isinstance(_p().alloc(3), int)),
    ("alloc_zero", lambda: _p().alloc(3) == 0),
    ("pages_one", lambda: (_p().alloc(3), _p().pages())[1] == 1),
    ("grows_to_two", lambda: (_p().alloc(5), _p().pages())[1] == 2),
    ("free_true", lambda: (_p().alloc(3), _p().free(0))[1] is True),
    ("free_twice", lambda: (_p().alloc(3), _p().free(0), _p().free(0))[2] is False),
    ("reuse_no_growth", lambda: (_p().alloc(4), _p().free(0), _p().alloc(1), _p().pages())[3] == 1),
    ("slot_page", lambda: (_p().alloc(5), _p().slot_page(4))[1] >= 1),
    ("compact_int", lambda: (_p().alloc(5), isinstance(_p().compact(), int))[1]),
    ("bad_n", lambda: (_p().alloc(1), _raises(lambda: _p().alloc(0)))[1]),
    ("huge_n", lambda: (_p().alloc(1), _raises(lambda: _p().alloc(10 ** 9)))[1]),
    ("slot_oob", lambda: (_p().alloc(1), _raises(lambda: _p().slot_page(99)))[1]),
    ("bad_page", lambda: (_p().alloc(1), _raises(lambda: pagegrow.PageGrow(0)))[1]),
    ("empty_compact", lambda: pagegrow.PageGrow(4).compact() == 0),
    ("perf_1m", lambda: _under(lambda: [(_p().alloc(1), _p().free(i % 8)) for i in range(1000000)], 0.3)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
