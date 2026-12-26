"""Measure elapsed time, including time spent waiting for network responses."""

from contextlib import contextmanager
from time import perf_counter


def elapsed_ms(start):
    return round((perf_counter() - start) * 1000, 3)


@contextmanager
def measure(timings, name):
    """A 'with' block records one operation without suppressing failures."""
    start = perf_counter()
    yield
    timings[name] = elapsed_ms(start)
