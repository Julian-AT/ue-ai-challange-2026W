from arena.resources import percentile, summarize_moves


def test_percentile_uses_nearest_rank():
    values = [float(v) for v in range(1, 101)]
    assert percentile(values, 0.5) == 51.0
    assert percentile(values, 0.99) == 100.0
    assert percentile([3.0, 1.0, 2.0], 0.0) == 1.0


def test_percentile_of_nothing_is_zero():
    assert percentile([], 0.99) == 0.0


def test_summarize_moves():
    usage = summarize_moves("simple", [1.0, 2.0, 9.0], games=2, overruns=0, errors=0, rss=181.27)
    assert (usage.moves, usage.p50_ms, usage.max_ms, usage.peak_rss_mb) == (3, 2.0, 9.0, 181.3)
