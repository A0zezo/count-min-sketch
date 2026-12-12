import pytest

from cms import CountMinSketch


def test_counts_are_exact_without_collisions():
    sketch = CountMinSketch(epsilon=0.0001, delta=0.0001)
    for key, count in (("a", 5), ("b", 3), ("c", 1)):
        sketch.add(key, count)
    assert sketch.estimate("a") == 5
    assert sketch.estimate("b") == 3
    assert sketch.estimate("c") == 1
    assert sketch.estimate("missing") == 0


def test_never_underestimates_under_load():
    sketch = CountMinSketch(epsilon=0.01, delta=0.01)
    truth = {}
    for i in range(20000):
        key = f"key{i % 500}"
        sketch.add(key)
        truth[key] = truth.get(key, 0) + 1
    for key, count in truth.items():
        assert sketch.estimate(key) >= count


def test_error_stays_within_the_bound():
    sketch = CountMinSketch(epsilon=0.01, delta=0.01)
    truth = {}
    for i in range(50000):
        key = f"k{i % 2000}"
        sketch.add(key)
        truth[key] = truth.get(key, 0) + 1
    bound = sketch.epsilon * sketch.total
    worst = max(sketch.estimate(k) - v for k, v in truth.items())
    assert worst <= bound


def test_table_dimensions_follow_the_formula():
    sketch = CountMinSketch(epsilon=0.01, delta=0.01)
    assert sketch.width == 272                     # ceil(e / 0.01)
    assert sketch.depth == 5                       # ceil(ln(100))
    assert sketch.memory_bytes() == sketch.width * sketch.depth * 8


def test_default_key_is_not_present():
    sketch = CountMinSketch()
    sketch.add("only")
    assert sketch.estimate("other") == 0
    assert sketch.total == 1


def test_merge_adds_tables():
    a = CountMinSketch(epsilon=0.01, delta=0.01)
    b = CountMinSketch(epsilon=0.01, delta=0.01)
    a.add("x", 2)
    b.add("x", 3)
    a.merge(b)
    assert a.estimate("x") == 5
    assert a.total == 5


def test_merge_rejects_mismatched_sketches():
    with pytest.raises(ValueError):
        CountMinSketch(epsilon=0.01, delta=0.01).merge(CountMinSketch(epsilon=0.02, delta=0.01))


def test_heavy_hitters_finds_the_frequent_keys():
    sketch = CountMinSketch(epsilon=0.001, delta=0.01)
    keys = []
    for i in range(1000):
        sketch.add("hot")
        keys.append("hot")
    for i in range(20):
        sketch.add(f"cold{i}")
        keys.append(f"cold{i}")
    hitters = sketch.heavy_hitters(set(keys), threshold_fraction=0.5)
    assert hitters and hitters[0][0] == "hot"
    assert all(key == "hot" for key, _ in hitters)


def test_validation():
    with pytest.raises(ValueError):
        CountMinSketch(epsilon=0)
    with pytest.raises(ValueError):
        CountMinSketch(delta=1.5)
    with pytest.raises(ValueError):
        CountMinSketch().add("k", -1)
    with pytest.raises(TypeError):
        CountMinSketch().add(5)
